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
  A telling value = an equal density, biomass or count above 1;
- where both copies give the station code of one survey (STATION_CODES): only records with the same code;
- the counts of a copy in PRESENCE_COUNTS are not compared, and not filled into other records: they only mean "present".
Without a decision: a record of a PANGAEA compilation and the same record (table and number) in the table's own dataset; the latter is kept
(since 2027-01-01, Datasets/pangaea_tables.py). Such a pair of datasets is matched by these numbers only, also when it is in the manual file.
Before that, remove_specimen_parts() keeps one record per specimen where a collection also publishes the specimen's tissue and DNA
samples as records (SPECIMEN_PARTS; stage "same specimen").
Records without a counterpart stay in the data, and so do those that contradict (unless their identifiers are the same).

Records matched through several pairs form one group, never with two records of one dataset (records that the earlier
stages removed count too), and never with two copies decided "not a duplicate", except with a third copy that `keep` prefers to both: the jars
that two museums have of one survey sample both go into the survey's record (since 2027-01-01; before, one of the jars stayed), and never with two records whose
densities or biomasses contradict each other (a third record without a value can match both; since 2027-01-01; equal identifiers go before). One record of the group is kept: that of
the copy the curator names in `keep` (a survey kept instead of a museum jar also goes before other jars of the group), else of the copy with the most records; a copy with a non-commercial licence only when no other
one in the group has a freer licence (user decision 2026-12-30, dataset_licenses.py). Its EMPTY values are filled from the others by
the rules of the dataset stage (dedup_fill.fill_values), except the publisher's own text (verbatimDepth, verbatimDate), a
depth of 0 m, a date of 1 January, the identificationQualifier of a record with another accepted taxon, the count of a museum lot where the kept
record is a survey record (since 2027-01-01, specimen_counts.py), and the density and biomass of a
whole station where the kept record is one of several samples there (STATION_QUANTITIES). The removed records are added to the links (stage "same record").
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import dedup_fill
sys.path.append(str(Path(__file__).resolve().parents[1] / 'Datasets'))
from pangaea_tables import same_records
from dataset_licenses import prefer_free
from dedup_stations import DEPTH_TOLERANCE_M, DEPTH_TOLERANCE_REL, NOT_FILLED, REL_TOLERANCE, _copy, _id, rounding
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
EVIDENCE = [('same record: PANGAEA table and record number', 'PANGAEA table and record number'),
            ('same record: occurrence ID', 'occurrenceID'),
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
# Surveys whose station codes are in both copies, with the replicate as the last digit: {copy: (harvest column, pattern)}. Replicates lie a few
# metres apart, less than the positions can tell. In a pair of these copies only records with the same code are the same; a record without a
# code is never matched (user decision 2027-01-01). Port survey CAISN 2011-2012: of 473 matches by taxon, place, date and count, 374 had the
# same code, 90 were museum lots of another core.
_CAISN_LOT = ('locality', r'(?i)\bSt\.?\s*(\d[A-E]\d)\b.*last digit')
STATION_CODES = {
    'GBIF|ac6fd346-e2fe-486b-913b-00fbe63264d8': ('eventID', r'_(\d[A-E]\d)_'),   # CAISN, e.g. Churchill_2E1_subtidal - deep
    'GBIF|e0fa07ae-74d9-44b1-8e05-5785482ccad2': _CAISN_LOT,                       # Canadian Museum of Nature: Annelida
    'GBIF|87f42a91-8dfd-44f1-aabb-8b6ef14aba82': _CAISN_LOT,                       # Crustacea
    'GBIF|b50dfef4-3f34-4829-9d6e-edd5fcdb2b29': _CAISN_LOT,                       # General Invertebrates
    'GBIF|0b94e07b-898e-47fc-b95f-31a5538f326b': _CAISN_LOT,                       # Molluscs
}
# Copies whose count is 1 in every record, also where other sources of the same samples count more animals: {copy: evidence}. The count says
# "present" and would contradict the real count (user decision 2027-01-01; SOURCE_ERRORS OG-30). After the last stage these counts are emptied
# (empty_presence_counts, user decision 2027-01-02; before, step 16 flagged them).
PRESENCE_COUNTS = {
    'GBIF|46293000-ddd1-4c32-a1e7-b5e793223ecd': 'Vannmiljo: 395 records of four samples of 2016, 386 of them in GBIF dc780d9c with counts up to 683',
}
# Collections that publish parts of one specimen as records of their own: {copy: (pattern of catalogNumber: specimen, part; parts in the order
# in which they are kept)}. One record per specimen stays (user decision 2027-01-01; SOURCE_ERRORS OG-111). Parts not listed stop the step.
SPECIMEN_PARTS = {
    'GBIF|9fdf31e5-8a56-4b65-86ce-acd8170eab97': (r'^(?P<specimen>.+)/(?P<number>\d+)-(?P<part>[A-Z]+)$', ['P', 'T', 'D']),   # NHMO: preserved, tissue, DNA
}
SPECIMEN_STAGE = 'same specimen'
SPECIMEN_CONFIDENCE = 'same specimen: another part of it in the collection'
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


def station_codes(records):
    """station code of the copies in STATION_CODES, read from the harvest file (missing for all others)"""
    out = pd.Series(pd.NA, index=records.index, dtype='string')
    copy = _copy(records)
    for name in sorted(set(copy) & set(STATION_CODES)):
        source, key = name.split('|', 1)
        files, id_column, key_column = HARVEST[source]
        column, pattern = STATION_CODES[name]
        t = pd.concat([pd.read_parquet(f, columns=[id_column, column], filters=[(key_column, '==', key)]) for f in files], ignore_index=True)
        t = t.dropna().astype({id_column: str}).drop_duplicates(id_column).set_index(id_column)[column]
        code = t.astype('string').str.extract(pattern, expand=False).str.upper()
        mine = copy.eq(name)
        out[mine] = records.loc[mine, 'sourceID'].astype(str).map(code).astype('string')
    return out


def remove_specimen_parts(df, links, source):
    """df, links, source: as in remove_shared_records(), which comes after this. Keeps one record per specimen of the copies in SPECIMEN_PARTS.
    Nothing is filled. Parts with another taxon, position or date than the kept record stay. Returns (records kept, all links)"""
    copy, new = _copy(df), []
    for name, (pattern, order) in SPECIMEN_PARTS.items():
        mine = df[copy.eq(name)]
        if mine.empty:
            continue
        files, id_column, key_column = HARVEST[name.split('|', 1)[0]]
        t = pd.concat([pd.read_parquet(f, columns=[id_column, 'catalogNumber'], filters=[(key_column, '==', name.split('|', 1)[1])]) for f in files])
        t = t.dropna().astype(str).drop_duplicates(id_column).set_index(id_column)['catalogNumber']
        part = mine['sourceID'].astype(str).map(t).astype('string').str.extract(pattern)
        unknown = sorted(set(part['part'].dropna()) - set(order))
        if unknown:
            raise ValueError(f'dedup_records.py, SPECIMEN_PARTS, {name}: unknown parts {unknown} in catalogNumber: add them to the list')
        same = ['acceptedAphiaID', 'decimalLatitudeStart', 'decimalLongitudeStart', 'year', 'startDayOfYear']
        t = mine[['record_row', *same]].assign(specimen=part['specimen'], rank=part['part'].map({p: i for i, p in enumerate(order)}),
                                               number=pd.to_numeric(part['number']))
        t = t.dropna(subset='specimen').sort_values(['specimen', 'rank', 'number'], kind='stable')
        t['kept_row'] = t.groupby(['specimen', *same], dropna=False)['record_row'].transform('first')
        t = t[t['record_row'].ne(t['kept_row'])]
        print(f'SPECIMEN_PARTS: {name}: {len(mine):,} records of {part["specimen"].nunique():,} specimens, {len(t):,} removed')
        new.append(pd.DataFrame({'removed_row': t['record_row'], 'kept_row': t['kept_row'], 'kept_copy': name, 'stage': SPECIMEN_STAGE,
                                 'matchedOn': 'catalogue number', 'confidence': SPECIMEN_CONFIDENCE, 'via': pd.NA}))
    new = pd.concat(new, ignore_index=True) if new else pd.DataFrame()
    if new.empty:
        return df, links
    links = pd.concat([dedup_fill.follow_removed(links, new, _id(source.loc[new['removed_row']])), new], ignore_index=True)
    return df[~df['record_row'].isin(set(new['removed_row']))].copy(), links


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
        'code': _codes(station_codes(df)),
        'lat': f('decimalLatitudeStart'), 'lon': f('decimalLongitudeStart'),
        'year': f('year').fillna(MISSING).astype('int64'), 'day': f('startDayOfYear').fillna(MISSING).astype('int64'),
        'low': low.where(high.ne(0)), 'high': high.where(high.ne(0)),
        'count': f('individualCount').where(lambda x: x > 0), 'density': f('density').where(lambda x: x > 0),
        'densityUnit': _codes(df['densityUnit']), 'rounding': rounding(_copy(df)),
        'biomass': (f('biomass') * np.where(milli, 0.001, 1.0)).where(lambda x: x > 0),
        'biomassUnit': _codes(unit.where(~milli, unit.str[1:]) + '|' + df['biomassType'].astype('string').fillna(''))})
    r.loc[r['copy'].isin(PRESENCE_COUNTS), 'count'] = np.nan
    r['round_lat'], r['round_lon'] = _decimals(r['lat'].to_numpy()), _decimals(r['lon'].to_numpy())
    return r


def empty_presence_counts(data):
    """individualCount emptied (in place) in the copies of PRESENCE_COUNTS: the records only say that the taxon was present. To be called
    after the last stage, because the stage of repeated events compares these counts. Not flagged: an empty count claims nothing doubtful.
    Stops when such a copy has a count other than 1: then the source may have begun to publish real counts."""
    from review_stop import stop
    source, count = _copy(data), pd.to_numeric(data['individualCount'], errors='coerce')
    for c in PRESENCE_COUNTS:
        rows = source.eq(c).fillna(False).astype(bool) & count.notna()
        other = count[rows & count.ne(1)]
        if len(other):
            stop(f'{c} has {len(other):,} counts other than 1 (up to {other.max():g}): it may publish real counts now.', 'Deduplicate/dedup_records.py',
                 'Look at the counts of this dataset. If they are real, delete its line in PRESENCE_COUNTS.', 20)
        data.loc[rows, 'individualCount'] = np.nan
        print(f'PRESENCE_COUNTS {c}: {int(rows.sum()):,} counts of 1 emptied' + ('' if rows.any() else ' - NONE FOUND: dataset republished under another key?'))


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
    coded = a['copy'].isin(STATION_CODES).all() and b['copy'].isin(STATION_CODES).all()   # both copies give station codes

    def compare(c):
        i, j = c['i'].to_numpy(), c['j'].to_numpy()
        p, q = (lambda k: A[k][i]), (lambda k: B[k][j])
        dlat, dlon = np.abs(p('lat') - q('lat')), np.abs(p('lon') - q('lon'))
        distance = np.maximum(dlat, dlon)
        out = {'row_a': p('row'), 'row_b': q('row'), 'distance': distance}
        out['same_taxon'] = ((p('taxon') == q('taxon')) & (p('taxon') >= 0)) | ((p('name') == q('name')) & (p('name') >= 0))
        out['other_number'] = (p('number') != q('number')) & (p('number') >= 0) & (q('number') >= 0)
        out['code_ok'] = ((p('code') == q('code')) & (p('code') >= 0)) if coded else True
        out['same_phylum'] = (p('phylum') == q('phylum')) & (p('phylum') >= 0)
        out['year_ok'] = p('year') == q('year')
        out['year_open'] = out['year_ok'] | (p('year') == MISSING) | (q('year') == MISSING)
        # values: the same, contradicting; telling = not just a count of 1
        same, differ, telling = (np.zeros(len(c), dtype=bool) for _ in range(3))
        for v, unit in [('count', None), ('density', 'densityUnit'), ('biomass', 'biomassUnit')]:
            x, y = p(v), q(v)
            both = ~np.isnan(x) & ~np.isnan(y) & ((p(unit) == q(unit)) if unit else True)
            equal = both & np.isclose(x, y, rtol=REL_TOLERANCE, atol=1e-9)
            if v == 'density':   # rounded in one of the two copies (dedup_stations.ROUNDED_DENSITIES)
                equal = equal | (both & (np.abs(x - y) < np.maximum(p('rounding'), q('rounding'))))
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
    for level, column, name in [(1, 'id', 'occurrenceID'), (2, 'number', 'catalogue number')]:
        c = compare(_join(A[column], (B[column], np.arange(len(b))), name))
        c = c[c['year_open'] & c['code_ok'] & (c['distance'] <= CATALOGUE_DEGREES) & (c['same_taxon'] | c['same_phylum'])]
        if len(c) and c['same_taxon'].mean() >= ID_MIN_SAME_TAXON:
            found.append(c.assign(evidence=level))
            used.append(name)
    # 2. content
    c = compare(_near(a, b))
    if 'catalogue number' in used:
        c = c[~c['other_number']]
    place = c['same_taxon'] & c['year_ok'] & c['position_ok'] & c['day_ok'] & c['code_ok']
    fits = place & c['depth_ok'] & ~c['differ']
    found.append(c[fits].assign(evidence=np.where(c.loc[fits, 'same_value'], 3, 4)))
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


def _contradict(a, b):
    """a, b: lists of (density, unit, rounding, biomass, unit) of two groups of records: two densities or two biomasses in the same unit that
    are not equal (the tolerances of match_pair)"""
    for d, u, r, m, v in a:
        for d2, u2, r2, m2, v2 in b:
            if u == u2 and abs(d - d2) > max(REL_TOLERANCE * abs(d2), r, r2):     # False when one is missing
                return True
            if v == v2 and abs(m - m2) > REL_TOLERANCE * abs(m2):
                return True
    return False


def _groups(edges, members, apart, loses=None, values=None):
    """joins the matched records into groups; members: {row: copies its record stands for}. An edge that would bring two
    records of one copy, or two copies decided "not a duplicate" (apart), into one group is not used. loses: {copy: the copies that the
    curator's keep puts behind it}; a copy that wins from both of two such copies may be in one group with them. values: {row: (density,
    unit, rounding, biomass, unit)}: an edge without an equal identifier is not used when it would bring two records with contradicting values
    into one group through a third one that has no value (since 2027-01-01).
    Returns ({row: root}, bool array: edge used, number of edges not used because of the values)"""
    parent = {}

    def find(x):
        while parent.setdefault(x, x) != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    copies, used, loses, clashes = dict(members), [], loses or {}, 0
    given = {r: [v] for r, v in (values or {}).items()}
    for x, y, evidence in zip(edges['row_a'], edges['row_b'], edges['evidence']):
        i, j = find(x), find(y)
        if i == j:
            used.append(True)
            continue
        ci, cj = copies[i], copies[j]
        ok = not (ci & cj) and not any(frozenset((p, q)) in apart and not any({p, q} <= loses.get(k, set()) for k in ci | cj)
                                       for p in ci for q in cj)
        if ok and evidence > 2 and _contradict(given.get(i, []), given.get(j, [])):
            ok, clashes = False, clashes + 1
        used.append(ok)
        if ok:
            parent[j] = i
            copies[i] = ci | cj
            given[i] = given.get(i, []) + given.get(j, [])
    return {x: find(x) for x in list(parent)}, np.array(used, dtype=bool), clashes


def remove_shared_records(df, links, source, manual, not_duplicates=(), noncommercial=None):
    """df: records after the station stage (column record_row); links: their table of removed records; source: identifiers of
    the input of Deduplicate (index = record_row); manual: read_manual(); not_duplicates: more pairs (copy, copy) decided
    "not a duplicate"; noncommercial: dataset_licenses.noncommercial_copies(). Returns (records kept, all links, log with one row per pair, rows of manual whose copies have no
    records here)."""
    decided = manual[manual['decision'].eq('duplicate')]
    copy = _copy(df)
    # PANGAEA compilations: the same record in the table's own dataset
    same = same_records(df)
    tables = pd.DataFrame({'row_a': df.loc[same['compilation'], 'record_row'].to_numpy(), 'row_b': df.loc[same['own'], 'record_row'].to_numpy(),
                           'copy_a': copy.loc[same['compilation']].to_numpy(), 'copy_b': copy.loc[same['own']].to_numpy()})
    tables = {pair: t[['row_a', 'row_b']].assign(evidence=0, distance=0.0) for pair, t in tables.groupby(['copy_a', 'copy_b'])}
    by_hand = [dedup_fill.pair_key(a, b) not in {dedup_fill.pair_key(*p) for p in tables} for a, b in zip(decided['copy_a'], decided['copy_b'])]
    decided = pd.concat([decided[by_hand], pd.DataFrame([{'copy_a': a, 'copy_b': b, 'decision': 'duplicate', 'keep': b} for a, b in tables],
                                                        columns=['copy_a', 'copy_b', 'decision', 'keep'])], ignore_index=True)
    print(f'PANGAEA compilations: {len(same):,} records that are also in the own dataset of their table, {len(tables)} datasets')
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
        if (a, b) in tables:
            e, contradicting, used = tables[(a, b)], 0, EVIDENCE[0][1]
        else:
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
    loses = {}
    for a, b, keep in zip(decided['copy_a'], decided['copy_b'], decided['keep']):
        if pd.notna(keep):
            loses.setdefault(keep, set()).add(b if keep == a else a)
    compared = ['density', 'densityUnit', 'rounding', 'biomass', 'biomassUnit']
    values = pd.concat([t.loc[t['row'].isin(rows) & (t['density'].notna() | t['biomass'].notna()), ['row', *compared]] for t in records.values()])
    values = dict(zip(values['row'], values[compared].itertuples(index=False, name=None)))
    root, used, clashes = _groups(edges, members, apart, loses, values)
    print(f'Record stage: matches not used because they would join contradicting densities or biomasses through a third record: {clashes:,}')
    log['not_joined'] = edges.loc[~used, 'pair'].value_counts().reindex(log.index).fillna(0).astype('int64')
    edges = edges[used]
    if edges.empty:
        return df, links, log.assign(removed_a=0, removed_b=0)[LOG_COLUMNS], gone

    # 3. the record that is kept: the curator's choice, else the copy with the most records (no non-commercial one if there is a freer one)
    order = {c: (-int(n), dedup_fill.SOURCE_ORDER.get(c.split('|')[0], 9), c) for c, n in size.items()}
    jars = set(df.loc[df['basisOfRecord'].astype('string').str.replace('_', '').str.lower().eq('preservedspecimen').fillna(False), 'record_row'])
    groups = {}
    for r in sorted(set(edges['row_a']) | set(edges['row_b'])):
        groups.setdefault(root[r], []).append(r)
    kept_for, other_jars = {}, 0
    for group in groups.values():
        own = {source_copy.at[r]: r for r in group}
        beaten = set().union(*[loses.get(c, set()) for c in own])
        free = [c for c in own if c not in beaten]
        if not free:
            raise ValueError('shared_records_manual.xlsx: the choices in keep contradict each other for ' + ', '.join(sorted(own)))
        # a survey record that the curator keeps instead of a museum jar also goes before the other jars of the group: a museum can
        # publish one jar in two datasets, and the second one may have no decision against the survey
        surveys = [c for c in free if own[c] not in jars and any(own[x] in jars for x in loses.get(c, set()) & set(own))]
        if surveys and any(own[c] in jars for c in free):
            free = [c for c in free if own[c] not in jars]
            other_jars += 1
        kept_for[own[prefer_free(sorted(free, key=order.get), noncommercial or {})]] = group

    print(f'Record stage: groups in which a survey record was kept instead of a second museum jar: {other_jars:,}')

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
        if c in PRESENCE_COUNTS:
            donor['individualCount'] = np.nan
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
