"""The columns that every source is brought to before the merge, and their data types (one copy since 2026-12-17; before, each source
notebook had its own). Used by GBIF/GBIF.ipynb, OBIS/OBIS.ipynb, CB/CB.ipynb, OGSL/OGSL.ipynb and All_data/merge_all.ipynb.

Data types: column_data_types.xlsx (column `final`: string, float64, Int64, boolean). A new column goes into OUTPUT_COLUMNS and into
that file. Each notebook keeps its own column_map: BENTH-MARC column -> column of the source.
"""
from pathlib import Path

import pandas as pd

TYPES_PATH = Path(__file__).resolve().parent / "column_data_types.xlsx"

OUTPUT_COLUMNS = [
    # institutionCode, collectionCode (2026-12-21): GBIF and OBIS only; read by Datasets/arcod_collections.py at the merge, dropped in Final/final.ipynb
    "ID", "sourceID", "occurrenceID", "sourceDatabase", "datasetKey", "datasetTitle", "datasetName", "institutionCode", "collectionCode", "issue",
    "decimalLatitudeStart", "decimalLongitudeStart", "decimalLatitudeStop", "decimalLongitudeStop", "footprintWKT",
    "coordinateUncertaintyInMeters", "hasGeospatialIssues", "minimumDepthInMeters", "maximumDepthInMeters", "verbatimDepth",
    "gebcoDepth", "eventID", "parentEventID", "waterBody", "largeMarineEcosystem", "locationID", "verbatimDate",
    "startDayOfYear", "endDayOfYear", "year", "eventRemarks", "verbatimScientificName", "acceptedScientificName",
    "identificationQualifier", "lifeStage", "sex", "taxonomicStatus", "taxonomicIssue", "taxonRank", "phylum", "class",
    "order", "family", "genus", "specificEpithet", "validAuthority", "aphiaID", "individualCount", "areaSampled",
    "areaSampledUnit", "volumeSampled_m3", "samplingEffort", "trawlingDistance_m", "density", "densityUnit", "biomass",
    "biomassUnit", "biomassType", "dynamicProperties", "basisOfRecord", "occurrenceRemarks", "gear", "gearCategory",
    "meshSize_mm", "sieveFraction_um", "flagged", "flaggedComment", "acceptedTaxonKey",
]


def column_types():
    """{column: data type} from column_data_types.xlsx."""
    table = pd.read_excel(TYPES_PATH, sheet_name=0)
    types = dict(zip(table["column"], table["final"].astype(str).str.strip()))
    unknown = {c: t for c, t in types.items() if t not in ("string", "float64", "Int64", "boolean")}
    if unknown:
        raise ValueError(f"{TYPES_PATH.name}: unknown data types {unknown}")
    return types


def coerce(series, dtype):
    """series as one of the four types. Text that is no number becomes missing; a fraction in an Int64 column is an error."""
    if dtype == "boolean":
        text = series.astype("string").str.strip().str.lower()
        return text.map({"true": True, "1": True, "1.0": True, "false": False, "0": False, "0.0": False}).astype("boolean")
    if dtype in ("float64", "Int64"):
        return pd.to_numeric(series, errors="coerce").astype(dtype)
    return series.astype("string")


def to_output_columns(source, column_map, database):
    """The source's records with OUTPUT_COLUMNS; columns that are not in column_map stay empty."""
    types = column_types()
    missing = sorted({s for s in column_map.values() if s not in source.columns})
    unknown = sorted(set(column_map) - set(OUTPUT_COLUMNS))
    if unknown:
        raise ValueError(f"column_map: not in OUTPUT_COLUMNS: {unknown}")
    if missing:
        print(f"{database}: source columns that are not there (left empty): {missing}")
    empty = pd.Series(pd.NA, index=source.index, dtype="string")
    out = pd.DataFrame({column: coerce(source[column_map[column]] if column_map.get(column) in source.columns else empty,
                                       types.get(column, "string")) for column in OUTPUT_COLUMNS}, index=source.index)
    out["sourceDatabase"] = pd.Series(database, index=source.index, dtype="string")
    return out


def apply_types(data, add_missing=False):
    """Every column of column_data_types.xlsx in its data type; add_missing: columns that are not there are added, empty."""
    for column, dtype in column_types().items():
        if column in data.columns:
            data[column] = coerce(data[column], dtype)
        elif add_missing:
            data[column] = coerce(pd.Series(pd.NA, index=data.index, dtype="string"), dtype)
    return data


def coverage(data):
    """Table with the data type and the filled values of every column, fullest first."""
    filled = data.notna().sum()
    table = pd.DataFrame({"column": data.columns, "dtype": data.dtypes.astype(str).values, "non_null_count": filled.values,
                          "null_count": (len(data) - filled).values, "non_null_pct": filled.values / max(len(data), 1) * 100})
    return table.sort_values(["non_null_count", "column"], ascending=[False, True])
