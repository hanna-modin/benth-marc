"""Which datasets may not be used commercially (licence with NC), for the choice of the kept copy in Deduplicate.

User decision 2026-12-30: when the same dataset, station or record is published under a non-commercial licence and under a freer one,
the freer version is kept, also when it has fewer records. Only NC counts: between CC0, CC BY and the open government licences the
order of each stage (most records, ...) decides as before. A record of a freer dataset is also never filled with values from a
non-commercial one (dedup_fill.fill_values). A curator's `keep` in the manual files wins over this rule. A copy whose
licence is not known never replaces another one.

Used by the three stages that choose between datasets: dedup_fill.py (copies of a dataset), dedup_stations.py (stations) and
dedup_records.py (shared records). The event stage compares a dataset with itself.

The licences of Final/datasets.xlsx are worked out in the last step only, and not for datasets that are removed here. This module reads
the same sources in the same order (Final/dataset_metadata.py), without asking the internet:
1. the curator's licence (Final/datasets_metadata_manual.xlsx);
2. the dataset's licence in the harvest (GBIF/datasets_GBIF.parquet, OBIS/datasets_OBIS.parquet);
3. the licence of the last run (sheet datasets of the manual file); CRITTERBASE: DataCite's answer for the dataset DOI, when cached.
As in the final file the stricter one of dataset and records counts: a dataset is also NC when most of its records say so.
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.append(str(Path(__file__).resolve().parents[1] / 'Final'))

# source: (dataset table, its key, its licence column, table of the records, its key)
HARVEST = {'GBIF': ('GBIF/datasets_GBIF.parquet', 'datasetKey', 'licenseName', 'GBIF/merged_GBIF.parquet', 'datasetKey'),
           'OBIS': ('OBIS/datasets_OBIS.parquet', 'id', 'intellectualrights', 'OBIS/merged_OBIS.parquet', 'dataset_id')}
OGSL_KEY = 'AmdBenthos'   # one row in the dataset table for all yearly OGSL keys


def is_noncommercial(code):
    """CC-BY-NC-4.0 -> True"""
    return 'NC' in str(code).split('-')


def _critterbase_datacite():
    """{CRITTERBASE dataset: licence code} from the cached DataCite answers for the DOIs of the export"""
    import json
    from dataset_metadata import CACHE_PATH, CB_EXPORT_PATH, license_code, normalize_doi
    if not (Path(CACHE_PATH).exists() and Path(CB_EXPORT_PATH).exists()):
        return {}
    cache = json.loads(Path(CACHE_PATH).read_text(encoding='utf-8'))
    out = {}
    table = pd.read_excel(CB_EXPORT_PATH, sheet_name='Dataset', usecols=['Name', 'DOI']).dropna()
    for name, doi in zip(table['Name'].astype(str), table['DOI']):
        rights = ((cache.get(f'datacite:{normalize_doi(doi)}') or {}).get('value') or {}).get('rights') or []
        codes = {license_code(x.get('id') or x.get('uri') or x.get('text')) for x in rights} - {None}
        if len(codes) == 1:
            out[name] = codes.pop()
    return out


def noncommercial_copies(copies):
    """copies: sourceDatabase|datasetKey. Returns {copy: True (non-commercial), False (freer) or None (licence not known)}"""
    from dataset_metadata import curator_cells, license_code, license_url, read_manual
    copies = sorted(set(copies))
    code = lambda text: license_code(text) or (text if isinstance(text, str) and license_url(text) else None)
    manual = read_manual()
    curator = {str(key): code(value) for (key, column), value in curator_cells(manual)[0].items() if column == 'license'}
    rows = manual['rows']
    last = {str(k): code(v) for k, v in zip(rows['datasetKey'], rows['license'])} if len(rows) else {}
    harvest, in_records = {}, {}
    for source, (table, key, column, records, record_key) in HARVEST.items():
        t = pd.read_parquet(table, columns=[key, column])
        harvest[source] = {str(k): code(v) for k, v in zip(t[key], t[column])}
        r = pd.read_parquet(records, columns=[record_key, 'license'])
        r['license'] = r['license'].map({v: license_code(v) for v in r['license'].dropna().unique()})
        n = r.groupby(r[record_key].astype(str))['license']
        in_records[source] = {k: (float(s.map(is_noncommercial).mean()), s.notna().any()) for k, s in n}
    datacite = _critterbase_datacite() if any(c.startswith('CRITTERBASE|') for c in copies) else {}

    out = {}
    for copy in copies:
        source, key = copy.split('|', 1)
        found = (curator.get(key) or harvest.get(source, {}).get(key) or last.get(OGSL_KEY if source == 'OGSL' else key)
                 or (datacite.get(key) if source == 'CRITTERBASE' else None))
        share, stated = in_records.get(source, {}).get(key, (0.0, False))
        out[copy] = True if is_noncommercial(found) or share > 0.5 else False if found or stated else None
    return out


def prefer_free(ordered, noncommercial):
    """ordered: the candidates, best first by the rule of the stage. The first one; but if that is non-commercial, the first one
    known to have a freer licence (if there is one)"""
    first = ordered[0]
    if noncommercial.get(first) is not True:
        return first
    return next((c for c in ordered if noncommercial.get(c) is False), first)
