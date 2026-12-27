"""Build or update Recovery/count_density_manual.xlsx: which values are counts and which are densities.

BENTH-MARC keeps counts and densities apart (user decision 2026-12-08): `individualCount` is the number of individuals
in the sample, `density` the number per m2 (or m3). Sheet critterbase is applied by CB/CB.ipynb (step 6, since 2026-12-27; rules in
CB/critterbase_quantities.py), sheet datasets by Recovery/recovery.ipynb (step 16).

Sheets:
- critterbase: one row per CRITTERBASE dataset x basis x ReferenceArea. basis: "Abundance" (records with Abundance, no
  Count), "Count" (records with Count) or "none" (neither, e.g. biomass only). CRITTERBASE glossary (CB/original.xlsx,
  sheet Glossary): Count = "Number of individuals in the sample"; Abundance = "Number of individuals per reference area
  [#/m**2] or reference volume [#/m**3], i.e. area/volume on which abundance was calculated"; ReferenceArea = "Area
  defined on which abundance was calculated"; SampledArea = "Area actually sampled"; SumWet = "Wetmass of individuals in
  the sample or per area of 1 m**2" (g). No sample has both SampledArea and ReferenceArea; no record has both Count and
  Abundance. The user fills:
    decision    Abundance rows only:
                  per m2              density = Abundance (used when empty; user decision 2026-12-08, checked against
                                      the sources of Renaud, PANGAEA.877932, and Kokorin et al. 2024, PANGAEA.967650)
                  per reference area  density = Abundance / ReferenceArea (Abundance is per ReferenceArea)
                  leave empty         not used
                Recovery takes ReferenceArea as areaSampled only where Abundance x ReferenceArea gives whole animals
                for the group. The gear's area (gear_area_m2, evidence only) is never used as areaSampled.
                Rows whose suggestion starts with "check" need a decision: step 6 stops while one has none.
    sumWetUnit  rows with SumWet: a unit (g, g/m2, g/1000 m2, ...) or leave empty. Empty: the unit follows the decision (per m2: g/m2,
                per reference area: g per that area, Count: g in the sample).
- datasets: one row per dataset and Recovery source whose individualCount values have decimals after Recovery (a count
  has none) or whose source states a density unit (dynamicProperties SampleSize, e.g. "#/m**2"), read from Recovery/count_density_candidates.csv, which Recovery writes. Every row needs a decision:
    count        keep as individualCount
    density      fill referenceArea and referenceUnit (m2, cm2 or m3): the area or volume the values are given per
    leave empty  not used
- readme: what the columns mean.

Rerunning keeps the user's columns by row key, adds new rows with an empty decision and refreshes the evidence. Rows
with a decision that no longer occur stay in the file (marked), so decisions are not lost.

Run from the repo root:  python Recovery/count_density_review.py                      # both sheets
                         python Recovery/count_density_review.py --sheet critterbase  # only this one; the other stays as it is
Sheet critterbase reads CB/count_density_review_input.parquet, which step 6 writes (all CRITTERBASE records in the LMEs; until 2026-12-27 the
records of the date step).
"""
import argparse
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from CB.critterbase_quantities import REVIEW_INPUT, basis_of  # noqa: E402

INPUT_PATH = ROOT / REVIEW_INPUT
CANDIDATES_PATH = ROOT / "Recovery" / "count_density_candidates.csv"
OUTPUT_PATH = ROOT / "Recovery" / "count_density_manual.xlsx"

CB_KEY = ["datasetKey", "basis", "referenceArea"]
CB_KEPT = ["decision", "referenceArea_m2", "sumWetUnit", "reference", "note"]
DATASET_KEY = ["datasetKey", "source"]
DATASET_KEPT = ["decision", "referenceArea", "referenceUnit", "reference", "note"]
# A density per m2 computed from counts in a sample of 1/k m2 is a multiple of k (0.1 m2 grab -> multiples of 10).
DIVISORS = [2, 4, 5, 10, 20, 25, 50, 100]
MULTIPLE_SHARE = 0.95
MIN_VALUES = 20
# Abundance x ReferenceArea within this of a whole number: a count in a sample of ReferenceArea, given per m2
# (published densities are rounded, e.g. 6.67 per m2 x 0.3 m2 = 2.001)
WHOLE_TOLERANCE = 0.02
WHOLE_SHARE = 0.9
GRAB_OR_CORER = r"grab|corer|core\b|\bvv|gkg|muc|box|ponar|okean|haps|mc-|multi"
ROUND_AREAS = {10.0, 100.0, 1000.0, 10000.0}


def is_multiple(values, k):
    ratio = values / k
    return (ratio - ratio.round()).abs().lt(1e-6)


def largest_multiple(values):
    """Largest k in DIVISORS of which at least MULTIPLE_SHARE of the positive values are multiples, and that share."""
    values = values[values.gt(0)]
    if len(values) < MIN_VALUES:
        return pd.NA, pd.NA
    best = (pd.NA, pd.NA)
    for k in DIVISORS:
        share = float(is_multiple(values, k).mean())
        if share >= MULTIPLE_SHARE:
            best = (k, round(share, 3))
    return best


def top_values(series, n=3):
    counts = series.dropna().astype(str).str.strip().replace("", pd.NA).dropna().value_counts()
    return "; ".join(f"{value} ({count:,})" for value, count in counts.head(n).items()) if len(counts) else ""


def area_key(series):
    return pd.to_numeric(series, errors="coerce").round(6).fillna(-1.0)


def suggest_cb(row):
    """Default: Abundance is individuals per m2 (user decision 2026-12-08). Flag groups whose values contradict it."""
    if row["basis"] != "Abundance":
        return "", ""
    ref, median, fractional = row["referenceArea"], row["median_abundance"], row["share_fractional"]
    whole, gear = row["share_whole_times_reference"], str(row["gear"]).lower()
    if ref == 1:
        return "per m2", "ReferenceArea 1 m2: per m2 and per reference area give the same density"
    if ref >= 10 and re.search(GRAB_OR_CORER, gear):
        return ("check: per reference area?", f"ReferenceArea {ref:g} m2 is far more than a grab or corer samples: "
                f"probably the unit of the values (per {ref:g} m2, {median / ref:.3g} ind/m2 at the median) rather than "
                f"the area sampled")
    if ref in ROUND_AREAS:
        return ("check: per reference area?", f"ReferenceArea is a round {ref:g} m2: the area swept, or the unit of the "
                f"values (per {ref:g} m2)? Median {median:g}: per m2 that is {median:g} ind/m2, per {ref:g} m2 "
                f"{median / ref:.3g} ind/m2")
    if ref < 1 and fractional < 0.05 and pd.notna(whole) and whole < WHOLE_SHARE:
        return ("check: per reference area?", f"whole values, but value x ReferenceArea is whole in only {whole:.0%}: as "
                f"densities per m2 from {ref:g} m2 they would be fractions of animals; they look like animals per "
                f"sample ({median / ref:.3g} ind/m2 at the median)")
    if pd.notna(whole) and whole >= WHOLE_SHARE:
        return "per m2", f"value x ReferenceArea gives whole animals in {whole:.0%}: per m2 from a {ref:g} m2 sample"
    return "per m2", "CRITTERBASE unit #/m**2; nothing contradicts it (ReferenceArea not confirmed as the area sampled)"


def suggest_dataset(row):
    source = str(row["source"]).lower()
    if "standardized number" in source:
        return ("leave empty", "catch standardized to a tow duration: a number per effort, neither a count in the "
                "sample nor a density per area")
    stated = row.get("share_density_unit_stated")
    if pd.notna(stated) and stated > 0.5:
        return "check: density", f"SampleSize states a density unit: {row['sampleSize']}"
    if "individuals per area" in source:
        return "check: density", "organismQuantityType 'individuals per area': a density; the area is not given"
    if row["median_value"] < 1:
        return "check: density?", f"median {row['median_value']:g}: below one individual, not a count"
    if row["share_fractional"] > 0.5:
        return "check: density?", f"{row['share_fractional']:.0%} of the values have decimals: a count has none"
    return "check", f"{row['share_fractional']:.0%} of the values have decimals"


def critterbase_table():
    cb = pd.read_parquet(INPUT_PATH)
    print(f"{INPUT_PATH.relative_to(ROOT)}: {len(cb):,} CRITTERBASE records")
    cb["basis"] = basis_of(cb["Count"], cb["Abundance"])
    cb["referenceArea"] = area_key(cb["ReferenceArea"])
    # grams per individual under the two SumWet readings (the number per sample and per m2 as Recovery reads them)
    per_sample = cb["Count"].fillna(cb["Abundance"])
    per_m2 = (cb["Count"] / cb["SampledArea"]).fillna(cb["Abundance"] / cb["ReferenceArea"])
    cb["g_per_ind_if_g"] = cb["SumWet"] / per_sample.where(per_sample.gt(0))
    cb["g_per_ind_if_g_m2"] = cb["SumWet"] / per_m2.where(per_m2.gt(0))
    cb["fractional"] = cb["Abundance"] % 1 != 0

    rows = []
    for key, g in cb.groupby(CB_KEY, sort=False):
        a = g["Abundance"].dropna()
        ref = key[2]
        positive = a[a.gt(0)]
        times = positive * ref
        share_whole = (float((times - times.round()).abs().le(WHOLE_TOLERANCE).mean())
                       if ref > 0 and len(positive) >= MIN_VALUES else pd.NA)
        multiple_of, share_multiple = largest_multiple(a)
        rows.append({
            **dict(zip(CB_KEY, key)), "datasetTitle": g["datasetTitle"].dropna().iloc[0] if g["datasetTitle"].notna().any() else "",
            "n_records": len(g), "n_abundance": len(a), "n_count": int(g["Count"].notna().sum()),
            "n_sumwet": int(g["SumWet"].notna().sum()), "cruises": g["Cruise"].nunique(),
            "gear": top_values(g["Gear"]), "gear_area_m2": top_values(g["gearArea"]),
            "sampled_area_m2": top_values(g["SampledArea"]), "max_replicates": g["Replicates"].max(),
            "share_fractional": round(float((a % 1 != 0).mean()), 3) if len(a) else pd.NA,
            "multiple_of": multiple_of, "share_multiple_of": share_multiple,
            "share_whole_times_reference": round(share_whole, 3) if pd.notna(share_whole) else pd.NA,
            "median_abundance": a.median() if len(a) else pd.NA,
            "median_ind_m2_if_per_reference_area": (a / ref).median() if len(a) and ref > 0 else pd.NA,
            "median_sumwet": g["SumWet"].median(),
            "median_g_per_ind_if_sumwet_g": g["g_per_ind_if_g"].median(),
            "median_g_per_ind_if_sumwet_g_m2": g["g_per_ind_if_g_m2"].median(),
        })
    table = pd.DataFrame(rows)
    table[["suggestion", "why"]] = table.apply(lambda row: pd.Series(suggest_cb(row)), axis=1)
    table["referenceArea"] = table["referenceArea"].replace(-1.0, np.nan)
    return table


def merge_kept(table, path, sheet, key, kept_columns, numeric_key=None):
    """Join the user's columns from the existing file; keep decided rows that no longer occur."""
    if path.exists():
        old = pd.read_excel(path, sheet_name=sheet, dtype={"datasetKey": "string"})
    else:
        old = pd.DataFrame(columns=[*key, *kept_columns])
    old = old.reindex(columns=[*key, *kept_columns])
    if numeric_key:
        old[numeric_key] = area_key(old[numeric_key])
        table = table.assign(**{numeric_key: area_key(table[numeric_key])})
    table = table.merge(old, on=key, how="left")
    gone = old.merge(table[key], on=key, how="left", indicator=True)
    gone = gone[gone["_merge"].eq("left_only") & gone["decision"].notna()].drop(columns="_merge")
    gone["why"] = "no records at the current input"
    table = pd.concat([table, gone], ignore_index=True)
    if numeric_key:
        table[numeric_key] = table[numeric_key].replace(-1.0, np.nan)
    return table


def critterbase_sheet():
    cb = critterbase_table()
    cb = merge_kept(cb, OUTPUT_PATH, "critterbase", CB_KEY, CB_KEPT, numeric_key="referenceArea")
    cb_columns = ["datasetKey", "datasetTitle", "basis", "referenceArea", *CB_KEPT, "suggestion", "why", "n_records",
                  "n_abundance", "n_count", "n_sumwet", "cruises", "gear", "gear_area_m2", "sampled_area_m2",
                  "max_replicates", "share_fractional", "multiple_of", "share_multiple_of",
                  "share_whole_times_reference", "median_abundance", "median_ind_m2_if_per_reference_area",
                  "median_sumwet", "median_g_per_ind_if_sumwet_g", "median_g_per_ind_if_sumwet_g_m2"]
    cb["order"] = np.where(cb["suggestion"].astype("string").str.startswith("check").fillna(False), 0, 1)
    return cb.sort_values(["order", "n_records"], ascending=[True, False])[cb_columns]


def datasets_sheet():
    candidates = pd.read_csv(CANDIDATES_PATH, dtype={"datasetKey": "string"})
    if len(candidates):
        candidates[["suggestion", "why"]] = candidates.apply(lambda row: pd.Series(suggest_dataset(row)), axis=1)
    else:
        candidates = candidates.assign(suggestion=pd.Series(dtype="string"), why=pd.Series(dtype="string"))
    datasets = merge_kept(candidates, OUTPUT_PATH, "datasets", DATASET_KEY, DATASET_KEPT)
    evidence = [c for c in candidates.columns if c not in [*DATASET_KEY, "datasetTitle", "sourceDatabase",
                                                           "suggestion", "why"]]
    dataset_columns = ["datasetKey", "datasetTitle", "sourceDatabase", "source", *DATASET_KEPT, "suggestion", "why",
                       *evidence]
    datasets = datasets.reindex(columns=dataset_columns)
    if "n_records" in datasets.columns:
        datasets = datasets.sort_values("n_records", ascending=False)
    return datasets


def main():
    parser = argparse.ArgumentParser(description="Build or update Recovery/count_density_manual.xlsx (decisions are kept)")
    parser.add_argument("--sheet", choices=["critterbase", "datasets"], help="refresh only this sheet")
    only = parser.parse_args().sheet
    if OUTPUT_PATH.exists():
        with open(OUTPUT_PATH, "r+b"):   # stops here if the file is open in Excel
            pass
    sheets = {}
    for sheet, build, needs in [("critterbase", critterbase_sheet, INPUT_PATH), ("datasets", datasets_sheet, CANDIDATES_PATH)]:
        if only == sheet and not needs.exists():
            raise FileNotFoundError(f"{needs.relative_to(ROOT)}: run the step that writes it first")
        if only in (None, sheet) and needs.exists():
            sheets[sheet] = build()
        elif OUTPUT_PATH.exists():
            print(f"Sheet {sheet} left as it is" + ("" if needs.exists() else f" ({needs.name} not found)"))
            sheets[sheet] = pd.read_excel(OUTPUT_PATH, sheet_name=sheet, dtype={"datasetKey": "string"})
        else:
            sheets[sheet] = pd.DataFrame(columns=[*DATASET_KEY, "suggestion", *DATASET_KEPT] if sheet == "datasets"
                                         else [*CB_KEY, "suggestion", *CB_KEPT])
    cb, datasets = sheets["critterbase"], sheets["datasets"]

    readme = pd.DataFrame([
        ("critterbase", "datasetKey", "CRITTERBASE dataset (as in the merged data)"),
        ("critterbase", "basis", "Abundance: records with Abundance and no Count; Count: records with Count; none: neither"),
        ("critterbase", "referenceArea", "the sample's ReferenceArea (m2); empty: none"),
        ("critterbase", "decision", "YOUR DECISION (Abundance rows): per m2 (or: density) / per reference area / "
                                    "leave empty. Empty = per m2. Rows whose suggestion starts with 'check' need one. "
                                    "'count' (Count rows) and 'leave empty' (rows without either) change nothing."),
        ("critterbase", "referenceArea_m2", "YOUR DECISION (optional, 'per reference area' rows only): the area in m2 "
                                            "the values are really given per, where CRITTERBASE's ReferenceArea does not "
                                            "fit the source (e.g. 0.001 for per 10 cm2). Replaces ReferenceArea in the "
                                            "density and the SumWet unit; the records are flagged with a comment."),
        ("critterbase", "sumWetUnit", "YOUR DECISION (rows with SumWet): a unit (g, g/m2, g/1000 m2, ...) or leave empty. Empty = "
                                      "the unit follows the decision (per m2: g/m2, per reference area: g per that area, "
                                      "Count: g in the sample). Glossary: 'in the sample or per area of 1 m**2'."),
        ("critterbase", "reference", "publication or document the decision rests on"),
        ("critterbase", "note", "free note; 'flag': the records get flagged = True with a comment on the doubt"),
        ("critterbase", "suggestion / why", "Claude's suggestion and reason (from the values only)"),
        ("critterbase", "n_records ... cruises", "records, of which with Abundance / Count / SumWet; cruises"),
        ("critterbase", "gear / gear_area_m2 / sampled_area_m2", "most common gears, their area in the Gear sheet, "
                                                                  "SampledArea values"),
        ("critterbase", "max_replicates", "largest Replicates of the samples ('Number of replicates per sample')"),
        ("critterbase", "share_fractional", "share of the Abundance values with decimals"),
        ("critterbase", "multiple_of / share_multiple_of", f"largest k in {DIVISORS} of which at least "
                                                           f"{MULTIPLE_SHARE:.0%} of the positive values are multiples"),
        ("critterbase", "share_whole_times_reference", f"share of the positive values for which Abundance x "
                                                       f"ReferenceArea is within {WHOLE_TOLERANCE} of a whole number "
                                                       "(e.g. 6.67 x 0.3 m2 = 2): counts in a sample of "
                                                       "ReferenceArea, expressed per m2 (by chance: about "
                                                       f"{2 * WHOLE_TOLERANCE:.0%} for values with decimals)"),
        ("critterbase", "median_abundance / median_ind_m2_if_per_reference_area", "median Abundance, and the median "
                                                                                 "density it gives when read per reference area"),
        ("critterbase", "median_g_per_ind_if_sumwet_g / _g_m2", "median SumWet per individual if SumWet is grams in "
                                                                "the sample / grams per m2 (counts per sample: Count, "
                                                                "or Abundance; per m2: Count / SampledArea, or "
                                                                "Abundance / ReferenceArea). The plausible one hints "
                                                                "at the unit."),
        ("datasets", "datasetKey / source", "dataset and the Recovery source of its individualCount values "
                                            "('(in input)': from the merged data, not filled by Recovery)"),
        ("datasets", "decision", "YOUR DECISION: count / density / leave empty (every row needs one)"),
        ("datasets", "referenceArea / referenceUnit", "density only: the area or volume the values are given per "
                                                      "(e.g. 10, cm2; 1, m2; 1, m3)"),
        ("datasets", "reference / note", "publication or document the decision rests on; free note ('flag': the "
                                         "records get flagged = True with a comment on the doubt)"),
        ("datasets", "suggestion / why", "Claude's suggestion and reason (from the values and the source only)"),
        ("datasets", "evidence columns", "n_records with that source, share with decimals, share whose SampleSize "
                                         "states a density unit and the SampleSize values, multiples, min / median "
                                         "/ max, organismQuantityType, gear"),
    ], columns=["sheet", "column", "meaning"])
    with pd.ExcelWriter(OUTPUT_PATH) as writer:
        cb.to_excel(writer, sheet_name="critterbase", index=False)
        datasets.to_excel(writer, sheet_name="datasets", index=False)
        readme.to_excel(writer, sheet_name="readme", index=False)
    check = cb["suggestion"].astype("string").str.startswith("check").fillna(False)
    print(f"Saved {OUTPUT_PATH.name}: critterbase {len(cb)} rows ({int(check.sum())} to check, "
          f"{int((check & cb['decision'].isna()).sum())} without a decision); datasets {len(datasets)} rows "
          f"({int(datasets['decision'].isna().sum())} without a decision)")


if __name__ == "__main__":
    main()
