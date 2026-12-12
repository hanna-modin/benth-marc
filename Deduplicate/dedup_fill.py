"""Title-level deduplication: keep the largest copy of a dataset and fill its empty values from the other copies.

Used by Deduplicate/deduplicate.ipynb (cell "Remove title duplicates"); replaces the manual choice of one source per
title (Deduplicate/dataset_deduplication_manual.xlsx, no longer read). User decisions 2026-12-12:

- A copy = sourceDatabase + datasetKey. Per datasetTitle with more than one copy, the copy with the MOST records is
  kept (tie: OBIS, GBIF, CRITTERBASE, OGSL). Every other copy (donor, largest first) is matched record by record with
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
    path = Path(path)
    if not path.exists():
        return pd.DataFrame(columns=MANUAL_COLUMNS)
    manual = pd.read_excel(path, sheet_name='pairs')
    bad = manual['decision'].notna() & ~manual['decision'].astype(str).str.strip().isin(DECISIONS)
    if bad.any():
        raise ValueError(f"{path}: decision must be one of {sorted(DECISIONS)} (or empty):\n"
                         f"{manual.loc[bad, ['datasetTitle', 'copy_a', 'copy_b', 'decision']].to_string()}")
    return manual


def deduplicate_titles(df, decisions):
    """decisions: DataFrame of copy_pairs_manual.xlsx (sheet pairs). Returns (deduplicated df with filledFrom,
    pair table of every pair, removed-records table, undecided pairs table)."""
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

    remove = pd.Series(False, index=df.index)
    remove_reason = pd.Series('', index=df.index)
    log = []
    for t, cg in sizes.groupby('title', sort=True):
        kept_copy = cg.iloc[0]['copy']
        k_idx = info.index[(info['title'] == t) & (info['copy'] == kept_copy)]
        for _, d in cg.iloc[1:].iterrows():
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
            row = {'datasetTitle': t, 'copy_a': a, 'copy_b': b, 'kept': kept_copy, 'kept_records': len(K),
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
    return df.loc[~remove].copy(), log, removed, undecided


def update_manual(path, log, suggestions=None):
    """Write copy_pairs_manual.xlsx: every pair below MIN_MATCH_SHARE, keeping decision/note/suggestion of existing
    rows (matched order-free), refreshing the numbers. suggestions: {pair_key: text} for new rows."""
    path = Path(path)
    old = read_decisions(path)
    low = log[log['match_share'] < MIN_MATCH_SHARE].copy() if len(log) else pd.DataFrame(columns=MANUAL_COLUMNS)
    low['_k'] = [pair_key(t, a, b) for t, a, b in zip(low['datasetTitle'], low['copy_a'], low['copy_b'])]
    keep_cols = ['suggestion', 'decision', 'note']
    if len(old):
        old['_k'] = [pair_key(str(t).strip(), str(a), str(b)) for t, a, b in zip(old['datasetTitle'], old['copy_a'], old['copy_b'])]
        low = low.drop(columns=[c for c in keep_cols if c in low.columns]).merge(
            old[['_k'] + keep_cols], on='_k', how='left')
        gone = old[~old['_k'].isin(set(low['_k']))]   # pairs no longer below the cut-off / no longer in the data
    else:
        for c in keep_cols:
            low[c] = pd.NA
        gone = old.iloc[0:0]
    if suggestions:
        low['suggestion'] = low['suggestion'].astype('object')
        miss = low['suggestion'].isna()
        low.loc[miss, 'suggestion'] = low.loc[miss, '_k'].map(suggestions)
    pairs = low[MANUAL_COLUMNS].sort_values(['datasetTitle', 'copy_a'])
    readme = pd.DataFrame({'column': MANUAL_COLUMNS + ['(sheet not_current)'], 'meaning': [
        'Dataset title shared by the two copies.',
        'Copy = sourceDatabase|datasetKey (the pair is matched order-free: copy_a/copy_b sorted).',
        'Second copy of the pair.',
        'Copy kept (most records; tie: OBIS, GBIF, CRITTERBASE, OGSL).',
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
        'Rows of pairs that are no longer below the cut-off or no longer in the data (kept for reference).']})
    with pd.ExcelWriter(path) as xw:
        pairs.to_excel(xw, sheet_name='pairs', index=False)
        if len(gone):
            gone.drop(columns='_k').to_excel(xw, sheet_name='not_current', index=False)
        readme.to_excel(xw, sheet_name='readme', index=False)
    return pairs
