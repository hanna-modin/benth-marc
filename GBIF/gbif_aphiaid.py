"""AphiaIDs for the GBIF records, independent of GBIF's taxonomy (replaces gbifID_to_aphiaID.R, 2026-12-12).

Why: gbifID_to_aphiaID.R looked up each acceptedTaxonKey with rgbif::name_usage(), which only knows the legacy GBIF
Backbone and is deprecated in rgbif 3.9 (GBIF moved to the Catalogue of Life eXtended Release, COL XR). Everything it
needed from GBIF (the accepted name and the phylum) is already in every downloaded record, under either taxonomy.

Routes, per record, in this order:
1. LSID: the publisher's WoRMS identifier in scientificNameID (urn:lsid:marinespecies.org:taxname:<AphiaID>, or a
   marinespecies.org URL with the id), else in taxonID (since 2026-12-20), read from the harvest file
   (GBIF/merged_GBIF.parquet, joined on gbifID = sourceID). The id is replaced by its valid_AphiaID (WoRMS AphiaRecordsByAphiaIDs).
   Not used when the id or its valid id has a status in LSID_SKIP_STATUS (e.g. deleted, since 2026-12-25).
2. Publisher's name (since 2026-12-20): verbatimScientificName looked up in WoRMS, used only for a record in the same phylum.
   The id it leads to is not used when WoRMS has deleted it (checked by id since 2026-12-25: WoRMS's search by name gives some
   deleted records as valid).
   GBIF often matches a name only to a higher group (Pista -> Terebellinae, Liljeborgia -> Arthropoda) or to a homonym
   (Thyasira gouldi -> T. tokunagai). Exact name first, then a close spelling (species names only). Names that WoRMS does not
   settle go to GBIF/publisher_names_manual.xlsx and this step stops until they are decided
   (GBIF/publisher_name_decisions.py). Only for datasets that are kept: step 9 removes the others.
   Records without a phylum (since 2027-01-02): GBIF could not place the name, so only routes 1 and 2 are used, with WoRMS records in the
   phyla of the database; what stays without a taxon is left out (GBIF/logs/unplaced_names_left_out.csv).
3. Name: GBIF's accepted name (acceptedScientificName) without author (GBIF name parser; for varieties and forms also
   the spelling with the marker, as WoRMS writes them), matched exactly in WoRMS (AphiaRecordsByNames, like=false,
   marine_only=false). Homonym-safe choice (as in gbifID_to_aphiaID.R since 2026-12-12): 1) accepted record in the
   record's phylum, 2) any record in that phylum, 3) an accepted record, 4) the first record; its valid_AphiaID.

Records with a publisher's id that is not used are flagged (UNUSED_ID_FLAG, since 2026-12-25).

LSID_FIRST (default True) puts the publisher's own identifier before the names. Records where the identifier and the names give
an AphiaID that differ are listed in GBIF/gbif_aphiaid_conflicts.csv. Records left without an AphiaID go on to the
manual file as before (All_data/merge_all.ipynb, GBIF/gbif_missing_aphiaID_manual.xlsx).

Caches (in git; they only speed up reruns): GBIF/name_parser_cache.csv (name -> canonical names),
GBIF/worms_name_cache.csv (canonical name + phylum -> chosen record; names without a WoRMS record are tried again after
MISS_RETRY_DAYS, names for which the WoRMS call failed at the next run), GBIF/worms_aphiaid_cache.csv (AphiaID -> status,
valid_AphiaID, phylum; the publisher's ids, their valid ids and, since 2026-12-25, the ids from the publisher's names),
GBIF/worms_publisher_name_cache.csv (publisher's name without author -> all its WoRMS records). Delete them to look
everything up again (e.g. after a WoRMS update).

Usage (from the repo root):  python GBIF/gbif_aphiaid.py [--final GBIF/gbif_final.parquet]
    [--harvest GBIF/merged_GBIF.parquet] [--output <parquet>] [--log-dir GBIF] [--cache-dir GBIF]
    [--publisher-names GBIF/publisher_names_manual.xlsx]
--output defaults to --final (the column aphiaID is filled in place, as gbifID_to_aphiaID.R did).
"""
from __future__ import annotations

import argparse
import concurrent.futures
import datetime as dt
import json
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "GBIF"), str(ROOT / "Datasets")]
import publisher_name_decisions as decisions  # noqa: E402
from dataset_decisions import read_decisions as read_dataset_decisions  # noqa: E402
from review_stop import stop  # noqa: E402

LSID_FIRST = True
WORMS = "https://www.marinespecies.org/rest"
GBIF_PARSER = "https://api.gbif.org/v1/parser/name"
BATCH_WORMS = 50          # WoRMS accepts at most 50 names / ids per call
BATCH_PARSER = 500
USER_AGENT = "benth-marc-pipeline (https://github.com/hanna-modin/benth-marc)"
LSID_PATTERNS = [
    re.compile(r"urn:lsid:marinespecies\.org:taxname:(\d+)", re.I),
    re.compile(r"marinespecies\.org/aphia\.php\?p=taxdetails&id=(\d+)", re.I),
]
INFRA_MARKERS = {"var.", "f.", "forma", "subvar.", "subf."}   # WoRMS writes these with the marker; subspecies without
PLACEHOLDERS = {"sp", "sp.", "spp", "spp.", "spec", "spec.", "indet", "indet."}   # "Loligo spec" -> "Loligo"
# Publisher ids with these WoRMS statuses are not used (the name route decides): they lead to another taxon or nowhere
# (checked 2026-12-12 on the May harvest: e.g. Themisto Goodsir 1842, a junior homonym, resolves to Siriella).
# "deleted" since 2026-12-25: a deleted record has no name and no classification and points to itself or to another taxon
# (152258 "Euchone chiade" to itself, so its 10 records had no phylum and the taxon filter removed them; 539405 "Dacrydium
# vitreum" to Dacrydium viviparum, 46 records; SOURCE_ERRORS OG-76, OG-78). WoRMS's search by name can still give such a record
# as "unaccepted" and valid: the id the publisher's name leads to is therefore checked by id too (by_id_check).
LSID_SKIP_STATUS = {"junior homonym", "unreplaced junior homonym", "quarantined", "misapplication", "nomen nudum",
                    "unavailable name", "not in WoRMS", "deleted"}
# Names without an exact WoRMS record: WoRMS taxamatch (AphiaRecordsByMatchNames), used only for these match types and
# only for a record in the same phylum: exact (e.g. other author), exact_subgenus ("Aceroides latipes" = "Aceroides
# (Aceroides) latipes"), near_1 (one letter, e.g. Gammaropsis sophia -> sophiae). Other types are logged, not used.
TAXAMATCH_ACCEPT = {"exact", "exact_subgenus", "near_1"}
# phonetic / near_2 only for the same genus and an epithet that differs by at most 2 letters (stroemi -> stroemii)
TAXAMATCH_SAME_GENUS = {"phonetic", "near_2"}
MISS_RETRY_DAYS = 30       # names without any match are cached as misses and looked up again after this many days
TODAY = dt.date.today().isoformat()


# ----------------------------------------------------------------------------------------------- HTTP helpers
def http_json(url: str, data: bytes | None = None, tries: int = 5):
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=headers), timeout=120) as r:
                if r.status == 204:
                    return None
                body = r.read()
                return json.loads(body) if body else None
        except urllib.error.HTTPError as e:
            if e.code in (204, 404):
                return None
            if attempt == tries - 1:
                raise
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if attempt == tries - 1:
                raise
        time.sleep(2 ** attempt)


def batches(items, size):
    items = list(items)
    for i in range(0, len(items), size):
        yield items[i:i + size]


def read_cache(path: Path, columns: list[str]) -> pd.DataFrame:
    if path.exists():
        return pd.read_csv(path, dtype="string", keep_default_na=False, na_values=[""])
    return pd.DataFrame({c: pd.Series(dtype="string") for c in columns})


# ----------------------------------------------------------------------------------------------- name parser
def canonical_names(names: list[str], cache_path: Path) -> pd.DataFrame:
    """name -> canonicalName and canonicalNameWithMarker (GBIF name parser), cached."""
    cols = ["name", "canonicalName", "canonicalWithMarker", "rankMarker", "retrieved"]
    cache = read_cache(cache_path, cols)
    todo = sorted(set(names) - set(cache["name"].dropna()))
    print(f"name parser: {len(names) - len(todo):,} names from the cache, {len(todo):,} to parse")
    rows = []
    for chunk in batches(todo, BATCH_PARSER):
        parsed = http_json(GBIF_PARSER, json.dumps(chunk).encode("utf-8"))
        if parsed is None or len(parsed) != len(chunk):
            raise RuntimeError("GBIF name parser returned an unexpected answer")
        for name, p in zip(chunk, parsed):
            rows.append({"name": name, "canonicalName": p.get("canonicalName"),
                         "canonicalWithMarker": p.get("canonicalNameWithMarker"),
                         "rankMarker": p.get("rankMarker"), "retrieved": TODAY})
    if rows:
        cache = pd.concat([cache, pd.DataFrame(rows, dtype="string")], ignore_index=True)
        cache.to_csv(cache_path, index=False)
    return cache.set_index("name")


def candidate_names(row) -> list[str]:
    """Spellings to try in WoRMS: plain canonical name, and with the rank marker for varieties and forms."""
    out = []
    marker = row.get("rankMarker")
    if isinstance(marker, str) and marker in INFRA_MARKERS and isinstance(row.get("canonicalWithMarker"), str):
        out.append(row["canonicalWithMarker"])
    if isinstance(row.get("canonicalName"), str) and row["canonicalName"]:
        out.append(row["canonicalName"])
    cleaned = []
    for name in out:
        words = name.split()
        while len(words) > 1 and words[-1].lower() in PLACEHOLDERS:
            words = words[:-1]
        cleaned.append(" ".join(words))
    return list(dict.fromkeys(cleaned))


# ----------------------------------------------------------------------------------------------- WoRMS
# Some names make the WoRMS server answer HTTP 500 (or time out) for the whole batch (found 2026-12-13: the real run
# stopped after 17 min, the rerun after 5 min). A batch that still fails after the retries is asked again name by name; names that fail on
# their own count as "no record" in this run, are listed in WORMS_ERRORS and are not cached (since 2026-12-20).
WORMS_ERRORS = Path(__file__).resolve().parent / "gbif_aphiaid_worms_errors.csv"   # main() puts it in --log-dir
_worms_failed: list[dict] = []
MAX_WORMS_FAILED = 25      # more failures = WoRMS down: stop instead of caching hundreds of false misses


def worms_name_batch(endpoint: str, chunk: list[str], params: list[tuple[str, str]]) -> list:
    def ask(names, tries):
        query = urllib.parse.urlencode([("scientificnames[]", n) for n in names] + params)
        return http_json(f"{WORMS}/{endpoint}?{query}", tries=tries) or [[] for _ in names]
    def server_problem(e):
        # 5xx and timeouts (the second real run on 2026-12-13 timed out on its first batch); 4xx are real errors
        return not (isinstance(e, urllib.error.HTTPError) and e.code < 500)
    retryable = (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, ConnectionError)
    try:
        return ask(chunk, 3)
    except retryable as e:
        if not server_problem(e):
            raise
        print(f"  WoRMS {endpoint}: {e!r} for a batch of {len(chunk)}; asking name by name")
    result = []
    for name in chunk:
        try:
            result.append(ask([name], 3)[0])
        except retryable as e:
            if not server_problem(e):
                raise
            print(f"  WoRMS {endpoint}: {e!r} for {name!r}: treated as no record")
            _worms_failed.append({"endpoint": endpoint, "name": name, "error": repr(e), "date": TODAY})
            pd.DataFrame(_worms_failed).to_csv(WORMS_ERRORS, index=False)
            if len(_worms_failed) > MAX_WORMS_FAILED:
                raise RuntimeError(f"More than {MAX_WORMS_FAILED} names failed at WoRMS ({WORMS_ERRORS}): the server "
                                   "is probably down or overloaded. Rerun later (nothing was cached for these names).")
            result.append([])
    return result


def worms_records_by_names(names: list[str]) -> dict[str, list[dict]]:
    out = {}
    names = list(names)
    for i, chunk in enumerate(batches(names, BATCH_WORMS)):
        result = worms_name_batch("AphiaRecordsByNames", chunk, [("like", "false"), ("marine_only", "false")])
        if len(result) != len(chunk):
            raise RuntimeError("WoRMS AphiaRecordsByNames returned a list of another length")
        for name, records in zip(chunk, result):
            out[name] = records or []
        if i % 20 == 0:
            print(f"  WoRMS names {min((i + 1) * BATCH_WORMS, len(names)):,}/{len(names):,}")
    return out


def edit_distance(a: str, b: str) -> int:
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def taxamatch_usable(record: dict, name: str, phylum: str) -> bool:
    if not phylum or (record.get("phylum") or "").lower() != phylum.lower():
        return False
    kind = record.get("match_type")
    if kind in TAXAMATCH_ACCEPT:
        return True
    if kind in TAXAMATCH_SAME_GENUS:
        a, b = name.split(), (record.get("scientificname") or "").split()
        return len(a) == len(b) >= 2 and a[0] == b[0] and edit_distance(" ".join(a[1:]), " ".join(b[1:])) <= 2
    return False


def worms_taxamatch(names: list[str]) -> dict[str, list[dict]]:
    out = {}
    names = list(names)
    for i, chunk in enumerate(batches(names, BATCH_WORMS)):
        result = worms_name_batch("AphiaRecordsByMatchNames", chunk, [("marine_only", "false")])
        if len(result) != len(chunk):
            raise RuntimeError("WoRMS AphiaRecordsByMatchNames returned a list of another length")
        for name, records in zip(chunk, result):
            out[name] = records or []
        if i % 20 == 0:
            print(f"  WoRMS taxamatch {min((i + 1) * BATCH_WORMS, len(names)):,}/{len(names):,}")
    return out


def pick_record(records: list[dict], phylum) -> tuple[dict | None, str]:
    """Homonym-safe choice (gbifID_to_aphiaID.R rule of 2026-12-12)."""
    if not records:
        return None, ""
    ph = phylum.lower() if isinstance(phylum, str) else None
    same = [ph is not None and (r.get("phylum") or "").lower() == ph for r in records]
    accepted = [r.get("status") == "accepted" for r in records]
    for rule, test in (("accepted, same phylum", lambda i: accepted[i] and same[i]),
                       ("same phylum", lambda i: same[i]),
                       ("accepted, other phylum", lambda i: accepted[i]),
                       ("first record", lambda i: True)):
        for i in range(len(records)):
            if test(i):
                return records[i], rule
    return None, ""


def valid_id(record: dict) -> int | None:
    vid = record.get("valid_AphiaID") or record.get("AphiaID")
    return int(vid) if vid else None


def name_route(pairs: pd.DataFrame, parser: pd.DataFrame, cache_path: Path) -> pd.DataFrame:
    """pairs: acceptedScientificName + phylum -> AphiaID by name (exact, then taxamatch)."""
    cols = ["canonical", "phylum", "AphiaID", "matchedAphiaID", "matchedName", "matchedStatus", "matchedPhylum",
            "rule", "retrieved"]
    cache = read_cache(cache_path, cols)
    retry_before = (dt.date.today() - dt.timedelta(days=MISS_RETRY_DAYS)).isoformat()
    miss = cache["AphiaID"].isna()
    cache = cache[~miss | (cache["retrieved"] >= retry_before)]          # old misses are looked up again
    cache_key = set(zip(cache["canonical"], cache["phylum"].fillna("")))
    pairs = pairs.copy()
    pairs["phylum_key"] = pairs["phylum"].fillna("")
    pairs["candidates"] = [candidate_names(parser.loc[n].to_dict()) if n in parser.index else []
                           for n in pairs["acceptedScientificName"]]
    todo = [(cands, ph) for cands, ph in zip(pairs["candidates"], pairs["phylum_key"])
            if cands and not any((c, ph) in cache_key for c in cands)]
    need = sorted({c for cands, _ in todo for c in cands})
    print(f"WoRMS by name: {len(todo):,} name/phylum pairs to look up ({len(need):,} spellings)")
    found = worms_records_by_names(need) if need else {}

    def row(c, ph, rec, rule):
        return {"canonical": c, "phylum": ph, "AphiaID": str(valid_id(rec)) if rec else None,
                "matchedAphiaID": str(rec.get("AphiaID")) if rec else None,
                "matchedName": rec.get("scientificname") if rec else None,
                "matchedStatus": rec.get("status") if rec else None,
                "matchedPhylum": rec.get("phylum") if rec else None, "rule": rule, "retrieved": TODAY}

    new_rows, unmatched = [], []
    for cands, ph in dict.fromkeys((tuple(c), p) for c, p in todo):
        hit = None
        for c in cands:
            rec, rule = pick_record(found.get(c, []), ph or None)
            if rec is not None:
                hit = row(c, ph, rec, rule)
                break
        if hit:
            new_rows.append(hit)
        else:
            unmatched.append((cands, ph))
    # taxamatch for names without an exact record (first spelling only)
    fuzzy = worms_taxamatch(sorted({cands[0] for cands, _ in unmatched})) if unmatched else {}
    for cands, ph in unmatched:
        records = fuzzy.get(cands[0], [])
        usable = [r for r in records if taxamatch_usable(r, cands[0], ph)]
        rec, rule = pick_record(usable, ph or None)
        if rec is not None:
            new_rows.append(row(cands[0], ph, rec, f"taxamatch {rec.get('match_type')}, {rule}"))
        else:
            seen = "; ".join(sorted({f"{r.get('scientificname')} ({r.get('match_type')}, {r.get('phylum')})"
                                     for r in records}))[:300]
            new_rows.append(row(cands[0], ph, None, f"no match{': taxamatch saw ' + seen if seen else ''}"))
    if new_rows:
        cache = pd.concat([cache, pd.DataFrame(new_rows, dtype="string")], ignore_index=True)
        cache = cache.drop_duplicates(["canonical", "phylum"], keep="last")
        # a failed call is not an answer: these names are used as they are in this run, but asked again in the next one
        failed = {f["name"] for f in _worms_failed}
        unsure = {(c, ph) for cands, ph in todo if failed & set(cands) for c in cands}
        answered = [(c, p) not in unsure for c, p in zip(cache["canonical"], cache["phylum"].fillna(""))]
        cache[answered].to_csv(cache_path, index=False)
    lookup = {(c, p): r for c, p, r in zip(cache["canonical"], cache["phylum"].fillna(""), cache.to_dict("records"))}
    out = []
    for name, ph, cands in zip(pairs["acceptedScientificName"], pairs["phylum_key"], pairs["candidates"]):
        hits = [lookup[(c, ph)] for c in cands if (c, ph) in lookup]
        hit = next((h for h in hits if isinstance(h["AphiaID"], str)), hits[0] if hits else None)
        has_id = hit is not None and isinstance(hit["AphiaID"], str)
        out.append({"acceptedScientificName": name, "phylum": ph or pd.NA,
                    "canonical": hit["canonical"] if hit else (cands[0] if cands else None),
                    "aphiaID_name": int(hit["AphiaID"]) if has_id else None,
                    "name_rule": hit["rule"] if hit else ("name not parsed" if not cands else "no match"),
                    "name_matched": hit["matchedName"] if has_id else None,
                    "name_matched_status": hit["matchedStatus"] if has_id else None,
                    "name_matched_phylum": hit["matchedPhylum"] if has_id else None})
    return pd.DataFrame(out)


def records_by_id(ids, cache_path: Path, what: str) -> pd.DataFrame:
    """WoRMS's own record of each id (AphiaRecordsByAphiaIDs; cache: AphiaID, scientificname, status, valid_AphiaID, phylum,
    retrieved). Ids that WoRMS did not know are asked again after MISS_RETRY_DAYS. -> the whole cache."""
    cache = read_cache(cache_path, ["AphiaID", "scientificname", "status", "valid_AphiaID", "phylum", "retrieved"])
    retry_before = (dt.date.today() - dt.timedelta(days=MISS_RETRY_DAYS)).isoformat()
    cache = cache[~(cache["status"].eq("not in WoRMS") & (cache["retrieved"] < retry_before)).fillna(False)]
    ids = set(map(str, ids))
    todo = sorted(ids - set(cache["AphiaID"].dropna()))
    print(f"WoRMS by AphiaID, {what}: {len(ids) - len(todo):,} ids from the cache, {len(todo):,} to look up", flush=True)
    for part in batches(todo, 20 * BATCH_WORMS):      # saved as it goes: a stop does not lose what was looked up
        rows = fetch_ids(part)
        if rows:
            cache = pd.concat([cache, pd.DataFrame(rows, dtype="string")], ignore_index=True)
            cache.to_csv(cache_path, index=False)
    return cache


def lsid_route(ids: list[int], cache_path: Path) -> pd.DataFrame:
    """AphiaID from scientificNameID -> its valid AphiaID."""
    cache = records_by_id(ids, cache_path, "publisher's ids")
    # the valid records the publisher ids point to (a synonym can point to a quarantined record)
    targets = cache.loc[cache["AphiaID"].isin(set(map(str, ids))), "valid_AphiaID"].dropna()
    cache = records_by_id(targets, cache_path, "their valid ids")
    status = cache.set_index("AphiaID")["status"]
    c = cache[cache["AphiaID"].isin(set(map(str, ids)))].copy()
    c["lsid_id"] = c["AphiaID"].astype(int)
    c["target_status"] = c["valid_AphiaID"].map(status)
    # valid_AphiaID; not used: ids WoRMS does not know, without a valid id, or whose own or target status is in
    # LSID_SKIP_STATUS
    c["aphiaID_lsid"] = pd.to_numeric(c["valid_AphiaID"], errors="coerce").astype("Int64")
    c.loc[c["status"].isin(LSID_SKIP_STATUS) | c["target_status"].isin(LSID_SKIP_STATUS) |
          c["target_status"].isna(), "aphiaID_lsid"] = pd.NA
    return c.rename(columns={"scientificname": "lsid_name", "status": "lsid_status", "phylum": "lsid_phylum",
                             "valid_AphiaID": "lsid_valid", "target_status": "lsid_valid_status"})[
        ["lsid_id", "aphiaID_lsid", "lsid_name", "lsid_status", "lsid_phylum", "lsid_valid", "lsid_valid_status"]]


# Records whose publisher's WoRMS id is not used are flagged (user 2026-12-25: until then only the step-8 log showed them, and the
# flag of a correction disappeared when step 8 began to skip deleted ids, e.g. 46 Dacrydium vitreum, SOURCE_ERRORS OG-60).
# The text before the id is the same for every reason (more than the 80 characters that Final/flag_categories.py takes for a
# new pattern) and holds no "; ". Step 8 writes into its own input, so an earlier run's comment is replaced, not added again.
UNUSED_ID_FLAG = "the publisher's WoRMS id (scientificNameID or taxonID) is not used for the AphiaID: "


def unused_id_reason(row) -> str:
    """Why the publisher's id was not used, from a row of lsid_route (empty fields: WoRMS did not answer for the id)."""
    i, status, valid, valid_status = (row["lsid_id"], row.get("lsid_status"), row.get("lsid_valid"), row.get("lsid_valid_status"))
    if pd.isna(status):
        return f"{i}, WoRMS did not answer for it in this run"
    if status == "not in WoRMS":
        return f"{i} is not in WoRMS"
    if status in LSID_SKIP_STATUS:
        return f"{i} has status {status} in WoRMS"
    if pd.isna(valid):
        return f"{i} has no valid id in WoRMS"
    if pd.isna(valid_status):
        return f"{i} leads to {valid}, which WoRMS does not know"
    return f"{i} leads to {valid}, status {valid_status} in WoRMS"


def flag_unused_ids(df: pd.DataFrame, rec: pd.DataFrame) -> int:
    """Puts the UNUSED_ID_FLAG comment on the records with a publisher's id that is not used (in place) -> number of records."""
    comment = df["flaggedComment"].astype("string")
    had = comment.str.contains(UNUSED_ID_FLAG, regex=False).fillna(False)
    comment = (comment.str.replace(rf"(^|; ){re.escape(UNUSED_ID_FLAG)}[^;]*", "", regex=True)
               .str.replace(r"^; ", "", regex=True).str.strip().replace("", pd.NA))
    unused = (rec["lsid_id"].notna() & rec["aphiaID_lsid"].isna()).astype(bool)
    new = pd.Series(pd.NA, index=df.index, dtype="string")
    new[unused] = [UNUSED_ID_FLAG + unused_id_reason(r) for r in rec.loc[unused].to_dict("records")]
    comment[unused] = (comment[unused] + "; " + new[unused]).fillna(new[unused])
    touched = had | unused
    df["flaggedComment"] = comment
    df["flagged"] = df["flagged"].astype("boolean")
    df.loc[touched, "flagged"] = comment[touched].notna()
    return int(unused.sum())


def fetch_ids(ids: list[str]) -> list[dict]:
    """One row per id; ids for which WoRMS fails (HTTP 5xx or no answer, also on their own) get no row, so they are not cached
    and are asked again at the next run, and are listed in WORMS_ERRORS (since 2026-12-25: a batch failed with HTTP 500)."""
    def ask(chunk):
        query = urllib.parse.urlencode([("aphiaids[]", i) for i in chunk])
        try:
            return {str(r["AphiaID"]): r for r in http_json(f"{WORMS}/AphiaRecordsByAphiaIDs?{query}", tries=3) or [] if r}, set()
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            if isinstance(e, urllib.error.HTTPError) and e.code < 500:
                raise
            if len(chunk) == 1:
                print(f"  WoRMS AphiaRecordsByAphiaIDs: {e!r} for {chunk[0]}: not answered, not cached", flush=True)
                _worms_failed.append({"endpoint": "AphiaRecordsByAphiaIDs", "name": chunk[0], "error": repr(e), "date": TODAY})
                pd.DataFrame(_worms_failed).to_csv(WORMS_ERRORS, index=False)
                if len(_worms_failed) > MAX_WORMS_FAILED:
                    raise RuntimeError(f"More than {MAX_WORMS_FAILED} names or ids failed at WoRMS ({WORMS_ERRORS}): the server is "
                                       "probably down or overloaded. Rerun later (what was looked up is cached).")
                return {}, {chunk[0]}
            half = len(chunk) // 2          # find the id the server fails on
            (a, fa), (b, fb) = ask(chunk[:half]), ask(chunk[half:])
            return {**a, **b}, fa | fb
    rows = []
    for chunk in batches(ids, BATCH_WORMS):
        got, failed = ask(chunk)
        for i in chunk:
            if i in failed:
                continue
            r = got.get(i)
            rows.append({"AphiaID": i, "scientificname": r.get("scientificname") if r else None,
                         "status": r.get("status") if r else "not in WoRMS",
                         "valid_AphiaID": str(r.get("valid_AphiaID")) if r and r.get("valid_AphiaID") else None,
                         "phylum": r.get("phylum") if r else None, "retrieved": TODAY})
    return rows


def lsid_from_text(text) -> int | None:
    if not isinstance(text, str):
        return None
    for pattern in LSID_PATTERNS:
        m = pattern.search(text)
        if m:
            return int(m.group(1))
    return None


# ----------------------------------------------------------------------------------------------- publisher's name
# Route 2: the name as the publisher wrote it (verbatimScientificName), before GBIF's accepted name. GBIF often matches a name only
# to a higher rank (Liljeborgia -> "Arthropoda", Pista -> "Terebellinae") or to a homonym (Thyasira gouldi -> T. tokunagai, Japan).
# Used only for a WoRMS record in the record's phylum; otherwise GBIF's accepted name decides as before.
SAME_PHYLUM = {"sipuncula": "annelida", "echiura": "annelida", "pogonophora": "annelida"}   # GBIF phylum -> phylum in WoRMS
NOT_ONE_TAXON = re.compile(r"[/|+]|\b(or|and)\b|&(?=\s*[A-Z][a-z]+ [a-z])", re.I)
COMPLEX = re.compile(r"\b(complex|agg|aggregate|cplx|group|clade|species flock)\b", re.I)
RANK_PREFIX = re.compile(r"^(sub|infra|super)?(kingdom|phylum|class|order|family|genus|species)\s+(?=[A-Z])", re.I)
PUBLISHER_WORKERS = 2      # parallel calls to WoRMS


def clean_publisher_name(text) -> tuple[str | None, str]:
    """Publisher's name -> (name to parse, reason when it is not used)."""
    if not isinstance(text, str) or not text.strip():
        return None, "no publisher name"
    name = " ".join(urllib.parse.unquote(text).replace("\xa0", " ").replace("_", " ").split())
    if COMPLEX.search(name):
        return None, "species complex or group"
    # authors are joined by "&", "and": look for a second taxon only before the author
    before_author = re.split(r"[,(]|\b[A-Z][^ ]*\b", name[1:])[0]
    if re.search(r"[/|+]| (sub)?section |\bor\b", name) or NOT_ONE_TAXON.search(before_author):
        return None, "more than one taxon"
    return RANK_PREFIX.sub("", name), ""


def taxon_parts(text) -> list[str]:
    """The taxa of a name that holds more than one: "Cossura longocirrata/pygodactylata" -> both species of Cossura. A part that is
    only an epithet gets the genus of the first part."""
    name = " ".join(urllib.parse.unquote(text).replace("\xa0", " ").replace("_", " ").split())
    parts = [p.strip() for p in re.split(r"[/|+]|\bor\b", name) if p.strip()]
    genus = parts[0].split()[0] if parts else ""
    return [f"{genus} {p}" if re.fullmatch(r"[a-zë-]{3,}", p) else p for p in parts]


def norm_phylum(value) -> str:
    value = value.lower() if isinstance(value, str) else ""
    return SAME_PHYLUM.get(value, value)


# Records that GBIF could not place (no phylum: "Animalia" only, or no taxon at all; harvested since 2027-01-02, SOURCE_ERRORS OG-116).
# Vannmiljo publishes names without author or higher group, and GBIF gives many of them no taxon ("Chone", "Oligochaeta").
# Their taxon comes only from the publisher's id or name: a WoRMS record in one of the phyla of the database (sheet keep_phyla of
# Filters/taxon_removals_manual.xlsx). Records whose name is not one of these (phytoplankton, bacteria, "unicell 3-5 um") are left out
# and listed in GBIF/logs/unplaced_names_left_out.csv.
PHYLA_FILE = ROOT / "Filters" / "taxon_removals_manual.xlsx"
DELETED_NAME = re.compile(r"\s*-\s*slettet\s+\d\d\.\d\d\.\d{4}\s+\d\d:\d\d:\d\d", re.I)   # Norwegian "deleted" + the time, inside the name
# What a sample is, in the publisher's own words (organismQuantityType), for records without a phylum: datasetKey -> words that leave the
# record out, and words that say that the sample holds bottom animals (then a name shared with a plant or an alga means the animal).
# Vannmiljo (2027-01-02): every one of its 65,477 records without a phylum has such a type. Source: the publisher's column; confidence high.
SAMPLE_WORDS = {
    "46293000-ddd1-4c32-a1e7-b5e793223ecd": {
        "left out": {
            "planteplankton": "phytoplankton sample", "begroing": "sample of algae growing on stones (periphyton)",
            "påvekstalger": "sample of algae growing on stones (periphyton)", "makrofytter": "sample of freshwater plants",
            "kransalger": "sample of stoneworts (Charophyceae)",
            "limnisk": "freshwater sample (limnisk/lotisk)",       # only marine records (user)
        },
        "animals": ["bunnsfauna", "bunnfauna"],                    # bottom fauna
    },
}
HOMONYM_FLAG = ("GBIF has no taxon for the publisher's name and WoRMS has several taxa of this name, the accepted one in a phylum "
                "of this database is used")


def our_phyla() -> set[str]:
    table = pd.read_excel(PHYLA_FILE, sheet_name="keep_phyla", dtype="string")
    return {norm_phylum(p.strip()) for p in table["phylum"].dropna()}


def unplaced_name(text):
    """The publisher's name of a record without a phylum, written as a name: "Phakellia.ventilabrum" -> "Phakellia ventilabrum",
    "Amphitrite - slettet 04.05.2020 15:07:58 cirrata - slettet ..." -> "Amphitrite cirrata"; always with a capital."""
    if not isinstance(text, str) or not text.strip():
        return text
    name = " ".join(DELETED_NAME.sub(" ", text).split())
    name = re.sub(r"^([^\W\d_]{3,})\.([a-z]{3,})$", r"\1 \2", name)
    return name[:1].upper() + name[1:]


def sample_kind(dataset_key, quantity_type) -> tuple[str, bool]:
    """-> (why a record without a phylum is left out, or ""; True when the sample holds bottom animals), from SAMPLE_WORDS."""
    words = SAMPLE_WORDS.get(dataset_key)
    if not words or not isinstance(quantity_type, str):
        return "", False
    text = quantity_type.lower()
    why = next((reason for word, reason in words["left out"].items() if word in text), "")
    return why, not why and any(word in text for word in words["animals"])


def phylum_fits(worms_phylum, phylum, ours: set[str]) -> bool:
    """A WoRMS record is in the record's phylum; for a record without one: in one of the phyla of the database."""
    found, wanted = norm_phylum(worms_phylum), norm_phylum(phylum)
    return found == wanted if wanted else found in ours


def publisher_records(names: list[str], cache_path: Path) -> dict[str, dict]:
    """canonical name -> {"exact": [records], "taxamatch": [records]}; cached after every call. Failed calls are not cached and
    listed in WORMS_ERRORS; names without a WoRMS record are asked again after MISS_RETRY_DAYS."""
    cache = read_cache(cache_path, ["canonical", "endpoint", "records", "retrieved"])
    oldest = (dt.date.today() - dt.timedelta(days=MISS_RETRY_DAYS)).isoformat()
    cache = cache[~(cache["records"].eq("[]") & (cache["retrieved"] < oldest)).fillna(False)]
    out: dict[str, dict] = {}
    for c, e, r in zip(cache["canonical"], cache["endpoint"], cache["records"]):
        out.setdefault(c, {})[e] = json.loads(r)
    keep = ("AphiaID", "scientificname", "authority", "status", "rank", "valid_AphiaID", "valid_name", "phylum", "match_type")

    def ask(job):
        endpoint, chunk = job
        path, extra = (("AphiaRecordsByNames", [("like", "false"), ("marine_only", "false")]) if endpoint == "exact" else
                       ("AphiaRecordsByMatchNames", [("marine_only", "false")]))
        url = f"{WORMS}/{path}?" + urllib.parse.urlencode([("scientificnames[]", n) for n in chunk] + extra)
        try:
            result = http_json(url, tries=3) or [[] for _ in chunk]
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            if isinstance(e, urllib.error.HTTPError) and e.code < 500:
                raise
            if len(chunk) == 1:
                print(f"  WoRMS {path}: {e!r} for {chunk[0]!r}: not answered, GBIF's name is used in this run", flush=True)
                _worms_failed.append({"endpoint": path, "name": chunk[0], "error": repr(e), "date": TODAY})
                pd.DataFrame(_worms_failed).to_csv(WORMS_ERRORS, index=False)
                if len(_worms_failed) > MAX_WORMS_FAILED:
                    raise RuntimeError(f"More than {MAX_WORMS_FAILED} names failed at WoRMS ({WORMS_ERRORS}): the server is probably "
                                       "down or overloaded. Rerun later (nothing was cached for these names).")
                return endpoint, []
            half = len(chunk) // 2          # find the name the server fails on
            return endpoint, ask((endpoint, chunk[:half]))[1] + ask((endpoint, chunk[half:]))[1]
        if len(result) != len(chunk):
            raise RuntimeError(f"WoRMS {path} returned a list of another length")
        return endpoint, [(n, [{k: r.get(k) for k in keep} for r in (rs or []) if r]) for n, rs in zip(chunk, result)]

    def run(endpoint, todo):
        nonlocal cache
        print(f"WoRMS, publisher's names ({endpoint}): {len(todo):,} to look up", flush=True)
        jobs = [(endpoint, chunk) for chunk in batches(todo, BATCH_WORMS)]
        with concurrent.futures.ThreadPoolExecutor(PUBLISHER_WORKERS) as pool:
            for i, (e, answers) in enumerate(pool.map(ask, jobs), 1):
                for n, records in answers:
                    out.setdefault(n, {})[e] = records
                if answers:
                    cache = pd.concat([cache, pd.DataFrame([{"canonical": n, "endpoint": e, "records": json.dumps(r), "retrieved": TODAY}
                                                            for n, r in answers], dtype="string")], ignore_index=True)
                    cache.to_csv(cache_path, index=False)
                if i % 20 == 0 or i == len(jobs):
                    print(f"  {endpoint} batch {i}/{len(jobs)}", flush=True)

    run("exact", sorted(n for n in set(names) if "exact" not in out.get(n, {})))
    # close spellings only for species names: a genus that differs by one letter is usually another genus
    run("taxamatch", sorted(n for n in set(names) if " " in n and out.get(n, {}).get("exact") == [] and "taxamatch" not in out[n]))
    return out


MISUSED = re.compile(r"\bsensu\b|\bauct\b|\bnon\b|\bnot\b|misspelling", re.I)   # WoRMS records of names used for another species
UNCERTAIN = {"taxon inquirendum", "nomen dubium", "uncertain", "unassessed", "temporary name"}
TO_DECIDE = "TO DECIDE: "
SEVERAL_TAXA = "more than one taxon in the name"


def shared_group(ids: list[int]) -> tuple[int, str] | None:
    """(AphiaID, "rank name") of the lowest group that holds all these taxa, from the WoRMS classification; None when there is none."""
    lines = []
    for i in ids:
        line, node = [], http_json(f"{WORMS}/AphiaClassificationByAphiaID/{i}")
        while node:
            line.append((int(node["AphiaID"]), f"{node.get('rank')} {node.get('scientificname')}"))
            node = node.get("child")
        lines.append(line)
    shared = [x for x in lines[0] if all(x in line for line in lines[1:])] if lines and all(lines) else []
    return shared[-1] if shared else None


def fold(text) -> str:
    """Lower case, without accents: Krøyer, Kröyer, Kroyer -> kroyer; Ørsted, Oersted -> orsted."""
    text = str(text or "").lower().replace("ø", "o").replace("æ", "ae").replace("ß", "ss")
    text = "".join(ch for ch in unicodedata.normalize("NFKD", text) if not unicodedata.combining(ch))
    return re.sub(r"(?<![a-z])oe", "o", text)


def surname(authority) -> str:
    names = re.findall(r"[^\W\d_]{4,}", str(authority or ""))
    return fold(names[0]) if names else ""


def year_of(text) -> str:
    y = re.search(r"\b(1[789]\d\d|20\d\d)\b", str(text or ""))
    return y.group() if y else ""


def publisher_author(text: str) -> str:
    """The text after the name (author, year), empty when the publisher gives none."""
    rest = re.sub(r"^\S+(\s+\([^)]*\))?", "", text or "", count=1)         # genus, subgenus
    m = re.search(r"\(?[A-ZÀ-Þ][^\W\d_]{2,}.*|\b1[789]\d\d\b.*|\b20\d\d\b.*", rest)
    return m.group() if m else ""


def same_spelling(a: str, b: str) -> bool:
    """Only endings differ (ICZN art. 33.4: -i / -ii; gender endings), or hyphens, rank words, subgenus."""
    def key(n):
        n = re.sub(r"\([^)]*\)|\b(var|f|forma|subsp|ssp)\.", " ", n).lower().replace("-", "").split()
        return [n[0]] + [re.sub(r"(ii|i|us|um|a|is|e|er|ra|rum)$", "", w) for w in n[1:]] if n else []
    return key(a) == key(b)


def choose_publisher(records: dict, canonical: str, phylum, text: str, gbif_id=None, gbif_name: str = "", ours: set[str] = frozenset(),
                     animals: bool = False) -> tuple:
    """-> (record or None, rule, candidates). None = GBIF's result stays. TO_DECIDE = WoRMS does not settle the name.
    ours: the phyla of the database, for records without a phylum; animals: the sample holds bottom animals (SAMPLE_WORDS)."""
    unplaced = norm_phylum(phylum) == ""

    def usable(r):
        return phylum_fits(r.get("phylum"), phylum, ours) and r.get("status") not in LSID_SKIP_STATUS

    def ids(rows):
        return {valid_id(r) for r in rows}

    def listed(pool):
        return "; ".join(f"{r.get('AphiaID')} {r.get('scientificname')} {r.get('authority') or ''} [{r.get('status')}] -> "
                         f"{valid_id(r)} {r.get('valid_name') or ''}" for r in pool)
    if "exact" not in records:
        return None, "WoRMS did not answer", ""
    gbif_id = None if pd.isna(gbif_id) else int(gbif_id)
    pool, kind = [r for r in records.get("exact", []) if usable(r)], "exact"
    if not pool and not records.get("exact"):
        pool = [r for r in records.get("taxamatch", []) if usable(r) and taxamatch_usable(r, canonical, r.get("phylum"))]
        kind = "close spelling"
    if not pool:
        if animals and not records.get("exact"):       # a bottom animal by its sample: not left out without a look
            return None, TO_DECIDE + "not in WoRMS", listed(records.get("taxamatch", []))
        return None, "not in WoRMS in this phylum", ""
    everything, all_ids = listed(pool), ids(pool) | {r.get("AphiaID") for r in pool}
    pool = [r for r in pool if r.get("status") == "accepted" or not MISUSED.search(str(r.get("authority") or ""))]
    # a name WoRMS calls unaccepted without saying what is valid says nothing
    pool = [r for r in pool if r.get("status") == "accepted" or r.get("status") in UNCERTAIN or r.get("valid_AphiaID")]
    if not pool:
        if gbif_id in all_ids:
            return None, "no valid name in WoRMS, GBIF's result is the same taxon", everything
        a, b = canonical.split(), (gbif_name or "").split()
        if len(a) == len(b) >= 2 and a[0] == b[0] and edit_distance(canonical, gbif_name) <= 2 and gbif_id:
            return None, "no valid name in WoRMS, GBIF's is another spelling of it", everything
        return None, TO_DECIDE + "no valid name in WoRMS", everything
    # without a phylum nothing tells an animal from a plant or an alga of the same name
    others = [r for r in records.get("exact" if kind == "exact" else "taxamatch", [])
              if unplaced and not animals and r.get("status") == "accepted" and norm_phylum(r.get("phylum")) not in ours]
    if others and not any(r.get("status") == "accepted" for r in pool):
        return None, "the accepted taxon of this name belongs to another phylum", f"{everything}; {listed(others)}"
    if others:
        return None, TO_DECIDE + "also the name of a taxon in another phylum", f"{everything}; {listed(others)}"
    given = publisher_author(text)
    fits = [r for r in pool if given and surname(r.get("authority")) and surname(r.get("authority")) in fold(given)]
    if len(ids(fits)) > 1:
        fits = [r for r in fits if year_of(r.get("authority")) == year_of(given)] or fits
    same_level = len((gbif_name or "").split()) >= len(canonical.split()) and gbif_id is not None     # GBIF's name is not a higher group
    if len(ids(fits)) == 1:
        best, why = fits[0], f"{kind}, author fits"
    elif len(ids(pool)) == 1:
        best, why = pool[0], kind
        if given and surname(best.get("authority")) and valid_id(best) != gbif_id and same_level:
            return None, TO_DECIDE + "the author in WoRMS is another one", everything
    else:
        accepted = [r for r in pool if r.get("status") == "accepted"]
        if len(ids(accepted)) != 1 or gbif_id in ids(pool) or given:
            return None, TO_DECIDE + "several WoRMS records of this name", everything
        best, why = accepted[0], f"{kind}, the accepted one of several"
    if valid_id(best) == gbif_id:
        return best, why, everything if len(records.get("exact", [])) > 1 else ""
    if best.get("status") in UNCERTAIN and same_level:
        return None, TO_DECIDE + "uncertain name in WoRMS", everything
    if kind == "close spelling" and not same_spelling(canonical, best.get("scientificname") or ""):
        other_genus = canonical.split()[0] != (best.get("scientificname") or " ").split()[0]
        if same_level or (unplaced and other_genus) or edit_distance(canonical, best.get("scientificname") or "") > 1:
            return None, TO_DECIDE + "spelling differs", everything
    valid_words = re.sub(r"\([^)]*\)", "", best.get("valid_name") or "").split()
    if len(canonical.split()) >= 2 > len(valid_words) and same_level:
        return None, TO_DECIDE + "species name, WoRMS gives a higher group", everything
    return best, why, everything if len(records.get("exact", [])) > 1 else ""


BY_ID_SKIP_STATUS = {"deleted"}


def by_id_check(chosen: list, cache_path: Path) -> list:
    """The records chosen by the publisher's name: not used when WoRMS's own record of the id or of its valid id
    (AphiaRecordsByAphiaIDs) has a status in BY_ID_SKIP_STATUS (GBIF's result stays). WoRMS's search by name gives some deleted
    records as unaccepted and valid (152258 "Euchone chiade", 2026-12-25; SOURCE_ERRORS OG-76). Only "deleted": the other
    statuses of LSID_SKIP_STATUS were tested on 2026-12-25 and changed 5 records whose names lead to an unreplaced junior homonym
    (e.g. Nucula minuta -> Nucula pusilla 506642, which then had no AphiaID at all); not decided, so the name route keeps them."""
    skip = BY_ID_SKIP_STATUS
    ids = {str(i) for x in chosen if x[0] for i in (x[0].get("AphiaID"), valid_id(x[0])) if i}
    status = records_by_id(ids, cache_path, "ids from the publisher's names").drop_duplicates("AphiaID").set_index("AphiaID")["status"]
    out = []
    for best, why, others in chosen:
        bad = [f"{i} {status.get(str(i))}" for i in dict.fromkeys((best.get("AphiaID"), valid_id(best)))
               if i and status.get(str(i)) in skip] if best else []
        out.append((None, f"by id in WoRMS: {', '.join(bad)}; GBIF's result stays", others or listed_record(best)) if bad
                   else (best, why, others))
    return out


def listed_record(r: dict) -> str:
    return f"{r.get('AphiaID')} {r.get('scientificname')} {r.get('authority') or ''} [{r.get('status')}] -> {valid_id(r)} {r.get('valid_name') or ''}"


def publisher_route(pairs: pd.DataFrame, parser: pd.DataFrame, cache_path: Path, id_cache_path: Path, ours: set[str]) -> pd.DataFrame:
    """pairs: verbatimScientificName, phylum, scientificName (GBIF's match), acceptedScientificName, aphiaID_name, name_matched, animals
    (the sample holds bottom animals, SAMPLE_WORDS).
    id_cache_path: the cache of WoRMS records by id (records_by_id)."""
    cleaned = {n: clean_publisher_name(n) for n in pairs["verbatimScientificName"].dropna().unique()}

    def canonical(name):
        if not isinstance(name, str) or name not in parser.index:
            return None
        found = candidate_names(parser.loc[name].to_dict())
        return found[0] if found else None
    # names with more than one taxon: GBIF takes one of them
    several = {n: taxon_parts(n) for n, (_, why) in cleaned.items() if why == "more than one taxon"}
    parts = {p: canonical(p) for ps in several.values() for p in ps}
    part_records = publisher_records(sorted({c for c in parts.values() if c}), cache_path)

    def taxa_of(name, phylum):
        """Accepted AphiaIDs of the taxa in the name, in this phylum (parts that WoRMS does not know are left out)."""
        ids = {}
        for part in several[name]:
            records = [x for x in part_records.get(parts[part], {}).get("exact", [])
                       if phylum_fits(x.get("phylum"), phylum, ours) and x.get("status") not in LSID_SKIP_STATUS]
            best, _ = pick_record(records, None)
            if best is not None:
                ids[valid_id(best)] = f"{best['AphiaID']} {best['scientificname']} {best.get('authority') or ''} [{best['status']}] -> " \
                                      f"{valid_id(best)} {best.get('valid_name') or ''}"
        return ids
    rows = []
    for r in pairs.to_dict("records"):
        name, why = cleaned.get(r["verbatimScientificName"], (None, "no publisher name"))
        c = canonical(name) if name else None
        g = canonical(r["scientificName"])
        if name and not c:
            why = "name not parsed"
        elif name and re.fullmatch(r"[A-Z]\S+ \([A-Z][^ )]+\)( sp+\.?)?", name):
            c, why = None, "subgenus name"
        elif c and g and g != c and g.startswith(c + " "):
            c, why = None, "GBIF name is finer (epithet in another field)"
        elif (c and c == r["name_matched"] and c == canonical(r["acceptedScientificName"])
              and str(r["name_rule"]).startswith("accepted, same phylum")):
            c, why = None, "same name as GBIF's accepted name"
        rows.append({**r, "pub_canonical": c, "pub_rule": why, "pub_text": name})
    out = pd.DataFrame(rows)
    found = publisher_records(sorted(out["pub_canonical"].dropna().unique()), cache_path)
    chosen = [choose_publisher(found.get(c, {}), c, p, t, i, canonical(n) or "", ours, a) if isinstance(c, str) else (None, w, "")
              for c, p, t, w, i, n, a in zip(out["pub_canonical"], out["phylum"], out["pub_text"], out["pub_rule"], out["aphiaID_name"],
                                             out["acceptedScientificName"], out["animals"])]
    chosen = by_id_check(chosen, id_cache_path)
    out["pub_rule"] = [x[1] for x in chosen]
    out["pub_others"] = [x[2] for x in chosen]
    for i, (name, ph) in enumerate(zip(out["verbatimScientificName"], out["phylum"])):
        taxa = taxa_of(name, ph) if name in several else {}
        if len(taxa) > 1:                       # the parts are not names of the same taxon
            out.loc[i, ["pub_text", "pub_rule", "pub_others"]] = [" ".join(str(name).split()), TO_DECIDE + SEVERAL_TAXA, "; ".join(taxa.values())]
    out["aphiaID_pub"] = pd.array([valid_id(x[0]) if x[0] else None for x in chosen], dtype="Int64")
    for col, key in (("pub_matched", "scientificname"), ("pub_authority", "authority"), ("pub_status", "status"), ("pub_rank", "rank"),
                     ("pub_valid_name", "valid_name")):
        out[col] = [x[0].get(key) if x[0] else None for x in chosen]
    return out


def apply_decisions(detail: pd.DataFrame, path: Path) -> pd.DataFrame:
    """detail: one row per record that has no usable publisher id. The curator's decisions are put in (they win over the automatic
    choice); names that still need one are appended to the manual file, and the step stops before it writes anything."""
    key = decisions.row_key(detail["pub_text"], detail["phylum"]).set_axis(detail.index)
    table = decisions.read_decisions(path)
    decision = key.map(table.set_index("key")["decision"])
    # a record without a phylum gets the AphiaID decided for the same name in a phylum, when there is only one
    by_name = table[table["decision"].str.fullmatch(r"\d+").fillna(False)].assign(name=lambda t: t["key"].str.split("|").str[0])
    by_name = by_name.groupby("name")["decision"].agg(lambda d: d.iloc[0] if d.nunique() == 1 else pd.NA)
    open_name = decision.isna() & key.str.endswith("|") & detail["pub_rule"].astype("string").str.startswith(TO_DECIDE).fillna(False)
    decision[open_name] = key[open_name].str[:-1].map(by_name).astype("string")
    number = decision.notna() & decision.ne("gbif").fillna(False)
    detail.loc[number, "aphiaID_pub"] = decision[number].astype("Int64")
    detail.loc[decision.eq("gbif").fillna(False), "aphiaID_pub"] = pd.NA
    detail.loc[decision.notna(), "pub_rule"] = "decided by the curator"
    # a decision "gbif" was made for the taxon that GBIF gave then
    then = table[table["decision"].eq("gbif").fillna(False)].set_index("key")["gbif_aphiaID"]
    now = detail.assign(key=key)[decision.eq("gbif").fillna(False)].groupby("key")["aphiaID_name"].agg(id_list)
    for k in now.index[now.ne(now.index.to_series().map(then).fillna(""))]:
        print(f"  decided gbif, but GBIF's taxon is another one now: {k} (then {then.get(k)}, now {now[k]}): check {path}")

    open_rows = detail[detail["pub_rule"].astype("string").str.startswith(TO_DECIDE).fillna(False)]
    if open_rows.empty:
        print(f"{path}: all names that WoRMS does not settle have a decision")
        return detail
    open_rows = open_rows.assign(key=key[open_rows.index])

    def joined(values):
        return "; ".join(dict.fromkeys(str(v) for v in values if pd.notna(v)))
    rows = open_rows.groupby("key", sort=False).agg(
        publisher_name=("pub_text", "first"), phylum=("phylum", "first"), reason=("pub_rule", joined), worms_candidates=("pub_others", "first"))
    # a decision is used for all records of the name, also those where GBIF's name agreed with WoRMS
    every = detail.assign(key=key)[key.isin(rows.index)].groupby("key").agg(
        records=("key", "size"), datasets=("datasetKey", "nunique"), gbif_name=("acceptedScientificName", joined),
        gbif_aphiaID=("aphiaID_name", id_list), gbif_taxon=("name_matched", joined))
    rows = rows.join(every).sort_values("records", ascending=False)
    rows["reason"] = rows["reason"].str.replace(TO_DECIDE, "", regex=False)
    rows[["suggestion", "suggestion_why"]] = [decisions.suggest(r, shared_group) for r in rows.to_dict("records")]
    added = decisions.append_new(rows, path)
    stop(f"{len(rows)} publisher's names ({rows['records'].sum():,} records) that WoRMS does not settle have no decision yet ({added} new).",
         Path(path).as_posix(), "Filter column decision on empty cells; type an AphiaID, or gbif (GBIF's accepted name decides).", 8)


def settle_unplaced(df: pd.DataFrame, rec: pd.DataFrame, detail: pd.DataFrame, unplaced: pd.Series, not_ours: pd.Series, a_lsid: pd.Series,
                    ours: set[str], log_dir: Path) -> pd.Series:
    """Records without a phylum: flags those whose name is shared by several taxa (in place) and returns which records are left out: a
    sample of plants, algae or freshwater (not_ours, SAMPLE_WORDS), no AphiaID, or a publisher's id of another phylum. They are listed by name in log_dir/logs/unplaced_names_left_out.csv."""
    if not unplaced.any():
        return unplaced
    rule = detail["pub_rule"].astype("string").reindex(df.index)
    foreign = a_lsid.notna() & ~rec["lsid_phylum"].map(norm_phylum).isin(ours)
    left_out = (unplaced & (df["aphiaID"].isna() | foreign | not_ours.notna())).astype(bool)
    homonym = (unplaced & ~left_out & a_lsid.isna() & rule.str.contains("the accepted one of several", regex=False).fillna(False)).astype(bool)
    old = df.loc[homonym, "flaggedComment"].astype("string").str.strip().replace("", pd.NA)
    new = old.where(old.str.contains(HOMONYM_FLAG, regex=False).fillna(False), (old + "; " + HOMONYM_FLAG).fillna(HOMONYM_FLAG))
    df.loc[homonym, "flaggedComment"] = new
    df.loc[homonym, "flagged"] = True
    why = rule.mask(foreign, "the publisher's WoRMS id belongs to another phylum: " + rec["lsid_phylum"].astype("string").fillna("none"))
    why = not_ours.fillna(why).fillna("no name")
    log = log_dir / "logs" / "unplaced_names_left_out.csv"
    log.parent.mkdir(parents=True, exist_ok=True)
    (pd.DataFrame({"datasetKey": df["datasetKey"], "verbatimScientificName": df["verbatimScientificName"], "why": why})[left_out]
     .value_counts(dropna=False).rename("records").reset_index().to_csv(log, index=False, encoding="utf-8-sig"))
    print(f"records without a phylum at GBIF: {int((unplaced & ~left_out).sum()):,} got a taxon from the publisher's id or name "
          f"({int(homonym.sum()):,} flagged: name shared by several taxa), {int(left_out.sum()):,} left out ({log})")
    return left_out


def id_list(values) -> str:
    return "; ".join(dict.fromkeys(str(int(v)) for v in values if pd.notna(v)))


# ----------------------------------------------------------------------------------------------- main
def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--final", default="GBIF/gbif_final.parquet")
    ap.add_argument("--harvest", default="GBIF/merged_GBIF.parquet")
    ap.add_argument("--output", default=None)
    ap.add_argument("--log-dir", default="GBIF")
    ap.add_argument("--cache-dir", default="GBIF")
    ap.add_argument("--manual", default="GBIF/gbif_missing_aphiaID_manual.xlsx",
                    help="its names are parsed too (All_data/merge_all.ipynb matches it by name without author)")
    ap.add_argument("--publisher-names", default="GBIF/publisher_names_manual.xlsx",
                    help="decisions on publisher's names that WoRMS does not settle (GBIF/publisher_name_decisions.py)")
    args = ap.parse_args(argv)
    global WORMS_ERRORS
    WORMS_ERRORS = Path(args.log_dir) / "gbif_aphiaid_worms_errors.csv"
    log_dir, cache_dir = Path(args.log_dir), Path(args.cache_dir)
    log_dir.mkdir(parents=True, exist_ok=True)
    cache_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_parquet(args.final)
    print(f"{args.final}: {len(df):,} records")
    for col in ("sourceID", "datasetKey", "acceptedScientificName", "verbatimScientificName", "phylum", "flagged", "flaggedComment"):
        if col not in df.columns:
            sys.exit(f"Column {col} missing in {args.final}")
    harvest = pd.read_parquet(args.harvest, columns=["gbifID", "scientificNameID", "taxonID", "scientificName", "organismQuantityType"])
    harvest["gbifID"] = harvest["gbifID"].astype("string")
    harvest = harvest.drop_duplicates("gbifID")
    sid = df["sourceID"].astype("string")
    lsid_text, taxon_text = (sid.map(harvest.set_index("gbifID")[c]) for c in ("scientificNameID", "taxonID"))
    gbif_match = sid.map(harvest.set_index("gbifID")["scientificName"]).astype("string")
    quantity_type = sid.map(harvest.set_index("gbifID")["organismQuantityType"]).astype("string")
    not_found = int((~sid.isin(harvest["gbifID"])).sum())
    if not_found:
        sys.exit(f"{not_found:,} records of {args.final} are not in {args.harvest} (gbifID = sourceID)")
    lsid = lsid_text.map(lsid_from_text).astype("Int64")
    from_taxon_id = lsid.isna() & taxon_text.map(lsid_from_text).notna()
    lsid = lsid.fillna(taxon_text.map(lsid_from_text).astype("Int64"))
    print(f"records with a WoRMS id only in taxonID: {int(from_taxon_id.sum()):,}")
    print(f"records with a WoRMS id in scientificNameID or taxonID: {int(lsid.notna().sum()):,} "
          f"({lsid.notna().mean():.1%}; {lsid.nunique():,} ids)")

    # route 1: LSID
    lsid_map = lsid_route(sorted(lsid.dropna().astype(int).unique()), cache_dir / "worms_aphiaid_cache.csv")
    rec = pd.DataFrame({"lsid_id": lsid}).merge(lsid_map.astype({"lsid_id": "Int64"}), on="lsid_id", how="left")
    rec.index = df.index

    # the publisher's name is used for records without a usable publisher id, in datasets that are kept (step 9 removes the others)
    datasets = read_dataset_decisions()
    kept = df["datasetKey"].astype("string").str.lower().isin(set(datasets.loc[datasets["decision"].eq("keep"), "datasetKey"]))
    # records that GBIF could not place: only the publisher's id or name counts, GBIF's "Animalia" says nothing
    phylum = df["phylum"].astype("string")
    unplaced = (phylum.fillna("").str.strip().eq("")).astype(bool)
    print(f"records without a phylum at GBIF: {int(unplaced.sum()):,}, in {df.loc[unplaced, 'datasetKey'].nunique():,} datasets")
    kinds = [sample_kind(k, q) for k, q in zip(df.loc[unplaced, "datasetKey"].astype("string").str.lower(), quantity_type[unplaced])]
    not_ours = pd.Series([k[0] for k in kinds], index=df.index[unplaced], dtype="string").reindex(df.index).replace("", pd.NA)
    animals = pd.Series([k[1] for k in kinds], index=df.index[unplaced], dtype="boolean").reindex(df.index).fillna(False).astype(bool)
    # a name that a dataset uses in its bottom-fauna samples means the same animal in its other samples (Patella in surveys of seaweeds)
    name_in_dataset = df["datasetKey"].astype("string") + "|" + df["verbatimScientificName"].astype("string").str.strip().str.lower()
    animals |= (unplaced & not_ours.isna() & name_in_dataset.isin(set(name_in_dataset[animals].dropna()))).astype(bool)
    need = rec["aphiaID_lsid"].isna() & kept & not_ours.isna()

    # route 3: GBIF's accepted name
    names = df["acceptedScientificName"].astype("string")
    pairs = (pd.DataFrame({"acceptedScientificName": names, "phylum": phylum})[phylum.fillna("").str.strip().ne("")]
             .dropna(subset=["acceptedScientificName"]).drop_duplicates().reset_index(drop=True))
    to_parse = set(pairs["acceptedScientificName"])
    if Path(args.manual).exists():
        to_parse |= set(pd.read_excel(args.manual)["acceptedScientificName"].dropna().astype(str).str.strip())
    verbatim = df["verbatimScientificName"].astype("string")
    ours = our_phyla()
    verbatim[unplaced] = verbatim[unplaced].map(unplaced_name).astype("string")
    to_parse |= set(gbif_match[need].dropna().unique())
    for n in verbatim[need].dropna().unique():
        name, why = clean_publisher_name(n)
        to_parse |= {name} if name else set(taxon_parts(n)) if why == "more than one taxon" else set()
    parser = canonical_names(sorted(to_parse), cache_dir / "name_parser_cache.csv")
    by_name = name_route(pairs, parser, cache_dir / "worms_name_cache.csv")
    key = pd.DataFrame({"acceptedScientificName": names, "phylum": phylum})
    joined = key.merge(by_name, on=["acceptedScientificName", "phylum"], how="left")
    joined.index = df.index
    rec = pd.concat([rec, joined], axis=1)

    # route 2: the publisher's own name
    pub_key = ["verbatimScientificName", "scientificName", "acceptedScientificName", "phylum", "animals"]
    detail = pd.DataFrame({"verbatimScientificName": verbatim, "scientificName": gbif_match, "acceptedScientificName": names,
                           "phylum": phylum, "animals": animals, "datasetKey": df["datasetKey"]})
    detail = pd.concat([detail, rec[["aphiaID_name", "name_matched", "name_rule"]]], axis=1)[need]
    by_pub = publisher_route(detail.drop_duplicates(pub_key).drop(columns="datasetKey").reset_index(drop=True), parser,
                             cache_dir / "worms_publisher_name_cache.csv", cache_dir / "worms_aphiaid_cache.csv", ours)
    index = detail.index
    detail = detail.merge(by_pub.drop(columns=["aphiaID_name", "name_matched", "name_rule"]), on=pub_key, how="left").set_axis(index)
    detail = apply_decisions(detail, Path(args.publisher_names))

    a_lsid = rec["aphiaID_lsid"].astype("Int64")
    a_name = pd.to_numeric(rec["aphiaID_name"], errors="coerce").astype("Int64")
    a_gbif, a_pub = a_name, detail["aphiaID_pub"].astype("Int64").reindex(df.index)
    a_name = a_pub.fillna(a_gbif)              # publisher's name, else GBIF's accepted name
    first, second = (a_lsid, a_name) if LSID_FIRST else (a_name, a_lsid)
    aphia = first.fillna(second)
    label_first, label_second = ("scientificNameID", "name") if LSID_FIRST else ("name", "scientificNameID")
    source = pd.Series(pd.NA, index=df.index, dtype="string")
    source[second.notna()] = label_second
    source[first.notna()] = label_first

    changed = (a_pub.notna() & (a_pub != a_gbif).fillna(True)).astype(bool)
    print(f"records whose AphiaID comes from the publisher's name and differs from GBIF's name: {int(changed.sum()):,}")
    print("publisher's name:", detail["pub_rule"].value_counts().to_dict())
    (detail[changed[need]].groupby(["verbatimScientificName", "acceptedScientificName", "phylum", "aphiaID_name", "name_matched", "aphiaID_pub",
                                    "pub_valid_name", "pub_rule", "pub_matched", "pub_authority", "pub_status", "pub_others"], dropna=False)
     .agg(records=("datasetKey", "size"), datasets=("datasetKey", "nunique")).reset_index().sort_values("records", ascending=False)
     .to_csv(log_dir / "gbif_aphiaid_publisher_names.csv", index=False))
    df["aphiaID"] = aphia.astype("Int64")
    flagged = flag_unused_ids(df, rec)
    print(f"records flagged because their publisher's WoRMS id is not used: {flagged:,}")
    left_out = settle_unplaced(df, rec, detail, unplaced, not_ours, a_lsid, ours, log_dir)
    out = args.output or args.final
    df[~left_out].reset_index(drop=True).to_parquet(out, index=False)
    rec, aphia, source, a_lsid, a_name = (x[~left_out] for x in (rec, aphia, source, a_lsid, a_name))

    # logs
    rec["aphiaID"] = aphia
    rec["aphiaIDSource"] = source
    rec["records"] = 1
    log = (rec.assign(lsid_id=rec["lsid_id"].astype("string"))
           .groupby(["acceptedScientificName", "phylum", "lsid_id", "aphiaID", "aphiaIDSource", "aphiaID_lsid",
                     "aphiaID_name", "name_rule", "name_matched", "lsid_name", "lsid_status", "lsid_phylum"],
                    dropna=False)["records"].sum().reset_index().sort_values("records", ascending=False))
    log.to_csv(log_dir / "gbif_aphiaid_log.csv", index=False)
    conflict = a_lsid.notna() & a_name.notna() & (a_lsid != a_name)
    conflicts = log[log["aphiaID_lsid"].notna() & log["aphiaID_name"].notna() &
                    (pd.to_numeric(log["aphiaID_lsid"]) != pd.to_numeric(log["aphiaID_name"]))]
    conflicts.to_csv(log_dir / "gbif_aphiaid_conflicts.csv", index=False)

    print(f"Wrote {out}")
    print("aphiaID source:", source.value_counts(dropna=False).to_dict())
    print(f"records where the two routes differ: {int(conflict.sum()):,} "
          f"({conflicts.shape[0]:,} name/id combinations; {log_dir / 'gbif_aphiaid_conflicts.csv'})")
    print(f"records without aphiaID: {int(aphia.isna().sum()):,} "
          f"({rec.loc[aphia.isna(), 'acceptedScientificName'].nunique():,} names)")
    print("EMPTY_COUNT:", int(aphia.isna().sum()))


if __name__ == "__main__":
    main()
