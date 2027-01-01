"""Record stage of the deduplication: datasets with different titles that share only part of their records.

Used by Deduplicate/deduplicate.ipynb after the copies of whole datasets (dedup_fill.py) and the duplicate stations
(dedup_stations.py). Added 2026-12-27 (user decision): the dataset stage finds only copies that share a title or a
datasetName and then removes the whole smaller copy; the station stage needs the same position to 4 decimals, the same day
and the same COMPLETE taxon list. Compilations, museum collections and survey databases repeat each other's records without
fitting either.

Which pairs: only those the curator decided "duplicate" in Deduplicate/shared_records_manual.xlsx, sheet `pairs`
(copy = sourceDatabase|datasetKey). Rows without a decision change nothing; the step says how many are open. Decisions can be
changed at any time: this step starts from its input every run. The columns after `note` are evidence for the curator, not
read here. The step does not look for new pairs.

How two records are matched (match_pair), one to one, the best evidence first:
- the same occurrenceID, or the same catalogue number (the number at its end, from the harvest files) with the same phylum,
  the position within CATALOGUE_DEGREES and no other year. Not used for a pair where fewer than ID_MIN_SAME_TAXON of
  these matches have the same taxon: then the numbers are running numbers, not identifiers. Where the catalogue numbers of a
  pair are used, two records with different numbers are never the same record (found in the test of 2026-12-27: Astacilla
  granulata USNM 86509 and 86511, two days apart at one station);
- otherwise the same accepted taxon or original name, the same year (or none in both), and
  - position: equal to 4 decimals; or within NEAR_DEGREES when one of the two is rounded so far that this explains the
    difference; or within NEAR_DEGREES when the depths agree within 1 m or a telling value is equal;
  - day: equal, one day apart (time zone), missing in one, or 1 January in one (stands for a year); other days only when a
    telling value is equal;
  - depth: equal within 1 m or 2 %; 0 m counts as not given (many sources write 0 for a missing depth);
  - count, density (same unit) and biomass (mg read as g): never contradicting (more than 1 % apart).
  A telling value = an equal density, biomass or count above 1.
Records without a counterpart stay in the data, and so do those that contradict (unless their identifiers are the same).

Records matched through several pairs form one group, never with two records of one dataset (records that the earlier
stages removed count too), and never with two copies decided "not a duplicate". One record of the group is kept: that of
the copy the curator names in `keep`, else of the copy with the most records; a copy with a non-commercial licence only when no other
one in the group has a freer licence (user decision 2026-12-30, dataset_licenses.py). Its EMPTY values are filled from the others by
the rules of the dataset stage (dedup_fill.fill_values), except the publisher's own text (verbatimDepth, verbatimDate), a
depth of 0 m, a date of 1 January, the identificationQualifier of a record with another accepted taxon, the count of a museum lot where the kept
record is a survey record (since 2027-01-01, specimen_counts.py), and the density and biomass of a
whole station where the kept record is one of several samples there (STATION_QUANTITIES). The removed records are added to the links (stage "same record").
"""
from pathlib import Path

import numpy as np
import pandas as pd

import dedup_fill
from dataset_licenses import prefer_free
from dedup_stations import DEPTH_TOLERANCE_M, DEPTH_TOLERANCE_REL, NOT_FILLED, REL_TOLERANCE, _copy, _id
from specimen_counts import LOT, without_lot_counts

STAGE = 'same record'
PAIR_COLUMNS = ['copy_a', 'title_a', 'copy_b', 'title_b', 'decision', 'keep', 'keep_why', 'note']
DECISIONS = {'duplicate', 'not a duplicate'}
EXACT_DEGREES = 1.5e-4        # equal to 4 decimals
NEAR_DEGREES = 0.0101         # about 1 km of latitude: positions rounded to 2 decimals
CATALOGUE_DEGREES = 0.0201
ID_MIN_SAME_TAXON = 0.8
MAX_CANDIDATES = 20_000_000   # per pair and kind of match; more = something is wrong with the pair
MISSING = -999999
# evidence, strongest first: label in column confidence, text in column matchedOn
EVIDENCE = [('same record: occurrence ID', 'occurrenceID'),
            ('same record: catalogue number', 'catalogue number'),
            ('same record: taxon, place, date and equal values', 'taxon, position, date and values'),
            ('same record: taxon, place and date', 'taxon, position and date')]
CONFIDENCE = [c for c, _ in EVIDENCE]
HARVEST = {'OBIS': (['OBIS/occurrences_west.parquet', 'OBIS/occurrences_east.parquet'], 'id', 'dataset_id'),
           'GBIF': (['GBIF/merged_GBIF.parquet'], 'gbifID', 'datasetKey')}
# Copies whose density and biomass belong to a station (several samples together), not to one sample: {copy: evidence}. A kept record
# whose own dataset has the same taxon more than once at the same place (4 decimals) and day is one of those samples and does not get them
# (user decision 2026-12-31); where the taxon is there once, its count is the station's total and the values fit.
STATION_QUANTITIES = {
    'CRITTERBASE|Kokorin et al. 2024': 'one density per station and taxon: 756 of 949 are the count of GBIF dbd8a5e8 divided by 0.3 m2 (three grabs of 0.1 m2)',
}
LOG_COLUMNS = ['copy_a', 'title_a', 'records_a', 'copy_b', 'title_b', 'records_b', 'numbers_used', 'matched', *CONFIDENCE,
               'contradicting', 'not_joined', 'removed_a', 'removed_b']


def read_manual(path):
    """sheet pairs of shared_records_manual.xlsx (empty table if missing); stops on invalid rows"""
    if not Path(path).exists():
        return pd.DataFrame(columns=PAIR_COLUMNS)
    t = pd.read_excel(path, sheet_name='pairs', dtype=str).reindex(columns=PAIR_COLUMNS).dropna(how='all')
    for c in ['copy_a', 'copy_b', 'decision', 'keep', 'keep_why']:
        t[c] = t[c].str.strip().replace('', pd.NA)
    problems = [
        (t['copy_a'].isna() | t['copy_b'].isna() | t['copy_a'].eq(t['copy_b']), 'every row needs two different copies'),
        (t['decision'].notna() & ~t['decision'].isin(DECISIONS), f'decision must be one of {sorted(DECISIONS)} (or empty)'),
        (t['keep'].notna() & t['keep'].ne(t['copy_a']) & t['keep'].ne(t['copy_b']), 'keep must be copy_a or copy_b of the row'),
        (t['keep'].notna() & t['keep_why'].isna(), 'keep_why must say why that copy is kept')]
    key = pd.Series([dedup_fill.pair_key(a, b) for a, b in zip(t['copy_a'], t['copy_b'])], index=t.index, dtype='object')
    problems.append((key.duplicated(keep=False), 'the same two copies in more than one row'))
    for bad, text in problems:
        if bad.any():
            raise ValueError(f"{path} (sheet pairs): {text}:\n{t.loc[bad, ['copy_a', 'copy_b', 'decision', 'keep']].to_string()}")
    return t.reset_index(drop=True)


def catalogue_numbers(records):
    """number at the end of the publisher's catalogNumber ("USNM 62454", "62454.567702" -> "62454"; 3 digits or more), from
    the harvest files: the column is not in the merged data"""
    out = pd.Series(pd.NA, index=records.index, dtype='string')
    for source, (files, id_column, key_column) in HARVEST.items():
        mine = records['sourceDatabase'].astype(str).eq(source)
        keys = sorted(records.loc[mine, 'datasetKey'].astype(str).unique())
        if not keys:
            continue
        tables = []
        for file in files:
            if not Path(file).exists():
                print(f'{file} not found: records are matched without its catalogue numbers')
                continue
            tables.append(pd.read_parquet(file, columns=[id_column, 'catalogNumber'], filters=[(key_column, 'in', keys)]))
        if not tables:
            continue
        t = pd.concat(tables, ignore_index=True).dropna()
        t = t.assign(**{id_column: t[id_column].astype(str)}).drop_duplicates(id_column).set_index(id_column)['catalogNumber']
        number = (t.astype('string').str.strip().str.replace(r'\.\d+$', '', regex=True).str.replace(r'[^0-9A-Za-z]', '', regex=True)
                  .str.extract(r'(\d{3,})$', expand=False).str.lstrip('0').replace('', pd.NA))
        out[mine] = records.loc[mine, 'sourceID'].astype(str).map(number).astype('string')
    return out


def _decimals(x):
    """half of the last given decimal of a coordinate (0.005 for 2 decimals), 0 for 4 decimals or more; positions
    stored in single precision (80.0199966) count as rounded"""
    half = np.zeros(len(x))
    for n in (3, 2, 1, 0):
        half[np.abs(x - np.round(x, n)) < 1e-5] = 0.5 * 10.0 ** -n
    return half


def _codes(x):
    """text as whole numbers (the same text = the same number; -1 = missing): joins on numbers are much faster"""
    return pd.factorize(x.astype('string').replace('', pd.NA))[0].astype('int64')


def _prepare(df):
    """the values that are compared, as plain columns; text as numbers (_codes)"""
    f = lambda c: pd.to_numeric(df[c], errors='coerce').astype('float64')
    low, high = f('minimumDepthInMeters'), f('maximumDepthInMeters')
    low, high = low.fillna(high), high.fillna(low)
    unit = df['biomassUnit'].astype('string').fillna('')
    milli = unit.str.startswith('mg')
    r = pd.DataFrame({
        'row': df['record_row'].astype('int64'), 'copy': _copy(df),
        'taxon': f('acceptedAphiaID').fillna(-1).astype('int64'),
        'name': _codes(df['verbatimScientificName'].astype('string').str.strip().str.lower()),
        'phylum': _codes(df['phylum']), 'id': _codes(df['occurrenceID']), 'number': _codes(catalogue_numbers(df)),
        'lat': f('decimalLatitudeStart'), 'lon': f('decimalLongitudeStart'),
        'year': f('year').fillna(MISSING).astype('int64'), 'day': f('startDayOfYear').fillna(MISSING).astype('int64'),
        'low': low.where(high.ne(0)), 'high': high.where(high.ne(0)),
        'count': f('individualCount').where(lambda x: x > 0), 'density': f('density').where(lambda x: x > 0),
        'densityUnit': _codes(df['densityUnit']),
        'biomass': (f('biomass') * np.where(milli, 0.001, 1.0)).where(lambda x: x > 0),
        'biomassUnit': _codes(unit.where(~milli, unit.str[1:]) + '|' + df['biomassType'].astype('string').fillna(''))})
    r['round_lat'], r['round_lon'] = _decimals(r['lat'].to_numpy()), _decimals(r['lon'].to_numpy())
    return r


def _join(a, b, name):
    """candidate pairs (positions in a and b) with the same number in the arrays a and b; negative = missing"""
    a = pd.DataFrame({'k': a, 'i': np.arange(len(a))})[a >= 0]
    b = pd.DataFrame({'k': b[0], 'j': b[1]})[b[0] >= 0]
    n = a['k'].value_counts().mul(b['k'].value_counts()).sum()
    if n > MAX_CANDIDATES:
        raise ValueError(f'{n:,.0f} candidate pairs on {name}: check this pair of copies')
    return a.merge(b, on='k')[['i', 'j']]


def _near(a, b):
    """candidate pairs with the same taxon or the same name, the same year, and positions at most one cell of NEAR_DEGREES apart"""
    cell = lambda t: (np.floor(t['lat'].to_numpy() / NEAR_DEGREES).astype('int64') + 10_000,
                      np.floor(t['lon'].to_numpy() / NEAR_DEGREES).astype('int64') + 20_000)
    place = lambda t, y, x: ((t['year'].to_numpy() - MISSING) * 100_000 + y) * 100_000 + x
    at = place(a, *cell(a))
    y, x = cell(b)
    around = np.concatenate([place(b, y + i, x + j) for i in (-1, 0, 1) for j in (-1, 0, 1)])
    who = np.tile(np.arange(len(b)), 9)
    near = np.flatnonzero(np.isin(at, around))              # most records of a large copy have nothing near
    here = np.isin(around, at[near])
    around, who = around[here], who[here]
    out = []
    for column in ('taxon', 'name'):
        u, v = a[column].to_numpy()[near], b[column].to_numpy()[who]
        k = pd.factorize(pd.MultiIndex.from_arrays([np.concatenate([u, v]), np.concatenate([at[near], around])]))[0].astype('int64')
        c = _join(np.where(u >= 0, k[:len(u)], -1), (np.where(v >= 0, k[len(u):], -1), who), f'{column}, position and year')
        out.append(pd.DataFrame({'i': near[c['i'].to_numpy()], 'j': c['j'].to_numpy()}))
    return pd.concat(out, ignore_index=True).drop_duplicates(ignore_index=True)


def match_pair(a, b):
    """a, b: _prepare() of the two copies. Returns (edges: row_a, row_b, evidence = position in EVIDENCE, distance; one to
    one), number of records of b whose only candidates contradict them, and which numbers were used"""
    A, B = ({c: t[c].to_numpy() for c in t.columns if c != 'copy'} for t in (a, b))

    def compare(c):
        i, j = c['i'].to_numpy(), c['j'].to_numpy()
        p, q = (lambda k: A[k][i]), (lambda k: B[k][j])
        dlat, dlon = np.abs(p('lat') - q('lat')), np.abs(p('lon') - q('lon'))
        distance = np.maximum(dlat, dlon)
        out = {'row_a': p('row'), 'row_b': q('row'), 'distance': distance}
        out['same_taxon'] = ((p('taxon') == q('taxon')) & (p('taxon') >= 0)) | ((p('name') == q('name')) & (p('name') >= 0))
        out['other_number'] = (p('number') != q('number')) & (p('number') >= 0) & (q('number') >= 0)
        out['same_phylum'] = (p('phylum') == q('phylum')) & (p('phylum') >= 0)
        out['year_ok'] = p('year') == q('year')
        out['year_open'] = out['year_ok'] | (p('year') == MISSING) | (q('year') == MISSING)
        # values: the same, contradicting; telling = not just a count of 1
        same, differ, telling = (np.zeros(len(c), dtype=bool) for _ in range(3))
        for v, unit in [('count', None), ('density', 'densityUnit'), ('biomass', 'biomassUnit')]:
            x, y = p(v), q(v)
            both = ~np.isnan(x) & ~np.isnan(y) & ((p(unit) == q(unit)) if unit else True)
            equal = both & np.isclose(x, y, rtol=REL_TOLERANCE, atol=1e-9)
            same, differ = same | equal, differ | (both & ~equal)
            telling = telling | (equal & ((x > 1) if v == 'count' else True))
        out['same_value'], out['differ'], out['telling'] = same & ~differ, differ, telling & ~differ
        # depth
        given = ~np.isnan(p('low')) & ~np.isnan(q('low'))
        gap = np.where(given, np.maximum(np.maximum(p('low') - q('high'), q('low') - p('high')), 0), 0)
        deepest = np.where(given, np.maximum(p('high'), q('high')), 0)
        out['depth_equal'] = given & (gap <= DEPTH_TOLERANCE_M)
        out['depth_ok'] = gap <= np.maximum(DEPTH_TOLERANCE_M, DEPTH_TOLERANCE_REL * deepest)
        # day
        known = (p('day') != MISSING) & (q('day') != MISSING)
        out['same_day'] = known & (p('day') == q('day'))
        out['day_ok'] = ~known | (np.abs(p('day') - q('day')) <= 1) | (p('day') == 1) | (q('day') == 1) | out['telling']
        # position
        out['exact'] = distance <= EXACT_DEGREES
        rounded = ((dlat <= np.maximum(p('round_lat'), q('round_lat')) + 1e-5) & (dlon <= np.maximum(p('round_lon'), q('round_lon')) + 1e-5))
        out['position_ok'] = out['exact'] | ((distance <= NEAR_DEGREES) & (rounded | out['depth_equal'] | out['telling']))
        return pd.DataFrame(out)

    found, used = [], []
    # 1. identifiers
    for level, column, name in [(0, 'id', 'occurrenceID'), (1, 'number', 'catalogue number')]:
        c = compare(_join(A[column], (B[column], np.arange(len(b))), name))
        c = c[c['year_open'] & (c['distance'] <= CATALOGUE_DEGREES) & (c['same_taxon'] | c['same_phylum'])]
        if len(c) and c['same_taxon'].mean() >= ID_MIN_SAME_TAXON:
            found.append(c.assign(evidence=level))
            used.append(name)
    # 2. content
    c = compare(_near(a, b))
    if 'catalogue number' in used:
        c = c[~c['other_number']]
    place = c['same_taxon'] & c['year_ok'] & c['position_ok'] & c['day_ok']
    fits = place & c['depth_ok'] & ~c['differ']
    found.append(c[fits].assign(evidence=np.where(c.loc[fits, 'same_value'], 2, 3)))
    e = pd.concat(found, ignore_index=True)
    # 3. one to one, the best evidence first
    e['distance'] = e['distance'].round(4)
    e = e.sort_values(['evidence', 'exact', 'telling', 'same_day', 'depth_equal', 'same_value', 'distance', 'row_a', 'row_b'],
                      ascending=[True, False, False, False, False, False, True, True, True], kind='stable')
    seen_a, seen_b, take = set(), set(), []
    for x, y in zip(e['row_a'].to_numpy(), e['row_b'].to_numpy()):
        good = x not in seen_a and y not in seen_b
        take.append(good)
        if good:
            seen_a.add(x)
            seen_b.add(y)
    e = e.loc[np.array(take, dtype=bool), ['row_a', 'row_b', 'evidence', 'distance']].reset_index(drop=True)
    contradicting = set(c.loc[place & (c['differ'] | ~c['depth_ok']), 'row_b']) - set(e['row_b'])
    return e, len(contradicting), ' + '.join(used)


def _groups(edges, members, apart):
    """joins the matched records into groups; members: {row: copies its record stands for}. An edge that would bring two
    records of one copy, or two copies decided "not a duplicate" (apart), into one group is not used.
    Returns ({row: root}, bool array: edge used)"""
    parent = {}

    def find(x):
        while parent.setdefault(x, x) != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    copies, used = dict(members), []
    for x, y in zip(edges['row_a'], edges['row_b']):
        i, j = find(x), find(y)
        if i == j:
            used.append(True)
            continue
        ci, cj = copies[i], copies[j]
        ok = not (ci & cj) and not any(frozenset((p, q)) in apart for p in ci for q in cj)
        used.append(ok)
        if ok:
            parent[j] = i
            copies[i] = ci | cj
    return {x: find(x) for x in list(parent)}, np.array(used, dtype=bool)


def remove_shared_records(df, links, source, manual, not_duplicates=(), noncommercial=None):
    """df: records after the station stage (column record_row); links: their table of removed records; source: identifiers of
    the input of Deduplicate (index = record_row); manual: read_manual(); not_duplicates: more pairs (copy, copy) decided
    "not a duplicate"; noncommercial: dataset_licenses.noncommercial_copies(). Returns (records kept, all links, log with one row per pair, rows of manual whose copies have no
    records here)."""
    decided = manual[manual['decision'].eq('duplicate')]
    copy = _copy(df)
    size = copy.value_counts()
    there = decided['copy_a'].isin(size.index) & decided['copy_b'].isin(size.index)
    gone, decided = decided[~there], decided[there]
    if decided.empty:
        return df, links, pd.DataFrame(columns=LOG_COLUMNS), gone
    title = df['datasetTitle'].astype('string').groupby(copy).first()
    apart = {frozenset(p) for p in not_duplicates}
    apart |= {frozenset(p) for p in manual.loc[manual['decision'].eq('not a duplicate'), ['copy_a', 'copy_b']].to_numpy()}

    # 1. match the records of every pair
    wanted = set(decided['copy_a']) | set(decided['copy_b'])
    records = dict(tuple(_prepare(df[copy.isin(wanted)]).groupby('copy')))
    log, edges = [], []
    for a, b in zip(decided['copy_a'], decided['copy_b']):
        if size[a] < size[b]:
            a, b = b, a
        e, contradicting, used = match_pair(records[a], records[b])
        edges.append(e.assign(pair=len(log), copy_a=a, copy_b=b))
        n = e['evidence'].value_counts()
        log.append({'copy_a': a, 'title_a': title.get(a), 'records_a': int(size[a]), 'copy_b': b, 'title_b': title.get(b),
                    'records_b': int(size[b]), 'numbers_used': used, 'matched': len(e),
                    **{c: int(n.get(i, 0)) for i, c in enumerate(CONFIDENCE)}, 'contradicting': contradicting})
    log = pd.DataFrame(log)
    edges = pd.concat(edges, ignore_index=True).sort_values(['evidence', 'distance', 'pair', 'row_a'], kind='stable').reset_index(drop=True)

    # 2. groups of records; the copies that the earlier stages already joined to a record count as members
    rows = set(edges['row_a']) | set(edges['row_b'])
    earlier = links.dropna(subset=['kept_row'])
    earlier = earlier[earlier['kept_row'].isin(rows)]
    needed = source.loc[sorted(rows | set(earlier['removed_row']))]
    source_copy, ids = _copy(needed), _id(needed)
    members = {r: {c} for r, c in source_copy.loc[sorted(rows)].items()}
    for kept_row, c in zip(earlier['kept_row'].astype('int64'), source_copy.loc[earlier['removed_row']]):
        members[kept_row].add(c)
    root, used = _groups(edges, members, apart)
    log['not_joined'] = edges.loc[~used, 'pair'].value_counts().reindex(log.index).fillna(0).astype('int64')
    edges = edges[used]
    if edges.empty:
        return df, links, log.assign(removed_a=0, removed_b=0)[LOG_COLUMNS], gone

    # 3. the record that is kept: the curator's choice, else the copy with the most records (no non-commercial one if there is a freer one)
    loses = {}
    for a, b, keep in zip(decided['copy_a'], decided['copy_b'], decided['keep']):
        if pd.notna(keep):
            loses.setdefault(keep, set()).add(b if keep == a else a)
    order = {c: (-int(n), dedup_fill.SOURCE_ORDER.get(c.split('|')[0], 9), c) for c, n in size.items()}
    groups = {}
    for r in sorted(set(edges['row_a']) | set(edges['row_b'])):
        groups.setdefault(root[r], []).append(r)
    kept_for = {}
    for group in groups.values():
        own = {source_copy.at[r]: r for r in group}
        beaten = set().union(*[loses.get(c, set()) for c in own])
        free = [c for c in own if c not in beaten]
        if not free:
            raise ValueError('shared_records_manual.xlsx: the choices in keep contradict each other for ' + ', '.join(sorted(own)))
        kept_for[own[prefer_free(sorted(free, key=order.get), noncommercial or {})]] = group

    # 4. links: a record that was not matched with the kept one itself gets the record in between in via
    neighbours = {}
    for x, y, v in zip(edges['row_a'], edges['row_b'], edges['evidence']):
        neighbours.setdefault(x, []).append((v, y))
        neighbours.setdefault(y, []).append((v, x))
    new = []
    for kept_row, group in kept_for.items():
        done, queue = {kept_row: (None, '')}, [kept_row]
        for x in queue:
            for v, y in sorted(neighbours[x]):
                if y not in done:
                    then = done[x][1]
                    done[y] = (x, CONFIDENCE[v] + (f'; then: {then}' if then else ''))
                    queue.append(y)
                    new.append((y, kept_row, source_copy.at[kept_row], STAGE, EVIDENCE[v][1], done[y][1],
                                ids.at[x] if x != kept_row else pd.NA))
    new = pd.DataFrame(new, columns=[*dedup_fill.LINK_COLUMNS, 'via'])

    # duplicates of a record that is now removed itself follow it to its kept record
    links = pd.concat([dedup_fill.follow_removed(links, new, ids), new], ignore_index=True)

    # 5. fill the kept records from the removed ones, the largest copy first; in a table of the kept records only, written
    # back once (writing single comments into the whole table takes minutes)
    df = df.copy()
    fields = {g: [c for c in cols if c not in NOT_FILLED] for g, cols in dedup_fill.fill_groups(df.columns).items()}
    fields = {g: cols for g, cols in fields.items() if cols}
    columns = [c for cols in fields.values() for c in cols]
    at = pd.Series(df.index, index=df['record_row'].to_numpy())
    kept = df.loc[at.loc[new['kept_row'].unique()]].copy()
    before = kept[columns].notna()
    removed_copy = source_copy.loc[new['removed_row']].to_numpy()
    place = pd.DataFrame({'copy': copy, 'taxon': df['acceptedAphiaID'], 'year': df['year'], 'day': df['startDayOfYear'],
                          'lat': df['decimalLatitudeStart'].round(4), 'lon': df['decimalLongitudeStart'].round(4)})
    station_columns = [c for g in ('density', 'biomass') for c in fields[g]]
    lots = 0
    for c in sorted(set(removed_copy), key=order.get):
        t = new[removed_copy == c]
        donor = df.loc[at.loc[t['removed_row']].to_numpy()].copy()
        donor.index = at.loc[t['kept_row']].to_numpy()
        no_depth = donor['maximumDepthInMeters'].fillna(donor['minimumDepthInMeters']).eq(0)
        donor.loc[no_depth, ['minimumDepthInMeters', 'maximumDepthInMeters']] = np.nan
        donor.loc[donor['startDayOfYear'].eq(1).fillna(False), ['startMonthOfYear', 'startDayOfYear']] = pd.NA
        donor.loc[donor['acceptedAphiaID'].ne(kept.loc[donor.index, 'acceptedAphiaID']).fillna(True), 'identificationQualifier'] = pd.NA
        if c in STATION_QUANTITIES:
            own = place[place['copy'].isin(set(copy.loc[donor.index]))]
            several = own.groupby(list(place.columns), dropna=False)['copy'].transform('size').loc[donor.index].gt(1)
            for x in station_columns:
                donor.loc[several, x] = np.nan if pd.api.types.is_float_dtype(donor[x]) else pd.NA
            print(f'STATION_QUANTITIES: {c}: density and biomass of the station not copied to {int(several.sum()):,} of {len(donor):,} kept records')
        donor, n = without_lot_counts(donor, kept)
        lots += n
        dedup_fill.fill_values(kept, donor, fields, f"{c.replace('|', ' dataset ', 1)} (same record)", noncommercial)
    print(f'Record stage: counts of museum lots not copied into survey records: {lots:,}')
    after = kept[columns].notna()
    changed = [c for c in columns if (after[c] & ~before[c]).any()] + ['flagged', 'flaggedComment', 'filledFromDuplicate', dedup_fill.DOCUMENTATION, LOT]
    for c in changed:
        df.loc[kept.index, c] = kept[c]
    filled = {k: int(v) for k, v in (after & ~before).sum().items() if v}
    print('Record stage, values filled into kept records from their removed duplicates: '
          + (', '.join(f'{k} {v:,}' for k, v in filled.items()) if filled else 'none'))

    # 6. how many records each pair removed: of the pair's own matches, those whose record is gone
    out = set(new['removed_row'])
    for side in 'ab':
        log[f'removed_{side}'] = (edges[edges[f'row_{side}'].isin(out)].groupby('pair').size().reindex(log.index).fillna(0).astype('int64'))
    return df[~df['record_row'].isin(out)].copy(), links, log[LOG_COLUMNS], gone
