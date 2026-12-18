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

The publisher's position is GBIF's with the flagged sign(s) changed back. Rule, per record:
1. Depth: the record's depth (maximumDepthInMeters, else minimumDepthInMeters, else the deeper number of a verbatimDepth
   in metres such as "930 m" or "146-150 m") fits GEBCO at a position when it is FIT_LOW to FIT_HIGH times the GEBCO depth
   there, or within FIT_METRES of it. A position outside the GEBCO grid of the study area (south of 49 N) is never
   checked. If the depth fits at exactly one of the two positions, that one is used.
2. Land: otherwise, if GEBCO is above sea level at one position and below it at the other, the one at sea is used,
   unless the record's depth is less than LAND_MIN_RATIO of GEBCO's depth there (a sample from 45 m cannot come from a
   seafloor at 1,042 m; the "land" position is then probably on a coast that GEBCO's ~450 m cells count as land, e.g.
   Tromsø, the Svalbard coast; added 2026-12-18 after the run: 17 records).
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
LAND_MIN_RATIO = 0.25   # land rule: a record depth below a quarter of GEBCO's depth at the sea position contradicts it
DECISIONS = {'gbif', 'original'}
SOUTH = 49.0   # southern edge of the study area and of the GEBCO grid
# the review file lists only the datasets that need a decision (unclear records south of the study area) or have one
DATASET_COLUMNS = ['datasetKey', 'title', 'records', 'unclear', 'unclear_south', 'taxa', 'publisher_positions',
                   'suggestion', 'decision', 'note']
RECORD_COLUMNS = ['datasetKey', 'sourceID', 'taxon', 'issue', 'latitude_gbif', 'longitude_gbif', 'latitude_publisher',
                  'longitude_publisher', 'depth', 'depth_source', 'gebco_gbif', 'gebco_publisher', 'rule', 'result']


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
    land_g, land_p = t['gebco_gbif'].to_numpy() > 0, t['gebco_publisher'].to_numpy() > 0
    sea_g, sea_p = t['gebco_gbif'].to_numpy() <= 0, t['gebco_publisher'].to_numpy() <= 0
    with np.errstate(invalid='ignore'):   # the record's depth (if any) must not contradict the position at sea
        sea_p &= np.isnan(depth) | (depth >= LAND_MIN_RATIO * -t['gebco_publisher'].to_numpy())
        sea_g &= np.isnan(depth) | (depth >= LAND_MIN_RATIO * -t['gebco_gbif'].to_numpy())
    t['rule'] = np.select([fit_p & ~fit_g, fit_g & ~fit_p, land_g & sea_p, land_p & sea_g],
                          ['original by depth', 'gbif by depth', 'original by land', 'gbif by land'], 'unclear')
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


def decide(t, manual):
    """t from check() + column result: original / gbif from the rule or, for unclear records, the dataset's decision;
    result 'stop' = unclear, publisher's position south of the study area, no decision"""
    t = t.copy()
    said = manual.dropna(subset=['decision']).drop_duplicates('datasetKey').set_index('datasetKey')['decision']
    decision = t['datasetKey'].map(said)
    rule = t['rule'].str.split(' ').str[0]
    t['result'] = np.where(t['rule'].ne('unclear'), rule,
                           np.where(decision.notna(), decision, np.where(t['south'], 'stop', 'gbif')))
    t['decided'] = t['rule'].eq('unclear') & decision.notna().to_numpy()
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
                 'filters. The rule (record depth against GEBCO, then land) settles most records; the others keep GBIF\'s '
                 'position, flagged. Listed here: only the datasets that need a decision (unclear records whose '
                 'publisher\'s position is south of the study area: the step stops until they have one) and those with '
                 'a decision. Every record: GBIF/logs/negated_coordinates.csv. CURATOR columns decision and note are kept '
                 'when the step runs again.'),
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
    ('not_current', '', 'Decided datasets that no longer have records with the issue; kept for reference, not read.'),
]


def update_manual(path, t, titles, manual):
    """write the review file when its content changes: one row per dataset that needs a decision (unclear records south
    of the study area) or has one; decisions and notes are kept (of datasets without records any more: sheet
    not_current). Returns True if written."""
    path = Path(path)
    decided = manual.loc[manual['decision'].notna() | manual['note'].notna(), 'datasetKey']
    needed = t.loc[t['rule'].eq('unclear') & t['south'], 'datasetKey']
    rows = dataset_rows(t, titles, set(needed) | set(decided))
    for c in ['decision', 'note']:
        values = {k: v for k, v in zip(manual['datasetKey'], manual[c]) if pd.notna(v)}
        rows[c] = pd.Series([values.get(k) for k in rows['datasetKey']], index=rows.index, dtype='object')
    gone = manual[~manual['datasetKey'].isin(set(rows['datasetKey'])) & (manual['decision'].notna() | manual['note'].notna())]
    readme = pd.DataFrame(README, columns=['sheet', 'column', 'meaning'])
    if path.exists():
        old = pd.read_excel(path, sheet_name=None)
        same = set(old) - {'not_current'} == {'datasets', 'readme'} and all(
            old[name].reindex(columns=new.columns).shape == new.shape
            and (_text(old[name].reindex(columns=new.columns)) == _text(new)).all()
            for name, new in [('datasets', rows), ('readme', readme)])
        if same and gone.empty:
            return False
        parts = [g for g in [old.get('not_current', pd.DataFrame()), gone] if len(g)]
        gone = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()
    with pd.ExcelWriter(path) as xw:
        rows.to_excel(xw, sheet_name='datasets', index=False)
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
    evidence = f"depth {row['depth']:g} m{' (verbatimDepth)' if row['depth_source'] == 'verbatimDepth' else ''}; GEBCO at GBIF's position {m(row['gebco_gbif'])}, at the publisher's {m(row['gebco_publisher'])}" \
        if pd.notna(row['depth']) else f"no depth; GEBCO at GBIF's position {m(row['gebco_gbif'])}, at the publisher's {m(row['gebco_publisher'])}"
    used = "the publisher's position is used" if row['result'] == 'original' else "GBIF's position is kept"
    if row['result'] == 'original' and row['south']:
        used += ' (south of the study area)'
    if row['rule'] != 'unclear':
        return f"{head}; {used} ({row['rule']}: {evidence}; GBIF/negated_coordinates.py)"
    if row['decided']:
        return f"{head}; the depth and land check cannot tell ({evidence}); {used} by the curator's decision for the dataset (GBIF/negated_coordinates_manual.xlsx)"
    return f"{head}; the depth and land check cannot tell ({evidence}); GBIF's position is kept, uncertain (GBIF/negated_coordinates_manual.xlsx)"


def flag_texts(t):
    """flaggedComment text per checked record (index of t), for the records with result original or gbif"""
    done = t[t['result'].isin(['original', 'gbif'])]
    return done.apply(_flag_text, axis=1) if len(done) else pd.Series(dtype='object')
