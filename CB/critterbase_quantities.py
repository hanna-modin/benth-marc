"""CRITTERBASE quantities: individualCount, density, areaSampled and biomass from Count, Abundance, SampledArea, ReferenceArea and SumWet
(2026-12-27; before, step 6 wrote Abundance into individualCount and step 16 moved it to density).

Used by CB/CB.ipynb (step 6), which writes the values, and by Recovery/recovery.ipynb (step 16), which checks that the decisions have not
changed since and flags the uncertain ones. The decisions are the curator's: Recovery/count_density_manual.xlsx, sheet critterbase, one row
per dataset, basis and ReferenceArea; Recovery/count_density_review.py adds new rows.

CRITTERBASE glossary (CB/original.xlsx, sheet Glossary): Count = "Number of individuals in the sample"; Abundance = "Number of individuals per
reference area [#/m**2]"; ReferenceArea = "Area defined on which abundance was calculated"; SampledArea = "Area actually sampled"; SumWet =
"Wetmass of individuals in the sample or per area of 1 m**2" (g). RULES below says what is written where, with source and confidence.
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DECISIONS = "Recovery/count_density_manual.xlsx"
SHEET = "critterbase"
REVIEW_INPUT = "CB/count_density_review_input.parquet"   # the records of step 6, read by Recovery/count_density_review.py
DENSITY_UNIT = "ind/m2"
SUMWET_UNITS = r"leave empty|(µg|ug|mg|g|kg)(/([\d.]+ )?(cm2|m2|km2))?"

# CRITTERBASE 'Count' values that are numbers per m2 (found by the multiples screen, count_multiples_screen.csv,
# 2026-12-09): Recovery moves them to density (ind/m2); listed here because
# their SumWet is per m2 too. {datasetKey: (year or None for all, the SampledArea of 1 m2 is the reference and is removed from areaSampled by
# Recovery, flaggedComment or None)}
# - Macrobenthos Degen (PANGAEA.962760), 1997 (ARK-XIII/2, box corer, Area 1.00): equal to 'Abundance per area
#   [#/m**2]' of its source dataset PANGAEA.828341 (Degen et al. 2014) in 102 of 106 matched records (biomass likewise
#   g/m**2). The 2012 records (ARK-XXVII/2, GKG, Area 0.25) are counts: x4 equals PANGAEA.828342's #/m**2 in all 106
#   matched records; kept as counts.
CB_COUNT_PER_M2 = {
    "Macrobenthos Degen": (1997, True, None),
}
# CRITTERBASE 'SumWet' that is wet weight per sample, not per m2 (the rules below would read them as per m2 or in g): biomassUnit set to
# the mass unit of the sample. {datasetKey: (year or None for all, unit)}
# - Macrobenthos Degen (PANGAEA.962760), 2012 (ARK-XXVII/2, box corer, SampledArea 0.25 m2): x4 equals 'Biomass, wet
#   mass per area [g/m**2]' of its source dataset PANGAEA.828342 (Degen et al. 2014) in all 125 records (matched by
#   station and name, checked 2026-12-09), like its counts. The 1997 SumWet equals PANGAEA.828341's g/m**2 (126 of 129).
# - Bodur et al 2024 (PANGAEA.959134, PS109 2017, TV-MUC 0.007 m2 and lander 0.04 m2): SumWet equals 'Wet mass [mg]'
#   of PANGAEA.959134 ("blotted wet formalin weight" per taxon and sample) in 102 of 173 records matched by event and
#   taxon (checked 2026-12-09; the others are below 1x, PANGAEA's sediment layers summed by the check): mg per sample.
# - Silberberg 2025 (meiobenthos, Mendeley Data 10.17632/6t5ks9rm4j.1, checked 2026-12-09): SumWet = the summed ug wet
#   weight of the measured nematodes per core layer / 1000 = mg wet weight per sample (32 of 32); one sample = one
#   depth layer of a 2 cm syringe core (3.14 cm2).
CB_SUMWET_PER_SAMPLE = {
    "Macrobenthos Degen": (2012, "g"),
    "Bodur et al 2024": (None, "mg"),
    "Silberberg 2025": (None, "mg"),
}

# (rule, column, confidence, what it rests on); the rules that filled values are listed in CB/cb_quantity_sources.xlsx
RULES = [
    ("Count", "individualCount", "direct", "CRITTERBASE Count: 'Number of individuals in the sample'."),
    ("Abundance per m2", "density", "derived",
     "CRITTERBASE Abundance (records without Count) read as individuals per m2, unchanged (user decision 2026-12-08). Glossary: 'Number of "
     "individuals per reference area [#/m**2] ... i.e. area on which abundance was calculated'. Checked against the sources of two datasets: "
     "Renaud (Andrade et al. 2017, https://doi.org/10.1594/PANGAEA.877932) gives counts of n pooled 0.1 m2 grabs, and Abundance = count / "
     "(n x 0.1 m2), ReferenceArea = n x 0.1 m2; Kokorin et al. 2024 (https://doi.org/10.1594/PANGAEA.967650) gives #/m**2, equal to Abundance, "
     "while ReferenceArea is 0.1 m2, one grab of three (https://doi.org/10.1016/j.polar.2025.101211). Groups whose values contradict this "
     "reading are flagged in Recovery/count_density_manual.xlsx."),
    ("Abundance per ReferenceArea (decision)", "density", "manual",
     "Decided 'per reference area' in Recovery/count_density_manual.xlsx: density = Abundance / ReferenceArea (m2), or / referenceArea_m2 "
     "where the curator gives the area of the source."),
    ("Abundance left empty (decision)", "density", "manual", "Decided 'leave empty' in Recovery/count_density_manual.xlsx: not used."),
    ("SampledArea", "areaSampled", "direct",
     "CRITTERBASE SampledArea: 'Area actually sampled'. ReferenceArea is NOT written to areaSampled: it is the area Abundance is given per. "
     "Recovery takes it as the area sampled only where density x ReferenceArea gives whole animals, or where a source gives the area."),
    ("SumWet per m2", "biomass", "derived",
     "CRITTERBASE SumWet is on the basis of the record's quantity (CRITTERBASE's own PANGAEA exports: wet mass per taxon in the sample per "
     "sampled area; Abundance and SumWet share their basis in every dataset checked against its source, user decision 2026-12-09). Records "
     "with Abundance per m2: g/m2. Records without Count and Abundance: the decision of their dataset's Abundance group with the same "
     "ReferenceArea, else g if the dataset has Count records, else g/m2."),
    ("SumWet per ReferenceArea", "biomass", "derived", "As above, records with Abundance per reference area: g per ReferenceArea (or referenceArea_m2)."),
    ("SumWet in the sample", "biomass", "derived", "As above, records with Count: g in the sample."),
    ("SumWet unit (decision)", "biomass", "manual", "Unit typed in column sumWetUnit of Recovery/count_density_manual.xlsx."),
    ("SumWet left empty (decision)", "biomass", "manual", "sumWetUnit 'leave empty' in Recovery/count_density_manual.xlsx: not used."),
    ("SumWet per sample (CB_SUMWET_PER_SAMPLE)", "biomass", "derived",
     "Wet weight per sample, found by comparing with the source dataset: Macrobenthos Degen 2012 (0.25 m2 box corer) x4 equals the g/m**2 of "
     "https://doi.org/10.1594/PANGAEA.828342 in all 125 records: g. Bodur et al 2024 equals 'Wet mass [mg]' of "
     "https://doi.org/10.1594/PANGAEA.959134: mg. Silberberg 2025: https://doi.org/10.17632/6t5ks9rm4j.1: mg."),
    ("SumWet is wet weight", "biomassType", "direct", "CRITTERBASE SumWet is 'Biomass, wet mass' (glossary; its PANGAEA exports): wet."),
]


def to_number(series):
    text = series.astype("string").str.strip().str.replace(",", ".", regex=False)
    return pd.to_numeric(text, errors="coerce").astype("float64")


def basis_of(count, abundance):
    """'Abundance' (no Count), 'Count' or 'none' for each record."""
    return pd.Series(np.where(abundance.notna() & count.isna(), "Abundance", np.where(count.notna(), "Count", "none")), index=count.index)


def group_key(dataset_key, basis, reference_area):
    """Row key of the decisions: dataset | basis | ReferenceArea (rounded; -1.0 = none)."""
    return (dataset_key.astype("string").str.strip() + "|" + basis.astype("string") + "|"
            + to_number(reference_area).round(6).fillna(-1.0).astype("string"))


def read_decisions(path=None):
    """The curator's decisions, checked, with the group key as index."""
    path = Path(path) if path is not None else ROOT / DECISIONS
    columns = ["datasetKey", "basis", "referenceArea", "decision", "referenceArea_m2", "sumWetUnit", "note", "suggestion"]
    table = (pd.read_excel(path, sheet_name=SHEET, dtype={"datasetKey": "string"}) if path.exists() else pd.DataFrame(columns=columns))
    for column in columns:
        if column not in table:
            table[column] = np.nan
    for column in ["decision", "sumWetUnit"]:
        table[column] = table[column].astype("string").str.strip().str.lower()
    # 'density' (Abundance rows) = per m2: Abundance is a density, given as #/m**2 (glossary). 'count' (Count rows) and 'leave empty' on rows
    # without Abundance or Count change nothing: those records have no Abundance to read
    table["decision"] = table["decision"].replace({"density": "per m2"})
    bad = (table["decision"].notna() & ~table["decision"].isin(["per m2", "per reference area", "leave empty", "count"])
           | table["decision"].eq("count").fillna(False) & table["basis"].ne("Count")
           | table["decision"].isin(["per m2", "per reference area"]).fillna(False) & table["basis"].ne("Abundance")
           | table["sumWetUnit"].notna() & ~table["sumWetUnit"].str.fullmatch(SUMWET_UNITS).fillna(False))
    if bad.any():
        raise ValueError(f"Unknown decisions in {DECISIONS} ({SHEET}): {table.loc[bad, ['datasetKey', 'basis', 'referenceArea', 'decision', 'sumWetUnit']]}")
    # referenceArea_m2 (optional, 'per reference area' rows only): the area the values are really given per, where the CRITTERBASE
    # ReferenceArea does not fit the source (curator's decision; e.g. Silberberg 2025: ind per 10 cm2 = 0.001 m2, ReferenceArea 0.062832).
    # ReferenceArea itself stays the row key.
    table["referenceArea_m2"] = pd.to_numeric(table["referenceArea_m2"], errors="coerce")
    bad = table["referenceArea_m2"].notna() & (table["referenceArea_m2"].le(0) | table["decision"].ne("per reference area").fillna(True))
    if bad.any():
        raise ValueError(f"referenceArea_m2 in {DECISIONS} ({SHEET}) needs decision 'per reference area' and a value > 0: "
                         f"{table.loc[bad, ['datasetKey', 'referenceArea', 'decision', 'referenceArea_m2']]}")
    table["key"] = group_key(table["datasetKey"], table["basis"], table["referenceArea"])
    return table.drop_duplicates("key").set_index("key")


def undecided(records, decisions):
    """What is missing for these records (columns datasetKey, Count, Abundance, ReferenceArea), as text; empty = nothing. A group with Abundance
    needs a row, and a decision when its suggestion starts with 'check'."""
    basis = basis_of(to_number(records["Count"]), to_number(records["Abundance"]))
    needed = set(group_key(records["datasetKey"], basis, records["ReferenceArea"])[basis.eq("Abundance")].dropna())
    absent = sorted(needed - set(decisions.index))
    check = decisions["suggestion"].astype("string").str.startswith("check").fillna(False) & decisions["decision"].isna()
    open_rows = sorted(needed & set(decisions.index[check]))
    if not absent and not open_rows:
        return ""
    return (f"CRITTERBASE Abundance groups (dataset | basis | ReferenceArea) not in {DECISIONS}: {absent[:10]} ({len(absent)}); marked 'check' "
            f"without a decision: {open_rows[:10]} ({len(open_rows)}).")


def quantities(records, decisions):
    """The quantities of CRITTERBASE records, by the decisions; same index as records.

    records: columns datasetKey, year, Count, Abundance, SampledArea, ReferenceArea, SumWet.
    Returns the BENTH-MARC columns (individualCount, density, densityUnit, areaSampled, areaSampledUnit, biomass, biomassUnit, biomassType), the
    rule behind each (countRule, densityRule, areaRule, biomassRule; names in RULES) and what the group's decision was (key, basis, decision,
    referenceArea, referenceArea_m2 = the curator's own area)."""
    count, abundance, reference = (to_number(records[c]) for c in ["Count", "Abundance", "ReferenceArea"])
    sampled, sumwet = to_number(records["SampledArea"]), to_number(records["SumWet"])
    basis = basis_of(count, abundance)
    key = group_key(records["datasetKey"], basis, reference)
    decision = key.map(decisions["decision"]).astype("string").fillna("per m2")
    own_area = key.map(decisions["referenceArea_m2"]).astype("float64")
    text = lambda: pd.Series(pd.NA, index=records.index, dtype="string")  # noqa: E731
    out = pd.DataFrame({"key": key, "basis": basis, "decision": decision, "referenceArea": reference, "referenceArea_m2": own_area})

    out["individualCount"] = count
    out["countRule"] = text().mask(count.notna(), "Count")

    # density
    per_area = own_area.fillna(reference)
    with_abundance = basis.eq("Abundance")
    by_area = with_abundance & decision.eq("per reference area").to_numpy(bool)
    no_area = by_area & ~per_area.gt(0)
    if no_area.any():
        raise ValueError(f"{DECISIONS} ({SHEET}): 'per reference area' needs a ReferenceArea or referenceArea_m2: {sorted(set(key[no_area]))[:10]}")
    by_m2 = with_abundance & decision.eq("per m2").to_numpy(bool)
    out["density"] = abundance.where(by_m2).fillna((abundance / per_area).where(by_area))
    out["densityUnit"] = text().mask(out["density"].notna(), DENSITY_UNIT)
    out["densityRule"] = (text().mask(by_m2, "Abundance per m2").mask(by_area, "Abundance per ReferenceArea (decision)")
                          .mask(with_abundance & ~by_m2 & ~by_area, "Abundance left empty (decision)"))

    # area actually sampled
    out["areaSampled"] = sampled
    out["areaSampledUnit"] = text().mask(sampled.notna(), "m2")
    out["areaRule"] = text().mask(sampled.notna(), "SampledArea")

    # biomass: the unit follows the basis of the record's quantity (RULES)
    abundance_group = group_key(records["datasetKey"], pd.Series("Abundance", index=records.index), reference)
    group_decision = abundance_group.map(decisions["decision"]).astype("string")
    group_area = per_area.where(own_area.notna()).fillna(abundance_group.map(decisions["referenceArea_m2"]).astype("float64")).fillna(reference)
    per_group_area = ("g/" + group_area.round(6).map(lambda a: f"{a:g}", na_action="ignore").astype("string") + " m2").astype("string")
    none = basis.eq("none")
    count_per_m2 = pd.Series(False, index=records.index)
    for dataset, (year, _, _) in CB_COUNT_PER_M2.items():
        rows = records["datasetKey"].eq(dataset).fillna(False).to_numpy(bool) & count.notna()
        count_per_m2 |= rows & (to_number(records["year"]).eq(year) if year is not None else True)
    has_count = set(records.loc[count.notna(), "datasetKey"].dropna())
    in_sample = (basis.eq("Count") & ~count_per_m2
                 | none & group_decision.isna().to_numpy(bool) & records["datasetKey"].isin(has_count).fillna(False).to_numpy(bool))
    by_group_area = reference.gt(0) & (by_area | none & group_decision.eq("per reference area").fillna(False).to_numpy(bool))
    unit = pd.Series("g/m2", index=records.index, dtype="string").mask(in_sample, "g").mask(by_group_area, per_group_area)
    rule = (pd.Series("SumWet per m2", index=records.index, dtype="string").mask(in_sample, "SumWet in the sample")
            .mask(by_group_area, "SumWet per ReferenceArea"))
    typed = key.map(decisions["sumWetUnit"]).astype("string")
    unit, rule = unit.mask(typed.notna(), typed), rule.mask(typed.notna(), "SumWet unit (decision)")
    not_used = typed.eq("leave empty").fillna(False).to_numpy(bool)
    rule = rule.mask(not_used, "SumWet left empty (decision)")
    for dataset, (year, sample_unit) in CB_SUMWET_PER_SAMPLE.items():
        rows = records["datasetKey"].eq(dataset).fillna(False).to_numpy(bool) & sumwet.notna() & ~not_used
        if year is not None:
            rows &= to_number(records["year"]).eq(year)
        unit, rule = unit.mask(rows, sample_unit), rule.mask(rows, "SumWet per sample (CB_SUMWET_PER_SAMPLE)")
    out["biomass"] = sumwet.mask(not_used)
    out["biomassUnit"] = unit.where(out["biomass"].notna())
    out["biomassType"] = text().mask(out["biomass"].notna(), "wet")
    out["biomassRule"] = rule.where(sumwet.notna())
    return out


def settings_without_records(records):
    """Datasets in CB_COUNT_PER_M2 and CB_SUMWET_PER_SAMPLE that are in the records, but without a record the setting applies to (the setting
    or the export changed), as text."""
    found = []
    for name, settings, column in [("CB_COUNT_PER_M2", CB_COUNT_PER_M2, "Count"), ("CB_SUMWET_PER_SAMPLE", CB_SUMWET_PER_SAMPLE, "SumWet")]:
        for dataset, (year, *_) in settings.items():
            rows = records["datasetKey"].eq(dataset).fillna(False).to_numpy(bool)
            hit = rows & records[column].notna() & (to_number(records["year"]).eq(year) if year is not None else True)
            if rows.any() and not hit.any():
                found.append(f"{name}: {dataset} is in the data but no record matches: check the setting")
    return found


def sources_table(result, records):
    """One row per rule: records and datasets it filled, confidence and what it rests on."""
    found = {}
    for column in ["countRule", "densityRule", "areaRule", "biomassRule"]:
        for rule, rows in result[column].dropna().groupby(result[column]):
            found[rule] = (len(rows), records.loc[rows.index, "datasetKey"].nunique())
    wet = result["biomassType"].notna()
    found["SumWet is wet weight"] = (int(wet.sum()), records.loc[wet, "datasetKey"].nunique())
    unknown = sorted(set(found) - {rule for rule, *_ in RULES})
    if unknown:
        raise ValueError(f"RULES has no entry for {unknown}")
    return pd.DataFrame([(rule, column, *found.get(rule, (0, 0)), confidence, why) for rule, column, confidence, why in RULES],
                        columns=["rule", "column", "records", "datasets", "confidence", "assumption"])


def groups_table(result, records):
    """One row per dataset, basis and ReferenceArea: the decision and the units written."""
    table = pd.DataFrame({"datasetKey": records["datasetKey"], "basis": result["basis"], "referenceArea": result["referenceArea"],
                          "decision": result["decision"].where(result["basis"].eq("Abundance")), "referenceArea_m2": result["referenceArea_m2"],
                          "densityRule": result["densityRule"], "biomassRule": result["biomassRule"], "biomassUnit": result["biomassUnit"]})
    return table.groupby(list(table.columns), dropna=False).size().rename("records").reset_index().sort_values("records", ascending=False)
