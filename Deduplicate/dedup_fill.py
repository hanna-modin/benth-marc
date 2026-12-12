"""Title-level deduplication: keep the largest copy of a dataset and fill its empty values from the other copies.

Used by Deduplicate/deduplicate.ipynb (cell "Remove title duplicates"); replaces the manual choice of one source per
title (Deduplicate/dataset_deduplication_manual.xlsx, no longer read). User decisions 2026-12-12:

- A copy = sourceDatabase + datasetKey. Per datasetTitle with more than one copy, the copy with the MOST records is
  kept (tie: OBIS, GBIF, CRITTERBASE, OGSL), unless the curator names the copy to keep in sheet `titles` of
  Deduplicate/copy_pairs_manual.xlsx (column keep, with the reason in keep_why; user decision 2026-12-12). Column
  kept_because (sheet titles and the log) says why each kept copy was kept. Every other copy (donor, largest first) is matched record by record with
  the kept copy (occurrenceID = verbatimID, then content keys, see LEVELS).
- A donor whose matched share (matched donor records / donor records) is at least MIN_MATCH_SHARE (0.9) is a copy.
  Below it, the curator decides per pair in Deduplicate/copy_pairs_manual.xlsx (decision "copy" / "not a copy");
  the step stops while a pair has no decision (the file is updated with the new pairs, decisions kept).
- Copy: matched donor records fill EMPTY values of the kept record, per column group (GROUPS), only where the kept
  record's filled members of the group agree with the donor; column filledFrom names the donor copy and the columns.
  Donor flaggedComment parts whose words match a filled group (TOPIC_WORDS) are appended to the kept record's
  flaggedComment and the record is flagged. ALL records of the donor copy are then removed (matched or not), as the
  old method did.
- Not a copy: the donor is kept unchanged (nothing filled, nothing removed).
DOI, citation, license, identifiers and taxonomy are never filled: they stay with the kept record.
"""
from pathlib import Path

import numpy as np
import pandas as pd

MIN_MATCH_SHARE = 0.9
SOURCE_ORDER = {'OBIS': 0, 'GBIF': 1, 'CRITTERBASE': 2, 'OGSL': 3}
DECISIONS = {'copy', 'not a copy'}
MANUAL_COLUMNS = ['datasetTitle', 'copy_a', 'copy_b', 'kept', 'kept_records', 'donor', 'donor_records', 'matched',
                  'match_share', 'donor_unmatched_no_counterpart', 'suggestion', 'decision', 'note']
TITLE_COLUMNS = ['datasetTitle', 'copies', 'kept_by_rule', 'keep', 'keep_why', 'kept', 'kept_because',
                 'previous_choice', 'note']
TITLE_KEPT = ['keep', 'keep_why', 'previous_choice', 'note']   # curator / one-off columns kept on rebuild

GROUPS = {
    'count': ['individualCount'],
    'density': ['density', 'densityUnit'],
    'biomass': ['biomass', 'biomassUnit', 'biomassType'],
    'area': ['areaSampled', 'areaSampledUnit'],
    'volume': ['volumeSampled_m3'],
    'trawlingDistance': ['trawlingDistance_m'],
    'samplingEffort': ['samplingEffort'],
    'depth': ['minimumDepthInMeters', 'maximumDepthInMeters', 'verbatimDepth'],
    'stopPosition': ['decimalLatitudeStop', 'decimalLongitudeStop'],
    'coordinateUncertainty': ['coordinateUncertaintyInMeters'],
    'footprintWKT': ['footprintWKT'],
    'startDate': ['year', 'startMonthOfYear', 'startDayOfYear'],
    'endDate': ['endMonthOfYear', 'endDayOfYear'],
    'verbatimDate': ['verbatimDate'],
    'gear': ['gear', 'gearCategory'],
    'meshSize': ['meshSize_mm'],
    'sieveFraction': None,  # the column name with µ, taken from the data
    'lifeStage': ['lifeStage'],
    'sex': ['sex'],
    'identificationQualifier': ['identificationQualifier'],
    'waterBody': ['waterBody'],
    'eventRemarks': ['eventRemarks'],
    'occurrenceRemarks': ['occurrenceRemarks'],
}
TOPIC_WORDS = {
    'count': ['count', 'individuals', 'percentage'],
    'density': ['density', 'per m2', 'individuals per', 'reference area', 'observedindividualcount'],
    'biomass': ['biomass', 'weight', 'weighed'],
    'area': ['area', 'sampled'],
    'volume': ['volume'],
    'depth': ['depth'],
    'startDate': ['date', 'year', 'day'],
    'endDate': ['date', 'day'],
    'verbatimDate': ['date'],
    'gear': ['gear'],
    'stopPosition': ['position', 'longitude', 'latitude'],
}


def _part(x):
    return x.astype('string').fillna('NA')


def _num(x, nd):
    return _part(x.astype('float64').round(nd))


def _txt(x):
    return _part(x.astype('string').str.strip().str.lower())


KEY_PARTS = {
    'taxon': lambda f: _part(f['acceptedAphiaID']),
    'verbatimName': lambda f: _txt(f['verbatimScientificName']),
    'date': lambda f: _part(f['year']) + '|' + _part(f['startDayOfYear']),
    'year': lambda f: _part(f['year']),
    'position': lambda f: _num(f['decimalLatitudeStart'], 2) + '|' + _num(f['decimalLongitudeStart'], 2),
    'depth': lambda f: _num(f['minimumDepthInMeters'], 0) + '|' + _num(f['maximumDepthInMeters'], 0),
    'values': lambda f: _num(f['individualCount'], 3) + '|' + _num(f['density'], 3) + '|' + _num(f['biomass'], 4),
    'stage': lambda f: _txt(f['lifeStage']) + '|' + _txt(f['sex']),
}
# after occurrenceID: most specific first; each level sees only records still unmatched and accepts a match only where
# the key is unique in both copies. Day-free levels: copies whose dates differ by a time zone (SOURCE_ERRORS OG-22).
LEVELS = [
    ('taxon+date+pos+depth+values+stage', ['taxon', 'date', 'position', 'depth', 'values', 'stage']),
    ('taxon+date+pos+values', ['taxon', 'date', 'position', 'values']),
    ('taxon+date+pos+depth', ['taxon', 'date', 'position', 'depth']),
    ('taxon+date+pos', ['taxon', 'date', 'position']),
    ('verbatimName+date+pos+depth+values', ['verbatimName', 'date', 'position', 'depth', 'values']),
    ('verbatimName+date+pos', ['verbatimName', 'date', 'position']),
    ('taxon+year+pos+depth+values', ['taxon', 'year', 'position', 'depth', 'values']),
    ('taxon+year+pos', ['taxon', 'year', 'position']),
]
BASE = ['taxon', 'date', 'position']
VBASE = ['verbatimName', 'date', 'position']


def make_key(frame, parts):
    out = None
    for p in parts:
        k = KEY_PARTS[p](frame)
        out = k if out is None else out + '#' + k
    return out


def _unique(keys):
    vc = keys.value_counts()
    return set(vc[vc == 1].index)


def _equal(a, b):
    if pd.api.types.is_numeric_dtype(a) and pd.api.types.is_numeric_dtype(b):
        a = a.astype('float64'); b = b.astype('float64')
        return pd.Series(np.isclose(a, b, rtol=1e-4, atol=1e-9), index=a.index) & a.notna() & b.notna()
    return (a.astype('string') == b.astype('string')).fillna(False)


def match_copies(K, D, fill_cols):
    """kept index -> donor index (Series, NA = unmatched), match method (Series)"""
    match = pd.Series(pd.NA, index=K.index, dtype='object')
    method = pd.Series('', index=K.index)
    kid, did = K['verbatimID'].astype('string'), D['verbatimID'].astype('string')
    if kid.notna().any() and did.notna().any():
        ku, du = _unique(kid.dropna()), _unique(did.dropna())
        lookup = pd.Series(D.index, index=did).loc[lambda s: s.index.isin(du)]
        ok = (kid.isin(du) & kid.isin(ku)).fillna(False)
        match[ok] = lookup.reindex(kid[ok]).values
        method[ok] = 'occurrenceID'
    for name, parts in LEVELS:
        rest = match.isna()
        Dr = D.loc[~D.index.isin(set(match.dropna()))]
        if not rest.any() or Dr.empty:
            break
        kk, dk = make_key(K.loc[rest], parts), make_key(Dr, parts)
        ku, du = _unique(kk), _unique(dk)
        lookup = pd.Series(Dr.index, index=dk).loc[lambda s: s.index.isin(du)]
        ok = kk.isin(du) & kk.isin(ku)
        match.loc[ok[ok].index] = lookup.reindex(kk[ok]).values
        method.loc[ok[ok].index] = name
    # groups still ambiguous under the base key, equal size in both copies, donor records identical in every fill
    # column: the pairing order cannot change what is filled, so pair them in order
    rest = match.isna()
    Dr = D.loc[~D.index.isin(set(match.dropna()))]
    if rest.any() and not Dr.empty:
        kk, dk = make_key(K.loc[rest], BASE), make_key(Dr, BASE)
        kg, dg = kk.groupby(kk).groups, dk.groupby(dk).groups
        for key_, didx in dg.items():
            kidx = kg.get(key_)
            if kidx is None or len(kidx) != len(didx) or len(didx) < 2:
                continue
            if len(Dr.loc[didx, fill_cols].astype('string').drop_duplicates()) != 1:
                continue
            match.loc[list(kidx)] = list(didx)
            method.loc[list(kidx)] = 'identical records paired'
    return match, method


def _comment_parts(text):
    if not isinstance(text, str):
        return []
    return [p.strip() for p in text.split(';') if p.strip()]


def pair_key(title, a, b):
    """order-free key of a pair (a harvest with other sizes can swap kept and donor)"""
    x, y = sorted([a, b])
    return f'{title}||{x}||{y}'


def read_decisions(path):
    """{'pairs': sheet pairs, 'titles': sheet titles} of copy_pairs_manual.xlsx (empty tables if missing)"""
    path = Path(path)
    out = {'pairs': pd.DataFrame(columns=MANUAL_COLUMNS), 'titles': pd.DataFrame(columns=TITLE_COLUMNS)}
    if not path.exists():
        return out
    sheets = pd.read_excel(path, sheet_name=None)
    manual = sheets.get('pairs', out['pairs'])
    bad = manual['decision'].notna() & ~manual['decision'].astype(str).str.strip().isin(DECISIONS)
    if bad.any():
        raise ValueError(f"{path}: decision must be one of {sorted(DECISIONS)} (or empty):\n"
                         f"{manual.loc[bad, ['datasetTitle', 'copy_a', 'copy_b', 'decision']].to_string()}")
    titles = sheets.get('titles', out['titles'])
    for c in TITLE_COLUMNS:
        if c not in titles.columns:
            titles[c] = pd.NA
    no_why = titles['keep'].notna() & titles['keep_why'].isna()
    if no_why.any():
        raise ValueError(f"{path} (sheet titles): keep_why must say why the curator keeps that copy:\n"
                         f"{titles.loc[no_why, ['datasetTitle', 'keep']].to_string()}")
    out.update(pairs=manual, titles=titles)
    return out


def _fmt_copies(cg):
    return '\n'.join(f"{c} ({n:,})" for c, n in zip(cg['copy'], cg['n']))


def choose_kept(sizes, titles):
    """Kept copy per title: the curator's keep (sheet titles), else the most records (tie: SOURCE_ORDER).
    keep may be a full copy (sourceDatabase|datasetKey) or a sourceDatabase that has one copy in the title.
    Returns a table with TITLE_COLUMNS (without the curator columns' old values) and stops on invalid keeps."""
    curator = {}
    for _, r in titles.iterrows():
        if pd.notna(r.get('keep')):
            curator[str(r['datasetTitle']).strip()] = (str(r['keep']).strip(), str(r['keep_why']).strip())
    rows, bad = [], []
    for t, cg in sizes.groupby('title', sort=True):
        rule = cg.iloc[0]['copy']
        n1 = cg.iloc[0]['n']
        n2 = cg.iloc[1]['n']
        if n1 > n2:
            because = f"most records ({n1:,} vs {n2:,} in {cg.iloc[1]['copy']})"
        else:
            because = f"tie in records ({n1:,}): source order OBIS, GBIF, CRITTERBASE, OGSL"
        kept = rule
        if t in curator:
            keep, why = curator[t]
            hit = cg.loc[(cg['copy'] == keep) | (cg['copy'].str.split('|').str[0] == keep), 'copy']
            if len(hit) != 1:
                bad.append((t, keep))
                continue
            kept = hit.iloc[0]
            because = f"curator's choice: {why}" + ('' if kept != rule else ' (also the rule: ' + because + ')')
        rows.append({'datasetTitle': t, 'copies': _fmt_copies(cg), 'kept_by_rule': rule, 'kept': kept,
                     'kept_because': because})
    if bad:
        raise ValueError('sheet titles: keep must be one copy of the title (sourceDatabase|datasetKey as in column '
                         'copies, or a sourceDatabase with one copy in the title):\n'
                         + '\n'.join(f'  {t}: {k}' for t, k in bad))
    return pd.DataFrame(rows, columns=['datasetTitle', 'copies', 'kept_by_rule', 'kept', 'kept_because'])


def deduplicate_titles(df, decisions):
    """decisions: read_decisions() of copy_pairs_manual.xlsx. Returns (deduplicated df with filledFrom, pair table
    of every pair, removed-records table, undecided pairs table, titles table (kept copy and why))."""
    if isinstance(decisions, pd.DataFrame):
        decisions = {'pairs': decisions, 'titles': pd.DataFrame(columns=TITLE_COLUMNS)}
    titles_manual = decisions['titles']
    decisions = decisions['pairs']
    groups = {g: (c if c is not None else [x for x in df.columns if x.startswith('sieveFraction')])
              for g, c in GROUPS.items()}
    fill_cols = [c for cols in groups.values() for c in cols]
    df = df.copy()
    if 'filledFrom' not in df.columns:
        df['filledFrom'] = pd.Series(pd.NA, index=df.index, dtype='string')
    for c in fill_cols:  # empty text / -999 = missing (as the merge does)
        if pd.api.types.is_numeric_dtype(df[c]):
            df[c] = df[c].mask(df[c] == -999)
        else:
            df[c] = df[c].astype('string').str.strip().replace('', pd.NA)
    decided = {}
    for _, r in decisions.iterrows():
        if pd.notna(r.get('decision')):
            decided[pair_key(str(r['datasetTitle']).strip(), str(r['copy_a']), str(r['copy_b']))] = \
                str(r['decision']).strip()
    title = df['datasetTitle'].astype('string').str.strip()
    copy = df['sourceDatabase'].astype('string') + '|' + df['datasetKey'].astype('string')
    info = pd.DataFrame({'title': title, 'copy': copy}).dropna()
    sizes = info.groupby(['title', 'copy']).size().rename('n').reset_index()
    sizes = sizes[sizes.groupby('title')['copy'].transform('size') > 1]
    sizes['src'] = sizes['copy'].str.split('|').str[0].map(SOURCE_ORDER).fillna(9)
    sizes = sizes.sort_values(['title', 'n', 'src'], ascending=[True, False, True])
    titles = choose_kept(sizes, titles_manual)
    kept_of = dict(zip(titles['datasetTitle'], titles['kept']))
    because_of = dict(zip(titles['datasetTitle'], titles['kept_because']))

    remove = pd.Series(False, index=df.index)
    remove_reason = pd.Series('', index=df.index)
    log = []
    for t, cg in sizes.groupby('title', sort=True):
        kept_copy = kept_of[t]
        k_idx = info.index[(info['title'] == t) & (info['copy'] == kept_copy)]
        for _, d in cg[cg['copy'] != kept_copy].iterrows():
            d_idx = info.index[(info['title'] == t) & (info['copy'] == d['copy'])]
            K, D = df.loc[k_idx], df.loc[d_idx]
            match, method = match_copies(K, D, fill_cols)
            m = match.dropna()
            share = len(set(m.values)) / len(D)
            Du = D.loc[~D.index.isin(set(m.values))]
            in_kept = (Du['verbatimID'].astype('string').isin(set(K['verbatimID'].dropna().astype('string'))).fillna(False)
                       | make_key(Du, BASE).isin(set(make_key(K, BASE)))
                       | make_key(Du, VBASE).isin(set(make_key(K, VBASE))))
            a, b = sorted([kept_copy, d['copy']])
            row = {'datasetTitle': t, 'copy_a': a, 'copy_b': b, 'kept': kept_copy,
                   'kept_because': because_of[t], 'kept_records': len(K),
                   'donor': d['copy'], 'donor_records': len(D), 'matched': len(m), 'match_share': round(share, 3),
                   'donor_unmatched_no_counterpart': int((~in_kept).sum())}
            if share >= MIN_MATCH_SHARE:
                row['decision_used'] = 'copy (match share >= %.0f %%)' % (100 * MIN_MATCH_SHARE)
            else:
                decision = decided.get(pair_key(t, kept_copy, d['copy']))
                row['decision_used'] = decision if decision else 'UNDECIDED'
                if decision != 'copy':   # not a copy, or undecided (the notebook stops then)
                    log.append(row)
                    continue
            Dm = D.loc[m.values]; Dm.index = m.index
            filled_note = pd.Series('', index=m.index)
            n_cells = carried = 0
            for g, cols in groups.items():
                kv, dv = df.loc[m.index, cols], Dm[cols]
                fillable = kv.isna() & dv.notna()
                if not fillable.any().any():
                    continue
                agree = pd.DataFrame({c: _equal(kv[c], dv[c]) for c in cols})
                contradict = (kv.notna() & dv.notna() & ~agree).any(axis=1)
                rows_fill = fillable.any(axis=1) & ~contradict
                for c in cols:
                    cells = fillable[c] & rows_fill
                    if cells.any():
                        idx = cells[cells].index
                        df.loc[idx, c] = dv.loc[idx, c].values
                        filled_note.loc[idx] = filled_note.loc[idx] + ', ' + c
                        n_cells += int(cells.sum())
                words = TOPIC_WORDS.get(g)
                if words:
                    for i in rows_fill[rows_fill].index:
                        parts = [p for p in _comment_parts(Dm.at[i, 'flaggedComment'])
                                 if any(w in p.lower() for w in words)]
                        if not parts:
                            continue
                        have = _comment_parts(df.at[i, 'flaggedComment'])
                        new = [p for p in parts if p not in have]
                        if new:
                            df.at[i, 'flaggedComment'] = '; '.join(have + new)
                            df.at[i, 'flagged'] = True
                            carried += 1
            src, key = d['copy'].split('|', 1)
            has = filled_note.ne('')
            note = f'{src} copy {key}: ' + filled_note[has].str.lstrip(', ')
            old = df.loc[note.index, 'filledFrom']
            df.loc[note.index, 'filledFrom'] = np.where(old.isna(), note, old.astype(str) + ' | ' + note)
            remove.loc[d_idx] = True     # every donor record (user decision 2026-12-12: drop, as before)
            remove_reason.loc[d_idx] = f'copy of {kept_copy}'
            row.update({'records_filled': int(has.sum()), 'cells_filled': n_cells,
                        'records_with_carried_comment': carried, 'donor_records_removed': len(D)})
            log.append(row)
    log = pd.DataFrame(log)
    removed = df.loc[remove, ['sourceDatabase', 'datasetKey', 'datasetTitle', 'sourceID']].assign(reason=remove_reason[remove])
    undecided = log[log['decision_used'].eq('UNDECIDED')] if len(log) else log
    return df.loc[~remove].copy(), log, removed, undecided, titles


def update_manual(path, log, titles, suggestions=None, previous=None):
    """Write copy_pairs_manual.xlsx: sheet pairs = every pair below MIN_MATCH_SHARE (suggestion/decision/note of
    existing rows kept, matched order-free; numbers refreshed); sheet titles = every title with more than one copy
    (keep/keep_why/previous_choice/note kept; copies, kept and kept_because refreshed). Rows no longer current go to
    sheet not_current. Writes only when the content changes. suggestions: {pair_key: text} for new pair rows;
    previous: {datasetTitle: text} for previous_choice of new title rows. Returns True if the file was written."""
    path = Path(path)
    old_all = read_decisions(path)
    old, old_t = old_all['pairs'], old_all['titles']
    low = log[log['match_share'] < MIN_MATCH_SHARE].copy() if len(log) else pd.DataFrame(columns=MANUAL_COLUMNS)
    low['_k'] = [pair_key(t, a, b) for t, a, b in zip(low['datasetTitle'], low['copy_a'], low['copy_b'])]
    keep_cols = ['suggestion', 'decision', 'note']
    if len(old):
        old['_k'] = [pair_key(str(t).strip(), str(a), str(b)) for t, a, b in zip(old['datasetTitle'], old['copy_a'], old['copy_b'])]
        low = low.drop(columns=[c for c in keep_cols if c in low.columns]).merge(
            old[['_k'] + keep_cols], on='_k', how='left')
        gone = old[~old['_k'].isin(set(low['_k']))].drop(columns='_k')
    else:
        for c in keep_cols:
            low[c] = pd.NA
        gone = old.iloc[0:0]
    if suggestions:
        low['suggestion'] = low['suggestion'].astype('object')
        miss = low['suggestion'].isna()
        low.loc[miss, 'suggestion'] = low.loc[miss, '_k'].map(suggestions)
    pairs = low[MANUAL_COLUMNS].sort_values(['datasetTitle', 'copy_a']).reset_index(drop=True)

    tt = titles.copy()
    if len(old_t):
        ot = old_t.copy()
        ot['datasetTitle'] = ot['datasetTitle'].astype(str).str.strip()
        tt = tt.merge(ot[['datasetTitle'] + TITLE_KEPT], on='datasetTitle', how='left')
        gone_t = old_t[~ot['datasetTitle'].isin(set(tt['datasetTitle']))]
    else:
        for c in TITLE_KEPT:
            tt[c] = pd.NA
        gone_t = old_t.iloc[0:0]
    if previous:
        tt['previous_choice'] = tt['previous_choice'].astype('object')
        miss = tt['previous_choice'].isna()
        tt.loc[miss, 'previous_choice'] = tt.loc[miss, 'datasetTitle'].map(previous)
    tt = tt[TITLE_COLUMNS].sort_values('datasetTitle').reset_index(drop=True)

    def same(a, b):
        if a.shape != b.shape:
            return False
        return a.astype(str).replace('<NA>', 'nan').reset_index(drop=True).equals(
            b.astype(str).replace('<NA>', 'nan').reset_index(drop=True))
    if path.exists() and same(pairs, old[MANUAL_COLUMNS] if len(old) else old.reindex(columns=MANUAL_COLUMNS)) \
            and same(tt, old_t[TITLE_COLUMNS]) and not len(gone) and not len(gone_t):
        return False

    readme = pd.DataFrame({'sheet': ['pairs'] * len(MANUAL_COLUMNS) + ['titles'] * len(TITLE_COLUMNS) + ['not_current'],
                           'column': MANUAL_COLUMNS + TITLE_COLUMNS + [''], 'meaning': [
        'Dataset title shared by the two copies.',
        'Copy = sourceDatabase|datasetKey (the pair is matched order-free: copy_a/copy_b sorted).',
        'Second copy of the pair.',
        'Copy kept (see sheet titles: most records, or the curator\'s keep).',
        'Records of the kept copy (input of Deduplicate).',
        'Other copy (donor): filled from and removed if decision = copy.',
        'Records of the donor copy.',
        'Donor records matched to a kept record (occurrenceID, then taxon/date/position/depth/values keys).',
        f'matched / donor_records. Pairs with a share >= {MIN_MATCH_SHARE} are copies without a decision; only pairs '
        'below it are listed here.',
        'Donor records whose occurrenceID and taxon+date+position are not in the kept copy (may still be the same '
        'records, e.g. other positions per grab).',
        "Claude's suggestion with evidence (not a decision).",
        'CURATOR: "copy" = fill the kept copy from the donor and remove ALL donor records; "not a copy" = keep the donor '
        'unchanged. The step stops while a pair has no decision.',
        'CURATOR: free note.',
        'Dataset title with more than one copy (all titles, also those whose copies match >= 90 %).',
        'Its copies (sourceDatabase|datasetKey) with their records in the input of Deduplicate.',
        'Copy the rule keeps: most records (tie: OBIS, GBIF, CRITTERBASE, OGSL).',
        'CURATOR: copy to keep instead of the rule (a copy as in column copies, without the record count, or just its '
        'sourceDatabase if the title has one copy from it). Empty = the rule. The other copies are filled into it.',
        'CURATOR: why that copy is kept (required when keep is filled; written into kept_because).',
        'Copy kept in this run.',
        "Why it is kept: the rule (record counts) or the curator's choice with keep_why.",
        'Source chosen per title by the old method (Deduplicate/dataset_deduplication_manual.xlsx, retired '
        '2026-12-12; information only).',
        'CURATOR: free note.',
        'Rows of either sheet that are no longer current (pair no longer below the cut-off, title no longer with '
        'more than one copy); kept for reference, not read.']})
    earlier = (pd.read_excel(path, sheet_name=None).get('not_current', pd.DataFrame()) if path.exists()
               else pd.DataFrame())   # rows moved there by earlier runs
    with pd.ExcelWriter(path) as xw:
        pairs.to_excel(xw, sheet_name='pairs', index=False)
        tt.to_excel(xw, sheet_name='titles', index=False)
        if len(gone) or len(gone_t) or len(earlier):
            pd.concat([earlier, gone.assign(sheet='pairs'), gone_t.assign(sheet='titles')], ignore_index=True)\
                .to_excel(xw, sheet_name='not_current', index=False)
        readme.to_excel(xw, sheet_name='readme', index=False)
    return True
