"""Translate the GBIF taxon keys of GBIFharvest.R from the legacy GBIF Backbone to COL XR (2026-12-12).

GBIFharvest.R filters the download by phylum keys (taxon_keys) and leaves out non-benthic taxa (exclude_classes,
exclude_orders, exclude_families, exclude_genera, exclude_species). These are legacy Backbone keys (numeric). With COL
XR (checklistKey 7ddf754f-d193-4cc9-b351-99906754a03b, user decision 2026-12-12) every key must be a COL XR key.

For each key: its Backbone record (GBIF species API v1: name, authorship, rank, status, classification), the best COL
XR match (species match API v2 with checklistKey, name + rank + higher classification; the accepted usage when the
match is a synonym), and the PRESENT records north of 62 N under both keys (occurrence search, checklistKey). Rows
that need a look get `review` reasons: no match, match type not EXACT, confidence < 90, other rank, synonym (the
accepted key is suggested), other phylum, Backbone key not accepted, record counts differ by more than 10 %.

Review file GBIF/gbif_taxon_keys_manual.xlsx (curator columns kept when the script is run again, matched on list +
backbone_key): `decision` (empty = use suggested_colxr_key; `drop` = leave the taxon out of the list; or another COL
XR key in `colxr_key_curator`), `note`. GBIFharvest.R reads the final keys from it.

Usage (repo root): python GBIF/gbif_taxon_keys.py   (about 10 minutes: ~5 web requests per key)
"""
from __future__ import annotations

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
BACKBONE = "d7dddbf4-2cf0-4f39-9b2a-bb099caae36c"
SCRIPT = Path("GBIF/GBIFharvest.R")
OUT = Path("GBIF/gbif_taxon_keys_manual.xlsx")
LISTS = ["taxon_keys", "exclude_classes", "exclude_orders", "exclude_families", "exclude_genera", "exclude_species"]
CURATOR = ["decision", "colxr_key_curator", "note"]
USER_AGENT = "benth-marc-pipeline (https://github.com/hanna-modin/benth-marc)"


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


def keys_from_script() -> list[tuple[str, int]]:
    text = SCRIPT.read_text(encoding="utf-8")
    out = []
    for name in LISTS:
        m = re.search(name + r" <- c\((.*?)\n\)", text, re.S)
        if not m:
            raise SystemExit(f"{name} not found in {SCRIPT}")
        body = re.sub(r"#[^\n]*", "", m.group(1))            # drop comments (phylum names)
        keys = [int(k) for k in re.findall(r"\d+", body)]
        out += [(name, k) for k in dict.fromkeys(keys)]
    return out


def count(checklist: str, key) -> int | None:
    d = get("https://api.gbif.org/v1/occurrence/search",
            {"checklistKey": checklist, "taxonKey": key, "decimalLatitude": "62,90", "hasCoordinate": "true",
             "occurrenceStatus": "PRESENT", "limit": 0})
    return d["count"] if d else None


def translate(list_name: str, key: int) -> dict:
    b = get(f"https://api.gbif.org/v1/species/{key}") or {}
    row = {"list": list_name, "backbone_key": key, "name": b.get("canonicalName") or b.get("scientificName"),
           "authorship": b.get("authorship"), "rank": b.get("rank"), "backbone_status": b.get("taxonomicStatus"),
           "kingdom": b.get("kingdom"), "phylum": b.get("phylum"), "class": b.get("class")}
    params = {"checklistKey": COL_XR, "scientificName": row["name"] or "", "taxonRank": row["rank"] or ""}
    if row["authorship"]:
        params["scientificNameAuthorship"] = row["authorship"]
    for rank in ("kingdom", "phylum", "class", "order", "family", "genus"):
        if b.get(rank) and (rank != row["rank"].lower() if row["rank"] else True):
            params[rank] = b[rank]
    m = get("https://api.gbif.org/v2/species/match", params) or {}
    usage, accepted = m.get("usage") or {}, m.get("acceptedUsage") or {}
    diag = m.get("diagnostics") or {}
    cls = {c.get("rank"): c.get("name") for c in m.get("classification") or []}
    row.update({"colxr_key": usage.get("key"), "colxr_name": usage.get("canonicalName") or usage.get("name"),
                "colxr_rank": usage.get("rank"), "colxr_status": usage.get("status"),
                "colxr_accepted_key": accepted.get("key"), "colxr_accepted_name": accepted.get("canonicalName")
                or accepted.get("name"), "colxr_phylum": cls.get("PHYLUM"), "match_type": diag.get("matchType"),
                "confidence": diag.get("confidence")})
    row["records_backbone_N62"] = count(BACKBONE, key)
    return suggest(row, fetch_counts=True)


# Taxa that COL XR does not have at the same rank, with an equivalent group checked by hand (2026-12-12):
# Calanoida = superorder Gymnoplea (its only order; 332,880 vs 341,980 PRESENT records N of 62),
# Arguloida = class Branchiura (its only order; 138 vs 137). COL XR has no copepod orders (Calanus finmarchicus:
# Copepoda > Neocopepoda > Gymnoplea > Calanidae) and no Stylommatophora (Arion: Eupulmonata > Arionoidei).
KNOWN_EQUIVALENTS = {"Calanoida": ("7NF5Y", "Gymnoplea"), "Arguloida": ("V9X8L", "Branchiura")}
RANK_ORDER = ["DOMAIN", "KINGDOM", "PHYLUM", "SUBPHYLUM", "SUPERCLASS", "CLASS", "SUBCLASS", "INFRACLASS",
              "SUBTERCLASS", "SUPERORDER", "ORDER", "SUBORDER", "INFRAORDER", "SUPERFAMILY", "FAMILY", "SUBFAMILY",
              "TRIBE", "GENUS", "SUBGENUS", "SPECIES", "SUBSPECIES", "VARIETY", "FORM"]


def suggest(row: dict, fetch_counts: bool) -> dict:
    """suggested_colxr_key + review. No suggestion when the match is a higher rank or another name: excluding the
    matched group would drop far more than the Backbone taxon (e.g. Arguloida -> Arthropoda)."""
    reasons = []
    rank, crank = row.get("rank") or "", row.get("colxr_rank") or ""
    higher = (rank in RANK_ORDER and crank in RANK_ORDER and RANK_ORDER.index(crank) < RANK_ORDER.index(rank))
    other_name = bool(row.get("colxr_name")) and str(row["colxr_name"]).lower() != str(row.get("name") or "").lower()
    if row.get("name") in KNOWN_EQUIVALENTS:
        sugg, name = KNOWN_EQUIVALENTS[row["name"]]
        reasons.append(f"not in COL XR at this rank; equivalent checked by hand: {name} ({sugg})")
    elif row.get("match_type") == "HIGHERRANK" or higher or (row.get("match_type") == "VARIANT" and other_name):
        sugg = None
        reasons.append("NO SAFE SUGGESTION (match is a higher rank or another name): decide drop or a key")
    else:
        sugg = row.get("colxr_accepted_key") or row.get("colxr_key")
    if fetch_counts or sugg != row.get("suggested_colxr_key"):
        row["records_colxr_N62"] = count(COL_XR, sugg) if sugg else None
    row["suggested_colxr_key"] = sugg
    if not row["colxr_key"]:
        reasons.append("no COL XR match")
    else:
        if row["match_type"] != "EXACT":
            reasons.append(f"match type {row['match_type']}")
        if (row["confidence"] or 0) < 90:
            reasons.append(f"confidence {row['confidence']}")
        if (row["colxr_rank"] or "") != (row["rank"] or ""):
            reasons.append(f"rank {row['rank']} -> {row['colxr_rank']}")
        if row["colxr_accepted_key"]:
            reasons.append(f"synonym in COL XR: accepted {row['colxr_accepted_name']}")
        if row["phylum"] and row["colxr_phylum"] and row["phylum"] != row["colxr_phylum"]:
            reasons.append(f"phylum {row['phylum']} -> {row['colxr_phylum']}")
    if row["backbone_status"] and row["backbone_status"] != "ACCEPTED":
        reasons.append(f"Backbone status {row['backbone_status']}")
    nb = 0 if pd.isna(row.get("records_backbone_N62")) else int(row["records_backbone_N62"])
    nc = 0 if pd.isna(row.get("records_colxr_N62")) else int(row["records_colxr_N62"])
    if max(nb, nc) >= 20 and abs(nb - nc) > 0.1 * max(nb, nc):
        reasons.append(f"records N of 62 differ ({nb:,} vs {nc:,})")
    row["review"] = "; ".join(reasons)
    return row


def main():
    if "--resuggest" in sys.argv:          # recompute suggestions/review from the existing file (no species match)
        df = pd.read_excel(OUT, sheet_name="keys")
        df = pd.DataFrame([suggest({k: (None if pd.isna(v) else v) for k, v in r.items()}, fetch_counts=False)
                           for r in df.to_dict("records")])
    else:
        keys = keys_from_script()
        print(f"{len(keys)} keys in {SCRIPT}")
        rows = []
        for i, (list_name, key) in enumerate(keys, 1):
            rows.append(translate(list_name, key))
            if i % 25 == 0 or i == len(keys):
                print(f"  {i}/{len(keys)}")
        df = pd.DataFrame(rows)
    for c in CURATOR:
        df[c] = pd.NA
    if OUT.exists():                                          # keep the curator's columns
        old = pd.read_excel(OUT, sheet_name="keys")
        old = old[["list", "backbone_key", *CURATOR]].set_index(["list", "backbone_key"])
        idx = df.set_index(["list", "backbone_key"]).index
        for c in CURATOR:
            df[c] = old[c].reindex(idx).values
    first = ["list", "name", "rank", "backbone_key", "suggested_colxr_key", "decision", "colxr_key_curator", "note",
             "review"]
    df = df[first + [c for c in df.columns if c not in first]]
    readme = pd.DataFrame({"column": [
        "list", "name / rank / authorship", "backbone_key", "suggested_colxr_key", "decision", "colxr_key_curator",
        "note", "review", "colxr_*", "match_type / confidence", "records_*_N62"], "meaning": [
        "list in GBIF/GBIFharvest.R (taxon_keys = phyla to download; exclude_* = taxa left out)",
        "legacy GBIF Backbone record of the key", "legacy Backbone key (numeric)",
        "COL XR key suggested by GBIF's species match (the accepted usage when the match is a synonym)",
        "CURATOR: empty = use suggested_colxr_key; drop = leave this taxon out of the list; key = use colxr_key_curator",
        "CURATOR: COL XR key to use instead (decision = key)", "CURATOR: free text",
        "why the row needs a look (empty = exact match, same rank, accepted, same phylum, similar record counts)",
        "COL XR match: key, name, rank, status, accepted usage, phylum", "species match diagnostics",
        "PRESENT records north of 62 N under the Backbone key and under the suggested COL XR key (GBIF search API)"]})
    with pd.ExcelWriter(OUT) as w:
        df.to_excel(w, sheet_name="keys", index=False)
        readme.to_excel(w, sheet_name="readme", index=False)
    print(f"Wrote {OUT}: {len(df)} rows, {int((df['review'] != '').sum())} with a review reason")
    print(df.loc[df["review"] != "", ["list", "name", "rank", "colxr_name", "colxr_rank", "review"]].to_string())


if __name__ == "__main__":
    main()
