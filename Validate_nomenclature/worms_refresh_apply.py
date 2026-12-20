"""Takes the changes of a WoRMS refresh into validated_nomenclature_manual.xlsx (since 2026-12-20).

Why: WoRMS renames taxa. GBIF records get today's accepted name, but the nomenclature file keeps the one of the day a taxon was added. Then one
species is in the data under two accepted names (Rhombaxinus equalis and Parathyasira equalis).

Run after a new harvest (repo root):
    Rscript Validate_nomenclature/validate_nomenclature.r --refresh     all ids again from WoRMS -> validated_nomenclature_refresh.csv
    python Validate_nomenclature/worms_refresh_review.py                -> worms_refresh_review.xlsx
    (look at the sheet nomenclature_changes; type keep old in column decision where the file should stay as it is)
    python Validate_nomenclature/worms_refresh_apply.py [--dry-run]
    python run_pipeline.py --from 10                                    new accepted taxa get their functional groups; stops on new taxa

Every row of the sheet nomenclature_changes is taken over, except rows with decision = keep old and rows for which WoRMS gives no accepted taxon
any more (the file keeps the old one, else the records would lose their taxon). Only columns that come from WoRMS change; decision,
decided_by, flagged and flaggedComment stay. Stops when the refresh is older than MAX_AGE_DAYS, or when a rule of the taxon filter would stop
working because its name changed (sheet removal_rules: change the rule first, then write something in the column note).
Every changed cell is listed in worms_refresh_applied.csv.
"""
import argparse
from pathlib import Path

import openpyxl
import pandas as pd

from taxa_decisions import NUMBERS, ROOT, save
from worms_refresh_review import norm, to_id

FOLDER = ROOT / "Validate_nomenclature"
MAX_AGE_DAYS = 30
NOT_FROM_WORMS = {"AphiaID", "decision", "decided_by", "worms_info", "suggestion", "flagged", "flaggedComment", "remove", "retrieved"}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--refresh", default=str(FOLDER / "validated_nomenclature_refresh.csv"))
    parser.add_argument("--review", default=str(FOLDER / "worms_refresh_review.xlsx"))
    parser.add_argument("--manual", default=str(FOLDER / "validated_nomenclature_manual.xlsx"))
    parser.add_argument("--log", default=str(FOLDER / "worms_refresh_applied.csv"))
    parser.add_argument("--dry-run", action="store_true", help="only show what would change")
    args = parser.parse_args(argv)

    new = pd.read_csv(args.refresh, dtype="string")
    new["AphiaID"] = to_id(new["AphiaID"])
    new = new.dropna(subset=["AphiaID"]).drop_duplicates("AphiaID").set_index("AphiaID")
    retrieved = new["retrieved"].dropna().iloc[0]
    if (pd.Timestamp.today() - pd.Timestamp(retrieved)).days > MAX_AGE_DAYS:
        raise SystemExit(f"Error: the refresh is of {retrieved}, older than {MAX_AGE_DAYS} days. Run the refresh and the review again.")
    review = pd.read_excel(args.review, sheet_name=None, dtype="string")
    changes, rules = review["nomenclature_changes"], review["removal_rules"]
    changes["AphiaID"] = to_id(changes["AphiaID"])
    decision = changes["decision"].str.strip().str.lower().replace("", pd.NA)
    bad = sorted(set(decision.dropna()) - {"keep old"})
    if bad:
        raise SystemExit(f"Error: {args.review}: column decision holds {bad}; use keep old or leave it empty")
    if len(rules):
        lost = rules[rules["change"].str.contains("NOT with", na=False) & rules["note"].isna()]
        if len(lost):
            raise SystemExit("Error: these rules of the taxon filter would stop working, because WoRMS changed the name:\n  "
                             + "\n  ".join(f"{r.file}: {r.rank} {r.name}" for r in lost.itertuples(index=False))
                             + f"\nWHAT TO DO: change the rule (or decide that it is not needed), write what you did in column note of the sheet removal_rules in "
                               f"{args.review}, then run this script again.")

    book = openpyxl.load_workbook(args.manual)
    sheet = book.worksheets[0]
    header = [cell.value for cell in sheet[1]]
    at = header.index("AphiaID") + 1
    row_of = {int(sheet.cell(r, at).value): r for r in range(sheet.max_row, 1, -1) if sheet.cell(r, at).value is not None}
    columns = [c for c in header if c in new.columns and c not in NOT_FROM_WORMS]
    log, kept, no_valid = [], 0, []
    for aphia_id, choice in zip(changes["AphiaID"], decision):
        if pd.notna(choice):
            kept += 1
            continue
        row, record = row_of[int(aphia_id)], new.loc[aphia_id]
        if not norm(record["valid_AphiaID"]) and norm(sheet.cell(row, header.index("valid_AphiaID") + 1).value):
            no_valid.append(int(aphia_id))
            continue
        for column in columns:
            cell = sheet.cell(row, header.index(column) + 1)
            before, now = norm(cell.value), norm(record[column])
            if before != now:
                cell.value = None if not now else int(now) if column in NUMBERS else str(record[column]).strip()
                log.append({"AphiaID": int(aphia_id), "scientificname": record["scientificname"], "column": column, "old": before, "new": now,
                            "retrieved": retrieved})
    log = pd.DataFrame(log, columns=["AphiaID", "scientificname", "column", "old", "new", "retrieved"])
    print(f"{log['AphiaID'].nunique()} taxa, {len(log)} cells change (WoRMS of {retrieved}); another accepted taxon: {int(log['column'].eq('valid_AphiaID').sum())}; "
          f"left as they are: {kept} by your decision, {len(no_valid)} without an accepted taxon in WoRMS")
    if args.dry_run or log.empty:
        return
    save(book, Path(args.manual))
    if Path(args.log).exists():
        log = pd.concat([pd.read_csv(args.log, dtype=str, keep_default_na=False), log.astype(str)], ignore_index=True)
    log.to_csv(args.log, index=False)
    print(f"written: {args.manual}; changes: {args.log}\nNext: python run_pipeline.py --from 10")


if __name__ == "__main__":
    main()
