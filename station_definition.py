"""What counts as one station (sampling event): same dataset, start position (5 decimals), year, day of year, gear.

Used by Filters/absences.ipynb.
"""
import pandas as pd

STATION_COLUMNS = [
    "datasetKey",
    "decimalLatitudeStart",
    "decimalLongitudeStart",
    "year",
    "startDayOfYear",
    "gear",
]


def normalize_station_columns(frame):
    missing = sorted(set(STATION_COLUMNS) - set(frame.columns))
    if missing:
        raise ValueError(f"Missing station columns: {missing}")

    values = frame[STATION_COLUMNS].copy()

    for column in ["decimalLatitudeStart", "decimalLongitudeStart"]:
        values[column] = pd.to_numeric(values[column], errors="coerce").round(5)

    for column in ["year", "startDayOfYear"]:
        values[column] = (
            pd.to_numeric(values[column], errors="coerce")
            .round()
            .astype("Int64")
        )

    values["datasetKey"] = values["datasetKey"].astype("string").str.strip()
    values["gear"] = values["gear"].astype("string").str.strip().str.casefold()
    return values


def station_key(frame):
    values = normalize_station_columns(frame)
    return (
        values.astype("string")
        .fillna("<NA>")
        .agg("|".join, axis=1)
    )

