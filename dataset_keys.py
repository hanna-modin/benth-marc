"""Check that the dataset keys written into a step's settings still exist in the data.

A dataset that is republished (new GBIF/OBIS key) or renamed (CRITTERBASE project) makes every setting that names the
old key match nothing, and the step then silently skips its rule. `check_dataset_keys` stops instead. It is called by
the steps with hard-coded keys (Recovery, Date, absences, final) and checks against `All_data/merged_all.parquet`
(every dataset kept by `Datasets/datasets_GBIF_OBIS_manual.xlsx`, before any record filter).

Keys found: every GBIF/OBIS key (UUID) anywhere in a setting (dict keys, values, tuples, text), and the CRITTERBASE
project names that are the keys (or items) of settings whose name starts with `CB_`. Added 2026-12-12.
"""
import re
from pathlib import Path

import pandas as pd

MERGED = Path("All_data/merged_all.parquet")
UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
_known = {}


def known_dataset_keys(path=MERGED):
    path = Path(path)
    if path not in _known:
        keys = pd.read_parquet(path, columns=["datasetKey"])["datasetKey"].dropna().astype(str).str.strip()
        _known[path] = set(keys)
    return _known[path]


def _uuids(value):
    found = set()
    if isinstance(value, str):
        found |= set(UUID.findall(value))
    elif isinstance(value, dict):
        for k, v in value.items():
            found |= _uuids(k) | _uuids(v)
    elif isinstance(value, (list, tuple, set, frozenset)):
        for v in value:
            found |= _uuids(v)
    return found


def _cb_names(value):
    items = value.keys() if isinstance(value, dict) else value if isinstance(value, (list, tuple, set, frozenset)) else []
    names = set()
    for item in items:
        if isinstance(item, tuple) and item and isinstance(item[0], str):
            item = item[0]
        if isinstance(item, str) and not UUID.search(item):
            names.add(item)
    return names


def check_dataset_keys(settings, path=MERGED):
    """settings: {setting name: value}, e.g. {n: v for n, v in globals().items() if n.isupper()}."""
    known = known_dataset_keys(path)
    missing = {}
    for name, value in settings.items():
        keys = _uuids(value)
        if name.startswith("CB_"):
            keys |= _cb_names(value)
        absent = sorted(k for k in keys if k not in known)
        if absent:
            missing[name] = absent
    if missing:
        lines = "\n".join(f"  {name}: {', '.join(keys)}" for name, keys in missing.items())
        raise ValueError(
            f"Dataset keys in the settings that are not in {path} (dataset republished under a new key, renamed, or "
            f"removed in Datasets/datasets_GBIF_OBIS_manual.xlsx?). Update or delete them in the setting:\n{lines}")
    n = sum(len(_uuids(v)) + (len(_cb_names(v)) if k.startswith("CB_") else 0) for k, v in settings.items())
    print(f"Dataset keys in the settings: all {n} found in {path}")
