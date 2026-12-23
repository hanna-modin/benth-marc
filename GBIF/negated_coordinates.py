"""GBIF records whose coordinate sign GBIF changed: which position is right. Used by Recovery/recovery.ipynb (step 16),
after the dataset and taxon filters, so that only records that can be in BENTH-MARC are checked (moved there from the
GBIF step on 2026-12-18, user: the review file listed parasites and terrestrial datasets; the GEBCO grid is downloaded
before Recovery anyway).

Why (review of the deduplication, 2026-12-18; SOURCE_ERRORS OG-52): GBIF changes the sign of a longitude or latitude
(issues PRESUMED_NEGATED_LONGITUDE, PRESUMED_NEGATED_LATITUDE) when the record's country does not fit the position and the
changed position does. That is right for some datasets (IO PAN, CAS, RBINS: the publisher's sign was wrong) and wrong for
others: the deep-sea stations of the NTNU University Museum west of Norway were moved onto the Norwegian coast (84 of 87
records fit GEBCO at the publisher's position within 25 %, none at GBIF's; correlation of the depths 0.99), and 16
Antarctic records (ANDEEP III 2005 in the Weddell Sea, three papers on 1998 Weddell Sea material) were moved to 70-71 N
off Norway, probably because Norway's claim to Dronning Maud Land gave them the country Norway.

The publisher's position is GBIF's with the flagged sign(s) changed back. GBIF's position is the default: GBIF chose it
because it fits the record's own country. Rule, per record:
0. A curator's decision for the record (review file, sheet records: sourceID + decision gbif / original) wins over
   everything below (since 2026-12-18, for records the rule gets wrong; SOURCE_ERRORS OG-59).
1. Depth: the record's depth (maximumDepthInMeters, else minimumDepthInMeters, else the deeper number of a verbatimDepth
   in metres such as "930 m" or "146-150 m") fits GEBCO at a position when it is FIT_LOW to FIT_HIGH times the GEBCO depth
   there, or within FIT_METRES of it. A position outside the GEBCO grid of the study area (south of 49 N) is never
   checked. If the depth fits at exactly one of the two positions, that one is used. Test (troubleshoot.md, 2026-12-18):
   on 148,741 stations whose position is not in doubt, with the longitude negated as GBIF does, the rule picks the wrong
   position in 3.2 % of its decisions (1-2 % in most depth classes, 4.9 % under 20 m, 9.3 % at 100-200 m).
2. Land: otherwise, if GEBCO is above sea level at the publisher's position and below it at GBIF's, GBIF's is kept,
   unless the record's depth is less than LAND_MIN_RATIO of GEBCO's depth there (then the record is unclear). Land at
   GBIF's position is NOT a reason for the publisher's (removed 2026-12-18 after the run, SOURCE_ERRORS OG-59: most of
   its 76 records were wrong; museum positions are often a town, station or island centre, and GEBCO's ~450 m cells put
   4.6 % of the positions checked as water in GIS on land).
3. Otherwise the record is unclear: GBIF's position is kept, unless its dataset has a curator's decision in MANUAL (sheet
   datasets, column decision: gbif / original). When the publisher's latitude is south of the study area, the step
   stops until the dataset has a decision: these may be Southern Hemisphere records that GBIF moved into the Arctic.
With "original", a record whose publisher's position is south of the study area lies outside BENTH-MARC's area: it
leaves the data at the LME step (LME_boundaries_2014/lme.ipynb), like every record outside the Arctic LMEs. Every
record with one of the two issues is flagged; flaggedComment says which position is used and why. Records GBIF moved
OUT of the harvest area are not in the harvest and cannot be put back. Every checked record is written to LOG.
"""
from pathlib import Path

import numpy as np
import pandas as pd

ISSUES = {'PRESUMED_NEGATED_LONGITUDE': 'longitude', 'PRESUMED_NEGATED_LATITUDE': 'latitude'}
FIT_LOW, FIT_HIGH, FIT_METRES = 0.8, 1.25, 20.0
LAND_MIN_RATIO = 0.25   # land rule: a record depth below a quarter of GEBCO's depth at GBIF's position contradicts it
DECISIONS = {'gbif', 'original'}
SOUTH = 49.0   # southern edge of the study area and of the GEBCO grid
# the review file lists only the datasets that need a decision (unclear records south of the study area) or have one
DATASET_COLUMNS = ['datasetKey', 'title', 'records', 'unclear', 'unclear_south', 'taxa', 'publisher_positions',
                   'suggestion', 'decision', 'note']
# sheet records: rows added by the curator (sourceID, decision, note); the other columns are filled at every run
RECORD_SHEET_COLUMNS = ['sourceID', 'datasetKey', 'taxon', 'latitude_gbif', 'longitude_gbif', 'latitude_publisher',
                        'longitude_publisher', 'depth', 'gebco_gbif', 'gebco_publisher', 'rule', 'decision', 'note']
RECORD_COLUMNS = ['datasetKey', 'sourceID', 'taxon', 'issue', 'latitude_gbif', 'longitude_gbif', 'latitude_publisher',
                  'longitude_publisher', 'depth', 'depth_source', 'gebco_gbif', 'gebco_publisher', 'rule', 'decided_by',
                  'result']


def _gebco(path, lat, lon):
    """GEBCO elevation (m, negative = below sea level) at the positions; NaN outside the grid"""
    import rasterio
    out = np.full(len(lat), np.nan)
    with rasterio.open(path) as src:
        b = src.bounds
        inside = (lat >= b.bottom) & (lat <= b.top) & (lon >= b.left) & (lon <= b.right)
        if inside.any():
            values = np.array([v[0] for v in src.sample(list(zip(lon[inside], lat[inside])))], dtype='float64')
            values[values == src.nodata] = np.nan
            out[inside] = values
    return out


VERBATIM_METRES = r'^\s*(\d+(?:\.\d+)?)\s*(?:-\s*(\d+(?:\.\d+)?))?\s*(?:m|meters|metres)\.?\s*$'


def _depth(r):
    """(depth in m, source) of the records: the numeric depth, else a verbatimDepth in metres"""
    numeric = r['maximumDepthInMeters'].astype('float64').fillna(r['minimumDepthInMeters'].astype('float64'))
    parts = r['verbatimDepth'].astype('string').str.extract(VERBATIM_METRES).astype('float64')
    verbatim = parts[1].fillna(parts[0])
    source = np.where(numeric.notna(), 'depth', np.where(verbatim.notna(), 'verbatimDepth', ''))
    return numeric.fillna(verbatim).to_numpy(), source


def _fits(depth, elevation):
    sea = -elevation
    with np.errstate(invalid='ignore', divide='ignore'):
        ratio = depth / sea
        return (sea > 0) & (((ratio >= FIT_LOW) & (ratio <= FIT_HIGH)) | (np.abs(depth - sea) <= FIT_METRES))


def check(records, gebco_path):
    """records: GBIF records (issue, decimalLatitudeStart, decimalLongitudeStart, minimum/maximumDepthInMeters,
    verbatimDepth, datasetKey, sourceID, acceptedScientificName) -> one row per record with one of ISSUES: both positions, GEBCO at both, rule result
    (original / gbif / unclear) and why. Index = index of records."""
    issue = records['issue'].astype('string').fillna('')
    flags = {name: issue.str.contains(name, regex=False) for name in ISSUES}
    rows = flags['PRESUMED_NEGATED_LONGITUDE'] | flags['PRESUMED_NEGATED_LATITUDE']
    r = records[rows]
    lat = r['decimalLatitudeStart'].astype('float64').to_numpy()
    lon = r['decimalLongitudeStart'].astype('float64').to_numpy()
    neg_lon = flags['PRESUMED_NEGATED_LONGITUDE'][rows].to_numpy()
    neg_lat = flags['PRESUMED_NEGATED_LATITUDE'][rows].to_numpy()
    taxon = r['acceptedScientificName'] if 'acceptedScientificName' in r else pd.Series(pd.NA, index=r.index)
    t = pd.DataFrame({
        'datasetKey': r['datasetKey'].astype('string').to_numpy(), 'sourceID': r['sourceID'].astype('string').to_numpy(),
        'taxon': taxon.astype('string').to_numpy(),
        'issue': np.where(neg_lon & neg_lat, 'both', np.where(neg_lon, 'longitude', 'latitude')),
        'latitude_gbif': lat, 'longitude_gbif': lon,
        'latitude_publisher': np.where(neg_lat, -lat, lat), 'longitude_publisher': np.where(neg_lon, -lon, lon)},
        index=r.index)
    t['depth'], t['depth_source'] = _depth(r)
    t['gebco_gbif'] = _gebco(gebco_path, t['latitude_gbif'].to_numpy(), t['longitude_gbif'].to_numpy())
    t['gebco_publisher'] = _gebco(gebco_path, t['latitude_publisher'].to_numpy(), t['longitude_publisher'].to_numpy())
    depth = t['depth'].to_numpy()
    fit_g, fit_p = _fits(depth, t['gebco_gbif'].to_numpy()), _fits(depth, t['gebco_publisher'].to_numpy())
    land_p = t['gebco_publisher'].to_numpy() > 0
    sea_g = t['gebco_gbif'].to_numpy() <= 0
    with np.errstate(invalid='ignore'):   # the record's depth (if any) must not contradict GBIF's position at sea
        sea_g &= np.isnan(depth) | (depth >= LAND_MIN_RATIO * -t['gebco_gbif'].to_numpy())
    t['rule'] = np.select([fit_p & ~fit_g, fit_g & ~fit_p, land_p & sea_g],
                          ['original by depth', 'gbif by depth', 'gbif by land'], 'unclear')
    t['south'] = t['latitude_publisher'] < SOUTH
    return t


def read_manual(path):
    """sheet datasets of the review file (decisions and notes); stops on an unknown decision"""
    if not Path(path).exists():
        return pd.DataFrame(columns=DATASET_COLUMNS)
    t = pd.read_excel(path, sheet_name='datasets').reindex(columns=DATASET_COLUMNS)
    d = t['decision'].astype('string').str.strip().str.lower()
    bad = d.notna() & ~d.isin(DECISIONS)
    if bad.any():
        raise ValueError(f"{path} (sheet datasets): decision must be one of {sorted(DECISIONS)} or empty:\n"
                         f"{t.loc[bad, ['datasetKey', 'title', 'decision']].to_string()}")
    t['decision'] = d
    t['note'] = t['note'].astype('object')
    return t


def read_records(path):
    """sheet records of the review file (per-record decisions and notes); stops on an unknown or repeated decision"""
    empty = pd.DataFrame(columns=RECORD_SHEET_COLUMNS)
    if not Path(path).exists():
        return empty
    with pd.ExcelFile(path) as xl:
        if 'records' not in xl.sheet_names:
            return empty
        r = pd.read_excel(xl, sheet_name='records', dtype={'sourceID': str}).reindex(columns=RECORD_SHEET_COLUMNS)
    r = r[r['sourceID'].notna()].copy()
    r['sourceID'] = r['sourceID'].astype(str).str.strip().str.replace(r'\.0$', '', regex=True)
    d = r['decision'].astype('string').str.strip().str.lower()
    bad = (d.notna() & ~d.isin(DECISIONS)) | r['sourceID'].duplicated(keep=False)
    if bad.any():
        raise ValueError(f"{path} (sheet records): one row per sourceID; decision must be one of {sorted(DECISIONS)} or "
                         f"empty:\n{r.loc[bad, ['sourceID', 'datasetKey', 'decision']].to_string()}")
    r['decision'] = d
    r['note'] = r['note'].astype('object')
    return r.reset_index(drop=True)


def decide(t, manual, records=None):
    """t from check() + columns result (original / gbif; 'stop' = unclear, publisher's position south of the study area,
    no decision) and decided_by: record (curator, sheet records) > rule > dataset (curator, sheet datasets, for unclear
    records) > default (GBIF's position)"""
    t = t.copy()
    said = manual.dropna(subset=['decision']).drop_duplicates('datasetKey').set_index('datasetKey')['decision']
    by_dataset = t['datasetKey'].map(said).to_numpy(dtype=object)
    said = pd.Series(dtype='object') if records is None else \
        records.dropna(subset=['decision']).set_index('sourceID')['decision']
    by_record = t['sourceID'].map(said).to_numpy(dtype=object)
    has_record, has_dataset = pd.notna(by_record), pd.notna(by_dataset)
    ruled = t['rule'].ne('unclear').to_numpy()
    rule = t['rule'].str.split(' ').str[0].to_numpy(dtype=object)
    t['decided_by'] = np.select([has_record, ruled, has_dataset], ['record', 'rule', 'dataset'], 'default')
    t['result'] = np.select([has_record, ruled, has_dataset, t['south'].to_numpy()],
                            [by_record, rule, by_dataset, 'stop'], 'gbif')
    t['decided'] = t['decided_by'].isin(['record', 'dataset'])
    return t


def _position(lat, lon):
    return f"{abs(lat):.2f} {'S' if lat < 0 else 'N'} {abs(lon):.2f} {'W' if lon < 0 else 'E'}"


def dataset_rows(t, titles, keys):
    """one row per dataset in keys for the review file (without decision and note)"""
    rows = []
    for key, g in t[t['datasetKey'].isin(set(keys))].groupby('datasetKey', sort=True):
        u = g[g['rule'].eq('unclear')]
        us = u[u['south']]
        show = us if len(us) else u
        if len(us):
            suggestion = ("check: the publisher's position is south of the study area (taxa, expedition, dataset title). "
                          "original = it is right (the record is then outside BENTH-MARC's area and leaves the data at "
                          "the LME step); gbif = GBIF's position is right")
        else:
            suggestion = "decided by the curator; empty = GBIF's position for the unclear records, flagged"
        positions = list(dict.fromkeys(_position(a, b) for a, b in zip(show['latitude_publisher'],
                                                                         show['longitude_publisher'])))
        rows.append({'datasetKey': key, 'title': titles.get(key, ''), 'records': len(g), 'unclear': len(u),
                     'unclear_south': len(us), 'taxa': '; '.join(show['taxon'].dropna().value_counts().index[:5]),
                     'publisher_positions': '; '.join(positions[:3]) + (' ...' if len(positions) > 3 else ''),
                     'suggestion': suggestion})
    return pd.DataFrame(rows, columns=DATASET_COLUMNS[:8])


def _text(t):
    """cell values as text, so that a sheet read back from Excel compares equal (IDs come back as numbers)"""
    def one(v):
        if pd.isna(v):
            return ''
        if isinstance(v, (bool, np.bool_)):
            return str(bool(v))
        if isinstance(v, (int, np.integer)) or (isinstance(v, (float, np.floating)) and float(v).is_integer()):
            return str(int(v))
        if isinstance(v, (float, np.floating)):
            return f'{v:.6g}'
        return str(v)
    return t.astype(object).map(one).to_numpy()


README = [
    ('file', '', 'Written by Recovery/recovery.ipynb (step 16; GBIF/negated_coordinates.py): GBIF records whose longitude or '
                 'latitude GBIF negated (issues PRESUMED_NEGATED_LONGITUDE / _LATITUDE), after the dataset and taxon '
                 'filters. The rule (record depth against GEBCO at both positions; GBIF\'s position when the '
                 'publisher\'s is on land) settles part of the records; the others keep GBIF\'s position, flagged. '
                 'Sheet datasets: only the datasets that need a decision (unclear records whose publisher\'s position '
                 'is south of the study area: the step stops until they have one) and those with a decision. Sheet '
                 'records: decisions for single records. Every record: GBIF/logs/negated_coordinates.csv. CURATOR '
                 'columns decision and note are kept when the step runs again.'),
    ('datasets', 'records', 'Records of the dataset with one of the issues.'),
    ('datasets', 'unclear', 'Records the rule cannot settle (no depth, or both or neither position fit; a position '
                            'south of 49 N is outside the GEBCO grid and cannot be checked).'),
    ('datasets', 'unclear_south', 'Unclear records whose publisher\'s latitude is south of the study area (49 N).'),
    ('datasets', 'taxa, publisher_positions', 'Of the unclear records: the most frequent taxa and up to three of the '
                                              'publisher\'s positions, to judge where the animals were found.'),
    ('datasets', 'decision', 'CURATOR, for the unclear records of the dataset: gbif = GBIF\'s position; original = the '
                             'publisher\'s position (south of the study area: the record leaves the data at the LME '
                             'step, like every record outside the Arctic LMEs). Another dataset can be added as a row '
                             '(datasetKey + decision) to decide its unclear records.'),
    ('records', '', 'CURATOR: one row per record whose position the curator decides, whatever the rule says (for '
                    'records the rule gets wrong, e.g. a depth that fits GEBCO at the wrong position by chance). Type '
                    'sourceID (the gbifID), decision and note; the other columns are filled at every run (rule = what '
                    'the rule says; "not checked in this run" = the record is no longer among the checked records).'),
    ('records', 'decision', 'gbif = GBIF\'s position; original = the publisher\'s position. Wins over the rule and '
                            'over the dataset\'s decision.'),
    ('not_current', '', 'Decided datasets that no longer have records with the issue; kept for reference, not read.'),
]


def record_rows(t, records):
    """sheet records: the curator's rows (sourceID, decision, note) with the other columns from this run's check"""
    info = t.drop_duplicates('sourceID').set_index('sourceID')
    rows = []
    for _, r in records.iterrows():
        row = {c: r.get(c) for c in RECORD_SHEET_COLUMNS}
        if r['sourceID'] in info.index:
            row.update({c: info.at[r['sourceID'], c] for c in RECORD_SHEET_COLUMNS[1:-2]})
        else:
            row['rule'] = 'not checked in this run'
        rows.append(row)
    return pd.DataFrame(rows, columns=RECORD_SHEET_COLUMNS)


def update_manual(path, t, titles, manual, records=None):
    """write the review file when its content changes: one row per dataset that needs a decision (unclear records south
    of the study area without a record decision) or has one; decisions and notes are kept (of datasets without records
    any more: sheet not_current); sheet records: the curator's rows, refreshed. Returns True if written."""
    path = Path(path)
    records = pd.DataFrame(columns=RECORD_SHEET_COLUMNS) if records is None else records
    decided = manual.loc[manual['decision'].notna() | manual['note'].notna(), 'datasetKey']
    by_record = t['decided_by'].eq('record') if 'decided_by' in t else pd.Series(False, index=t.index)
    needed = t.loc[t['rule'].eq('unclear') & t['south'] & ~by_record, 'datasetKey']
    rows = dataset_rows(t, titles, set(needed) | set(decided))
    for c in ['decision', 'note']:
        values = {k: v for k, v in zip(manual['datasetKey'], manual[c]) if pd.notna(v)}
        rows[c] = pd.Series([values.get(k) for k in rows['datasetKey']], index=rows.index, dtype='object')
    gone = manual[~manual['datasetKey'].isin(set(rows['datasetKey'])) & (manual['decision'].notna() | manual['note'].notna())]
    rec = record_rows(t, records)
    readme = pd.DataFrame(README, columns=['sheet', 'column', 'meaning'])
    if path.exists():
        old = pd.read_excel(path, sheet_name=None, dtype={'sourceID': str})
        same = set(old) - {'not_current'} == {'datasets', 'records', 'readme'} and all(
            old[name].reindex(columns=new.columns).shape == new.shape
            and (_text(old[name].reindex(columns=new.columns)) == _text(new)).all()
            for name, new in [('datasets', rows), ('records', rec), ('readme', readme)])
        if same and gone.empty:
            return False
        parts = [g for g in [old.get('not_current', pd.DataFrame()), gone] if len(g)]
        gone = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()
    with pd.ExcelWriter(path) as xw:
        rows.to_excel(xw, sheet_name='datasets', index=False)
        rec.to_excel(xw, sheet_name='records', index=False)
        if len(gone):
            gone.drop_duplicates('datasetKey', keep='last').to_excel(xw, sheet_name='not_current', index=False)
        readme.to_excel(xw, sheet_name='readme', index=False)
    return True


def write_log(path, t):
    """every checked record (both positions, depth, GEBCO at both, rule, result) as csv"""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    t[RECORD_COLUMNS].sort_values(['datasetKey', 'sourceID']).to_csv(path, index=False)


def _flag_text(row):
    what = {'longitude': 'the longitude', 'latitude': 'the latitude', 'both': 'the latitude and longitude'}[row['issue']]
    head = f"GBIF changed the sign of {what} (PRESUMED_NEGATED_{'LATITUDE/LONGITUDE' if row['issue'] == 'both' else row['issue'].upper()})"

    def m(v):
        return 'outside the grid' if pd.isna(v) else f'{-v:g} m' if v <= 0 else f'land (+{v:g} m)'
    # "; " only between the comments (Final/flag_categories.py splits flaggedComment there), ", " inside one
    evidence = f"depth {row['depth']:g} m{' (verbatimDepth)' if row['depth_source'] == 'verbatimDepth' else ''}, GEBCO at GBIF's position {m(row['gebco_gbif'])}, at the publisher's {m(row['gebco_publisher'])}" \
        if pd.notna(row['depth']) else f"no depth, GEBCO at GBIF's position {m(row['gebco_gbif'])}, at the publisher's {m(row['gebco_publisher'])}"
    used = "the publisher's position is used" if row['result'] == 'original' else "GBIF's position is kept"
    if row['result'] == 'original' and row['south']:
        used += ' (south of the study area)'
    if row['decided_by'] == 'record':
        return (f"{head}; {used} by the curator's decision for this record (the rule says: {row['rule']}, {evidence}, "
                f"GBIF/negated_coordinates_manual.xlsx, sheet records)")
    if row['rule'] != 'unclear':
        return f"{head}; {used} ({row['rule']}: {evidence}, GBIF/negated_coordinates.py)"
    if row['decided']:
        return f"{head}; the depth and land check cannot tell ({evidence}); {used} by the curator's decision for the dataset (GBIF/negated_coordinates_manual.xlsx)"
    return f"{head}; the depth and land check cannot tell ({evidence}); GBIF's position is kept, uncertain (GBIF/negated_coordinates_manual.xlsx)"


def flag_texts(t):
    """flaggedComment text per checked record (index of t), for the records with result original or gbif"""
    done = t[t['result'].isin(['original', 'gbif'])]
    return done.apply(_flag_text, axis=1) if len(done) else pd.Series(dtype='object')
