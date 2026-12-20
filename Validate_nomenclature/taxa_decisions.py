"""One decision per new taxon, in Validate_nomenclature/validated_nomenclature_manual.xlsx (since 2026-12-17, user).

Columns of that file used here:
  decision         keep / remove; empty = not decided (the pipeline stops). Replaced the column `remove` (x = remove) on 2026-12-17.
  decided_by       curator = you; "auto remove: ..." / "auto keep: ..." = the pipeline, with the reason; "curator (before 2026-12-17)"
  worms_info       marine / brackish / ... flags and functional groups of the accepted taxon in WoRMS
  suggestion       what WoRMS suggests for a row without a decision

The pipeline decides only what your own lists already settle:
  auto remove      a list of the taxon filter removes the taxon: Filters/taxon_removals_manual.xlsx, or remove = x in
                   functional_groups_manual.xlsx. The records are removed by that list (Filters/filters.ipynb), not by this row.
  auto keep        another name of the same accepted taxon was already kept by you; or the taxon is listed under not_removed or
                   exceptions in taxon_removals_manual.xlsx, or is a low-resolution name decided per dataset, and WoRMS gives
                   no reason to remove it
These rows are worked out again on every run: when you change a rule, they change with it (and stop if nothing decides them any
more). To overrule one, type the other decision; it then counts as yours.

Usage (repo root), called by run_pipeline.py:
  python Validate_nomenclature/taxa_decisions.py add-taxa     after step 10: appends validated_nomenclature_new.xlsx
  python Validate_nomenclature/taxa_decisions.py add-groups   after step 11: appends functional_groups_new.xlsx, stops if undecided
  python Validate_nomenclature/taxa_decisions.py check        before steps 12 and 13: stops if undecided
"""
import os
import sys
from pathlib import Path

import openpyxl
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "Filters")]
from review_stop import message  # noqa: E402

NOMENCLATURE = ROOT / "Validate_nomenclature" / "validated_nomenclature_manual.xlsx"
NOMENCLATURE_NEW = ROOT / "Validate_nomenclature" / "validated_nomenclature_new.xlsx"
GROUPS = ROOT / "Functional_groups" / "functional_groups_manual.xlsx"
GROUPS_NEW = ROOT / "Functional_groups" / "functional_groups_new.xlsx"
WORMS_IDS = ROOT / "GBIF" / "worms_aphiaid_cache.csv"     # AphiaID -> accepted AphiaID, as step 8 got it from WoRMS
COLUMNS = ["decision", "decided_by", "worms_info", "suggestion"]
NUMBERS = {"AphiaID", "aphiaID", "valid_AphiaID", "taxonRankID", "parentNameUsageID", "originalNameUsageID", "isMarine", "isBrackish",
           "isFreshwater", "isTerrestrial", "isExtinct"}


def is_auto(table):
    return table["decided_by"].astype("string").str.startswith("auto").fillna(False).astype(bool)


def curator_removed(table):
    """AphiaIDs that you marked remove (auto rows are left to the list they name)."""
    return set(pd.to_numeric(table.loc[table["decision"].eq("remove") & ~is_auto(table), "AphiaID"]).dropna().astype(int))


def read_nomenclature(path=NOMENCLATURE):
    table = pd.read_excel(path)
    missing = [c for c in COLUMNS if c not in table]
    if missing:
        raise SystemExit(f"Error: {path.name}: columns missing: {missing}")
    for column in COLUMNS:
        table[column] = table[column].astype("string").str.strip().replace("", pd.NA).astype("object")
    table["decision"] = table["decision"].astype("string").str.lower()
    bad = sorted(set(table["decision"].dropna()) - {"keep", "remove"})
    if bad:
        raise SystemExit(f"Error: {path.name}: column decision holds {bad}; use keep or remove")
    return table


def save(book, path):
    try:
        book.save(path)
    except PermissionError:
        raise SystemExit(f"Error: {path.relative_to(ROOT)} is open in Excel: close it and run the step again") from None


def append(new, path):
    """Append the rows of `new` whose AphiaID is not in the manual file yet. Returns the number of ids."""
    book = openpyxl.load_workbook(path)
    sheet = book.worksheets[0]
    header = [cell.value for cell in sheet[1]]
    at = header.index("AphiaID")
    known = {int(r[at]) for r in sheet.iter_rows(min_row=2, values_only=True) if r[at] is not None}
    new = new[~pd.to_numeric(new["AphiaID"]).astype(int).isin(known)]
    if new.empty:
        return 0
    for row in new.to_dict("records"):
        values = []
        for column in header:
            value = row.get(column)
            if value is None or pd.isna(value):
                value = None
            elif column in NUMBERS:
                value = int(float(value))
            values.append(value)
        sheet.append(values)
    save(book, path)
    return new["AphiaID"].nunique()


def add_taxa():
    if not NOMENCLATURE_NEW.exists():
        return
    new = pd.read_excel(NOMENCLATURE_NEW, dtype=object)
    no_record = new[new["status"].isna()]
    print(f"New AphiaIDs appended to {NOMENCLATURE.name}: {append(new[new['status'].notna()], NOMENCLATURE)}")
    ids = pd.to_numeric(read_nomenclature()["AphiaID"])
    lost = [int(i) for i in no_record["AphiaID"] if int(i) not in set(ids)]
    if lost:
        raise SystemExit(f"Error: WoRMS gave no record for {len(lost)} AphiaIDs: {lost[:20]}\nWHAT TO DO: run python run_pipeline.py --from 10 again "
                         f"(often WoRMS just did not answer). If it stays, add a row by hand to {NOMENCLATURE.relative_to(ROOT).as_posix()}.")


def outdated(table, cache=WORMS_IDS):
    """Taxa that this file calls accepted, but for which WoRMS gave step 8 another accepted taxon: the GBIF records have the new name, the
    other records the old one. Only a message: the refresh settles it (Validate_nomenclature/worms_refresh_apply.py)."""
    if not cache.exists():
        return pd.DataFrame()
    worms = pd.read_csv(cache, dtype="string").drop_duplicates("AphiaID", keep="last")
    worms = worms.assign(**{c: pd.to_numeric(worms[c], errors="coerce") for c in ("AphiaID", "valid_AphiaID")}).dropna(subset=["valid_AphiaID"])
    table = table.assign(**{c: pd.to_numeric(table[c], errors="coerce") for c in ("AphiaID", "valid_AphiaID")})
    both = table[["AphiaID", "scientificname", "valid_AphiaID"]].merge(worms[["AphiaID", "valid_AphiaID", "status"]], on="AphiaID", suffixes=("", "_worms"))
    both = both[both["valid_AphiaID"].notna() & both["valid_AphiaID"].ne(both["valid_AphiaID_worms"])
                & both["status"].ne("not in WoRMS")]
    if len(both):
        print(f"NOTE: WoRMS has another accepted taxon now for {len(both)} taxa of {NOMENCLATURE.name}, e.g. "
              f"{', '.join(both['scientificname'].astype(str).head(8))}. The same species can be in the data under two names. "
              "To update the file: see the top of Validate_nomenclature/worms_refresh_apply.py")
    return both


def add_groups():
    if not GROUPS_NEW.exists():
        return
    new = pd.read_excel(GROUPS_NEW, dtype=object)
    failed = new["note"].astype("string").str.contains(r"^Error|Query failed", regex=True).fillna(False).astype(bool)
    failed_ids = set(new.loc[failed, "AphiaID"].astype(int))
    print(f"New taxa appended to {GROUPS.name}: {append(new[~new['AphiaID'].astype(int).isin(failed_ids)], GROUPS)}")
    lost = sorted(failed_ids - set(pd.to_numeric(pd.read_excel(GROUPS, usecols=["AphiaID"])["AphiaID"]).dropna().astype(int)))
    if lost:
        raise SystemExit(f"Error: WoRMS did not answer for the functional groups of {len(lost)} taxa: {lost[:20]}\n"
                         "WHAT TO DO: run python run_pipeline.py --from 11 again")


def update():
    """Works out the auto rows; returns (undecided rows, curator rows that a rule contradicts, kept taxa without a functional group row)."""
    from taxon_filter_check import Filter, evidence, text_groups, verdict
    from taxonomy import accepted_taxonomy
    os.chdir(ROOT)  # caches of taxonomy.py
    table, groups = read_nomenclature(), pd.read_excel(GROUPS)
    before = table[COLUMNS].copy()
    auto = is_auto(table)
    word = table["decided_by"].astype("string").str.extract(r"^auto (keep|remove):")[0]
    overruled = auto & table["decision"].notna() & table["decision"].ne(word).fillna(False)
    typed = table["decision"].notna() & table["decided_by"].isna()
    table.loc[overruled | typed, "decided_by"] = "curator"
    todo = is_auto(table) | (table["decision"].isna())
    table.loc[todo, ["decision", "decided_by"]] = pd.NA

    taxon_filter, group_text = Filter(table, groups), text_groups(groups)
    accepted = accepted_taxonomy(table)
    mine = table[~todo & table["decision"].eq("keep").fillna(False)].dropna(subset=["valid_AphiaID"])
    kept_already = mine.drop_duplicates("valid_AphiaID").set_index("valid_AphiaID")["scientificname"].to_dict()
    excepted = {pair: rule for rule, pairs in taxon_filter.exceptions.items() for pair in pairs}

    def taxon_of(valid):
        return {k: (None if pd.isna(v) else v) for k, v in accepted.loc[int(valid)].items()}

    for i in table.index[todo]:
        valid = table.at[i, "valid_AphiaID"]
        if pd.isna(valid):
            table.at[i, "suggestion"] = "WoRMS gives no accepted name (deleted or unresolved id)"
            continue
        valid, taxon = int(valid), taxon_of(valid)
        text, parasitic = group_text.get(valid, ("", False))
        reasons, result = verdict(taxon, text, parasitic)
        table.at[i, "worms_info"] = evidence(taxon, text, parasitic)
        decision, why = None, None
        where, reason = taxon_filter.route(valid, taxon, [int(table.at[i, "AphiaID"])])
        pairs = list(taxon_filter._pairs(valid, taxon))
        by_decision = taxon_filter.kept_by_decision(valid, taxon)
        exception = next((excepted[p] for p in pairs if p in excepted), None)
        if where:
            decision, why = "remove", where + (f" ({reason})" if isinstance(reason, str) and reason else "")
        elif valid in kept_already:
            decision, why = "keep", f"same accepted taxon as {kept_already[valid]}, which you kept"
        elif not reasons and by_decision:
            decision, why = "keep", f"sheet not_removed: {by_decision}"
        elif not reasons and exception:
            decision, why = "keep", f"sheet exceptions: not removed by rule {exception[0]} {exception[1]}"
        elif not reasons and str(taxon.get("valid_name")) in taxon_filter.low_res:
            decision, why = "keep", "decided per dataset (low_resolution_manual.xlsx)"
        if decision:
            table.loc[i, ["decision", "decided_by", "suggestion"]] = [decision, f"auto {decision}: {why}", pd.NA]
        else:
            table.at[i, "suggestion"] = (f"remove: WoRMS says {', '.join(reasons)}" if reasons else
                                         "keep: WoRMS says benthic, marine or brackish" if result == "benthic" else
                                         "keep? WoRMS gives no functional group, but no reason to remove it either")

    # write only the cells that changed
    changed = [(i, c) for c in COLUMNS for i in table.index[table[c].astype("string").fillna("").ne(before[c].astype("string").fillna(""))]]
    if changed:
        book = openpyxl.load_workbook(NOMENCLATURE)
        sheet = book.worksheets[0]
        header = [cell.value for cell in sheet[1]]
        for i, column in changed:
            assert int(sheet.cell(i + 2, header.index("AphiaID") + 1).value) == int(table.at[i, "AphiaID"])
            value = table.at[i, column]
            sheet.cell(i + 2, header.index(column) + 1).value = None if pd.isna(value) else str(value)
        save(book, NOMENCLATURE)
    counted = table.loc[is_auto(table), "decision"].value_counts()
    print(f"Taxa decided by your lists: {int(counted.get('remove', 0))} remove, {int(counted.get('keep', 0))} keep; cells updated: {len(changed)}")

    undecided = table[table["decision"].isna()]
    contradicted = []
    for i in table.index[table["decided_by"].eq("curator").fillna(False) & table["decision"].eq("keep").fillna(False) & table["valid_AphiaID"].notna()]:
        valid = int(table.at[i, "valid_AphiaID"])
        where, _ = taxon_filter.route(valid, taxon_of(valid), [int(table.at[i, "AphiaID"])])
        if where:
            contradicted.append(f"{table.at[i, 'scientificname']} (AphiaID {int(table.at[i, 'AphiaID'])}): {where}")
    kept = pd.to_numeric(table.loc[table["decision"].ne("remove").fillna(True), "valid_AphiaID"]).dropna().astype(int)
    return undecided, contradicted, sorted(set(kept) - set(pd.to_numeric(groups["AphiaID"]).dropna().astype(int)))


def check():
    undecided, contradicted, no_group = update()
    if contradicted:
        raise SystemExit("Error: you decided keep, but a list of the taxon filter still removes these taxa:\n  " + "\n  ".join(contradicted[:30]) +
                         "\nWHAT TO DO: in Filters/taxon_removals_manual.xlsx delete the rule or add the taxon to the sheet exceptions (or change the "
                         "decision to remove), then run: python run_pipeline.py --from 11")
    if len(undecided):
        names = "\n".join(f"  {r.scientificname} ({r.rank}, AphiaID {int(r.AphiaID)}): {r.suggestion}" for r in undecided.head(40).itertuples())
        more = f"\n  ... and {len(undecided) - 40} more" if len(undecided) > 40 else ""
        raise SystemExit("Error: " + message(f"{len(undecided)} taxa have no decision yet (name: suggestion):\n{names}{more}",
                                            NOMENCLATURE.relative_to(ROOT).as_posix(),
                                            "Filter column decision on empty cells and type keep or remove (help: columns worms_info and suggestion).", 11))
    if no_group:
        raise SystemExit(f"Error: {len(no_group)} kept taxa have no row in {GROUPS.name} yet (e.g. after a rule was deleted): {no_group[:20]}\n"
                         "WHAT TO DO: run python run_pipeline.py --from 11")
    print("All taxa have a decision")


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command == "add-taxa":
        add_taxa()
        update()
        outdated(read_nomenclature())
    elif command == "add-groups":
        add_groups()
        check()
    elif command == "check":
        check()
    else:
        raise SystemExit(__doc__)
