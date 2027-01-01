"""Station stage of the deduplication: the same station published in two datasets with different titles.

Used by Deduplicate/deduplicate.ipynb after the copies of whole datasets are joined (Deduplicate/dedup_fill.py).

Candidates (found in the notebook): stations with the same position (4 decimals), year, day of year and COMPLETE list of
accepted taxa but another dataset title. A missing year or day counts as equal to a missing year or day.

Which station of such a group is kept (mark_duplicates, KEEP_ORDER; column kept_because of stations.parquet and of the
review file says why for every other station):
0. not a station of a dataset with a NON-COMMERCIAL licence when another one has a freer licence (user decision 2026-12-30,
   dataset_licenses.py); among the freer ones (or when there is none) the rules below decide;
1. the station with the MOST RECORDS (user decision 2026-12-15; until then coverage came first, so a station with
   1 specimen could replace one with 12);
2. on equal numbers, the station with the larger share of records with areaSampled, then volumeSampled_m3,
   trawlingDistance_m, biomass, gear, depth, individualCount, density (the first of these that differs decides);
3. on a FULL TIE (same number of records and the same shares), the station of the dataset whose title sorts first in
   Python's string order: digits, then upper case, then lower case ("AOOS ..." before "Arctic Ocean Diversity", "ZIN
   megabenthic ..." before "ZINRAS ..."; a missing title, "<MISSING>", before all). This rule is ARBITRARY: the two
   stations have the same taxa and records with the same kinds of values, so the data hardly depends on it, but the
   kept records carry their own dataset's datasetKey, citation, licence and rightsHolder, so it decides which dataset
   is credited for them. It decided 5,397 of the 7,221 removed stations (14,245 of 20,046 records) in the run of
   2026-12-18, mostly between compilations (AOOS, Arctic Ocean Diversity, ZINRAS, Russian expeditions, NMNH). Until
   2026-12-18 the same order followed implicitly from the order of the station table; it is now an explicit last key.
User decisions 2026-12-15 on which candidates are removed:

- Contradicting stations are NOT removed until the curator decides: a taxon whose count, density, biomass or depth is
  given in both datasets and differs (see _contradictions). Review file Deduplicate/station_duplicates_manual.xlsx,
  sheet `stations`, decision "duplicate" / "not a duplicate". Stations whose records share their occurrenceIDs are
  the same records, whatever their values.
- Stations with ONE taxon and NO year are weak evidence: they are removed only when the two datasets share at least
  MIN_SUPPORTED_STATIONS better-supported stations (3 or more taxa, or 2 or more taxa and a full date), or when the
  curator decides "duplicate" for the two datasets (sheet `undated_pairs`, "duplicate" / "not a duplicate"; until 2026-12-22
  "copy" / "not a copy").
- All other candidates are removed.
Both sheets are filled by this step (decisions and notes are kept). Candidates without a decision stay in the data; the
step does not stop for them, it prints how many are open.

Records are paired ONE TO ONE (LINK_LEVELS): a record is removed only when it has its own counterpart of the same taxon
at the kept station; records left over stay in the data. The step stops when a kept record would get two duplicates from
one dataset (user decision 2026-12-15). EMPTY values of a kept record are filled from its removed counterpart by the
rules of the dataset stage (dedup_fill.fill_values: per column group, only where the filled values agree; noted in
filledFromDuplicate as "<source> dataset <key> (same station): <columns>"; user decision 2026-12-18), except the
publisher's own text (NOT_FILLED: verbatimDepth, verbatimDate), which must not come from another dataset, and the count of a museum lot, which is
not copied into a survey record (since 2027-01-01, specimen_counts.py). Column duplicateRecords of a kept
record lists the records removed for it ("<sourceDatabase>:<datasetKey>:<sourceID>", separated by " | "), from both
stages; the table Deduplicate/duplicates.parquet has one row per removed record.
"""
from pathlib import Path

import numpy as np
import pandas as pd

import dedup_fill
from specimen_counts import without_lot_counts   # in the repository root, which dedup_fill puts on the path

MIN_SUPPORTED_STATIONS = 10
REL_TOLERANCE = 0.01          # counts, densities, biomass: equal within 1 %
# copies whose densities are rounded: {copy: largest rounding error, ind/m2}; in a comparison with them, densities this close are equal.
# PANGAEA.777191, 777193 and 777195 give whole numbers per 10 cm2 (steps of 1,000 ind/m2); PANGAEA.803129 has the same samples unrounded: all its 339
# records but 3 (less than half an animal per 10 cm2) are in them within 500 ind/m2 (checked 2027-01-01; SOURCE_ERRORS PG-12)
ROUNDED_DENSITIES = {'GBIF|30cbd2cc-136f-48f7-b8c7-6bd6474ff58a': 500.0, 'GBIF|f4d54717-969b-43b4-954f-323be1956fae': 500.0,
                     'GBIF|a65616ac-83a5-491a-9c14-9db8a26c0e91': 500.0}
DEPTH_TOLERANCE_M = 1.0       # depth ranges must overlap within 1 m or 2 % of the depth (feet/fathoms, rounding)
DEPTH_TOLERANCE_REL = 0.02
SAME_ID_SHARE = 0.9           # station whose records share >= 90 % of their occurrenceIDs: the same records
CONF_ID = 'same occurrence ID'
CONF_DATE = 'same station, date and taxa'
CONF_YEAR = 'same station, year and taxa, no day'
CONF_NO_DATE = 'same station and taxa, no date'
STATION_COLUMNS = ['dataset_a', 'dataset_b', 'latitude', 'longitude', 'year', 'startDayOfYear', 'taxa',
                   'records_removed', 'kept_if_duplicate', 'kept_because', 'differences', 'decision', 'note']
# which station of a group of candidates is kept, most important first (columns of the notebook's station table; the
# coverages are the % of the station's records with a value); on a full tie the dataset title that sorts first
KEEP_ORDER = ['recordCount', 'areaSampled_coverage', 'volumeSampled_m3_coverage', 'trawlingDistance_m_coverage',
              'biomass_coverage', 'gear_coverage', 'depth_coverage', 'individualCount_coverage', 'density_coverage']
FREER = 'freer licence: this station is non-commercial (or its licence is not known), the kept one is not'
COMPILATION = "the table's own dataset: the other station is from a PANGAEA compilation (Datasets/pangaea_tables.py)"
FULL_TIE = 'full tie (same number of records and shares): the dataset title that sorts first is kept'
PAIR_COLUMNS = ['dataset_a', 'dataset_b', 'undated_one_taxon_stations', 'records', 'supported_stations',
                'example_taxa', 'decision', 'note']
STATION_DECISIONS = {'duplicate', 'not a duplicate'}
PAIR_DECISIONS = {'duplicate', 'not a duplicate'}   # one word for the same decision everywhere (user 2026-12-22)
OLD_PAIR_DECISIONS = {'copy': 'duplicate', 'not a copy': 'not a duplicate'}
KEYS = ['lat_round4', 'lon_round4', 'year_key', 'day_key', 'title_key']
MISSING = -999999


def _pair(a, b):
    return tuple(sorted([str(a), str(b)]))


def _add_keys(t):
    t['year_key'] = t['year'].astype('Int64').fillna(MISSING).astype('int64')
    t['day_key'] = t['startDayOfYear'].astype('Int64').fillna(MISSING).astype('int64')
    t['title_key'] = t['datasetTitle'].astype('string').fillna('<MISSING>').astype(str)
    return t


def read_manual(path):
    """{'stations': ..., 'undated_pairs': ...} of station_duplicates_manual.xlsx; stops on an unknown decision"""
    out = {'stations': pd.DataFrame(columns=STATION_COLUMNS), 'undated_pairs': pd.DataFrame(columns=PAIR_COLUMNS)}
    if Path(path).exists():
        sheets = pd.read_excel(path, sheet_name=None)
        out = {k: sheets[k].reindex(columns=v.columns) if k in sheets else v for k, v in out.items()}
    for sheet, allowed in [('stations', STATION_DECISIONS), ('undated_pairs', PAIR_DECISIONS)]:
        d = out[sheet]['decision']
        old = d.astype('string').str.strip().isin(list(OLD_PAIR_DECISIONS)).fillna(False)
        if sheet == 'undated_pairs' and old.any():
            raise ValueError(f"{path} (sheet undated_pairs): the decision words changed on 2026-12-22: write "
                             + ", ".join(f'"{n}" instead of "{o}"' for o, n in OLD_PAIR_DECISIONS.items())
                             + f" ({int(old.sum())} rows)")
        bad = d.notna() & ~d.astype(str).str.strip().isin(allowed)
        if bad.any():
            raise ValueError(f"{path} (sheet {sheet}): decision must be one of {sorted(allowed)} (or empty):\n"
                             f"{out[sheet].loc[bad, ['dataset_a', 'dataset_b', 'decision']].to_string()}")
    return out


def _station_key(a, b, lat, lon, year, day):
    def whole(v):
        return MISSING if pd.isna(v) else int(v)
    return (*_pair(a, b), f'{float(lat):.4f}', f'{float(lon):.4f}', whole(year), whole(day))


def mark_duplicates(stations, keys):
    """stations (columns station_id, datasetTitle, KEEP_ORDER, compilation = 1 for a PANGAEA compilation, else 0, noncommercial = True, False or missing (not known)) + duplicate: False for the station kept among the stations
    with the same keys, True for the others (the candidates); kept_because: on the candidates, why the kept station
    was preferred (see the module docstring)"""
    st = stations.copy()
    title = st['datasetTitle'].astype('string').fillna('<MISSING>').astype(str)
    order = st.assign(_title=title).sort_values(['compilation'] + KEEP_ORDER + ['_title'], ascending=[True] + [False] * len(KEEP_ORDER) + [True])
    group = order.groupby(keys, sort=False, dropna=False).ngroup()
    kept_id = order.groupby(group)['station_id'].transform('first').reindex(st.index)
    # a non-commercial station does not win from a freer one
    nc = order['noncommercial'].astype('boolean')
    freer = order['station_id'].where(nc.eq(False).fillna(False)).groupby(group).transform('first')
    won = nc.fillna(False).astype('float64').groupby(group).transform('first').eq(1)
    switch = (won & freer.notna()).reindex(st.index)
    kept_id = kept_id.mask(switch, freer.reindex(st.index)).astype('int64')
    place = pd.Series(np.arange(len(order)), index=order['station_id'].to_numpy())
    st['duplicate'] = kept_id.ne(st['station_id'])
    dup = st[st['duplicate']]
    kept = st.set_index('station_id').loc[kept_id[st['duplicate']].to_numpy()]
    because = pd.Series(pd.NA, index=dup.index, dtype='object')
    better = place.loc[dup['station_id'].to_numpy()].to_numpy() < place.loc[kept_id[st['duplicate']].to_numpy()].to_numpy()
    because[better] = FREER
    because[because.isna() & (dup['compilation'].to_numpy() > kept['compilation'].to_numpy())] = COMPILATION
    n = dup['recordCount'].to_numpy()
    for c in KEEP_ORDER:
        a, b = kept[c].to_numpy(dtype='float64'), dup[c].to_numpy(dtype='float64')
        new = because.isna().to_numpy() & (a != b)
        if c == 'recordCount':
            text = [f'most records ({x:g} vs {y:g})' for x, y in zip(a[new], b[new])]
        else:
            name = c.removesuffix('_coverage')
            text = [f'same number of records ({m:g}), more of them with {name} ({x:g} % vs {y:g} %)'
                    for m, x, y in zip(n[new], a[new], b[new])]
        because[new] = text
    st['kept_because'] = because.fillna(FULL_TIE).reindex(st.index)
    return st


def rounding(copies):
    """largest rounding error of the densities of each record (ROUNDED_DENSITIES, with 1 % room), 0 = not rounded; copies: Series of copy keys"""
    return copies.map(ROUNDED_DENSITIES).astype('float64').fillna(0.0) * 1.01


def _contradictions(R, K):
    """removed records R and kept records K (column kept_station) -> station_id, acceptedAphiaID, text for every taxon
    whose values are given in both stations and differ. A value agrees when any record pair of the taxon agrees, or
    the sums of the taxon agree (one dataset may give the taxon in several records)."""
    out = []
    by = ['station_id', 'acceptedAphiaID']
    name = R.groupby(by)['acceptedScientificName'].first()
    for column, units in [('individualCount', []), ('density', ['densityUnit']),
                          ('biomass', ['biomassUnit', 'biomassType'])]:
        on = ['kept_station', 'acceptedAphiaID'] + units
        r = R.loc[R[column].notna(), ['station_id'] + on + [column]].copy()
        k = K.loc[K[column].notna(), on + [column]].copy()
        for t, frame in ((r, R), (k, K)):
            t[column] = t[column].astype('float64')
            t['_rounding'] = rounding(_copy(frame.loc[t.index])) if column == 'density' else 0.0
            for u in units:
                t[u] = t[u].astype('string').fillna('')
        j = r.merge(k, on=on, suffixes=('', '_kept'))
        if j.empty:
            continue
        j['ok'] = (np.isclose(j[column], j[column + '_kept'], rtol=REL_TOLERANCE, atol=1e-9)
                   | (j[column] - j[column + '_kept']).abs().lt(j[['_rounding', '_rounding_kept']].max(axis=1)))
        ok = j.groupby(by)['ok'].any()
        sum_k = k.groupby(['kept_station', 'acceptedAphiaID'])[column].sum()
        sums = r.groupby(by).agg(s=(column, 'sum'), kept_station=('kept_station', 'first')).reindex(ok.index)
        sums['k'] = sum_k.reindex(pd.MultiIndex.from_arrays(
            [sums['kept_station'], sums.index.get_level_values('acceptedAphiaID')])).to_numpy()
        bad = ok.index[~ok.to_numpy() & ~np.isclose(sums['s'], sums['k'], rtol=REL_TOLERANCE)]
        for i in bad:
            out.append((*i, f"{column} {sums.at[i, 's']:g} vs {sums.at[i, 'k']:g} ({name.get(i)})"))

    def low(t):
        return t['minimumDepthInMeters'].fillna(t['maximumDepthInMeters']).astype('float64')

    def high(t):
        return t['maximumDepthInMeters'].fillna(t['minimumDepthInMeters']).astype('float64')

    def span(a, b):
        return f'{a:g}' if a == b else f'{a:g}-{b:g}'

    r = R[by + ['kept_station']].assign(lo=low(R), hi=high(R)).dropna(subset=['lo'])
    k = K[['kept_station', 'acceptedAphiaID']].assign(lo_kept=low(K), hi_kept=high(K)).dropna(subset=['lo_kept'])
    j = r.merge(k, on=['kept_station', 'acceptedAphiaID'])
    if len(j):
        tol = np.maximum(DEPTH_TOLERANCE_M, DEPTH_TOLERANCE_REL * j[['hi', 'hi_kept']].max(axis=1))
        j['ok'] = (j['lo'] - tol <= j['hi_kept']) & (j['lo_kept'] - tol <= j['hi'])
        g = j.groupby(by)
        ok, first = g['ok'].any(), g.first()
        for i in ok.index[~ok]:
            f = first.loc[i]
            out.append((*i, f"depth {span(f['lo'], f['hi'])} vs {span(f['lo_kept'], f['hi_kept'])} m ({name.get(i)})"))
    return pd.DataFrame(out, columns=by + ['text'])


def _copy(frame):
    return frame['sourceDatabase'].astype(str) + '|' + frame['datasetKey'].astype(str)


def _id(frame):
    return (frame['sourceDatabase'].astype(str) + ':' + frame['datasetKey'].astype(str) + ':'
            + frame['sourceID'].astype(str))


# what a removed and a kept record of one taxon at one station must share, most specific first; the last level pairs the
# records that are left in order. Density and biomass levels added 2026-12-18 (review: 224 removed records were linked
# to a kept record with another density although one with the same density was there).
LINK_LEVELS = [['occurrenceID'], ['individualCount', 'density', 'biomass', 'minimumDepthInMeters'],
               ['individualCount', 'minimumDepthInMeters'], ['density', 'minimumDepthInMeters'],
               ['biomass', 'minimumDepthInMeters'], ['minimumDepthInMeters'], ['individualCount'], ['density'],
               ['biomass'], []]


def _link_records(R, K, confidence):
    """pairs each record of the removed stations one to one with a record of its taxon at the kept station
    (LINK_LEVELS); records without a counterpart are not in the result (they stay in the data)"""
    by = ['kept_station', 'acceptedAphiaID']
    values = sorted({c for level in LINK_LEVELS for c in level})
    r = R[by + ['record_row', 'station_id'] + values].assign(_step=rounding(_copy(R)) * 2 / 1.01).sort_values('record_row')
    # one copy of the kept station per removed station, so that every removed station is paired on its own
    k = K[by + ['record_row'] + values].assign(kept_copy=_copy(K), _step_kept=rounding(_copy(K)) * 2 / 1.01).sort_values('record_row')
    k = k.merge(r[['station_id', 'kept_station', '_step']].drop_duplicates(), on='kept_station')
    # densities of a rounded copy and of its counterpart: both in the steps of the rounded one
    step = k.assign(_step=k[['_step', '_step_kept']].max(axis=1)).groupby('station_id')['_step'].max()
    by = ['station_id'] + by
    for t in (r, k):
        for c in values:
            t[c] = t[c].astype('string') if c == 'occurrenceID' else t[c].astype('float64').round(3)
        in_steps = t['station_id'].map(step).fillna(0.0)
        t['density'] = t['density'].where(in_steps.eq(0), (t['density'] / in_steps.where(in_steps.gt(0))).round() * in_steps)
    out = []
    for level in LINK_LEVELS:
        keys = by + level
        a, b = r.dropna(subset=level[:1]), k.dropna(subset=level[:1])   # the first value of a level must be given
        a = a.assign(_i=a.groupby(keys, dropna=False).cumcount())
        b = b.assign(_i=b.groupby(keys, dropna=False).cumcount())
        m = a[keys + ['_i', 'record_row']].merge(b[keys + ['_i', 'record_row', 'kept_copy']], on=keys + ['_i'],
                                                 suffixes=('', '_kept'))
        out.append(pd.DataFrame({
            'removed_row': m['record_row'], 'kept_row': m['record_row_kept'], 'kept_copy': m['kept_copy'],
            'stage': 'same station', 'matchedOn': 'occurrenceID' if level == ['occurrenceID'] else 'position, date and taxon',
            'confidence': m['station_id'].map(confidence)}))
        r = r[~r['record_row'].isin(set(m['record_row']))]
        used = pd.MultiIndex.from_frame(m[['station_id', 'record_row_kept']])
        k = k[~pd.MultiIndex.from_frame(k[['station_id', 'record_row']]).isin(used)]
    return pd.concat(out, ignore_index=True)


# never filled at the station stage: the publisher's own text, which must not come from another dataset (decision in
# force: verbatimDepth holds only the publisher's own text). Sample run 2026-12-18: without this, 83 records with a depth
# of 800-1,854 m got verbatimDepth "0" from the Alaska Ocean Observing System (SOURCE_ERRORS OG-57).
NOT_FILLED = ['verbatimDepth', 'verbatimDate']


def _fill_from_links(df, links, noncommercial=None):
    """fills EMPTY values of the kept records from their linked removed records (links: removed_row -> kept_row, values of
    df['record_row']), by the rules of the dataset stage (dedup_fill.fill_values). A kept record with several removed
    records is filled from them one after the other. df is changed in place. Returns {column: cells filled}."""
    groups = {g: [c for c in cols if c not in NOT_FILLED] for g, cols in dedup_fill.fill_groups(df.columns).items()}
    groups = {g: cols for g, cols in groups.items() if cols}
    at = pd.Series(df.index, index=df['record_row'].to_numpy())
    pairs = links.dropna(subset=['kept_row']).copy()
    pairs['round'] = pairs.groupby('kept_row').cumcount()
    before = df[[c for cols in groups.values() for c in cols]].notna()
    lots = 0
    for _, r in pairs.groupby('round'):
        donor = df.loc[at.loc[r['removed_row'].astype('int64')].to_numpy()].copy()
        donor.index = at.loc[r['kept_row'].astype('int64')].to_numpy()
        for (src, key), d in donor.groupby([donor['sourceDatabase'].astype(str), donor['datasetKey'].astype(str)]):
            d, n = without_lot_counts(d, df)
            lots += n
            dedup_fill.fill_values(df, d, groups, f'{src} dataset {key} (same station)', noncommercial)
    print(f'Station stage: counts of museum lots not copied into survey records: {lots:,}')
    after = df[before.columns].notna()
    return {c: int(n) for c, n in (after & ~before).sum().items() if n}


def remove_station_duplicates(df, stations, links, manual, noncommercial=None):
    """df: records after the dataset stage, with column record_row (their row in the input of Deduplicate); stations: the
    notebook's station table (duplicate = candidate); links: dedup_fill's table of removed records; manual:
    read_manual(); noncommercial: dataset_licenses.noncommercial_copies(). Returns (records kept, stations with the decision, all links, {sheet: rows for the review file})."""
    df = df.copy()
    df['lat_round4'] = df['decimalLatitudeStart'].round(4)
    df['lon_round4'] = df['decimalLongitudeStart'].round(4)
    df = _add_keys(df)
    st = _add_keys(stations.copy())
    st['_g'] = list(zip(st['lat_round4'].astype(str), st['lon_round4'].astype(str), st['year_key'], st['day_key'],
                        [tuple(int(x) for x in t) for t in st['taxonList']]))
    st['taxa'] = st['taxonList'].map(len)
    keeper = st[~st['duplicate']].set_index('_g')['station_id']
    title = st.set_index('station_id')['title_key']
    st['kept_station'] = st['_g'].map(keeper).where(st['duplicate'])
    st = st.drop(columns='_g')
    n = len(df)
    df = df.merge(st[KEYS + ['station_id']], on=KEYS, how='left', validate='many_to_one')
    if len(df) != n or df['station_id'].isna().any():
        raise ValueError('records without a station: the station table does not belong to these records')

    cand = st[st['duplicate']].copy()
    cand['kept_station'] = cand['kept_station'].astype('int64')
    cand['kept_title'] = cand['kept_station'].map(title)
    cand['_pair'] = [_pair(a, b) for a, b in zip(cand['title_key'], cand['kept_title'])]
    R = df[df['station_id'].isin(set(cand['station_id']))].copy()
    R['kept_station'] = R['station_id'].map(cand.set_index('station_id')['kept_station'])
    K = df[df['station_id'].isin(set(cand['kept_station']))].copy()
    K['kept_station'] = K['station_id']

    # same records: the occurrenceIDs are in the kept station
    ids = set(zip(K['kept_station'], K['occurrenceID'].astype('string').fillna('')))
    R['_same_id'] = [o != '' and (s, o) in ids
                     for s, o in zip(R['kept_station'], R['occurrenceID'].astype('string').fillna(''))]
    cand['same_id'] = cand['station_id'].map(R.groupby('station_id')['_same_id'].mean()) >= SAME_ID_SHARE

    # values that contradict the kept station
    text = _contradictions(R, K).groupby('station_id')['text'].agg(
        lambda s: '; '.join(s.head(5)) + (f' (+{len(s) - 5} more)' if len(s) > 5 else ''))
    cand['differences'] = cand['station_id'].map(text)
    contradicts = cand['differences'].notna() & ~cand['same_id']
    said = {_station_key(r['dataset_a'], r['dataset_b'], r['latitude'], r['longitude'], r['year'], r['startDayOfYear']):
            str(r['decision']).strip() for _, r in manual['stations'].iterrows() if pd.notna(r['decision'])}
    cand['_key'] = [_station_key(*v) for v in zip(cand['title_key'], cand['kept_title'], cand['lat_round4'],
                                                  cand['lon_round4'], cand['year'], cand['startDayOfYear'])]
    station_decision = cand['_key'].map(said)

    # one taxon and no year: supported by the other stations the two datasets share?
    undated = cand['year'].isna() & cand['taxa'].eq(1) & ~cand['same_id']
    full_date = cand['year'].notna() & cand['startDayOfYear'].notna()
    supported = (cand['taxa'].ge(3) | (cand['taxa'].ge(2) & full_date)) & ~contradicts
    n_supported = cand.loc[supported, '_pair'].value_counts().to_dict()
    cand['supported_stations'] = [n_supported.get(p, 0) for p in cand['_pair']]
    pair_said = {_pair(r['dataset_a'], r['dataset_b']): str(r['decision']).strip()
                 for _, r in manual['undated_pairs'].iterrows() if pd.notna(r['decision'])}
    pair_copy = pd.Series([pair_said.get(p) == 'duplicate' for p in cand['_pair']], index=cand.index)
    weak = undated & cand['supported_stations'].lt(MIN_SUPPORTED_STATIONS)

    cand['result'] = 'removed'
    cand.loc[weak & ~pair_copy, 'result'] = 'kept: one taxon, no date, the datasets share too few other stations'
    cand.loc[contradicts & ~station_decision.eq('duplicate'), 'result'] = 'kept: values contradict'
    cand['confidence'] = np.select(
        [cand['same_id'], cand['year'].isna(), cand['startDayOfYear'].isna()], [CONF_ID, CONF_NO_DATE, CONF_YEAR],
        CONF_DATE)

    # rows for the review file
    c = cand[contradicts]
    station_rows = pd.DataFrame({
        'dataset_a': [p[0] for p in c['_pair']], 'dataset_b': [p[1] for p in c['_pair']],
        'latitude': c['lat_round4'].to_numpy(), 'longitude': c['lon_round4'].to_numpy(), 'year': c['year'].to_numpy(),
        'startDayOfYear': c['startDayOfYear'].to_numpy(), 'taxa': c['taxa'].to_numpy(),
        'records_removed': c['recordCount'].to_numpy(), 'kept_if_duplicate': c['kept_title'].to_numpy(),
        'kept_because': c['kept_because'].to_numpy(), 'differences': c['differences'].to_numpy(),
        '_key': c['_key'].to_numpy()})
    name = R.groupby('station_id')['acceptedScientificName'].first()
    w = cand[weak & ~contradicts]
    w = w.assign(_name=w['station_id'].map(name))
    pair_rows = pd.DataFrame([
        {'dataset_a': p[0], 'dataset_b': p[1], 'undated_one_taxon_stations': len(g), 'records': int(g['recordCount'].sum()),
         'supported_stations': int(g['supported_stations'].iloc[0]),
         'example_taxa': '; '.join(g['_name'].value_counts().head(5).index), '_key': p}
        for p, g in w.groupby('_pair')], columns=PAIR_COLUMNS[:6] + ['_key'])

    # remove, and link every removed record to a kept record of the same taxon
    gone = cand[cand['result'].eq('removed')].set_index('station_id')
    R = R[R['station_id'].isin(set(gone.index))]
    new = _link_records(R, K, gone['confidence'])
    ids_removed = _id(R)
    ids_removed.index = R['record_row']
    # duplicates of a record that is now removed itself follow it to its kept record
    links = pd.concat([dedup_fill.follow_removed(links, new, ids_removed), new.assign(via=pd.NA)], ignore_index=True)
    # empty values of the kept records are filled from their removed duplicates, as in the dataset stage (user decision
    # 2026-12-18; before, the station stage filled nothing: e.g. 199 densities, 70 counts, 498 depths were lost in the run
    # of 2026-12-18). A density next to a count is a fill (two column groups), not a contradiction.
    filled = _fill_from_links(df, new, noncommercial)
    print('Station stage, values filled into kept records from their removed duplicates: '
          + (', '.join(f'{c} {n:,}' for c, n in filled.items()) if filled else 'none'))
    removed = df['record_row'].isin(set(new['removed_row']))
    n_removed = df.loc[removed, 'station_id'].value_counts()
    kept = df[~removed].drop(columns=[*KEYS, 'station_id'])
    st = st.drop(columns=['year_key', 'day_key', 'title_key', 'taxa']).merge(
        cand[['station_id', 'result', 'confidence', 'differences']], on='station_id', how='left')
    st['duplicate'] = st['result'].eq('removed')
    st['recordsRemoved'] = st['station_id'].map(n_removed).fillna(0).astype('int64')
    return kept, st, links, {'stations': station_rows, 'undated_pairs': pair_rows}


def add_duplicate_columns(kept, links, source):
    """(kept + column duplicateRecords, duplicates table with one row per removed record). source: identifiers of the
    input of Deduplicate (index = record_row)."""
    links = links.copy()
    links['kept_row'] = links['kept_row'].astype('Int64')
    rows = set(kept['record_row'])
    lost = set(links['kept_row'].dropna()) - rows
    if (lost or links['removed_row'].duplicated().any() or set(links['removed_row']) & rows
            or len(kept) + len(links) != len(source)):
        raise ValueError(f'the links do not fit the records: {len(lost)} links to records that are not kept; '
                         f'{len(kept):,} kept + {len(links):,} removed, {len(source):,} in the input')
    removed = source.loc[links['removed_row']]
    links['removed'] = _id(removed).to_numpy()
    # one duplicate per kept record and dataset; more only where the dataset repeats itself (dedup_events.py, parts of one specimen)
    matched = links.dropna(subset=['kept_row'])
    matched = matched[~matched['confidence'].str.contains('same event|same specimen|part of the station total', regex=True, na=False)]
    per_dataset = pd.DataFrame({'kept_row': matched['kept_row'].to_numpy(),
                                'copy': _copy(source.loc[matched['removed_row']]).to_numpy()})
    twice = per_dataset[per_dataset.duplicated()]
    if len(twice):
        raise ValueError(f'{twice["kept_row"].nunique()} kept records have more than one duplicate from the same dataset, '
                         f'e.g. from {twice["copy"].iloc[0]}')
    listed = (links.dropna(subset=['kept_row']).sort_values(['kept_row', 'removed_row'])
              .groupby('kept_row')['removed'].agg(' | '.join))
    listed.index = listed.index.astype('int64')
    kept = kept.copy()
    kept['duplicateRecords'] = kept['record_row'].map(listed).astype('string')
    copy = links['kept_copy'].str.split('|', n=1, expand=True)

    def text(values):
        return pd.Series(values).astype('string').to_numpy()

    source_id = source['sourceID'].astype('string')
    has = links['kept_row'].notna()
    kept_id = pd.Series(pd.NA, index=links.index, dtype='string')
    kept_id[has] = source_id.loc[links.loc[has, 'kept_row'].astype('int64')].to_numpy()
    table = pd.DataFrame({
        'removedSourceDatabase': text(removed['sourceDatabase'].to_numpy()),
        'removedDatasetKey': text(removed['datasetKey'].to_numpy()),
        'removedDatasetTitle': text(removed['datasetTitle'].to_numpy()),
        'removedSourceID': text(removed['sourceID'].to_numpy()),
        'removedOccurrenceID': text(removed['occurrenceID'].to_numpy()),
        'keptSourceDatabase': text(copy[0].to_numpy()), 'keptDatasetKey': text(copy[1].to_numpy()),
        'keptSourceID': kept_id.to_numpy(), 'stage': text(links['stage'].to_numpy()),
        'matchedOn': text(links['matchedOn'].to_numpy()), 'confidence': text(links['confidence'].to_numpy()),
        'via': text(links['via'].to_numpy())})
    return kept.drop(columns='record_row'), table


def update_manual(path, rows, manual):
    """Write station_duplicates_manual.xlsx when its content changes; decisions and notes are kept; rows with a decision
    or note that are no longer current go to sheet not_current. Returns True if the file was written."""
    path = Path(path)
    new, gone = {}, []
    for sheet, cols in [('stations', STATION_COLUMNS), ('undated_pairs', PAIR_COLUMNS)]:
        old = manual[sheet].copy()
        if sheet == 'stations':
            old['_key'] = [_station_key(*v) for v in zip(old['dataset_a'], old['dataset_b'], old['latitude'],
                                                         old['longitude'], old['year'], old['startDayOfYear'])]
        else:
            old['_key'] = [_pair(a, b) for a, b in zip(old['dataset_a'], old['dataset_b'])]
        cur = rows[sheet].drop_duplicates('_key').copy()
        first = old.drop_duplicates('_key')
        for c in ['decision', 'note']:
            values = {k: v for k, v in zip(first['_key'], first[c]) if pd.notna(v)}
            cur[c] = pd.Series([values.get(k) for k in cur['_key']], index=cur.index, dtype='object')
        left = old[~old['_key'].isin(set(cur['_key'])) & (old['decision'].notna() | old['note'].notna())]
        gone.append(left.drop(columns='_key').assign(sheet=sheet))
        new[sheet] = cur[cols].sort_values(cols[:6]).reset_index(drop=True)

    def text(t):
        return t.astype(object).map(lambda v: '' if pd.isna(v) else f'{v:.6g}'
                                    if isinstance(v, (int, float, np.number)) else str(v)).to_numpy()
    readme = pd.DataFrame([
        ('file', '', 'Written by Deduplicate/deduplicate.ipynb (Deduplicate/dedup_stations.py). CURATOR columns: decision, '
                     'note; they are kept when the step runs again. Stations listed here stay in the data until you '
                     'decide.'),
        ('stations', '', 'Same position, date and complete taxon list in two datasets, but values that differ.'),
        ('stations', 'records_removed', 'Records of that station (those with a counterpart are removed when the decision is "duplicate").'),
        ('stations', 'kept_if_duplicate', 'Dataset whose station is kept when the decision is "duplicate". Which one: not a '
                                          'non-commercial one when another has a freer licence; then the '
                                          'station with the most records; on equal numbers the one with the larger share '
                                          'of records with areaSampled, then volumeSampled_m3, trawlingDistance_m, '
                                          'biomass, gear, depth, individualCount, density; on a full tie the dataset '
                                          'whose title sorts first (digits, then upper case, then lower case). The last '
                                          'rule is arbitrary: it only decides which dataset is credited (datasetKey, '
                                          'citation, licence) for the kept records.'),
        ('stations', 'kept_because', 'Which of these rules chose the kept station, with the numbers of both stations.'),
        ('stations', 'differences', 'Value of the station that would be removed vs the kept one (up to 5). Counts, densities '
                                    f'and biomass differ by more than {REL_TOLERANCE:.0%}; depth ranges do not overlap '
                                    f'within {DEPTH_TOLERANCE_M:g} m or {DEPTH_TOLERANCE_REL:.0%}.'),
        ('stations', 'decision', 'CURATOR: "duplicate" = remove the station of the other dataset; "not a duplicate" = keep '
                                 'both.'),
        ('undated_pairs', '', 'Pairs of datasets that share stations with one taxon and no year, but fewer than '
                              f'{MIN_SUPPORTED_STATIONS} better-supported stations (3 or more taxa, or 2 or more taxa and '
                              'a full date).'),
        ('undated_pairs', 'decision', 'CURATOR: "duplicate" = remove these stations from one of the two datasets; "not a duplicate" '
                                      '= keep both.'),
        ('not_current', '', 'Rows with a decision or note that no longer occur in the data; not read.')],
        columns=['sheet', 'column', 'meaning'])
    sheets = pd.read_excel(path, sheet_name=None) if path.exists() else {}
    old_readme = sheets.get('readme', pd.DataFrame()).reindex(columns=readme.columns)
    same_readme = old_readme.shape == readme.shape and (text(old_readme) == text(readme)).all()
    if path.exists() and same_readme and all(new[s].shape == manual[s].shape and (text(new[s]) == text(manual[s])).all()
                                             for s in new):
        return False
    gone = [g for g in [sheets.get('not_current', pd.DataFrame()), *gone] if len(g)]
    with pd.ExcelWriter(path) as xw:
        for s, t in new.items():
            t.to_excel(xw, sheet_name=s, index=False)
        if gone:
            pd.concat(gone, ignore_index=True).to_excel(xw, sheet_name='not_current', index=False)
        readme.to_excel(xw, sheet_name='readme', index=False)
    return True
