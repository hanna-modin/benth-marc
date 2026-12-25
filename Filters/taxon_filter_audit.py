"""Audit of the taxonomic filter: estimated false-inclusion and false-exclusion rates (reviewer question, 2026-12-23).

Not a pipeline step: the pipeline does not read it and it removes nothing. Manuscript/manuscript_figures.ipynb reads the results.

The taxon filter check (Filters/taxon_filter_check.py, step 12) gives for every taxon of the merged data, and for the taxa left
out at the OBIS harvest, what the filter does with it and what WoRMS says (benthic / no information / a reason to remove:
pelagic, not marine, parasitic, extinct). Agreement with WoRMS is not a measure of error: WoRMS attributes are incomplete and
often inherited from a higher taxon, and part of the filter was built from them. Every taxon where the two disagree has been
decided by the curator (Filters/taxon_filter_manual.xlsx, Validate_nomenclature/validated_nomenclature_manual.xlsx): those
groups count as reviewed, with no error. A disagreement without such a decision is audited (the whole group).

The audit: taxa drawn at random from the other groups, which the curator classifies WITHOUT seeing what the filter does with them.
  group                                    records counted in          drawn (GROUPS below)
  kept, WoRMS says benthic                 the final file              random taxa + random records
  kept, WoRMS gives no information         the final file              idem
  removed, WoRMS gives a reason to remove  the merged data (step 9)    idem
  removed, WoRMS gives no information      the merged data             idem
  left out at the OBIS harvest             the raw OBIS download       idem (those WoRMS calls benthic: reviewed)
Random taxa: a simple random sample; the share of wrongly placed taxa estimates the share of TAXA. Random records: records drawn
at random with replacement, so a taxon comes up in proportion to its records; the share of draws whose taxon is wrongly placed
estimates the share of RECORDS. A group with no more taxa than its sample size is audited whole (exact rates).
Taxa left out at the GBIF harvest cannot be audited: GBIF leaves them out of the download (only their numbers are known).

File Filters/taxon_filter_audit_manual.xlsx (yours; a rebuild only appends rows and never changes your columns):
  sheet audit   one row per taxon, in random order; you fill in verdict, reason, source, note
  sheet readme  what to do
  sheet sample  (hidden) the draw, with group and outcome per taxon: do not unhide it before the audit is done
verdict: keep (belongs in BENTH-MARC), remove (does not; reason says why), mixed (the name covers benthic and non-benthic
  animals, e.g. Copepoda, so only the sample could tell), unclear (not enough information)
Rates: mixed and unclear count as right for the lower value and as wrong for the upper value. 95 % interval: Jeffreys intervals
per group, combined by simulation (from the lower value's 2.5 % to the upper value's 97.5 %).
False inclusion = share of the final file (records / taxa) that should not be there. False exclusion = records (taxa) removed
by the filter in error, as a share of all benthic records (taxa) of the merged data. Harvest = share of the records (taxa) left
out at the OBIS harvest that should have been kept.

Usage (repo root):
  python Filters/taxon_filter_audit.py build [--redraw] [--out FOLDER]   draw the sample (once) and write or update the audit file
  --redraw  draw again from the current groups and sizes: with the same groups, a larger size keeps all earlier draws
  python Filters/taxon_filter_audit.py rates [--out FOLDER]              progress and estimated rates
  --out  folder for the audit file instead of Filters/ (tests)
"""
import argparse
import sys
import zlib
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "Filters"))
from taxon_filter_check import taxon_name  # noqa: E402  one rule for names that WoRMS does not give as accepted
CHECK_LOG = ROOT / "Filters" / "logs" / "taxon_filter_check.xlsx"
FINAL = ROOT / "Final" / "merged_all_final.parquet"
MERGED = ROOT / "All_data" / "merged_all.parquet"
OBIS_RAW = [ROOT / "OBIS" / f"occurrences_{side}.parquet" for side in ("west", "east")]
REVIEW = ROOT / "Filters" / "taxon_filter_manual.xlsx"
NOMENCLATURE = ROOT / "Validate_nomenclature" / "validated_nomenclature_manual.xlsx"
WORMS_CACHES = [ROOT / "Filters" / "taxon_filter_worms_records.csv", ROOT / "Filters" / "accepted_taxa_worms_cache.csv"]
AUDIT_NAME = "taxon_filter_audit_manual.xlsx"
WORMS_LINK = "https://www.marinespecies.org/aphia.php?p=taxdetails&id={}"

SEED = 20261223  # fixed: the same inputs give the same sample
SIMULATIONS = 20000
BENTHIC, NO_INFO = "benthic", "no information"
KEPT, REMOVED, HARVEST = "kept", "removed", "left out at the OBIS harvest"
NOT_IN_FINAL = "kept_not_in_final"  # kept by the filter, no record in the final file: not a group, only in the merge totals
# group: (label, outcome, records counted in, random taxa, random records); 0, 0 = disagreement with WoRMS, reviewed by the curator
GROUPS = {
    # 150 records (user 2026-12-25): this group holds 97 % of the final records; no error in 150 -> false inclusion below 1.7 %
    "kept_benthic": ("kept, WoRMS says benthic", KEPT, "final file", 60, 150),
    "kept_no_info": ("kept, WoRMS gives no habitat information", KEPT, "final file", 80, 80),
    "kept_worms_remove": ("kept, WoRMS gives a reason to remove", KEPT, "final file", 0, 0),
    "removed_worms_agrees": ("removed, WoRMS gives a reason to remove", REMOVED, "merged data", 40, 40),
    "removed_no_info": ("removed, WoRMS gives no habitat information", REMOVED, "merged data", 30, 30),
    "removed_worms_benthic": ("removed, WoRMS says benthic", REMOVED, "merged data", 0, 0),
    "harvest_worms_agrees": ("left out at the OBIS harvest, WoRMS gives a reason to remove or no information", HARVEST,
                             "raw OBIS download", 30, 30),
    "harvest_worms_benthic": ("left out at the OBIS harvest, WoRMS says benthic", HARVEST, "raw OBIS download", 0, 0),
}
VERDICTS = ["keep", "remove", "mixed", "unclear"]
REASONS = ["pelagic (plankton or nekton)", "sea-ice fauna", "freshwater or land", "parasite", "extinct or fossil", "vertebrate",
           "not a metazoan", "other (see note)"]
INFO = ["no", "AphiaID", "name", "rank", "phylum", "class", "order", "family", "WoRMS"]
YOURS = ["verdict", "reason", "source", "note"]
SAMPLE_COLUMNS = ["group", "design", "draw", "AphiaID", "name", "outcome", "records", "drawn", "seed"]


# ---------------------------------------------------------------- groups
def _reviewed_ids(check):
    """Accepted AphiaIDs that the curator decided: review of the filter check, curator rows of the nomenclature file, kept by decision."""
    ids = set()
    if REVIEW.exists():
        for sheet in ("review", "solved"):
            table = pd.read_excel(REVIEW, sheet_name=sheet)
            table = table[table["problem"].astype("string").str[0].isin(["2", "3", "4"]).fillna(False).astype(bool)]
            ids |= set(pd.to_numeric(table["AphiaID"], errors="coerce").dropna().astype(int))
    # as in the check: decided_by = curator (decided singly), or removed by the curator (also before 2026-12-17); the old
    # "keep" rows of before 2026-12-17 were not decided singly and do not count
    names = pd.read_excel(NOMENCLATURE)
    by = names["decided_by"].astype("string")
    single = by.eq("curator") | (by.str.startswith("curator") & names["decision"].astype("string").str.lower().eq("remove"))
    curator = names[single.fillna(False).astype(bool)]
    for column in ("AphiaID", "valid_AphiaID"):
        if column in curator:
            ids |= set(pd.to_numeric(curator[column], errors="coerce").dropna().astype(int))
    ids |= set(check.loc[check["kept_by_decision"].notna(), "AphiaID"].astype(int))
    return ids


def taxon_groups(check_log=CHECK_LOG, final=FINAL):
    """One row per taxon and group: AphiaID, name, rank, phylum, class, group, outcome, worms_verdict, records (where the group's
    records are counted), records_merge (kept and removed taxa), reviewed."""
    check = pd.read_excel(check_log, sheet_name="taxa_in_data")
    check["AphiaID"] = pd.to_numeric(check["AphiaID"]).astype(int)
    reviewed = _reviewed_ids(check)
    counts = pd.read_parquet(final, columns=["acceptedAphiaID"])["acceptedAphiaID"]
    counts = pd.to_numeric(counts, errors="coerce").dropna().astype(int).value_counts()
    missing = set(counts.index) - set(check["AphiaID"])
    if missing:
        print(f"Warning: {len(missing)} taxa of the final file are not in {check_log.name} (another run?); they are left out")

    kept = check["removed_by"].isna()
    verdict = check["worms_verdict"].fillna(NO_INFO)
    group = np.select(
        [kept & verdict.eq(BENTHIC), kept & verdict.eq(NO_INFO), kept, ~kept & verdict.eq(BENTHIC), ~kept & verdict.eq(NO_INFO)],
        ["kept_benthic", "kept_no_info", "kept_worms_remove", "removed_worms_benthic", "removed_no_info"], "removed_worms_agrees")
    data = check.assign(group=group, outcome=np.where(kept, KEPT, REMOVED), worms_verdict=verdict, records_merge=check["records"])
    data["records"] = np.where(kept, data["AphiaID"].map(counts).fillna(0), data["records_merge"]).astype(int)
    # kept at the merge, but no record left in the final file (removed later, e.g. as duplicates): counts only at the merge
    data.loc[kept & data["records"].eq(0), "group"] = NOT_IN_FINAL

    harvest = pd.read_excel(check_log, sheet_name="taxa_excluded_obis")
    harvest["AphiaID"] = pd.to_numeric(harvest["AphiaID"]).astype(int)
    hverdict = harvest["worms_verdict"].fillna(NO_INFO)
    harvest = harvest.assign(group=np.where(hverdict.eq(BENTHIC), "harvest_worms_benthic", "harvest_worms_agrees"),
                             outcome=HARVEST, worms_verdict=hverdict, records_merge=np.nan)
    columns = ["AphiaID", "name", "rank", "phylum", "class", "group", "outcome", "worms_verdict", "records", "records_merge"]
    table = pd.concat([data[columns], harvest[columns]], ignore_index=True)
    table["records"] = pd.to_numeric(table["records"]).astype(int)
    table["reviewed"] = table["AphiaID"].isin(reviewed)
    return _fill_names(table)


def _fill_names(table):
    """Names that the check log left blank (logs written before 2026-12-25, when the check used WoRMS's valid_name only):
    the check's own rule (taxon_name), from the WoRMS records cached by the filter steps, else the name in the data."""
    blank = table["name"].isna()
    if not blank.any():
        return table
    ids = set(table.loc[blank, "AphiaID"].astype(int))
    records = {}
    cache = ROOT / "Filters" / "taxon_filter_worms_records.csv"
    if cache.exists():
        worms = pd.read_csv(cache, dtype="string")
        worms["key"] = pd.to_numeric(worms["key"], errors="coerce")
        records = {int(r["key"]): r for r in worms[worms["key"].isin(ids)].to_dict("records")}
    names = pd.read_excel(NOMENCLATURE)
    for r in names[pd.to_numeric(names["AphiaID"], errors="coerce").isin(ids)].to_dict("records"):
        records.setdefault(int(r["AphiaID"]), r)
    in_data = {}
    for path, column in [(MERGED, "verbatimScientificName"), *[(p, "scientificName") for p in OBIS_RAW]]:
        if path.exists():
            part = pd.read_parquet(path, columns=["aphiaID", column]).dropna()
            part = part[pd.to_numeric(part["aphiaID"], errors="coerce").isin(ids)].drop_duplicates("aphiaID")
            for aphia, name in part.itertuples(index=False):
                in_data.setdefault(int(aphia), name)
    table.loc[blank, "name"] = [taxon_name(records.get(i, {}), in_data.get(i)) or f"AphiaID {i} (no name)"
                                for i in table.loc[blank, "AphiaID"].astype(int)]
    return table


def comparison(check_log=CHECK_LOG, final=FINAL):
    """The filter compared with WoRMS, for the manuscript: numbers by group (dict of plain numbers) and the table by group."""
    table = taxon_groups(check_log, final)
    by_group = table.groupby("group").agg(taxa=("AphiaID", "size"), records=("records", "sum"),
                                          reviewed_taxa=("reviewed", "sum")).reindex(GROUPS).fillna(0).astype(int)
    disagreement = [g for g, v in GROUPS.items() if v[3] == 0]
    by_group["reviewed_taxa"] = by_group["reviewed_taxa"].astype("Int64").where(by_group.index.isin(disagreement))  # else not asked
    by_group.insert(0, "label", [GROUPS[g][0] for g in by_group.index])
    by_group.insert(1, "records counted in", [GROUPS[g][2] for g in by_group.index])
    in_final = table["outcome"].eq(KEPT) & table["group"].ne(NOT_IN_FINAL)
    final_records = int(table.loc[in_final, "records"].sum())
    final_taxa = int(in_final.sum())
    merge = table[table["outcome"].isin([KEPT, REMOVED])]
    benthic_merge = int(merge.loc[merge["worms_verdict"].eq(BENTHIC), "records_merge"].sum())
    harvest_sheet = pd.read_excel(check_log, sheet_name="harvest")
    g = by_group
    numbers = {
        "final_records": final_records,
        "final_taxa": final_taxa,
        "kept_benthic_records_pct": 100 * g.at["kept_benthic", "records"] / final_records,
        "kept_benthic_taxa": g.at["kept_benthic", "taxa"],
        "kept_no_info_records": g.at["kept_no_info", "records"],
        "kept_no_info_records_pct": 100 * g.at["kept_no_info", "records"] / final_records,
        "kept_no_info_taxa": g.at["kept_no_info", "taxa"],
        "kept_worms_remove_records": g.at["kept_worms_remove", "records"],
        "kept_worms_remove_records_pct": 100 * g.at["kept_worms_remove", "records"] / final_records,
        "kept_worms_remove_taxa": g.at["kept_worms_remove", "taxa"],
        "merge_records": int(merge["records_merge"].sum()),
        "merge_taxa": len(merge),
        "removed_records": int(merge.loc[merge["outcome"].eq(REMOVED), "records_merge"].sum()),
        "removed_taxa": int(merge["outcome"].eq(REMOVED).sum()),
        "removed_worms_benthic_records": g.at["removed_worms_benthic", "records"],
        "removed_worms_benthic_taxa": g.at["removed_worms_benthic", "taxa"],
        "removed_worms_benthic_pct_of_benthic": 100 * g.at["removed_worms_benthic", "records"] / benthic_merge,
        "removed_no_info_records": g.at["removed_no_info", "records"],
        "removed_no_info_taxa": g.at["removed_no_info", "taxa"],
        "harvest_obis_records": int(g.loc[["harvest_worms_agrees", "harvest_worms_benthic"], "records"].sum()),
        "harvest_obis_taxa": int(g.loc[["harvest_worms_agrees", "harvest_worms_benthic"], "taxa"].sum()),
        "harvest_obis_worms_benthic_records": g.at["harvest_worms_benthic", "records"],
        "harvest_obis_worms_benthic_taxa": g.at["harvest_worms_benthic", "taxa"],
        "harvest_gbif_records_n62": int(harvest_sheet.loc[harvest_sheet["harvest"].eq("GBIF"), "records_left_out"].sum()),
        "disagreements_taxa": int(g.loc[[k for k, v in GROUPS.items() if v[3] == 0], "taxa"].sum()),
        "disagreements_reviewed_taxa": int(g.loc[[k for k, v in GROUPS.items() if v[3] == 0], "reviewed_taxa"].sum()),
    }
    numbers = {k: (float(v) if isinstance(v, (float, np.floating)) else int(v)) for k, v in numbers.items()}
    return numbers, by_group


# ---------------------------------------------------------------- sample and audit file
def _stream(seed, group, kind):
    """Own random stream per group and kind of draw: changing one sample size changes no other draw."""
    return np.random.default_rng([seed, zlib.crc32(group.encode()), kind])


def draw(table, seed=SEED):
    """The sample: per group random taxa and random records, the whole group when it is small, unreviewed disagreements whole.
    Random taxa = the first n of a fixed random order of the group, random records = the first n of a fixed random sequence,
    so a larger sample size keeps every earlier draw and only adds new ones (as long as the group's taxa stay the same)."""
    rows = []
    for group, (_, outcome, _, n_taxa, n_records) in GROUPS.items():
        members = table[table["group"].eq(group)].sort_values("AphiaID").reset_index(drop=True)
        if n_taxa == 0:  # disagreement with WoRMS: only those without a curator decision are audited
            members = members[~members["reviewed"]]
            picks = [("whole group", i) for i in range(len(members))]
        elif len(members) <= n_taxa:
            picks = [("whole group", i) for i in range(len(members))]
        else:
            taxa = _stream(seed, group, 0).permutation(len(members))[:n_taxa]
            weights = members["records"].to_numpy(float)
            records = _stream(seed, group, 1).choice(len(members), size=n_records, replace=True, p=weights / weights.sum())
            picks = [("random taxa", i) for i in taxa] + [("random records", i) for i in records]
        counter = {}
        for design, i in picks:
            number = counter[design] = counter.get(design, 0) + 1  # numbered per kind of draw: a larger size only adds
            m = members.iloc[i]
            rows.append([group, design, number, int(m["AphiaID"]), m["name"], outcome, int(m["records"]), date.today().isoformat(), seed])
    return pd.DataFrame(rows, columns=SAMPLE_COLUMNS)


def _classification(ids):
    """order and family per AphiaID, a help for the auditor: from the merged data and the raw OBIS download, else the WoRMS
    caches of the filter steps; empty when none has it."""
    parts = []
    sources = [(FINAL, "acceptedAphiaID"), (MERGED, "acceptedAphiaID"), (MERGED, "aphiaID"), *[(p, "aphiaID") for p in OBIS_RAW]]
    for path, key in sources:
        if path.exists():
            part = pd.read_parquet(path, columns=[key, "order", "family"]).rename(columns={key: "AphiaID"})
            part["AphiaID"] = pd.to_numeric(part["AphiaID"], errors="coerce")
            part = part[part["AphiaID"].isin(ids)].dropna(subset=["order", "family"], how="all")
            parts.append(part.drop_duplicates("AphiaID").astype({"order": "string", "family": "string"}))
    for path in WORMS_CACHES:
        if path.exists():
            cache = pd.read_csv(path, dtype="string")
            key = "key" if "key" in cache else "AphiaID"
            parts.append(cache[[key, "order", "family"]].rename(columns={key: "AphiaID"}))
    if not parts:
        return pd.DataFrame({"AphiaID": list(ids), "order": pd.NA, "family": pd.NA})
    cache = pd.concat(parts).dropna(subset=["AphiaID"])
    cache["AphiaID"] = pd.to_numeric(cache["AphiaID"], errors="coerce")
    cache = cache.dropna(subset=["AphiaID"]).drop_duplicates("AphiaID")
    cache["AphiaID"] = cache["AphiaID"].astype(int)
    return cache[cache["AphiaID"].isin(ids)]


def _readme(sample):
    sizes = "; ".join(f"{GROUPS[g][0]}: {v[3]} taxa + {v[4]} records" for g, v in GROUPS.items() if v[3])
    counts = sample.groupby("group")["AphiaID"].nunique()
    return [
        ("What", "Blind audit of the taxonomic filter, to estimate false-inclusion and false-exclusion rates (reviewer question, "
                 "2026-12-23). Script: Filters/taxon_filter_audit.py (its header explains the design). Not a pipeline step."),
        ("Your task", "For each row of sheet audit, decide whether the taxon belongs in BENTH-MARC, from WoRMS (link) and the "
                      "literature. Do NOT look up what the filter does with it (filter lists, check tables, data files) "
                      "until the audit is done, and do not unhide sheet sample: the rows mix kept, removed and excluded taxa. "
                      "Work from the top: the rows are in random order, so if you stop early the rows done are still a random "
                      "sample (the intervals are only wider)."),
        ("keep", "The taxon belongs in BENTH-MARC: an extant invertebrate metazoan of marine or brackish water that lives on or in "
                 "the sea floor, as adult or in the stage usually sampled (benthic; benthopelagic counts as benthic)."),
        ("remove", "It does not belong: give the reason (list, or other + note): pelagic, sea-ice fauna, freshwater or land, "
                   "parasite (removed by decision), extinct or fossil, vertebrate, not a metazoan (e.g. Foraminifera, algae: "
                   "BENTH-MARC holds metazoans only, user 2026-12-25)."),
        ("mixed", "The name covers benthic and non-benthic animals (e.g. Copepoda, Hydrozoa): only the sample could tell."),
        ("unclear", "Not enough information to decide. Say why in note."),
        ("source", "Where the verdict comes from: WoRMS (with what it says), a paper (DOI), a handbook. One per row."),
        ("Rates", "python Filters/taxon_filter_audit.py rates (or run Manuscript/manuscript_figures.ipynb). Mixed and unclear "
                  "count as right for the lower value and as wrong for the upper value."),
        ("Sample", f"Drawn {sample['drawn'].iloc[0] if len(sample) else ''} with seed {SEED}: {sizes}. Disagreements with WoRMS "
                   "that the curator already decided are not audited again (they count as reviewed). Taxa per group in this "
                   "file: " + ", ".join(f"{g} {n}" for g, n in counts.items()) + ". A taxon can come up in more than one group: "
                   "it has one row here."),
        ("Rebuild", "python Filters/taxon_filter_audit.py build: appends taxa that are new in the sample, never changes the columns "
                    "verdict, reason, source, note. To audit more: raise the numbers in GROUPS of the script and run build --redraw. "
                    "Each group and kind of draw has its own random stream and the taxa come in a fixed random order, so the "
                    "draws so far stay and only new taxa are added at the bottom (also in random order). After a new "
                    "pipeline run the groups change: --redraw then draws partly other taxa (your verdicts stay, per AphiaID)."),
    ]


def _write_sheet_rows(sheet, header, rows):
    sheet.delete_rows(1, sheet.max_row)
    sheet.append(header)
    for row in rows:
        sheet.append(row)
    for cell in sheet[1]:
        cell.font = Font(bold=True)


def build(folder, redraw=False):
    path = folder / AUDIT_NAME
    table = taxon_groups()
    book = load_workbook(path) if path.exists() else None
    sample = None
    if book is not None and "sample" in book.sheetnames and not redraw:
        sample = pd.read_excel(path, sheet_name="sample")
    if sample is None:
        sample = draw(table)
        print(f"Sample drawn: {len(sample)} draws, {sample['AphiaID'].nunique()} taxa")
    ids = list(dict.fromkeys(sample["AphiaID"].astype(int)))

    if book is None:
        book = Workbook()
        sheet = book.active
        sheet.title = "audit"
        sheet.append(INFO + YOURS)
        for cell in sheet[1]:
            cell.font = Font(bold=True)
        sheet.freeze_panes = "C2"
        for letter, width in zip("ABCDEFGHIJKLM", [6, 10, 34, 11, 15, 16, 18, 20, 9, 10, 26, 40, 40]):
            sheet.column_dimensions[letter].width = width
        for cell in sheet[1][len(INFO):]:
            cell.fill = PatternFill("solid", fgColor="FFF2CC")
    sheet = book["audit"]
    header = [cell.value for cell in sheet[1]]
    missing = [c for c in INFO + YOURS if c not in header]
    if missing:
        raise SystemExit(f"Error: {path.name}, sheet audit: columns missing: {missing}")
    at = {c: header.index(c) + 1 for c in INFO + YOURS}
    known = {int(r[at["AphiaID"] - 1]) for r in sheet.iter_rows(min_row=2, values_only=True) if r[at["AphiaID"] - 1] is not None}
    numbers = [r[at["no"] - 1] for r in sheet.iter_rows(min_row=2, values_only=True) if isinstance(r[at["no"] - 1], int)]
    new = [i for i in ids if i not in known]
    order = np.random.default_rng(SEED + 1).permutation(len(new))
    info = table.drop_duplicates("AphiaID").set_index("AphiaID")
    cls = _classification(new).set_index("AphiaID")
    next_no = max(numbers, default=0) + 1
    for k, position in enumerate(order):
        aphia = new[position]
        row = sheet.max_row + 1
        values = {"no": next_no + k, "AphiaID": aphia, "name": info.at[aphia, "name"], "rank": info.at[aphia, "rank"],
                  "phylum": info.at[aphia, "phylum"], "class": info.at[aphia, "class"],
                  "order": cls.at[aphia, "order"] if aphia in cls.index else None,
                  "family": cls.at[aphia, "family"] if aphia in cls.index else None}
        for column, value in values.items():
            sheet.cell(row, at[column], None if pd.isna(value) else value)
        link = sheet.cell(row, at["WoRMS"], "WoRMS")
        link.hyperlink = WORMS_LINK.format(aphia)
        link.font = Font(color="0563C1", underline="single")
    last = max(sheet.max_row, 2)
    sheet.data_validations.dataValidation = []
    verdicts = DataValidation(type="list", formula1='"' + ",".join(VERDICTS) + '"', allow_blank=True)
    verdicts.add(f"{sheet.cell(2, at['verdict']).coordinate}:{sheet.cell(last + 500, at['verdict']).coordinate}")
    reasons = DataValidation(type="list", formula1='"' + ",".join(REASONS) + '"', allow_blank=True, showErrorMessage=False)
    reasons.add(f"{sheet.cell(2, at['reason']).coordinate}:{sheet.cell(last + 500, at['reason']).coordinate}")
    sheet.data_validations.append(verdicts)
    sheet.data_validations.append(reasons)
    sheet.auto_filter.ref = f"A1:{sheet.cell(sheet.max_row, sheet.max_column).coordinate}"

    readme = book["readme"] if "readme" in book.sheetnames else book.create_sheet("readme")
    _write_sheet_rows(readme, ["topic", "text"], _readme(sample))
    readme.column_dimensions["A"].width = 12
    readme.column_dimensions["B"].width = 150
    for row in readme.iter_rows(min_row=2):
        row[1].alignment = Alignment(wrap_text=True, vertical="top")
    hidden = book["sample"] if "sample" in book.sheetnames else book.create_sheet("sample")
    _write_sheet_rows(hidden, SAMPLE_COLUMNS, sample[SAMPLE_COLUMNS].itertuples(index=False, name=None))
    hidden.sheet_state = "hidden"
    book.active = book.sheetnames.index("audit")
    try:
        book.save(path)
    except PermissionError:
        raise SystemExit(f"Error: {path} is open in Excel: close it and run again") from None
    print(f"{path}: {len(new)} taxa added, {len(known)} were there")
    return path


# ---------------------------------------------------------------- rates
def _wrong(outcome, verdict):
    """1 = the filter put the taxon on the wrong side, 0 = right, 'doubt' = mixed / unclear, None = no verdict yet."""
    if pd.isna(verdict):
        return None
    if verdict in ("mixed", "unclear"):
        return "doubt"
    return int((outcome == KEPT and verdict == "remove") or (outcome != KEPT and verdict == "keep"))


def _percentile(values, q):
    """Percentile of the simulations; NaN while a group has no verdict yet."""
    values = np.broadcast_to(values, (SIMULATIONS,))
    return float("nan") if np.isnan(values).all() else float(np.nanpercentile(values, q))


def audited_rates(path, table=None, seed=SEED):
    """Per group and overall estimates from the audit file. Returns (by_group, overall, progress)."""
    table = taxon_groups() if table is None else table
    sample = pd.read_excel(path, sheet_name="sample")
    audit = pd.read_excel(path, sheet_name="audit")
    audit["verdict"] = audit["verdict"].astype("string").str.strip().str.lower()
    bad = sorted(set(audit["verdict"].dropna()) - set(VERDICTS))
    if bad:
        raise SystemExit(f"Error: {path.name}: verdict holds {bad}; use {VERDICTS}")
    verdict = dict(zip(pd.to_numeric(audit["AphiaID"]).astype(int), audit["verdict"]))
    sample["result"] = [_wrong(o, verdict.get(int(a))) for o, a in zip(sample["outcome"], sample["AphiaID"])]
    to_do = sample.loc[sample["result"].isna(), "AphiaID"].nunique()
    progress = {"taxa": int(sample["AphiaID"].nunique()), "to_do": int(to_do)}

    size = table.groupby("group").agg(taxa=("AphiaID", "size"), records=("records", "sum")).reindex(GROUPS).fillna(0)
    rng = np.random.default_rng(seed)
    rows, sims = [], {}
    for group, (label, outcome, where, n_taxa, _) in GROUPS.items():
        part = sample[sample["group"].eq(group) & sample["result"].notna()]
        row = {"group": group, "label": label, "records counted in": where, "taxa": int(size.at[group, "taxa"]),
               "records": int(size.at[group, "records"])}
        estimate = {}
        for unit, design in (("taxa", "random taxa"), ("records", "random records")):
            whole = part[part["design"].eq("whole group")]
            drawn = part[part["design"].eq(design)]
            if n_taxa == 0 and whole.empty:  # all reviewed by the curator
                low = high = np.zeros(SIMULATIONS)
                n = errors = doubts = 0
                how = "reviewed"
            elif not whole.empty or n_taxa == 0:  # whole group audited: exact
                weight = whole["records"].to_numpy(float) if unit == "records" else np.ones(len(whole))
                err = whole["result"].eq(1).to_numpy()
                doubt = whole["result"].eq("doubt").to_numpy()
                if n_taxa == 0:  # unreviewed disagreements are part of a reviewed group
                    total = size.at[group, unit]
                else:
                    total = weight.sum()
                low = np.full(SIMULATIONS, weight[err].sum() / total if total else 0.0)
                high = np.full(SIMULATIONS, weight[err | doubt].sum() / total if total else 0.0)
                n, errors, doubts = len(whole), int(err.sum()), int(doubt.sum())
                how = "whole group"
            else:
                n = len(drawn)
                errors = int(drawn["result"].eq(1).sum())
                doubts = int(drawn["result"].eq("doubt").sum())
                low = rng.beta(errors + 0.5, n - errors + 0.5, SIMULATIONS) if n else np.full(SIMULATIONS, np.nan)
                high = rng.beta(errors + doubts + 0.5, n - errors - doubts + 0.5, SIMULATIONS) if n else np.full(SIMULATIONS, np.nan)
                how = design
            if how == design:
                point_low, point_high = (errors / n, (errors + doubts) / n) if n else (np.nan, np.nan)
            else:
                point_low, point_high = float(low[0]), float(high[0])
            estimate[unit] = (point_low, point_high, low, high)
            row.update({f"{unit}: how": how, f"{unit}: audited": n, f"{unit}: wrong": errors, f"{unit}: mixed or unclear": doubts,
                        f"{unit}: wrong %": 100 * point_low, f"{unit}: wrong % (upper)": 100 * point_high})
        sims[group] = estimate
        rows.append(row)
    by_group = pd.DataFrame(rows)

    def combine(groups, unit, weights):
        lo = sum(weights[g] * sims[g][unit][2] for g in groups)
        hi = sum(weights[g] * sims[g][unit][3] for g in groups)
        point_lo = sum(weights[g] * sims[g][unit][0] for g in groups)
        point_hi = sum(weights[g] * sims[g][unit][1] for g in groups)
        return point_lo, point_hi, lo, hi

    overall = {}
    kept = [g for g, v in GROUPS.items() if v[1] == KEPT]
    removed = [g for g, v in GROUPS.items() if v[1] == REMOVED]
    harvest = [g for g, v in GROUPS.items() if v[1] == HARVEST]
    merge = table[table["outcome"].isin([KEPT, REMOVED])]
    for unit in ("records", "taxa"):
        share = {g: size.at[g, unit] / size.loc[kept, unit].sum() for g in kept}
        fi = combine(kept, unit, share)
        # false exclusion at the merge: removed in error / (benthic among the kept + removed in error)
        count = {g: size.at[g, unit] for g in removed}
        kept_merge = merge.loc[merge["outcome"].eq(KEPT), "records_merge"].sum() if unit == "records" else merge["outcome"].eq(KEPT).sum()
        e_lo, e_hi, e_lo_s, e_hi_s = combine(removed, unit, count)
        fe_lo_s = e_lo_s / (kept_merge * (1 - fi[2]) + e_lo_s)
        fe_hi_s = e_hi_s / (kept_merge * (1 - fi[3]) + e_hi_s)
        fe = (e_lo / (kept_merge * (1 - fi[0]) + e_lo), e_hi / (kept_merge * (1 - fi[1]) + e_hi), fe_lo_s, fe_hi_s)
        hshare = {g: size.at[g, unit] / size.loc[harvest, unit].sum() for g in harvest}
        hv = combine(harvest, unit, hshare)
        for name, (p_lo, p_hi, s_lo, s_hi) in (("false_inclusion", fi), ("false_exclusion", fe), ("harvest_benthic", hv)):
            overall[f"{name}_{unit}_pct"] = 100 * p_lo
            overall[f"{name}_{unit}_pct_upper"] = 100 * p_hi
            overall[f"{name}_{unit}_pct_ci_low"] = 100 * _percentile(s_lo, 2.5)
            overall[f"{name}_{unit}_pct_ci_high"] = 100 * _percentile(s_hi, 97.5)
    overall["audited_taxa"] = progress["taxa"] - progress["to_do"]
    overall["wrong_taxa"] = int(sample.loc[sample["result"].eq(1), "AphiaID"].nunique())
    overall["mixed_or_unclear_taxa"] = int(sample.loc[sample["result"].eq("doubt"), "AphiaID"].nunique())
    overall = {k: (float(v) if isinstance(v, (float, np.floating)) else int(v)) for k, v in overall.items()}
    return by_group, overall, progress


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("command", choices=["build", "rates"])
    parser.add_argument("--redraw", action="store_true", help="draw a new sample (verdicts are kept per AphiaID)")
    parser.add_argument("--out", type=Path, default=ROOT / "Filters", help="folder of the audit file (tests)")
    args = parser.parse_args()
    if args.command == "build":
        build(args.out, args.redraw)
        return
    path = args.out / AUDIT_NAME
    if not path.exists():
        raise SystemExit(f"Error: {path} does not exist: run build first")
    by_group, overall, progress = audited_rates(path)
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 30)
    print(f"Audited: {progress['taxa'] - progress['to_do']} of {progress['taxa']} taxa")
    print(by_group.drop(columns=["label"]).to_string(index=False))
    for key, value in overall.items():
        print(f"{key}: {value:.4g}" if isinstance(value, float) else f"{key}: {value}")
    if progress["to_do"]:
        print("Not finished: the rates use the verdicts given so far")


if __name__ == "__main__":
    sys.exit(main())
