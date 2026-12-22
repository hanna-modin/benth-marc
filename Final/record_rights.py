"""Record-level datasetID, license, rightsHolder and bibliographicCitation, used by Final/final.ipynb.

Called after Final/datasets.xlsx is complete (Final/dataset_metadata.py). User decisions 2026-12-15:

- datasetID: the dataset's own DOI as https://doi.org/<DOI>, else the dataset's url (OBIS: its dataset page). The
  publishers' record-level datasetID is not used (internal codes, DOIs of papers, SOURCE_ERRORS OG-27). datasetKey stays
  the key to Final/datasets.xlsx: a few datasets share a DOI.
- license: SPDX code. Where the record's own licence (GBIF, OBIS) differs from the dataset's, the STRICTER of the two
  (the one with more conditions: BY, NC, SA, ND). Same conditions: the dataset's. Conditions that cannot be ranked
  (e.g. SA against NC): the step stops.
- rightsHolder: the record's own, else the dataset's (often inferred: rightsHolderBasis in Final/datasets.xlsx). A
  value the curator gave the dataset wins over the records.
- bibliographicCitation: always the dataset's citation, never the record's own.
- datasetTitle (user decision 2026-12-22): the dataset table's title, so that records and table agree after
  Final/dataset_metadata.py changes a title (CRITTERBASE: the DOI's title).

Every dataset whose records differ from the dataset table is listed in Final/record_rights_differences.csv.
"""
import re
from pathlib import Path

import pandas as pd

from dataset_metadata import clean_text, license_code

COLUMNS = ["datasetID", "license", "rightsHolder", "bibliographicCitation"]
REQUIRED = ["datasetID", "license", "bibliographicCitation"]
REPORT_PATH = Path("Final/record_rights_differences.csv")
# sourceDatabase -> harvest file, its record ID (= sourceID)
RECORD_FILES = {"GBIF": ("GBIF/merged_GBIF.parquet", "gbifID"), "OBIS": ("OBIS/merged_OBIS.parquet", "id")}
# Licences outside Creative Commons found in the records: (pattern, code, conditions)
OTHER_LICENSES = [(re.compile(r"open-government-licence/version/3", re.I), "OGL-UK-3.0", {"BY"}),
                  (re.compile(r"open[ -]government[ -]licen[cs]e[ -]+(?:-[ -]*)?canada|ogl-canada", re.I), "OGL-Canada-2.0", {"BY"})]


def record_license(text):
    """SPDX code of a record's licence text; stops on a text it does not know"""
    for pattern, code, _ in OTHER_LICENSES:
        if pattern.search(str(text)):
            return code
    code = license_code(text)
    if code is None:
        raise ValueError(f"licence in the records not recognized: '{text}' (add it to Final/dataset_metadata.py "
                         "license_code or to OTHER_LICENSES in Final/record_rights.py)")
    return code


def conditions(code):
    """CC-BY-NC-4.0 -> {BY, NC}; CC0-1.0 and public domain -> no conditions"""
    for _, other, conds in OTHER_LICENSES:
        if code == other:
            return conds
    if code in ("CC0-1.0", "PDM-1.0"):
        return set()
    if not str(code).startswith("CC-"):
        raise ValueError(f"licence '{code}': conditions unknown, cannot tell which licence is stricter")
    return set(re.findall(r"\b(BY|NC|SA|ND)\b", code))


def stricter(record, dataset):
    """The licence with more conditions; the dataset's if the conditions are the same"""
    r, d = conditions(record), conditions(dataset)
    if r <= d:
        return dataset
    if d < r:
        return record
    raise ValueError(f"licences {record} (records) and {dataset} (dataset) cannot be ranked: decide the dataset's "
                     "licence in Final/datasets_metadata_manual.xlsx")


def record_holder(text):
    """A record's rightsHolder without HTML, repeated whitespace and surrounding quotation marks"""
    text = clean_text(text)
    return (text.strip('"').strip() or None) if text else None


def add_record_rights(final_df, datasets, record_files=RECORD_FILES):
    """final_df with the four columns (overwritten if present), and the table of differences per dataset"""
    table = datasets.assign(datasetKey=datasets["datasetKey"].astype(str)).set_index("datasetKey")
    if table.index.duplicated().any():
        raise ValueError("datasetKey occurs more than once in the dataset table")
    keys = final_df["datasetKey"].astype(str)
    missing = set(keys.unique()) - set(table.index)
    if missing:
        raise ValueError(f"{len(missing)} datasets not in the dataset table, e.g. {sorted(missing)[:3]}")

    doi = table["DOI"].astype("string").str.strip().replace("", pd.NA)
    dataset_id = ("https://doi.org/" + doi).fillna(table["url"].astype("string"))
    out = final_df.drop(columns=[c for c in COLUMNS if c in final_df.columns])
    out["datasetID"] = keys.map(dataset_id).astype("string")
    out["bibliographicCitation"] = keys.map(table["bibliographicCitation"]).astype("string")
    if "datasetTitle" in out.columns:  # in place: the column keeps its position
        out["datasetTitle"] = keys.map(table["datasetTitle"]).astype("string")

    own = pd.DataFrame(pd.NA, index=final_df.index, columns=["license", "rightsHolder"], dtype="string")
    source_id = final_df["sourceID"].astype("string").str.strip()
    for database, (path, id_column) in record_files.items():
        rows = final_df["sourceDatabase"].eq(database).fillna(False).astype(bool)
        source = pd.read_parquet(path, columns=[id_column, "license", "rightsHolder"])
        source[id_column] = source[id_column].astype("string").str.strip()
        source = source[source[id_column].isin(source_id[rows])].drop_duplicates(id_column).set_index(id_column)
        unmatched = ~source_id[rows].isin(source.index)
        if unmatched.any():
            raise ValueError(f"{int(unmatched.sum())} {database} records of the final file are not in {path}")
        for column, clean in (("license", record_license), ("rightsHolder", record_holder)):
            text = source[column].astype("string").str.strip().replace("", pd.NA)
            text = text.map({v: clean(v) for v in text.dropna().unique()}).astype("string")
            own.loc[rows, column] = source_id[rows].map(text).astype("string")

    by_dataset = {c: keys.map(table[c]).astype("string") for c in ("license", "rightsHolder")}
    pairs = pd.DataFrame({"r": own["license"], "d": by_dataset["license"]}).dropna().drop_duplicates()
    choice = {(p.r, p.d): stricter(p.r, p.d) for p in pairs.itertuples()}
    out["license"] = by_dataset["license"].fillna(own["license"])
    for (record, dataset), value in choice.items():
        if value != dataset:
            out.loc[(own["license"].eq(record) & by_dataset["license"].eq(dataset)).fillna(False), "license"] = value
    curated = keys.map(table["rightsHolderBasis"]).eq("curator").fillna(False)
    out["rightsHolder"] = own["rightsHolder"].mask(curated).fillna(by_dataset["rightsHolder"])

    empty = {c: int(out[c].isna().sum()) for c in REQUIRED if out[c].isna().any()}
    if empty:
        raise ValueError(f"records without a value: {empty}")

    parts = []
    for column in ("license", "rightsHolder"):
        differs = (own[column].notna() & own[column].ne(by_dataset[column]).fillna(True)).astype(bool)
        part = pd.DataFrame({"sourceDatabase": final_df["sourceDatabase"].astype("string"), "datasetKey": keys,
                             "in_records": own[column], "in_dataset_table": by_dataset[column],
                             "used": out[column]})[differs]
        part.insert(2, "column", column)
        parts.append(part)
    report = pd.concat(parts)
    report = report.groupby(list(report.columns), dropna=False).size().reset_index(name="records")
    report.insert(2, "datasetTitle", report["datasetKey"].map(table["datasetTitle"]))
    return out, report.sort_values(["column", "records"], ascending=[True, False]).reset_index(drop=True)
