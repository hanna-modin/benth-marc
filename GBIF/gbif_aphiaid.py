"""AphiaIDs for the GBIF records, independent of GBIF's taxonomy (replaces gbifID_to_aphiaID.R, 2026-12-12).

Why: gbifID_to_aphiaID.R looked up each acceptedTaxonKey with rgbif::name_usage(), which only knows the legacy GBIF
Backbone and is deprecated in rgbif 3.9 (GBIF moved to the Catalogue of Life eXtended Release, COL XR). Everything it
needed from GBIF (the accepted name and the phylum) is already in every downloaded record, under either taxonomy.

Two routes, per record:
1. LSID: the publisher's WoRMS identifier in scientificNameID (urn:lsid:marinespecies.org:taxname:<AphiaID>, or a
   marinespecies.org URL with the id), read from the harvest file (GBIF/merged_GBIF.parquet, joined on gbifID =
   sourceID). The id is replaced by its valid_AphiaID (WoRMS AphiaRecordsByAphiaIDs).
2. Name: GBIF's accepted name (acceptedScientificName) without author (GBIF name parser; for varieties and forms also
   the spelling with the marker, as WoRMS writes them), matched exactly in WoRMS (AphiaRecordsByNames, like=false,
   marine_only=false). Homonym-safe choice (as in gbifID_to_aphiaID.R since 2026-12-12): 1) accepted record in the
   record's phylum, 2) any record in that phylum, 3) an accepted record, 4) the first record; its valid_AphiaID.

Which route wins is set by LSID_FIRST (default True: the publisher's own identifier). Records where both routes give
an AphiaID that differ are listed in GBIF/gbif_aphiaid_conflicts.csv. Records left without an AphiaID go on to the
manual file as before (All_data/merge_all.ipynb, GBIF/gbif_missing_aphiaID_manual.xlsx).

Caches (in git; they only speed up reruns): GBIF/name_parser_cache.csv (name -> canonical names),
GBIF/worms_name_cache.csv (canonical name + phylum -> chosen record; names without a WoRMS record are not cached, so
they are tried again), GBIF/worms_aphiaid_cache.csv (AphiaID -> status, valid_AphiaID, phylum). Delete them to look
everything up again (e.g. after a WoRMS update).

Usage (from the repo root):  python GBIF/gbif_aphiaid.py [--final GBIF/gbif_final.parquet]
    [--harvest GBIF/merged_GBIF.parquet] [--output <parquet>] [--log-dir GBIF] [--cache-dir GBIF]
--output defaults to --final (the column aphiaID is filled in place, as gbifID_to_aphiaID.R did).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import pandas as pd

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
LSID_SKIP_STATUS = {"junior homonym", "unreplaced junior homonym", "quarantined", "misapplication", "nomen nudum",
                    "unavailable name", "not in WoRMS"}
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
# their own count as "no record" and are listed in WORMS_ERRORS (they then go through taxamatch / the manual file).
WORMS_ERRORS = Path(__file__).resolve().parent / "gbif_aphiaid_worms_errors.csv"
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
        cache.to_csv(cache_path, index=False)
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


def lsid_route(ids: list[int], cache_path: Path) -> pd.DataFrame:
    """AphiaID from scientificNameID -> its valid AphiaID."""
    cols = ["AphiaID", "scientificname", "status", "valid_AphiaID", "phylum", "retrieved"]
    cache = read_cache(cache_path, cols)
    todo = sorted(set(map(str, ids)) - set(cache["AphiaID"].dropna()))
    print(f"WoRMS by AphiaID: {len(ids) - len(todo):,} ids from the cache, {len(todo):,} to look up")
    rows = fetch_ids(todo)
    if rows:
        cache = pd.concat([cache, pd.DataFrame(rows, dtype="string")], ignore_index=True)
    # the valid records the publisher ids point to (a synonym can point to a quarantined record)
    targets = cache.loc[cache["AphiaID"].isin(set(map(str, ids))), "valid_AphiaID"].dropna()
    more = sorted(set(targets) - set(cache["AphiaID"].dropna()))
    rows = fetch_ids(more)
    if rows:
        cache = pd.concat([cache, pd.DataFrame(rows, dtype="string")], ignore_index=True)
    if len(todo) + len(more):
        cache.to_csv(cache_path, index=False)
    status = cache.set_index("AphiaID")["status"]
    c = cache[cache["AphiaID"].isin(set(map(str, ids)))].copy()
    c["lsid_id"] = c["AphiaID"].astype(int)
    c["target_status"] = c["valid_AphiaID"].map(status)
    # valid_AphiaID; not used: ids WoRMS does not know, without a valid id, or whose own or target status is in
    # LSID_SKIP_STATUS
    c["aphiaID_lsid"] = pd.to_numeric(c["valid_AphiaID"], errors="coerce").astype("Int64")
    c.loc[c["status"].isin(LSID_SKIP_STATUS) | c["target_status"].isin(LSID_SKIP_STATUS) |
          c["target_status"].isna(), "aphiaID_lsid"] = pd.NA
    return c.rename(columns={"scientificname": "lsid_name", "status": "lsid_status", "phylum": "lsid_phylum"})[
        ["lsid_id", "aphiaID_lsid", "lsid_name", "lsid_status", "lsid_phylum"]]


def fetch_ids(ids: list[str]) -> list[dict]:
    rows = []
    for chunk in batches(ids, BATCH_WORMS):
        query = urllib.parse.urlencode([("aphiaids[]", i) for i in chunk])
        result = http_json(f"{WORMS}/AphiaRecordsByAphiaIDs?{query}") or []
        got = {str(r["AphiaID"]): r for r in result if r}
        for i in chunk:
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
    args = ap.parse_args(argv)
    log_dir, cache_dir = Path(args.log_dir), Path(args.cache_dir)
    log_dir.mkdir(parents=True, exist_ok=True)
    cache_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_parquet(args.final)
    print(f"{args.final}: {len(df):,} records")
    for col in ("sourceID", "acceptedScientificName", "phylum"):
        if col not in df.columns:
            sys.exit(f"Column {col} missing in {args.final}")
    harvest = pd.read_parquet(args.harvest, columns=["gbifID", "scientificNameID"])
    harvest["gbifID"] = harvest["gbifID"].astype("string")
    harvest = harvest.drop_duplicates("gbifID")
    sid = df["sourceID"].astype("string")
    lsid_text = sid.map(harvest.set_index("gbifID")["scientificNameID"])
    not_found = int((~sid.isin(harvest["gbifID"])).sum())
    if not_found:
        sys.exit(f"{not_found:,} records of {args.final} are not in {args.harvest} (gbifID = sourceID)")
    lsid = lsid_text.map(lsid_from_text).astype("Int64")
    print(f"records with a WoRMS id in scientificNameID: {int(lsid.notna().sum()):,} "
          f"({lsid.notna().mean():.1%}; {lsid.nunique():,} ids)")

    # route 1: LSID
    lsid_map = lsid_route(sorted(lsid.dropna().astype(int).unique()), cache_dir / "worms_aphiaid_cache.csv")
    rec = pd.DataFrame({"lsid_id": lsid}).merge(lsid_map.astype({"lsid_id": "Int64"}), on="lsid_id", how="left")
    rec.index = df.index

    # route 2: name
    names = df["acceptedScientificName"].astype("string")
    phylum = df["phylum"].astype("string")
    pairs = (pd.DataFrame({"acceptedScientificName": names, "phylum": phylum})
             .dropna(subset=["acceptedScientificName"]).drop_duplicates().reset_index(drop=True))
    to_parse = set(pairs["acceptedScientificName"])
    if Path(args.manual).exists():
        to_parse |= set(pd.read_excel(args.manual)["acceptedScientificName"].dropna().astype(str).str.strip())
    parser = canonical_names(sorted(to_parse), cache_dir / "name_parser_cache.csv")
    by_name = name_route(pairs, parser, cache_dir / "worms_name_cache.csv")
    key = pd.DataFrame({"acceptedScientificName": names, "phylum": phylum})
    joined = key.merge(by_name, on=["acceptedScientificName", "phylum"], how="left")
    joined.index = df.index
    rec = pd.concat([rec, joined], axis=1)

    a_lsid = rec["aphiaID_lsid"].astype("Int64")
    a_name = pd.to_numeric(rec["aphiaID_name"], errors="coerce").astype("Int64")
    first, second = (a_lsid, a_name) if LSID_FIRST else (a_name, a_lsid)
    aphia = first.fillna(second)
    label_first, label_second = ("scientificNameID", "name") if LSID_FIRST else ("name", "scientificNameID")
    source = pd.Series(pd.NA, index=df.index, dtype="string")
    source[second.notna()] = label_second
    source[first.notna()] = label_first

    df["aphiaID"] = aphia.astype("Int64")
    out = args.output or args.final
    df.to_parquet(out, index=False)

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
