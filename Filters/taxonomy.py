"""Taxonomy columns from the validated nomenclature, and specificEpithet (used by Filters/filters.ipynb).

accepted_taxonomy(): one row per accepted AphiaID (valid_AphiaID) of Validate_nomenclature/validated_nomenclature_manual.xlsx.
    The file has one row per AphiaID found in the data, so an accepted taxon can have several rows (its own and its
    synonyms'). Rank, status, unacceptreason, classification and environment flags must come from the accepted taxon's
    OWN row (AphiaID == valid_AphiaID): a synonym row holds the synonym's values (e.g. 'Caecidotea phreatica' row:
    genus Caecidotea, status 'superseded combination', for the accepted Conasellus phreaticus). Until 2026-12-10
    filters.ipynb took the first row per valid_AphiaID, which was a synonym row for 45 accepted taxa (taxonRank wrong in
    17,262 records, taxonomicStatus in 20,066, genus in 1,841). For the few accepted taxa without an own row, the
    first row is used (only the valid_* fields of that row are certain) and they are listed.

fill_specific_epithet(): user decision 2 (2026-12-07): specificEpithet from WoRMS for ALL records at species rank or
    below; infraspecific ranks get the epithet of the parent species (WoRMS parentNameUsageID, as in
    arctic-benthic-hotspots Subspecies/subspecies.ipynb); source values that differ are replaced and logged; empty above
    species rank. a-b-h then groups to species with genus + specificEpithet.
    - Species: the epithet of the accepted name (valid_name without the genus and a subgenus in parentheses), e.g.
      'Golfingia (Golfingia) vulgaris' -> vulgaris.
    - Subspecies, Variety, Forma (and the rarer infraspecific ranks): the parent's epithet. The parent is looked up by
      parentNameUsageID of the accepted taxon's row, in the nomenclature file or, if absent, the WoRMS REST API
      (cached in PARENT_CACHE). If the parent is itself infraspecific, its parent is used, up to the species. Where the
      parent's epithet differs from the second word of the infraspecific name, the parent wins and the case is listed
      in the review csv; where no parent is found, the second word of the name is used and listed.
"""
import json
import time
import urllib.request
from pathlib import Path

import pandas as pd

TAXONOMY_FIELDS = ["status", "unacceptreason", "rank", "phylum", "class", "order", "family", "genus", "valid_authority",
                   "valid_name", "isMarine", "isBrackish", "parentNameUsageID"]
INFRASPECIFIC = {"Subspecies", "Variety", "Subvariety", "Forma", "Subforma", "Natio", "Mutatio", "Form"}
SPECIES = "Species"
PARENT_CACHE = Path("Filters/specific_epithet_worms_cache.csv")
WORMS_URL = "https://www.marinespecies.org/rest/AphiaRecordByAphiaID/{}"


def accepted_taxonomy(nomenclature):
    """One row per valid_AphiaID: the accepted taxon's own row, else (listed) the first row with that valid_AphiaID."""
    table = nomenclature.dropna(subset=["valid_AphiaID"]).copy()
    table["valid_AphiaID"] = pd.to_numeric(table["valid_AphiaID"]).astype("int64")
    table["AphiaID"] = pd.to_numeric(table["AphiaID"], errors="coerce").astype("Int64")
    own = table[table["AphiaID"].eq(table["valid_AphiaID"]).fillna(False)].drop_duplicates("valid_AphiaID")
    rest = table[~table["valid_AphiaID"].isin(own["valid_AphiaID"])].drop_duplicates("valid_AphiaID")
    if len(rest):
        print(f"{len(rest)} accepted AphiaIDs have no own row in the nomenclature file; their rank, status and "
              f"classification come from a synonym's row: {sorted(rest['valid_AphiaID'].tolist())}")
    return pd.concat([own, rest]).set_index("valid_AphiaID")


def name_epithet(name):
    """Second word of a scientific name, ignoring a subgenus in parentheses: 'Golfingia (Golfingia) vulgaris' -> 'vulgaris'."""
    if pd.isna(name):
        return pd.NA
    words = [w for w in str(name).split() if not (w.startswith("(") and w.endswith(")"))]
    return words[1] if len(words) >= 2 else pd.NA


def _read_cache(path):
    if Path(path).exists():
        cache = pd.read_csv(path, dtype={"AphiaID": "int64"})
        return {int(r.AphiaID): r._asdict() for r in cache.itertuples(index=False)}
    return {}


def _worms_record(aphia_id, cache, path, pause=0.2):
    if aphia_id in cache:
        return cache[aphia_id]
    with urllib.request.urlopen(WORMS_URL.format(aphia_id), timeout=60) as response:
        body = response.read().decode("utf-8")
    record = json.loads(body) if body.strip() else {}
    row = {"AphiaID": aphia_id, "scientificname": record.get("scientificname"), "rank": record.get("rank"),
           "status": record.get("status"), "valid_AphiaID": record.get("valid_AphiaID"),
           "parentNameUsageID": record.get("parentNameUsageID"),
           "retrieved": time.strftime("%Y-%m-%d")}
    cache[aphia_id] = row
    pd.DataFrame(cache.values()).to_csv(path, index=False)
    time.sleep(pause)
    return row


def _species_ancestor(aphia_id, nomenclature_rows, cache, cache_path, max_steps=4):
    """Follow parentNameUsageID from an infraspecific taxon up to the species; returns (species record dict, path)."""
    current = aphia_id
    path = []
    for _ in range(max_steps):
        if current in nomenclature_rows.index:
            row = nomenclature_rows.loc[current]
            record = {"AphiaID": current, "scientificname": row["scientificname"], "rank": row["rank"],
                      "parentNameUsageID": row["parentNameUsageID"], "source": "nomenclature file"}
        else:
            record = dict(_worms_record(int(current), cache, cache_path), source="WoRMS API")
        path.append(f"{record['scientificname']} ({record['rank']}, {record['source']})")
        if record["rank"] == SPECIES:
            return record, path
        if record["rank"] not in INFRASPECIFIC or pd.isna(record["parentNameUsageID"]):
            return None, path
        current = int(record["parentNameUsageID"])
    return None, path


def species_epithets(taxonomy, nomenclature, cache_path=PARENT_CACHE):
    """specificEpithet per accepted AphiaID (Series) and a review table of the infraspecific cases."""
    rank = taxonomy["rank"].astype("string").str.strip()
    epithet = pd.Series(pd.NA, index=taxonomy.index, dtype="string")
    species = rank.eq(SPECIES).fillna(False)
    epithet[species] = taxonomy.loc[species, "valid_name"].map(name_epithet).astype("string")

    nomenclature_rows = nomenclature.dropna(subset=["AphiaID"]).copy()
    nomenclature_rows["AphiaID"] = pd.to_numeric(nomenclature_rows["AphiaID"]).astype("int64")
    nomenclature_rows = nomenclature_rows.drop_duplicates("AphiaID").set_index("AphiaID")
    cache = _read_cache(cache_path)
    review = []
    for aphia_id in taxonomy.index[rank.isin(INFRASPECIFIC).fillna(False)]:
        name = taxonomy.at[aphia_id, "valid_name"]
        from_name = name_epithet(name)
        parent_id = taxonomy.at[aphia_id, "parentNameUsageID"]
        if pd.isna(parent_id):
            parent, path = None, []
        else:
            parent, path = _species_ancestor(int(parent_id), nomenclature_rows, cache, cache_path)
        from_parent = name_epithet(parent["scientificname"]) if parent else pd.NA
        value = from_parent if pd.notna(from_parent) else from_name
        epithet[aphia_id] = value
        problem = ("no species parent found: second word of the name used" if pd.isna(from_parent)
                   else "parent's epithet differs from the name's second word: parent used" if from_parent != from_name
                   else None)
        review.append({"acceptedAphiaID": aphia_id, "valid_name": name, "rank": rank[aphia_id],
                       "parentNameUsageID": parent_id, "parent_path": " -> ".join(path),
                       "epithet_from_parent": from_parent, "epithet_from_name": from_name,
                       "specificEpithet": value, "problem": problem})
    return epithet, pd.DataFrame(review)


def fill_specific_epithet(data, taxonomy, nomenclature, cache_path=PARENT_CACHE):
    """Set data['specificEpithet'] from the accepted taxon (decision 2). Returns (data, change log, review table)."""
    epithet, review = species_epithets(taxonomy, nomenclature, cache_path)
    accepted = pd.to_numeric(data["acceptedAphiaID"], errors="coerce").astype("Int64")
    new = accepted.map(epithet).astype("string")
    old = data["specificEpithet"].astype("string").str.strip().replace("", pd.NA)
    changed = ~((old == new).fillna(False) | (old.isna() & new.isna()))
    action = pd.Series(pd.NA, index=data.index, dtype="string")
    action[changed & old.isna()] = "filled"
    action[changed & old.notna() & new.notna()] = "replaced"
    action[changed & old.notna() & new.isna()] = "emptied (above species rank)"
    log = (pd.DataFrame({"sourceDatabase": data["sourceDatabase"], "acceptedAphiaID": accepted,
                         "acceptedScientificName": data["acceptedScientificName"], "taxonRank": data["taxonRank"],
                         "old": old, "new": new, "action": action})[changed]
           .groupby(["action", "sourceDatabase", "acceptedAphiaID", "acceptedScientificName", "taxonRank", "old", "new"],
                    dropna=False).size().rename("records").reset_index())
    data["specificEpithet"] = new
    return data, log, review
