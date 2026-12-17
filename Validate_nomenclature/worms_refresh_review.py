"""Review file for a WoRMS refresh of the taxonomy (added 2026-12-12; user: after a new harvest, standardize all names
against WoRMS at the same time).

Run after
    Rscript Validate_nomenclature/validate_nomenclature.r --refresh   -> validated_nomenclature_refresh.csv
    Rscript Functional_groups/functional_groups.r --refresh           -> functional_groups_refresh.csv
    python Validate_nomenclature/worms_refresh_review.py              -> worms_refresh_review.xlsx

It changes NO manual file. Only taxa in the current data are compared (the ids of All_data/unique_aphiaIDs.csv, the
same input as the refresh). Sheets:
- nomenclature_changes: ids whose WoRMS record differs from validated_nomenclature_manual.xlsx in a field the pipeline
  uses (valid id/name, status, rank, classification, environment flags, ...), old and new values side by side, with
  the curator's remove / flagged / flaggedComment. Column `decision` for the curator (empty = take WoRMS's new values).
- nomenclature_new_ids: ids of the data that have no row in the manual file yet (the normal review of new taxa).
- not_in_worms: ids WoRMS returned no record for.
- functional_group_changes: accepted ids (today's) whose functional groups/stages differ from
  functional_groups_manual.xlsx, or that have no row there (new accepted ids, e.g. after a rename); with the curator's
  remove of the old rows.
- removal_rules: rules of Filters/taxon_removals_manual.xlsx (sheet remove) and the medusa genera
  (Filters/medusa_manual.xlsx sheet taxa) whose name matched a taxon of the data with the old names but does not with
  the refreshed names (the rule would stop working silently), and rules that newly match.
- merge_removal_ids: the hard-coded AphiaIDs that All_data/merge_all.ipynb removes: ids whose status changed, and ids
  of the data that are synonyms (today) of a listed id but not listed themselves.
- readme.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
NOMEN_MANUAL = ROOT / "Validate_nomenclature" / "validated_nomenclature_manual.xlsx"
FG_MANUAL = ROOT / "Functional_groups" / "functional_groups_manual.xlsx"
RULES = ROOT / "Filters" / "taxon_removals_manual.xlsx"
MEDUSA = ROOT / "Filters" / "medusa_manual.xlsx"
MERGE_NB = ROOT / "All_data" / "merge_all.ipynb"
IDS = ROOT / "All_data" / "unique_aphiaIDs.csv"

# fields of the nomenclature file the pipeline uses (Filters/filters.ipynb, Filters/taxonomy.py)
COMPARE = ["scientificname", "authority", "status", "unacceptreason", "rank", "valid_AphiaID", "valid_name",
           "valid_authority", "parentNameUsageID", "kingdom", "phylum", "class", "order", "family", "genus",
           "isMarine", "isBrackish", "isFreshwater", "isTerrestrial", "isExtinct"]
SHOWN = ["valid_AphiaID", "valid_name", "status", "rank", "phylum", "class", "order", "family", "genus"]
CURATOR = ["remove", "flagged", "flaggedComment"]
RULE_RANKS = ["class", "order", "family", "genus", "acceptedScientificName", "acceptedAphiaID"]


def norm(value):
    """Comparable text: numbers without '.0', booleans as 0/1, blanks as empty."""
    if value is None or (isinstance(value, float) and pd.isna(value)) or value is pd.NA:
        return ""
    text = str(value).replace(" ", " ").strip()
    if text.lower() in ("nan", "none", "na", "<na>"):
        return ""
    if text.lower() in ("true", "false"):
        return "1" if text.lower() == "true" else "0"
    if re.fullmatch(r"-?\d+\.0+", text):
        text = text.split(".")[0]
    return text


def to_id(series):
    return pd.to_numeric(series, errors="coerce").astype("Int64")


def accepted_rows(table):
    """The accepted taxon's own row per valid_AphiaID (as Filters/taxonomy.py uses it)."""
    own = table[table["AphiaID"] == table["valid_AphiaID"]]
    return own.drop_duplicates("AphiaID").set_index("AphiaID")


def name_sets(table):
    """Names per rule rank that taxa of the data carry (accepted taxa's own rows)."""
    own = accepted_rows(table)
    sets = {rank: set(own[rank].map(norm)) - {""} for rank in ["class", "order", "family", "genus"]}
    sets["acceptedScientificName"] = set(table["valid_name"].map(norm)) - {""}
    sets["acceptedAphiaID"] = {norm(v) for v in table["valid_AphiaID"]} - {""}
    return sets


def merge_removal_ids():
    cells = json.loads(MERGE_NB.read_text(encoding="utf-8"))["cells"]
    for cell in cells:
        source = "".join(cell["source"])
        match = re.search(r"aphia_ids_to_remove\s*=\s*\[(.*?)\]", source, re.S)
        if match:
            body = re.sub(r"#.*", "", match.group(1))
            return [int(x) for x in re.findall(r"\d+", body)]
    raise ValueError(f"aphia_ids_to_remove not found in {MERGE_NB}")


def stage_summary(table):
    """'stage: group' per accepted id, sorted, for comparing functional-group rows."""
    table = table.copy()
    table["AphiaID"] = to_id(table["AphiaID"])
    table["pair"] = table["stage"].map(norm) + ": " + table["functional_group_raw"].map(norm)
    return table.groupby("AphiaID")["pair"].agg(lambda s: " | ".join(sorted(set(s))))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--refresh-dir", help="folder of the two *_refresh.csv files (default: their repo folders)")
    parser.add_argument("--ids", default=str(IDS), help="AphiaIDs of the data (csv with column aphiaID)")
    parser.add_argument("--out", default=str(ROOT / "Validate_nomenclature" / "worms_refresh_review.xlsx"))
    args = parser.parse_args()
    nomen_refresh_path = (Path(args.refresh_dir) / "validated_nomenclature_refresh.csv" if args.refresh_dir
                          else ROOT / "Validate_nomenclature" / "validated_nomenclature_refresh.csv")
    fg_refresh_path = (Path(args.refresh_dir) / "functional_groups_refresh.csv" if args.refresh_dir
                       else ROOT / "Functional_groups" / "functional_groups_refresh.csv")

    data_ids = set(to_id(pd.read_csv(args.ids)["aphiaID"]).dropna().astype(int))
    old = pd.read_excel(NOMEN_MANUAL)
    old["remove"] = old["decision"].eq("remove").map({True: "x", False: None})  # column decision since 2026-12-17
    old["AphiaID"] = to_id(old["AphiaID"])
    old["valid_AphiaID"] = to_id(old["valid_AphiaID"])
    new = pd.read_csv(nomen_refresh_path, dtype=str)
    new["AphiaID"] = to_id(new["AphiaID"])
    new["valid_AphiaID"] = to_id(new["valid_AphiaID"])
    retrieved = new["retrieved"].dropna().iloc[0] if new["retrieved"].notna().any() else ""
    new = new[new["AphiaID"].isin(data_ids)].drop_duplicates("AphiaID")
    missing_refresh = data_ids - set(new["AphiaID"].dropna().astype(int))
    if missing_refresh:
        print(f"WARNING: {len(missing_refresh)} ids of the data are not in the refresh (rerun the refresh): "
              f"{sorted(missing_refresh)[:20]}")

    # --- nomenclature
    old_data = old[old["AphiaID"].isin(data_ids)].drop_duplicates("AphiaID").set_index("AphiaID")
    found = new[new["status"].notna()].set_index("AphiaID")
    not_in_worms = new[new["status"].isna()][["AphiaID"]].merge(
        old_data.reset_index()[["AphiaID", "scientificname", "status", "valid_name"] + CURATOR], on="AphiaID",
        how="left")
    new_ids = found[~found.index.isin(old_data.index)].reset_index()
    rows = []
    for aphia_id in found.index.intersection(old_data.index):
        o, n = old_data.loc[aphia_id], found.loc[aphia_id]
        changed = [c for c in COMPARE if c in n.index and c in o.index and norm(o[c]) != norm(n[c])]
        if not changed:
            continue
        row = {"AphiaID": aphia_id, "scientificname": n["scientificname"], "changed": ", ".join(changed),
               "valid_id_changed": norm(o["valid_AphiaID"]) != norm(n["valid_AphiaID"])}
        for c in SHOWN:
            row[f"old_{c}"], row[f"new_{c}"] = o.get(c), n.get(c)
        for c in COMPARE:
            if c not in SHOWN and c in changed:
                row.setdefault("other_changes", [])
                row["other_changes"].append(f"{c}: {norm(o[c])} -> {norm(n[c])}")
        row["other_changes"] = "; ".join(row.get("other_changes", []))
        for c in CURATOR:
            row[c] = o.get(c)
        row["decision"] = ""
        if norm(n["valid_AphiaID"]) == "" and norm(o["valid_AphiaID"]) != "":
            row["note"] = "WoRMS gives NO valid id now (records would lose their accepted taxon): keep old?"
        elif norm(o["valid_AphiaID"]) == "" and norm(n["valid_AphiaID"]) != "":
            row["note"] = "valid id new (was empty)"
        else:
            row["note"] = ""
        rows.append(row)
    changes = pd.DataFrame(rows)
    if len(changes):
        changes = changes.sort_values(["valid_id_changed", "AphiaID"], ascending=[False, True])

    # --- functional groups (today's accepted ids of the data)
    fg_old = pd.read_excel(FG_MANUAL)
    fg_old["AphiaID"] = to_id(fg_old["AphiaID"])
    if fg_refresh_path.exists():
        fg_new = pd.read_csv(fg_refresh_path, dtype=str)
    else:  # nomenclature-only review (functional_groups.r --refresh not run yet)
        print(f"NOTE: {fg_refresh_path} not found: functional groups not compared")
        fg_new = pd.DataFrame(columns=["AphiaID", "scientificname", "stage", "functional_group_raw", "note", "retrieved"])
    old_sum, new_sum = stage_summary(fg_old), stage_summary(fg_new)
    old_remove = fg_old.assign(r=fg_old["remove"].map(norm).str.lower().eq("x")).groupby("AphiaID")["r"].any()
    names = fg_new.assign(AphiaID=to_id(fg_new["AphiaID"])).drop_duplicates("AphiaID").set_index("AphiaID")
    fg_rows = []
    for aphia_id, groups in new_sum.items():
        before = old_sum.get(aphia_id)
        if before is None or before != groups:
            fg_rows.append({"AphiaID": aphia_id, "scientificname": names.loc[aphia_id, "scientificname"],
                            "kind": "new accepted id (no row in the manual file)" if before is None else "changed",
                            "old_stages_groups": before, "new_stages_groups": groups,
                            "old_remove": bool(old_remove.get(aphia_id, False)) if before is not None else None,
                            "remove": "", "note": ""})
    fg_changes = pd.DataFrame(fg_rows)
    fg_failed = fg_new[fg_new["note"].fillna("").str.match(r"Error|Query failed")]

    # --- removal rules and medusa genera
    old_sets, new_sets = name_sets(old_data.reset_index()), name_sets(found.reset_index())
    rules = pd.read_excel(RULES, sheet_name="remove", dtype={"name": "string"})
    rules = rules.assign(file="Filters/taxon_removals_manual.xlsx")[["file", "rank", "name", "reason"]]
    if MEDUSA.exists():
        medusa = pd.read_excel(MEDUSA, sheet_name="taxa", dtype={"name": "string"})
        rules = pd.concat([rules, medusa.assign(file="Filters/medusa_manual.xlsx")[["file", "rank", "name", "reason"]]])
    rule_rows = []
    own_old, own_new = accepted_rows(old_data.reset_index()), accepted_rows(found.reset_index())
    for rule in rules.itertuples(index=False):
        rank, name = norm(rule.rank), norm(rule.name)
        if rank not in RULE_RANKS:
            continue
        before, now = name in old_sets[rank], name in new_sets[rank]
        if before == now:
            continue
        if rank == "acceptedScientificName":
            hit = old_data[old_data["valid_name"].map(norm) == name] if before else found[found["valid_name"].map(norm) == name]
            where = sorted({norm(v) for v in (found.reindex(hit.index)["valid_name"] if before
                                              else old_data.reindex(hit.index)["valid_name"])} - {""})
        elif rank == "acceptedAphiaID":
            where = []
        else:
            hit = own_old[own_old[rank].map(norm) == name] if before else own_new[own_new[rank].map(norm) == name]
            other = own_new if before else own_old
            where = sorted({norm(v) for v in other.reindex(hit.index)[rank]} - {""})
        rule_rows.append({"file": rule.file, "rank": rank, "name": name, "reason": rule.reason,
                          "change": "matched before, NOT with the refreshed names" if before
                          else "matches now, not before",
                          "names_of_these_taxa_" + ("now" if before else "before"): "; ".join(where), "note": ""})
    rule_changes = pd.DataFrame(rule_rows)

    # --- merge_all's hard-coded removals
    listed = merge_removal_ids()
    listed_valid = set(found.reindex(listed)["valid_AphiaID"].dropna().astype(int)) | set(listed)
    merge_rows = []
    for aphia_id in listed:
        if aphia_id in found.index and aphia_id in old_data.index:
            if norm(old_data.loc[aphia_id, "status"]) != norm(found.loc[aphia_id, "status"]) or \
               norm(old_data.loc[aphia_id, "valid_AphiaID"]) != norm(found.loc[aphia_id, "valid_AphiaID"]):
                merge_rows.append({"AphiaID": aphia_id, "scientificname": found.loc[aphia_id, "scientificname"],
                                   "issue": "listed id: status or valid id changed",
                                   "old": f"{norm(old_data.loc[aphia_id, 'status'])} {norm(old_data.loc[aphia_id, 'valid_AphiaID'])}",
                                   "new": f"{norm(found.loc[aphia_id, 'status'])} {norm(found.loc[aphia_id, 'valid_AphiaID'])}"})
    for aphia_id, row in found.iterrows():
        if aphia_id not in listed and pd.notna(row["valid_AphiaID"]) and int(row["valid_AphiaID"]) in listed_valid:
            merge_rows.append({"AphiaID": aphia_id, "scientificname": row["scientificname"],
                               "issue": "in the data, synonym of a listed id, not listed itself (not removed)",
                               "old": "", "new": f"valid {norm(row['valid_AphiaID'])} {norm(row['valid_name'])}"})
    merge_changes = pd.DataFrame(merge_rows)

    readme = pd.DataFrame({"item": [
        "what", "retrieved", "taxa compared", "decision (nomenclature_changes)", "remove (functional_group_changes)",
        "removal_rules", "merge_removal_ids", "not done here"], "text": [
        "Comparison of a WoRMS refresh with the curator's files. NO manual file was changed.",
        f"WoRMS records retrieved {retrieved}; functional groups {fg_new['retrieved'].dropna().iloc[0] if fg_new['retrieved'].notna().any() else ''}.",
        f"{len(data_ids):,} AphiaIDs of the data ({args.ids}); {len(found):,} found in WoRMS; "
        f"{len(changes):,} changed; {len(new_ids):,} new; {len(not_in_worms):,} not in WoRMS; "
        f"{len(fg_changes):,} functional-group rows changed or new ({len(fg_failed):,} queries failed).",
        "Empty = take WoRMS's new values into validated_nomenclature_manual.xlsx (your remove / flagged / "
        "flaggedComment are kept); 'keep old' = leave the row as it is. Applying is a separate step.",
        "x = remove the taxon (as in functional_groups_manual.xlsx). Rows with kind 'new accepted id' need a decision.",
        "Name-based rules that stop matching after the refresh would let their taxa through silently: rename the "
        "rule (or add one) where the taxa are still to be removed.",
        "Hard-coded ids in All_data/merge_all.ipynb (removed before the nomenclature step).",
        "Functional groups of accepted ids that are not in the data any more are not checked."]})

    with pd.ExcelWriter(args.out) as writer:
        readme.to_excel(writer, sheet_name="readme", index=False)
        changes.to_excel(writer, sheet_name="nomenclature_changes", index=False)
        new_ids.to_excel(writer, sheet_name="nomenclature_new_ids", index=False)
        not_in_worms.to_excel(writer, sheet_name="not_in_worms", index=False)
        fg_changes.to_excel(writer, sheet_name="functional_group_changes", index=False)
        rule_changes.to_excel(writer, sheet_name="removal_rules", index=False)
        merge_changes.to_excel(writer, sheet_name="merge_removal_ids", index=False)
    print(readme.loc[2, "text"])
    print(f"removal rules changing: {len(rule_changes)}; merge_all id issues: {len(merge_changes)}")
    print(f"written: {args.out}")


if __name__ == "__main__":
    main()
