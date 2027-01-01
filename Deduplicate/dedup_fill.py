"""Title-level deduplication: keep the largest copy of a dataset and fill its empty values from the other copies.

Used by Deduplicate/deduplicate.ipynb (cell "Remove title duplicates"); replaces the manual choice of one source per
title (Deduplicate/dataset_deduplication_manual.xlsx, no longer read). User decisions 2026-12-12:

- A copy = sourceDatabase + datasetKey. Candidate pairs (user decision 2026-12-13): two copies that share the dataset
  title (datasetTitle, from Datasets/datasets_GBIF_OBIS.xlsx for OBIS/GBIF, CRITTERBASE's Title) OR a record-level
  datasetName (Darwin Core; publishers use it for sub-collections and projects, e.g. MAREANO "grab_2006-2022", UiT
  "Artsprosjekt_..."). The record name finds OBIS/GBIF copies whose dataset titles differ (ICES VME) and the dataset
  title finds copies whose record names differ (MAREANO grab CRITTERBASE/OBIS). Before 2026-12-13 OBIS records carried
  their datasetName as datasetTitle, and pairs were formed only by that one column.
  Copies whose dataset titles AND record names differ (e.g. the OBIS and GBIF versions of the MAREANO grab, beam trawl
  and RP-sledge data) are named by the curator in sheet `extra_pairs` of Deduplicate/duplicate_pairs_manual.xlsx (user
  decision 2026-12-15; before, Final/final.ipynb removed them by hand). They are matched and decided like the others.
  Column match = "station totals" (since 2026-12-30): one copy has a row per grab, the other one row per station, often with rounded
  positions or another day. Then every record of the smaller copy is matched with the record of the same taxon at the station
  that fits best (match_station_totals); several records can share one kept record, and nothing is filled.
- Each pair is matched record by record, the smaller copy (donor) against the larger (occurrenceID, then
  content keys, see LEVELS). Matched share (matched donor records / donor records) >= MIN_MATCH_SHARE (0.9): a copy.
  Below it the curator decides per pair in Deduplicate/duplicate_pairs_manual.xlsx (decision "duplicate" / "not a duplicate", keyed
  by the two copies); the step stops while a pair has no decision (the file is updated, decisions kept). Exception:
  pairs linked ONLY by a datasetName and matching < NAME_ONLY_MIN_SHARE (0.05) are "not a duplicate" without a decision
  (unrelated datasets of one project; 253 pairs in the 2026-12 harvest, all <= 3.3 %), listed in the log only.
- Copies joined by "duplicate" pairs form a group (a pair inside a group needs no decision; a pair decided "not a duplicate"
  inside a group stops the step). Per group the copy with the MOST records is kept (tie: OBIS, GBIF, CRITTERBASE,
  OGSL), unless that copy has a non-commercial licence and another one of the group a freer licence: then the largest of the freer
  ones (user decision 2026-12-30, dataset_licenses.py), or the curator names the copy to keep in sheet `titles` (column keep, with the reason in keep_why; user
  decision 2026-12-12). Column kept_because (sheet titles and the log) says why. Every other copy of the group (donor,
  largest first) is matched with the kept copy and filled into it.
- Copy: matched donor records fill EMPTY values of the kept record, per column group (GROUPS), only where the kept
  record's filled members of the group agree with the donor; column filledFromDuplicate names the donor copy and the columns.
  A record of a freer dataset is never filled from a dataset with a non-commercial licence (user decision 2026-12-30; all stages).
  Donor flaggedComment parts whose words match a filled group (TOPIC_WORDS) are appended to the kept record's
  flaggedComment and the record is flagged. ALL records of the donor copy are then removed (matched or not), as the
  old method did.
- Not a copy: the donor is kept unchanged (nothing filled, nothing removed).
- Every removed donor record is listed with the kept record it matched (links, the last table returned; user decision
  2026-12-15): Deduplicate/dedup_stations.py adds the station duplicates and writes them to column duplicateRecords and
  the table Deduplicate/duplicates.parquet.
DOI, citation, license, identifiers and taxonomy are never filled: they stay with the kept record.
"""
import itertools
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from dataset_licenses import prefer_free

sys.path.append(str(Path(__file__).resolve().parents[1]))
from documentation_entries import COLUMN as DOCUMENTATION, add_entries, entries_for
from specimen_counts import LOT
sys.path.append(str(Path(__file__).resolve().parents[1] / 'Datasets'))
import pangaea_tables

MIN_MATCH_SHARE = 0.9
NAME_ONLY_MIN_SHARE = 0.05   # pairs linked only by a record datasetName and matching less: not a duplicate, no decision
SOURCE_ORDER = {'OBIS': 0, 'GBIF': 1, 'CRITTERBASE': 2, 'OGSL': 3}
# Vocabulary (user 2026-12-22): "duplicate" / "not a duplicate" is the decision; "copy" only names one source's version of a
# dataset (sourceDatabase|datasetKey). Until 2026-12-22 the decision was "copy" / "not a copy" in copy_pairs_manual.xlsx.
DECISIONS = {'duplicate', 'not a duplicate'}
OLD_DECISIONS = {'copy': 'duplicate', 'not a copy': 'not a duplicate'}
MANUAL_COLUMNS = ['datasetTitle', 'linked_by', 'copy_a', 'copy_b', 'larger', 'larger_records', 'smaller', 'smaller_records',
                  'also_copies', 'matched',
                  'match_share', 'donor_unmatched_no_counterpart', 'suggestion', 'decision', 'note']
EXTRA_COLUMNS = ['copy_a', 'copy_b', 'why']   # sheet extra_pairs: copies whose names differ, named by the curator
EXTRA_MATCH = 'match'   # optional column of sheet extra_pairs: empty = record by record, or STATION_TOTALS
STATION_TOTALS = 'station totals'
STATION_METHOD = 'taxon at the same station (station totals)'
# largest difference between the positions of one station in the two copies: one of them may be rounded to 0.1 degree
STATION_LATITUDE, STATION_LONGITUDE = 0.06, 0.11
STATION_MIN_SHARE = 0.5   # share of the taxa of a station that the best station of the other copy must have
TITLE_COLUMNS = ['datasetTitle', 'copies', 'kept_by_rule', 'keep', 'keep_why', 'kept', 'kept_because',
                 'previous_choice', 'note']
TITLE_KEPT = ['keep', 'keep_why', 'previous_choice', 'note']   # curator / one-off columns kept on rebuild
# sheet unmatched (user decision 2026-12-18, review finding 6): records of a removed copy without a counterpart in the kept
# copy are removed too, unless the curator types keep for that copy
UNMATCHED_COLUMNS = ['group', 'donor', 'kept', 'donor_records', 'unmatched', 'unmatched_kept_nearby', 'decision', 'note']
UNMATCHED_DECISIONS = {'remove', 'keep'}
NEARBY_DEGREES = 0.05   # cell size for unmatched_kept_nearby: same year, neighbouring cells of about 5 km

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
    'sieveFraction': None,  # sieveFraction_um, found by its prefix (files made before the rename of 2026-12-15 have _µm)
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
    kid, did = K['occurrenceID'].astype('string'), D['occurrenceID'].astype('string')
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


def match_station_totals(K, D):
    """For copies with a row per grab (D) and station totals (K): kept index (repeated when several records of D belong to it) ->
    donor index (Series). A station of D (position, year) belongs to the event of K (eventID, else position, date and area sampled) within
    STATION_LATITUDE / STATION_LONGITUDE in the same year with the most taxa whose summed count is equal, then with the most
    similar taxon list, if it has at least STATION_MIN_SHARE of the taxa. Its records are matched on the taxon; the others stay unmatched."""
    def sample(f):
        place = make_key(f, ['date']) + '|' + _num(f['decimalLatitudeStart'], 5) + '|' + _num(f['decimalLongitudeStart'], 5)
        return place + '|' + _num(f['areaSampled'], 5)
    event = K['eventID'].astype('string') if 'eventID' in K.columns else pd.Series(pd.NA, index=K.index, dtype='string')
    events = []
    for _, g in K.groupby(event.fillna(sample(K)), sort=True):
        g = g[g['acceptedAphiaID'].notna()]
        if len(g):
            events.append((float(g['decimalLatitudeStart'].iloc[0]), float(g['decimalLongitudeStart'].iloc[0]), g['year'].iloc[0],
                           g.groupby('acceptedAphiaID')['individualCount'].sum(min_count=1),
                           pd.Series(g.index, index=g['acceptedAphiaID']).groupby(level=0).first()))
    kept, donor = [], []
    for (lat, lon, year), g in D.groupby(['decimalLatitudeStart', 'decimalLongitudeStart', 'year']):
        g = g[g['acceptedAphiaID'].notna()]
        counts = g.groupby('acceptedAphiaID')['individualCount'].sum(min_count=1)
        best = None
        for la, lo, y, totals, rows in events:
            if y != year or abs(la - lat) > STATION_LATITUDE or abs(lo - lon) > STATION_LONGITUDE:
                continue
            both = counts.index.intersection(totals.index)
            if len(both) < STATION_MIN_SHARE * len(counts):
                continue
            equal = int((counts[both] - totals[both]).abs().le(0.5).sum())
            score = (equal, len(both) / len(counts.index.union(totals.index)))
            if best is None or score > best[0]:
                best = (score, rows)
        if best is not None:
            row = g['acceptedAphiaID'].map(best[1]).dropna()
            kept += list(row)
            donor += list(row.index)
    return pd.Series(donor, index=kept, dtype='object')


LINK_COLUMNS = ['removed_row', 'kept_row', 'kept_copy', 'stage', 'matchedOn', 'confidence']


def link_confidence(method):
    """confidence label of a donor record (station labels: Deduplicate/dedup_stations.py)"""
    if method == 'occurrenceID':
        return 'same occurrence ID'
    if method == STATION_METHOD:
        return 'copy of the dataset, part of the station total'
    return 'copy of the dataset, matched on content' if method else 'copy of the dataset, no matching record'


def follow_removed(links, new, ids):
    """links with the duplicates of a record that is now removed itself (new: removed_row -> kept_row, kept_copy, confidence)
    following it to its kept record: column via gets the record in between (ids: record_row -> its identifier), confidence
    "...; then: ...". Used by the stages after the dataset stage."""
    links = links.copy()
    if 'via' not in links.columns:
        links['via'] = pd.NA
    links['via'] = links['via'].astype('object')
    step = new.set_index('removed_row')
    through = links['kept_row'].isin(step.index)
    if through.any():
        row = links.loc[through, 'kept_row'].astype('int64')
        passed = pd.Series(ids.loc[row].to_numpy(), index=row.index)
        before = links.loc[through, 'via']
        links.loc[through, 'via'] = np.where(before.isna(), passed, before.astype(str) + ' | ' + passed)
        links.loc[through, 'confidence'] = links.loc[through, 'confidence'] + '; then: ' + step['confidence'].loc[row].to_numpy()
        links.loc[through, 'kept_copy'] = step['kept_copy'].loc[row].to_numpy()
        links.loc[through, 'kept_row'] = step['kept_row'].loc[row].to_numpy()
    return links


def _comment_parts(text):
    """the comments of a flaggedComment: "; " separates them (as in Final/flag_categories.py); a ";" without a space
    belongs to a comment (e.g. a quoted gear string)"""
    if not isinstance(text, str):
        return []
    return [p.strip() for p in text.split('; ') if p.strip()]


def pair_key(a, b):
    """order-free key of a pair of copies (sourceDatabase|datasetKey); decisions are keyed by the two copies only, so
    they survive a change of the names that link the pair"""
    x, y = sorted([str(a).strip(), str(b).strip()])
    return f'{x}||{y}'


def _names(df):
    """dataset title (from the dataset list) and record-level datasetName per record, stripped, empty = NA"""
    out = {}
    for kind, col in [('dataset title', 'datasetTitle'), ('datasetName', 'datasetName')]:
        if col in df.columns:
            out[kind] = df[col].astype('string').str.strip().replace('', pd.NA)
    return out


def candidate_pairs(df, copy, extra=None):
    """{(copy_a, copy_b): {'dataset title': set of names, 'datasetName': set of names}} for every two copies that share
    a dataset title or a record-level datasetName, plus the pairs the curator names (extra = sheet extra_pairs; link
    'curator'); stops when a copy named there is not in the data"""
    links = {}
    for kind, name in _names(df).items():
        t = pd.DataFrame({'n': name, 'c': copy}).dropna().drop_duplicates()
        t = t[t.groupby('n')['c'].transform('size') > 1]
        for n, c in t.groupby('n')['c']:
            for a, b in itertools.combinations(sorted(c.unique()), 2):
                links.setdefault((a, b), {}).setdefault(kind, set()).add(n)
    present, missing = set(copy.dropna()), []
    title = _names(df).get('dataset title')
    for _, r in (extra.iterrows() if extra is not None else []):
        a, b = sorted([str(r['copy_a']).strip(), str(r['copy_b']).strip()])
        gone = [c for c in (a, b) if c not in present]
        if gone or a == b:
            missing.append(f"{a} / {b}" + (f" (not in the data: {', '.join(gone)})" if gone else ' (the same copy twice)'))
            continue
        names = {n for c in (a, b) for n in title[copy.eq(c).fillna(False)].dropna().unique()} if title is not None else set()
        links.setdefault((a, b), {})['curator'] = names or {f'{a} / {b}'}
    if missing:
        raise ValueError('duplicate_pairs_manual.xlsx (sheet extra_pairs): correct or delete these rows (a copy = '
                         'sourceDatabase|datasetKey; a dataset may have been republished under a new key):\n  '
                         + '\n  '.join(missing))
    return links


class _Groups:
    """union-find over copies"""
    def __init__(self):
        self.parent = {}

    def find(self, x):
        self.parent.setdefault(x, x)
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a, b):
        self.parent[self.find(a)] = self.find(b)


def read_decisions(path):
    """{'pairs': sheet pairs, 'titles': sheet titles, 'extra_pairs': sheet extra_pairs, 'unmatched': sheet unmatched} of
    duplicate_pairs_manual.xlsx (empty tables if missing)"""
    path = Path(path)
    out = {'pairs': pd.DataFrame(columns=MANUAL_COLUMNS), 'titles': pd.DataFrame(columns=TITLE_COLUMNS),
           'extra_pairs': pd.DataFrame(columns=EXTRA_COLUMNS), 'unmatched': pd.DataFrame(columns=UNMATCHED_COLUMNS)}
    if not path.exists():
        return out
    sheets = pd.read_excel(path, sheet_name=None)
    manual = sheets.get('pairs', out['pairs'])
    old = manual['decision'].astype('string').str.strip().isin(list(OLD_DECISIONS)).fillna(False)
    if old.any():
        raise ValueError(f"{path} (sheet pairs): the decision words changed on 2026-12-22: write "
                         + ", ".join(f'"{n}" instead of "{o}"' for o, n in OLD_DECISIONS.items())
                         + f" ({int(old.sum())} rows)")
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
    extra = sheets.get('extra_pairs', out['extra_pairs']).reindex(columns=[*EXTRA_COLUMNS, EXTRA_MATCH]).dropna(how='all')
    extra[EXTRA_MATCH] = extra[EXTRA_MATCH].astype('string').str.strip().str.lower()
    if not extra[EXTRA_MATCH].dropna().eq(STATION_TOTALS).all():
        raise ValueError(f"{path} (sheet extra_pairs): match must be empty or '{STATION_TOTALS}':\n{extra[['copy_a', 'copy_b', EXTRA_MATCH]].to_string()}")
    if extra[EXTRA_COLUMNS].isna().any(axis=None):
        raise ValueError(f"{path} (sheet extra_pairs): every row needs copy_a, copy_b and why:\n{extra.to_string()}")
    unmatched = sheets.get('unmatched', out['unmatched']).reindex(columns=UNMATCHED_COLUMNS)
    unmatched['decision'] = unmatched['decision'].astype('string').str.strip().str.lower()
    bad = unmatched['decision'].notna() & ~unmatched['decision'].isin(UNMATCHED_DECISIONS)
    if bad.any():
        raise ValueError(f"{path} (sheet unmatched): decision must be one of {sorted(UNMATCHED_DECISIONS)} (or empty = "
                         f"remove):\n{unmatched.loc[bad, ['group', 'donor', 'decision']].to_string()}")
    out.update(pairs=manual, titles=titles, extra_pairs=extra.reset_index(drop=True), unmatched=unmatched)
    return out


def _nearby(K, U):
    """number of records of U that have a record of K in the same year within about 5 km (same or neighbouring cell
    of NEARBY_DEGREES latitude x NEARBY_DEGREES / cos(latitude) longitude): probably the same samples, unmatched
    because a value differs"""
    def cells(f):
        lat = pd.to_numeric(f['decimalLatitudeStart'], errors='coerce').to_numpy(dtype='float64')
        lon = pd.to_numeric(f['decimalLongitudeStart'], errors='coerce').to_numpy(dtype='float64')
        year = pd.to_numeric(f['year'], errors='coerce').fillna(-1).to_numpy(dtype='int64')
        y = np.floor(lat / NEARBY_DEGREES)
        x = np.floor(lon * np.cos(np.radians(np.clip(lat, -89, 89))) / NEARBY_DEGREES)
        return year, y, x
    ky, kyc, kxc = cells(K)
    have = set(zip(ky, kyc, kxc))
    uy, uyc, uxc = cells(U)
    return int(sum(any((a, b + i, c + j) in have for i in (-1, 0, 1) for j in (-1, 0, 1))
                   for a, b, c in zip(uy, uyc, uxc) if not (np.isnan(b) or np.isnan(c))))


def _decided(pairs):
    """{pair_key: decision}; stops when one pair has two different decisions (rows of an older file version could
    list the same two copies under several titles)"""
    decided, clash = {}, []
    for _, r in pairs.iterrows():
        if pd.isna(r.get('decision')):
            continue
        k, v = pair_key(r['copy_a'], r['copy_b']), str(r['decision']).strip()
        if decided.get(k, v) != v:
            clash.append(k)
        decided[k] = v
    if clash:
        raise ValueError('duplicate_pairs_manual.xlsx (sheet pairs): different decisions for the same two copies:\n  '
                         + '\n  '.join(sorted(set(clash))))
    return decided


def _fmt_copies(cg):
    return '\n'.join(f"{c} ({n:,})" for c, n in zip(cg['copy'], cg['n']))


def choose_kept(sizes, titles, noncommercial=None):
    """Kept copy per group (column title = the group's label): the curator's keep (sheet titles), else the most records
    (tie: SOURCE_ORDER), but not a non-commercial copy when there is a freer one (noncommercial:
    dataset_licenses.noncommercial_copies()). keep may be a full copy (sourceDatabase|datasetKey): it applies to the group that holds that
    copy, whatever the group's label; or a sourceDatabase that has one copy in the group (matched by the label).
    Returns a table with TITLE_COLUMNS (without the curator columns' old values) and stops on invalid keeps."""
    by_label, by_copy = {}, {}
    for _, r in titles.iterrows():
        if pd.notna(r.get('keep')):
            keep, why = str(r['keep']).strip(), str(r['keep_why']).strip()
            if '|' in keep:
                by_copy[keep] = (keep, why)
            else:
                by_label[str(r['datasetTitle']).strip()] = (keep, why)
    rows, bad = [], []
    for t, cg in sizes.groupby('title', sort=True):
        rule = cg.iloc[0]['copy']
        n1 = cg.iloc[0]['n']
        n2 = cg.iloc[1]['n']
        if n1 > n2:
            because = f"most records ({n1:,} vs {n2:,} in {cg.iloc[1]['copy']})"
        else:
            because = f"tie in records ({n1:,}): source order OBIS, GBIF, CRITTERBASE, OGSL"
        freer = prefer_free(list(cg['copy']), noncommercial or {})
        if freer != rule:
            n = dict(zip(cg['copy'], cg['n']))
            because = f"freer licence ({n[freer]:,} records; {rule} with {n1:,} records is non-commercial)"
            rule = freer
        kept = rule
        chosen = [by_copy[c] for c in cg['copy'] if c in by_copy] or ([by_label[t]] if t in by_label else [])
        if len(chosen) > 1:
            bad.append((t, ' and '.join(k for k, _ in chosen)))
            continue
        if chosen:
            keep, why = chosen[0]
            hit = cg.loc[(cg['copy'] == keep) | (cg['copy'].str.split('|').str[0] == keep), 'copy']
            if len(hit) != 1:
                bad.append((t, keep))
                continue
            kept = hit.iloc[0]
            because = f"curator's choice: {why}" + ('' if kept != rule else ' (also the rule: ' + because + ')')
        rows.append({'datasetTitle': t, 'copies': _fmt_copies(cg), 'kept_by_rule': rule, 'kept': kept,
                     'kept_because': because})
    if bad:
        raise ValueError('sheet titles: keep must be one copy of the group (sourceDatabase|datasetKey as in column '
                         'copies, or a sourceDatabase with one copy in the group), one keep per group:\n'
                         + '\n'.join(f'  {t}: {k}' for t, k in bad))
    return pd.DataFrame(rows, columns=['datasetTitle', 'copies', 'kept_by_rule', 'kept', 'kept_because'])


def fill_groups(columns):
    """GROUPS with the sieve fraction column(s) found in columns"""
    return {g: (c if c is not None else [x for x in columns if x.startswith('sieveFraction')]) for g, c in GROUPS.items()}


def fill_values(df, donor, groups, label, noncommercial=None):
    """Fills EMPTY values of the kept records df.loc[donor.index] from donor (one donor record per kept record, same
    index), per column group, only where the kept record's filled members of the group agree with the donor; donor
    flaggedComment parts about a filled group (TOPIC_WORDS) are appended and the record flagged; the donor's filledFromDocumentation entries
    about the filled columns are copied (since 2026-12-30); the helper column LOT goes along with a count (specimen_counts.py); filledFromDuplicate gets
    "<label>: <columns>". df is changed in place. Used by all stages (dedup_stations.py since 2026-12-18).
    noncommercial (dataset_licenses.noncommercial_copies()): a kept record that is not non-commercial itself takes nothing from a
    non-commercial donor (user decision 2026-12-30).
    A PANGAEA compilation gives other datasets no depth and no samplingEffort (pangaea_tables.NOT_COPIED).
    Returns (bool Series: kept record filled, cells filled, records with a carried comment)."""
    if noncommercial:
        nc = lambda t: (t['sourceDatabase'].astype(str) + '|' + t['datasetKey'].astype(str)).map(noncommercial).eq(True).to_numpy()
        donor = donor[~(nc(donor) & ~nc(df.loc[donor.index, ['sourceDatabase', 'datasetKey']]))]
    if donor.empty:
        return pd.Series(False, index=donor.index), 0, 0
    compiled = (donor['datasetKey'].astype(str).isin(pangaea_tables.KEYS) & ~df.loc[donor.index, 'datasetKey'].astype(str).isin(pangaea_tables.KEYS)).to_numpy()
    if compiled.any():
        donor = donor.copy()
        for c in pangaea_tables.NOT_COPIED:
            if c in donor.columns:
                donor.loc[compiled, c] = np.nan if pd.api.types.is_float_dtype(donor[c]) else pd.NA
    filled_note = pd.Series('', index=donor.index)
    n_cells = carried = 0
    for grp, cols in groups.items():
        kv, dv = df.loc[donor.index, cols], donor[cols]
        fillable = kv.isna() & dv.notna()
        if not fillable.any().any():
            continue
        agree = pd.DataFrame({c: _equal(kv[c], dv[c]) for c in cols})
        contradict = (kv.notna() & dv.notna() & ~agree).any(axis=1)
        rows_fill = fillable.any(axis=1) & ~contradict
        for c in cols:
            cells = fillable[c] & rows_fill
            if cells.any():
                ix = cells[cells].index
                df.loc[ix, c] = dv.loc[ix, c].values
                filled_note.loc[ix] = filled_note.loc[ix] + ', ' + c
                n_cells += int(cells.sum())
                if c == 'individualCount' and LOT in donor.columns:
                    df.loc[ix, LOT] = donor.loc[ix, LOT].values
        words = TOPIC_WORDS.get(grp)
        if words:
            for i in rows_fill[rows_fill].index:
                parts = [p for p in _comment_parts(donor.at[i, 'flaggedComment'])
                         if any(w in p.lower() for w in words)]
                if not parts:
                    continue
                have = _comment_parts(df.at[i, 'flaggedComment'])
                new = [p for p in parts if p not in have]
                if new:
                    df.at[i, 'flaggedComment'] = '; '.join(have + new)
                    df.at[i, 'flagged'] = True
                    carried += 1
    has = filled_note.ne('')
    note = f'{label}: ' + filled_note[has].str.lstrip(', ')
    old = df.loc[note.index, 'filledFromDuplicate']
    df.loc[note.index, 'filledFromDuplicate'] = np.where(old.isna(), note, old.astype(str) + ' | ' + note)
    if DOCUMENTATION in donor.columns:   # a filled value that the donor has from a document: its entry goes along
        told = has & donor[DOCUMENTATION].notna()
        pairs = pd.DataFrame({'text': donor.loc[told, DOCUMENTATION].astype(str), 'columns': filled_note[told]})
        known = {(a, b): entries_for(a, b.lstrip(', ').split(', ')) for a, b in pairs.drop_duplicates().itertuples(index=False)}
        entry = pd.Series([known[k] for k in zip(pairs['text'], pairs['columns'])], index=pairs.index, dtype='string').dropna()
        if len(entry):
            df.loc[entry.index, DOCUMENTATION] = add_entries(df.loc[entry.index, DOCUMENTATION], entry)
    return has, n_cells, carried


def deduplicate_titles(df, decisions, noncommercial=None):
    """decisions: read_decisions() of duplicate_pairs_manual.xlsx; noncommercial: dataset_licenses.noncommercial_copies(). Returns (deduplicated df with filledFromDuplicate, pair table
    of every candidate pair and every filled donor, removed-records table, undecided pairs table, titles table (one row
    per group of copies: kept copy and why))."""
    if isinstance(decisions, pd.DataFrame):
        decisions = {'pairs': decisions, 'titles': pd.DataFrame(columns=TITLE_COLUMNS)}
    titles_manual = decisions['titles']
    extra_pairs = decisions.get('extra_pairs')
    decided = _decided(decisions['pairs'])
    unmatched_said = decisions.get('unmatched', pd.DataFrame(columns=UNMATCHED_COLUMNS))
    keep_unmatched = set(unmatched_said.loc[unmatched_said['decision'].eq('keep'), 'donor'].astype(str))
    groups = fill_groups(df.columns)
    fill_cols = [c for cols in groups.values() for c in cols]
    df = df.copy()
    if 'filledFromDuplicate' not in df.columns:
        df['filledFromDuplicate'] = pd.Series(pd.NA, index=df.index, dtype='string')
    if DOCUMENTATION not in df.columns:
        df[DOCUMENTATION] = pd.Series(pd.NA, index=df.index, dtype='string')
    cleaned = {}
    for c in fill_cols:  # empty text / -999 = missing (as the merge does); spaces at the ends removed; counted per column
        if pd.api.types.is_numeric_dtype(df[c]):
            missing = df[c] == -999
            n = int(missing.sum())
            df[c] = df[c].mask(missing)
        else:
            old = df[c].astype('string')
            df[c] = old.str.strip().replace('', pd.NA)
            n = int(old.fillna('<NA>').ne(df[c].fillna('<NA>')).sum())
        if n:
            cleaned[c] = n
    if cleaned:
        print('Values cleaned before matching (spaces at the ends removed; empty text and -999 = missing): '
              + ', '.join(f'{c} {n:,}' for c, n in cleaned.items()))
    copy = (df['sourceDatabase'].astype('string') + '|' + df['datasetKey'].astype('string'))
    idx_of = copy.dropna().groupby(copy.dropna()).groups
    size = {c: len(i) for c, i in idx_of.items()}
    order = lambda c: (-size[c], SOURCE_ORDER.get(c.split('|')[0], 9), c)   # larger first, then source order

    # 1. every candidate pair: matched with the larger copy as the kept side
    links = candidate_pairs(df, copy, extra_pairs)
    totals = ({pair_key(r['copy_a'], r['copy_b']) for _, r in extra_pairs.iterrows() if r.get(EXTRA_MATCH) == STATION_TOTALS}
              if extra_pairs is not None and EXTRA_MATCH in extra_pairs else set())

    def match_pair(k, d):
        """matched records of two copies: kept index -> donor index, and how (list)"""
        if pair_key(k, d) in totals:
            found = match_station_totals(df.loc[idx_of[k]], df.loc[idx_of[d]])
            return found, [STATION_METHOD] * len(found)
        match, method = match_copies(df.loc[idx_of[k]], df.loc[idx_of[d]], fill_cols)
        found = match.dropna()
        return found, list(method[found.index])
    rows, matches = [], {}
    for (a, b), ls in sorted(links.items()):
        k_copy, d_copy = sorted([a, b], key=order)
        K, D = df.loc[idx_of[k_copy]], df.loc[idx_of[d_copy]]
        m, method = matches[(k_copy, d_copy)] = match_pair(k_copy, d_copy)
        share = len(set(m.values)) / len(D)
        Du = D.loc[~D.index.isin(set(m.values))]
        in_kept = (Du['occurrenceID'].astype('string').isin(set(K['occurrenceID'].dropna().astype('string'))).fillna(False)
                   | make_key(Du, BASE).isin(set(make_key(K, BASE)))
                   | make_key(Du, VBASE).isin(set(make_key(K, VBASE))))
        by_title = 'dataset title' in ls or 'curator' in ls
        row = {'datasetTitle': ' / '.join(sorted(set().union(*ls.values()))),
               'linked_by': ' + '.join(k for k in ['dataset title', 'datasetName', 'curator'] if k in ls),
               'copy_a': a, 'copy_b': b, 'kept': k_copy, 'kept_records': len(K), 'donor': d_copy,
               'donor_records': len(D), 'matched': len(m), 'match_share': round(share, 3),
               'donor_unmatched_no_counterpart': int((~in_kept).sum())}
        decision = decided.get(pair_key(a, b))
        if share >= MIN_MATCH_SHARE:
            row['decision_used'] = 'duplicate (match share >= %.0f %%)' % (100 * MIN_MATCH_SHARE)
            if decision and decision != 'duplicate':   # the share wins; say so (review 2026-12-18)
                row['decision_used'] += f'; the curator\'s "{decision}" is overridden'
                print(f'WARNING: {a} / {b}: decided "{decision}" in the manual file, but {share:.0%} of the records match: '
                      'treated as a duplicate')
        elif decision:
            row['decision_used'] = decision
        elif not by_title and share < NAME_ONLY_MIN_SHARE:
            row['decision_used'] = ('not a duplicate (only a record datasetName shared, match share < %.0f %%)'
                                    % (100 * NAME_ONLY_MIN_SHARE))
        else:
            row['decision_used'] = 'UNDECIDED'
        rows.append(row)
    log = pd.DataFrame(rows)

    # 2. groups of copies joined by "duplicate" pairs; an undecided pair inside one group needs no decision
    g = _Groups()
    for r in rows:
        if r['decision_used'].startswith('duplicate'):
            g.union(r['copy_a'], r['copy_b'])
    for r in rows:
        same = g.find(r['copy_a']) == g.find(r['copy_b'])
        if r['decision_used'] == 'UNDECIDED' and same:
            r['decision_used'] = 'duplicate (same group through other copies)'
        elif r['decision_used'] == 'not a duplicate' and same:
            r['decision_used'] = 'CONFLICT'
    log = pd.DataFrame(rows)
    conflict = log[log['decision_used'].eq('CONFLICT')] if len(log) else log
    if len(conflict):
        raise ValueError('pairs decided "not a duplicate" whose copies are joined as duplicates through other copies (decide '
                         'the other pairs of the group "not a duplicate" too, or this pair "duplicate"):\n'
                         + conflict[['datasetTitle', 'copy_a', 'copy_b', 'match_share']].to_string(index=False))
    # 2b. a question is asked per PAIR OF GROUPS (user 2026-12-13: a dataset published in OBIS and GBIF is one group, so
    # its two copies against another dataset are one question): a curator's "not a duplicate" for any pair between two
    # groups holds for all pairs between them; of the open pairs between two groups only one (the pair of the groups'
    # largest copies, else the best-matching pair) is listed, the others wait for its decision
    gm = {}
    for c in sorted({r['copy_a'] for r in rows} | {r['copy_b'] for r in rows}):
        gm.setdefault(g.find(c), []).append(c)
    gm = {k: sorted(v, key=order) for k, v in gm.items()}
    by_gpair = {}
    for r in rows:
        ga, gb = g.find(r['copy_a']), g.find(r['copy_b'])
        others = []
        for c, gx in [(r['copy_a'], ga), (r['copy_b'], gb)]:
            rest = [x for x in gm[gx] if x != c]
            if rest:
                others.append(f"{c} = also {', '.join(rest)}")
        r['also_copies'] = '; '.join(others)
        if ga != gb:
            by_gpair.setdefault(tuple(sorted([ga, gb])), []).append(r)
    for (ga, gb), rs in by_gpair.items():
        said = [r for r in rs if r['decision_used'] == 'not a duplicate']
        open_ = [r for r in rs if r['decision_used'] == 'UNDECIDED']
        if said:
            for r in open_:
                r['decision_used'] = f"not a duplicate (as decided for {said[0]['copy_a']} / {said[0]['copy_b']})"
        elif len(open_) > 1:
            heads = {gm[ga][0], gm[gb][0]}
            rep = next((r for r in open_ if {r['copy_a'], r['copy_b']} == heads),
                       max(open_, key=lambda r: r['match_share']))
            for r in open_:
                if r is not rep:
                    r['decision_used'] = f"waits for the decision on {rep['copy_a']} / {rep['copy_b']}"
    log = pd.DataFrame(rows)
    members = {}
    for c in sorted({r['copy_a'] for r in rows} | {r['copy_b'] for r in rows}):
        members.setdefault(g.find(c), []).append(c)
    members = [sorted(v, key=order) for v in members.values() if len(v) > 1]
    # group label: the dataset title of its largest copy (else its record datasetName); unique per group
    names = _names(df)
    first = lambda c, kind: (names[kind].loc[idx_of[c]].dropna().mode().iloc[0]
                             if kind in names and names[kind].loc[idx_of[c]].notna().any() else None)
    labels, used = {}, {}
    for mem in members:
        lab = next((x for x in [first(mem[0], 'dataset title'), first(mem[0], 'datasetName')] if x), mem[0])
        used[lab] = used.get(lab, 0) + 1
        labels[tuple(mem)] = lab if used[lab] == 1 else f'{lab} [{mem[0]}]'
    sizes = pd.DataFrame([{'title': labels[tuple(mem)], 'copy': c, 'n': size[c]} for mem in members for c in mem],
                         columns=['title', 'copy', 'n'])
    titles = choose_kept(sizes, titles_manual, noncommercial)
    kept_of = dict(zip(titles['datasetTitle'], titles['kept']))
    because_of = dict(zip(titles['datasetTitle'], titles['kept_because']))

    # 3. fill each kept copy from the other copies of its group (largest first); remove every donor record, except the
    # unmatched ones of a copy the curator marked keep in sheet unmatched
    remove = pd.Series(False, index=df.index)
    remove_reason = pd.Series('', index=df.index)
    fills, links_out = [], []
    for mem in members:
        lab = labels[tuple(mem)]
        kept_copy = kept_of[lab]
        k_idx = idx_of[kept_copy]
        for d_copy in [c for c in mem if c != kept_copy]:
            d_idx = idx_of[d_copy]
            K, D = df.loc[k_idx], df.loc[d_idx]
            m, method = matches.get((kept_copy, d_copy), (None, None))
            if m is None:   # the pair was matched the other way round, or is joined only through other copies
                m, method = match_pair(kept_copy, d_copy)
            unmatched = d_idx[~d_idx.isin(set(m.values))]
            keep_these = d_copy in keep_unmatched
            gone_idx = d_idx[d_idx.isin(set(m.values))] if keep_these else d_idx
            how = pd.Series(method, index=m.values, dtype='object').reindex(gone_idx)
            links_out.append(pd.DataFrame({
                'removed_row': gone_idx, 'kept_row': pd.Series(m.index, index=m.values).reindex(gone_idx).values,
                'kept_copy': kept_copy, 'stage': 'copy of a dataset', 'matchedOn': how.values,
                'confidence': [link_confidence(h if isinstance(h, str) else '') for h in how]}))
            Dm = D.loc[m.values]; Dm.index = m.index
            src, key = d_copy.split('|', 1)
            if pair_key(kept_copy, d_copy) in totals:   # several records per kept record: nothing is filled
                has, n_cells, carried = pd.Series(dtype=bool), 0, 0
            else:
                has, n_cells, carried = fill_values(df, Dm, groups, f'{src} copy {key}', noncommercial)
            remove.loc[gone_idx] = True     # every donor record (user decision 2026-12-12: drop, as before), except below
            remove_reason.loc[gone_idx] = f'copy of {kept_copy}'
            fills.append({'group': lab, 'kept': kept_copy, 'kept_because': because_of[lab], 'donor': d_copy,
                          'kept_records': len(K), 'donor_records': len(D), 'matched': len(m),
                          'match_share': round(len(set(m.values)) / len(D), 3),
                          'decision_used': 'filled into the kept copy of the group',
                          'records_filled': int(has.sum()), 'cells_filled': n_cells,
                          'records_with_carried_comment': carried, 'donor_records_removed': len(gone_idx),
                          'unmatched': len(unmatched),
                          'unmatched_kept_nearby': _nearby(K, D.loc[unmatched]) if len(unmatched) else 0,
                          'unmatched_kept_by_decision': len(unmatched) if keep_these else 0})
    log = pd.concat([log.assign(table='pair'), pd.DataFrame(fills).assign(table='fill')], ignore_index=True)
    removed = df.loc[remove, ['sourceDatabase', 'datasetKey', 'datasetTitle', 'sourceID']].assign(reason=remove_reason[remove])
    undecided = log[log['decision_used'].eq('UNDECIDED')]
    links_out = pd.concat(links_out, ignore_index=True) if links_out else pd.DataFrame(columns=LINK_COLUMNS)
    return df.loc[~remove].copy(), log, removed, undecided, titles, links_out


def update_manual(path, log, titles, suggestions=None, previous=None):
    """Write duplicate_pairs_manual.xlsx: sheet pairs = every pair below MIN_MATCH_SHARE (suggestion/decision/note of
    existing rows kept, matched order-free; numbers refreshed); sheet titles = every title with more than one copy
    (keep/keep_why/previous_choice/note kept; copies, kept and kept_because refreshed); sheet unmatched = every removed
    copy with records that have no counterpart in the kept copy (decision/note kept). Rows no longer current go to
    sheet not_current. Writes only when the content changes. suggestions: {pair_key: text} for new pair rows;
    previous: {datasetTitle: text} for previous_choice of new title rows. Returns True if the file was written."""
    path = Path(path)
    old_all = read_decisions(path)
    old, old_t, extra, old_u = old_all['pairs'], old_all['titles'], old_all['extra_pairs'], old_all['unmatched']
    review = log['decision_used'].isin(['UNDECIDED', 'duplicate', 'not a duplicate']) if len(log) else []
    low = (log[(log['table'] == 'pair') & (log['match_share'] < MIN_MATCH_SHARE) & review].copy() if len(log)
           else pd.DataFrame(columns=MANUAL_COLUMNS))
    low['_k'] = [pair_key(a, b) for a, b in zip(low['copy_a'], low['copy_b'])]
    low = low.rename(columns={'kept': 'larger', 'kept_records': 'larger_records', 'donor': 'smaller',
                              'donor_records': 'smaller_records'})
    keep_cols = ['suggestion', 'decision', 'note']
    if len(old):
        old['_k'] = [pair_key(a, b) for a, b in zip(old['copy_a'], old['copy_b'])]
        first = old.sort_values('decision', na_position='last').drop_duplicates('_k')   # older files: one pair per title
        low = low.drop(columns=[c for c in keep_cols if c in low.columns]).merge(
            first[['_k'] + keep_cols], on='_k', how='left')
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
        # a curator's keep (full copy) follows its copy when the group's label changed
        moved = set()
        for i, r in ot[~ot['datasetTitle'].isin(set(tt['datasetTitle'])) & ot['keep'].notna()].iterrows():
            keep = str(r['keep']).strip()
            hit = tt.index[tt['copies'].astype(str).str.split('\n').apply(
                lambda cs: any(c.rsplit(' (', 1)[0] == keep for c in cs)) & tt['keep'].isna()]
            if len(hit) == 1:
                for c in TITLE_KEPT:
                    tt.at[hit[0], c] = r[c]
                moved.add(i)
        gone_t = old_t[~ot['datasetTitle'].isin(set(tt['datasetTitle'])) & ~ot.index.isin(moved)]
    else:
        for c in TITLE_KEPT:
            tt[c] = pd.NA
        gone_t = old_t.iloc[0:0]
    if previous:
        tt['previous_choice'] = tt['previous_choice'].astype('object')
        miss = tt['previous_choice'].isna()
        tt.loc[miss, 'previous_choice'] = tt.loc[miss, 'datasetTitle'].map(previous)
    tt = tt[TITLE_COLUMNS].sort_values('datasetTitle').reset_index(drop=True)

    fill_rows = log[log['table'].eq('fill')] if len(log) and 'unmatched' in log else pd.DataFrame(columns=['unmatched'])
    un = fill_rows[fill_rows['unmatched'].fillna(0).gt(0)]
    un = un[['group', 'donor', 'kept', 'donor_records', 'unmatched', 'unmatched_kept_nearby']].copy()
    said_u = old_u.dropna(subset=['donor']).drop_duplicates('donor', keep='last').set_index('donor')
    for c in ['decision', 'note']:
        un[c] = pd.Series([said_u[c].get(d) if d in said_u.index else pd.NA for d in un['donor']], index=un.index,
                          dtype='object')
    un = un[UNMATCHED_COLUMNS].sort_values(['group', 'donor']).reset_index(drop=True)
    gone_u = old_u[~old_u['donor'].isin(set(un['donor'])) & (old_u['decision'].notna() | old_u['note'].notna())]

    def same(a, b):
        if a.shape != b.shape:
            return False
        return a.astype(str).replace('<NA>', 'nan').reset_index(drop=True).equals(
            b.astype(str).replace('<NA>', 'nan').reset_index(drop=True))
    if path.exists() and same(pairs, old.reindex(columns=MANUAL_COLUMNS)) \
            and same(tt, old_t[TITLE_COLUMNS]) and same(un, old_u.reindex(columns=UNMATCHED_COLUMNS)) \
            and not len(gone) and not len(gone_t) and not len(gone_u):
        return False

    readme = pd.DataFrame({'sheet': ['pairs'] * len(MANUAL_COLUMNS) + ['titles'] * len(TITLE_COLUMNS)
                                    + ['extra_pairs'] * (len(EXTRA_COLUMNS) + 1) + ['unmatched'] * len(UNMATCHED_COLUMNS)
                                    + ['not_current'],
                           'column': MANUAL_COLUMNS + TITLE_COLUMNS + EXTRA_COLUMNS + [EXTRA_MATCH] + UNMATCHED_COLUMNS + [''], 'meaning': [
        'Names the two copies share: the dataset title (from Datasets/datasets_GBIF_OBIS.xlsx) and/or the record-level '
        'datasetName (a sub-collection or project name some publishers give each record).',
        'Which name links the pair: dataset title, datasetName or both; curator = named in sheet extra_pairs. Pairs linked only by a datasetName and matching '
        f'less than {NAME_ONLY_MIN_SHARE:.0%} are "not a duplicate" without a decision and are not listed (see '
        'Deduplicate/dedup_fill_log.csv).',
        'Copy = sourceDatabase|datasetKey (the pair is matched order-free: copy_a/copy_b sorted).',
        'Second copy of the pair.',
        'Larger copy of the pair (the smaller is matched against it). NOT necessarily the copy that is kept: which copy '
        'of a group is kept is in sheet titles.',
        'Records of the larger copy (input of Deduplicate).',
        'Smaller copy of the pair.',
        'Records of the smaller copy.',
        'Other copies of the same dataset (OBIS/GBIF/CRITTERBASE copies already matched >= 90 % or decided "duplicate"): '
        'the decision holds for the two datasets, i.e. for every pair between these copies. Only one row is listed per '
        'pair of datasets.',
        'Donor records matched to a kept record (occurrenceID, then taxon/date/position/depth/values keys).',
        f'matched / donor_records. Pairs with a share >= {MIN_MATCH_SHARE} are duplicates without a decision; only pairs '
        'below it are listed here.',
        'Donor records whose occurrenceID and taxon+date+position are not in the kept copy (may still be the same '
        'records, e.g. other positions per grab).',
        "Claude's suggestion with evidence (not a decision).",
        'CURATOR: "duplicate" = fill the kept copy from the donor and remove ALL donor records; "not a duplicate" = keep the donor '
        'unchanged. The step stops while a pair has no decision.',
        'CURATOR: free note.',
        'Group of copies (pairs that match >= 90 % or are decided "duplicate", joined): labelled with the dataset title of '
        'its largest copy.',
        'Its copies (sourceDatabase|datasetKey) with their records in the input of Deduplicate.',
        'Copy the rule keeps: most records (tie: OBIS, GBIF, CRITTERBASE, OGSL); a copy with a non-commercial licence only when no '
        'other copy has a freer one.',
        'CURATOR: copy to keep instead of the rule (a copy as in column copies, without the record count, or just its '
        'sourceDatabase if the title has one copy from it). Empty = the rule. The other copies are filled into it.',
        'CURATOR: why that copy is kept (required when keep is filled; written into kept_because).',
        'Copy kept in this run.',
        "Why it is kept: the rule (record counts, freer licence) or the curator's choice with keep_why.",
        'Source chosen per title by the old method (Deduplicate/dataset_deduplication_manual.xlsx, retired '
        '2026-12-12; information only).',
        'CURATOR: free note.',
        'CURATOR: copies of one dataset whose dataset titles and datasetNames differ, so the step cannot find them itself. '
        'One copy (sourceDatabase|datasetKey). The pair is then matched and decided like the others (>= 90 % = duplicate).',
        'CURATOR: the other copy.',
        'CURATOR: why they are the same dataset (required).',
        f'CURATOR, optional: "{STATION_TOTALS}" when one copy has a row per grab and the other one row per station (positions may be rounded, '
        'days may differ): each record is matched with the record of the same taxon at the best-fitting station, several records can belong to one '
        'kept record, and nothing is filled. Empty = matched record by record.',
        'Group of copies (as in sheet titles).',
        'A copy that is removed (sourceDatabase|datasetKey): its matched records are removed and fill the kept copy.',
        'The copy that is kept.',
        'Records of the removed copy (input of Deduplicate).',
        'Records of the removed copy without a counterpart in the kept copy (no occurrenceID or content match). They are '
        'removed too unless decision = keep; listed in Final/duplicates.parquet with confidence "copy of the dataset, '
        'no matching record".',
        'Of them, records with a record of the kept copy in the same year within about 5 km: probably the same samples, '
        'unmatched because a value differs (position, date without day, count, name) or replicate grabs share one depth. '
        'Few or none: the kept copy may lack these samples.',
        'CURATOR: empty or remove = remove the unmatched records (the default; the step does not stop); keep = keep them '
        'as records of this copy (only its matched records are removed). Added 2026-12-18 (review finding 6).',
        'CURATOR: free note.',
        'Rows of the sheets that are no longer current (pair no longer below the cut-off, title no longer with '
        'more than one copy, copy no longer with unmatched records); kept for reference, not read.']})
    earlier = (pd.read_excel(path, sheet_name=None).get('not_current', pd.DataFrame()) if path.exists()
               else pd.DataFrame())   # rows moved there by earlier runs
    with pd.ExcelWriter(path) as xw:
        pairs.to_excel(xw, sheet_name='pairs', index=False)
        tt.to_excel(xw, sheet_name='titles', index=False)
        extra.to_excel(xw, sheet_name='extra_pairs', index=False)
        un.to_excel(xw, sheet_name='unmatched', index=False)
        if len(gone) or len(gone_t) or len(gone_u) or len(earlier):
            pd.concat([earlier, gone.assign(sheet='pairs'), gone_t.assign(sheet='titles'), gone_u.assign(sheet='unmatched')],
                      ignore_index=True).to_excel(xw, sheet_name='not_current', index=False)
        readme.to_excel(xw, sheet_name='readme', index=False)
    return True
