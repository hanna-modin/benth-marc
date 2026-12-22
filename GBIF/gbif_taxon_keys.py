"""COL XR keys for the GBIF harvest: the phyla to download and the taxa to leave out.

GBIFharvest.R needs COL XR keys (checklistKey 7ddf754f-d193-4cc9-b351-99906754a03b, user decision 2026-12-12).
- Phyla: `taxon_keys` in GBIFharvest.R (legacy Backbone keys), translated once (2026-12-12). Their rows in the review file
  are kept as they are; a phylum added there needs a row (the step stops).
- Taxa to leave out: the rules with harvest = x in Filters/taxon_removals_manual.xlsx (since 2026-12-16 the only list to
  edit; before, Backbone keys in GBIFharvest.R). Each rule's name is looked up in COL XR at its rank, once; the result is
  kept in the review file. The phylum is compared with WoRMS, because one name can mean different groups (Craniata:
  brachiopods in WoRMS, vertebrates elsewhere).

Exceptions to these rules (sheet `exceptions`) get a key too (list = except): they are downloaded although their group is
left out. An exception without a COL XR key is lost at GBIF when its group has a key; the script names it.

Review file GBIF/gbif_taxon_keys_manual.xlsx, sheet `keys`, column `status` of the taxa to leave out:
  ok = exact match, accepted, same rank, same phylum: used;  needs decision = something differs (see `review`): the
  script STOPS until `decision` is filled (ok = use suggested_colxr_key; key = use colxr_key_curator; skip = do not leave
  it out at the harvest; called drop until 2026-12-22);  no key = COL XR does not have the taxon: not left out at GBIF, Filters/filters.ipynb removes it.
Sheet `retired`: the keys used until 2026-12-16 that are no longer needed, and rules whose mark was removed (record only;
a decision there comes back when the rule is marked again).

run_pipeline.py runs this before GBIFharvest.R. Usage (repo root): python GBIF/gbif_taxon_keys.py [--refresh]
  --refresh  look up every taxon to leave out again (decisions are kept)
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import pandas as pd

COL_XR = "7ddf754f-d193-4cc9-b351-99906754a03b"
SCRIPT = Path("GBIF/GBIFharvest.R")
RULES = Path("Filters/taxon_removals_manual.xlsx")
OUT = Path("GBIF/gbif_taxon_keys_manual.xlsx")
CURATOR = ["decision", "colxr_key_curator", "note"]
LISTS = ["exclude", "except"]       # taxa left out, and the exceptions inside them
DECISIONS = {"", "ok", "key", "skip"}   # skip was drop until 2026-12-22 (one word per meaning in all manual files, user)
USER_AGENT = "benth-marc-pipeline (https://github.com/hanna-modin/benth-marc)"
# Groups that COL XR has under another name or rank, checked by hand: Calanoida = superorder Gymnoplea (its only order;
# 332,880 vs 341,980 PRESENT records N of 62, 2026-12-12); Hexapoda = subphylum (8,684,705 records = Insecta 8,532,079 +
# Collembola 152,516 + Diplura and Protura, 2026-12-16; WoRMS gives insects the class Hexapoda).
KNOWN_EQUIVALENTS = {"Calanoida": ("7NF5Y", "Gymnoplea"), "Hexapoda": ("L2655", "Hexapoda, subphylum")}


def get(url: str, params: dict | list | None = None, tries: int = 5):
    if params:
        url += "?" + urllib.parse.urlencode(params, doseq=True)
    for attempt in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if attempt == tries - 1:
                raise
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if attempt == tries - 1:
                raise
        time.sleep(2 ** attempt)


def count(checklist: str, key) -> int | None:
    d = get("https://api.gbif.org/v1/occurrence/search",
            {"checklistKey": checklist, "taxonKey": key, "decimalLatitude": "62,90", "hasCoordinate": "true",
             "occurrenceStatus": "PRESENT", "limit": 0})
    return d["count"] if d else None


def marked_rules() -> pd.DataFrame:
    rules = pd.read_excel(RULES, sheet_name="remove", dtype="string")
    if "harvest" not in rules:
        raise SystemExit(f"{RULES}: column `harvest` is missing in sheet remove")
    mark = rules["harvest"].str.strip().str.lower().fillna("")
    if (~mark.isin(["", "x"])).any():
        raise SystemExit(f"{RULES}: column `harvest` may only hold x or nothing")
    marked = pd.DataFrame({"list": "exclude", "rank": rules["rank"].str.strip(), "name": rules["name"].str.strip()})[mark.eq("x")]
    # taxa that these rules leave alone (sheet exceptions): downloaded although their group is left out
    exceptions = pd.read_excel(RULES, sheet_name="exceptions", dtype="string").dropna(how="all")
    pairs = set(zip(marked["rank"], marked["name"]))
    used = [pair in pairs for pair in zip(exceptions["rule_rank"].str.strip(), exceptions["rule_name"].str.strip())]
    kept = pd.DataFrame({"list": "except", "rank": exceptions["rank"].str.strip(), "name": exceptions["name"].str.strip()})[used]
    return pd.concat([marked, kept.drop_duplicates()], ignore_index=True)


def worms_phylum(rank: str, name: str) -> str | None:
    """Phylum of the taxon in WoRMS; None when WoRMS does not have the name at this rank (or several phyla)."""
    found = get(f"https://www.marinespecies.org/rest/AphiaRecordsByName/{urllib.parse.quote(name)}",
                {"like": "false", "marine_only": "false", "extant_only": "false"}) or []
    phyla = {r.get("phylum") for r in found if r.get("scientificname") == name and r.get("status") == "accepted"
             and (rank == "acceptedScientificName" or str(r.get("rank")).lower() == rank)}
    return phyla.pop() if len(phyla) == 1 else None


def look_up(rank: str, name: str) -> dict:
    """One taxon to leave out: COL XR match, suggested key, status and why it needs a look."""
    row = {"list": "exclude", "rank": rank, "name": name}
    if name in KNOWN_EQUIVALENTS:
        key, equivalent = KNOWN_EQUIVALENTS[name]
        return {**row, "suggested_colxr_key": key, "status": "ok", "review": f"equivalent checked by hand: {equivalent} ({key})",
                "records_colxr_N62": count(COL_XR, key)}
    params = {"checklistKey": COL_XR, "scientificName": name, "kingdom": "Animalia"}
    if rank != "acceptedScientificName":
        params["taxonRank"] = rank.upper()
    phylum = worms_phylum(rank, name)
    if phylum:      # tells homonyms apart (Sphaeriidae: bivalves and beetles)
        params["phylum"] = phylum
    match = get("https://api.gbif.org/v2/species/match", params) or {}
    usage, accepted = match.get("usage") or {}, match.get("acceptedUsage") or {}
    diagnostics = match.get("diagnostics") or {}
    classes = {c.get("rank"): c.get("name") for c in match.get("classification") or []}
    found = usage.get("canonicalName") or usage.get("name")
    row.update({"colxr_key": usage.get("key"), "colxr_name": found, "colxr_rank": usage.get("rank"), "colxr_status": usage.get("status"),
                "colxr_accepted_key": accepted.get("key"), "colxr_accepted_name": accepted.get("canonicalName") or accepted.get("name"),
                "colxr_phylum": classes.get("PHYLUM"), "match_type": diagnostics.get("matchType"), "confidence": diagnostics.get("confidence")})
    if not usage.get("key") or diagnostics.get("matchType") == "HIGHERRANK" or str(found).lower() != name.lower():
        return {**row, "status": "no key", "review": f"not in COL XR under this name (nearest: {found}, {usage.get('rank')})" if found else "not in COL XR"}
    reasons = []
    if rank != "acceptedScientificName" and usage.get("rank") != rank.upper():
        reasons.append(f"rank {rank} -> {usage.get('rank')}")
    if usage.get("status") != "ACCEPTED":
        reasons.append(f"{usage.get('status')} in COL XR: accepted {row['colxr_accepted_name']}")
    if diagnostics.get("matchType") != "EXACT" or (diagnostics.get("confidence") or 0) < 90:
        reasons.append(f"match {diagnostics.get('matchType')}, confidence {diagnostics.get('confidence')}")
    if phylum is None or phylum != row["colxr_phylum"]:
        reasons.append(f"phylum in WoRMS {phylum or 'not found'}, in COL XR {row['colxr_phylum']}")
    key = accepted.get("key") or usage["key"]
    return {**row, "suggested_colxr_key": key, "status": "needs decision" if reasons else "ok", "review": "; ".join(reasons),
            "records_colxr_N62": count(COL_XR, key)}


README = pd.DataFrame([
    ("list", "taxon_keys = phyla to download; exclude = taxa left out (rules with harvest = x in Filters/taxon_removals_manual.xlsx); except = exceptions to them"),
    ("rank / name", "as in the rule; phyla: from the legacy Backbone"),
    ("backbone_key", "phyla only: legacy Backbone key, as in GBIF/GBIFharvest.R"),
    ("suggested_colxr_key", "COL XR key found for the name"),
    ("status", "ok = used; needs decision = fill `decision`; no key = not left out at GBIF, removed later by the filter"),
    ("decision", "CURATOR: ok = use suggested_colxr_key; key = use colxr_key_curator; skip = do not leave it out at the harvest"),
    ("colxr_key_curator", "CURATOR: COL XR key to use instead (decision = key)"), ("note", "CURATOR: free text"),
    ("review", "what differs"), ("colxr_* / match_type / confidence", "GBIF species match against COL XR"),
    ("records_*_N62", "PRESENT records north of 62 N (GBIF search API)"),
    ("sheet retired", "keys used until 2026-12-16 and no longer needed; record only"),
], columns=["column", "meaning"])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--refresh", action="store_true", help="look up every taxon to leave out again")
    refresh = parser.parse_args().refresh
    with open(OUT, "r+b"):      # fails now, not after the look-ups, when the file is open in Excel
        pass
    sheets = pd.read_excel(OUT, sheet_name=None, dtype=object)
    old = sheets["keys"]
    retired = sheets.get("retired", pd.DataFrame())
    phyla, excluded = old[old["list"].eq("taxon_keys")], old[old["list"].isin(LISTS)]
    legacy = old[~old["list"].isin(["taxon_keys", *LISTS])]       # lists of the file before 2026-12-16

    block = re.search(r"taxon_keys <- c\((.*?)\n\)", SCRIPT.read_text(encoding="utf-8"), re.S)
    wanted = {int(k) for k in re.findall(r"\d+", re.sub(r"#[^\n]*", "", block.group(1)))}
    missing = wanted - set(phyla["backbone_key"].astype(int))
    if missing:
        raise SystemExit(f"{OUT}: add a row (list = taxon_keys, backbone_key, suggested_colxr_key) for the phyla {sorted(missing)}")

    rules = marked_rules()
    known = {(r["list"], r["rank"], r["name"]): r for r in pd.concat([retired[retired["list"].isin(LISTS)] if len(retired) else retired, excluded]).to_dict("records")}
    rows = []
    for list_name, rank, name in rules.itertuples(index=False):
        before = known.get((list_name, rank, name))
        if before and not refresh:
            rows.append(before)
            continue
        print(f"GBIF: {rank} {name}", flush=True)
        rows.append({**look_up(rank, name), "list": list_name, **{c: (before or {}).get(c) for c in CURATOR}})
    current = pd.DataFrame(rows)
    in_use = set(zip(current["list"], current["rank"], current["name"]))
    unmarked = excluded[[pair not in in_use for pair in zip(excluded["list"], excluded["rank"], excluded["name"])]]
    if len(retired):
        retired = retired[~(retired["list"].isin(LISTS) & pd.Series([p in in_use for p in zip(retired["list"], retired["rank"], retired["name"])], index=retired.index))]
    retired = pd.concat([t for t in (retired, legacy, unmarked) if len(t)], ignore_index=True) if len(legacy) + len(unmarked) + len(retired) else retired

    keys = pd.concat([phyla, current], ignore_index=True)
    first = ["list", "rank", "name", "status", "suggested_colxr_key", *CURATOR, "review", "records_colxr_N62"]
    keys = keys.reindex(columns=[*first, *[c for c in keys if c not in first]])
    decision = keys["decision"].astype("string").str.strip().str.lower().fillna("")
    if decision.eq("drop").any():
        raise SystemExit(f"{OUT}: the decision drop was renamed skip on 2026-12-22: replace drop with skip in sheet keys")
    if (~decision.isin(DECISIONS)).any():
        raise SystemExit(f"{OUT}: decision must be ok, key, skip or empty")
    with pd.ExcelWriter(OUT) as writer:
        keys.to_excel(writer, sheet_name="keys", index=False)
        README.to_excel(writer, sheet_name="readme", index=False)
        retired.to_excel(writer, sheet_name="retired", index=False)
    exclude = keys["list"].isin(LISTS)
    print(f"{OUT}: {int((~exclude).sum())} phyla; taxa to leave out and exceptions: {keys.loc[exclude, 'status'].value_counts().to_dict()}")
    print(keys.loc[exclude, ["list", "rank", "name", "status", "suggested_colxr_key", "records_colxr_N62", "review"]].to_string(index=False))
    lost = keys.loc[keys["list"].eq("except") & keys["status"].eq("no key") & decision.ne("key"), "name"]
    if len(lost):
        print(f"NOTE: exceptions without a COL XR key, only kept where their group is not left out at GBIF: {', '.join(lost)}")
    undecided = exclude & keys["status"].eq("needs decision") & decision.eq("")
    if undecided.any():
        print(f"STOP: fill `decision` in {OUT} (sheet keys) for: {', '.join(keys.loc[undecided, 'name'])}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
