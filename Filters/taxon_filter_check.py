"""Check the taxonomic filter against WoRMS BEFORE it is applied (pipeline step between functional_groups.r and filters.ipynb).

The filter = four lists that Filters/filters.ipynb applies: `decision` = remove in validated_nomenclature_manual.xlsx, `remove` = x in
functional_groups_manual.xlsx, and the sheets `keep_phyla` and `remove` (with `exceptions`) of taxon_removals_manual.xlsx. The
rules with harvest = x (large groups) are also left out at both harvests. This step changes none of them and removes no records: it compares them with WoRMS
(functional groups, isMarine / isBrackish / isFreshwater / isTerrestrial, isExtinct, parasitism) and with each other.

WoRMS verdict per taxon (the same criteria as the `remove` = x decisions in the two manual files):
  reasons to remove: "not marine" (neither isMarine nor isBrackish is 1, and isMarine = 0 or freshwater / terrestrial = 1),
      "extinct" (isExtinct = 1), "pelagic" (functional groups of the adult stage, or of polyp / medusa / colony when no
      adult stage is given, include plankton / nekton / neuston and no benthic group), "parasitic" (Ecological interactions = parasitic),
      NOT_APPLICABLE (no parasitism stated, but the only functional group is "not applicable", as for many parasites; counts as
      "parasitic" when a rule's reason is checked)
  "benthic": none of these, marine or brackish, and a benthic (or benthopelagic) group for those stages
  "no information": neither
WoRMS attributes are incomplete and often inherited from a higher taxon, so a verdict is a reason to look, not a proof.

Problems that need a decision (sheet `review` of Filters/taxon_filter_manual.xlsx, one row per taxon):
  1 marked harvest = x, but also in sheet not_removed (kept by decision)
  2 kept by the filter, but WoRMS gives a reason to remove it (taxa in the merged data)
  3 removed by the filter, but WoRMS says benthic (taxa in the merged data)
  4 excluded at the harvest, but WoRMS says benthic (taxa in the raw OBIS download; vertebrates are not checked)
  5 rule contradicted by WoRMS (rules for a genus or species, not already listed above)
  6 rule cannot match (since 2026-12-21): WoRMS has no taxon of that name at that rank, or (rules for acceptedScientificName)
    WoRMS accepts the taxon under another name; such a rule removes nothing. Not asked for harvest rules that still leave records
    out of the OBIS download (Hexapoda: OBIS writes it in `class`, WoRMS calls it a subphylum)
  7 removed only by a doubtful inherited group (since 2027-01-02): the taxon has an x in functional_groups_manual.xlsx, and its pelagic
    group is inherited in WoRMS, not its own. Asked when its nearest relatives with a group of their own (same genus or family, for a
    taxon without family the same order) are mostly benthic; or when the relatives are not mostly pelagic and the group comes from a
    class or higher, or from a taxon that WoRMS no longer accepts. Found by hand before: the shrimp family Pandalidae ("plankton" from
    the family Physetocarididae), bobtail squids and octopods ("nekton" from Cephalopoda), SOURCE_ERRORS WO-9
New taxa that the curator decided in validated_nomenclature_manual.xlsx (decided_by = curator) are not asked again in 2, 3 and 7.
The review file says per taxon what happens NOW (KEPT or REMOVED). The curator types in `decision` what SHOULD happen: keep, remove,
or later (not sure yet: leave it for now). Same as now = DONE. Different from now = CHANGE LIST: the column `how_to_change` says which
list to edit; this script never edits the lists. Once the list is changed the row moves to the sheet `solved` by itself.
The step STOPS (exit code 1) while a row is TO DECIDE or CHANGE LIST.

Full tables, rewritten every run: Filters/logs/taxon_filter_check.xlsx (sheets rules, harvest, taxa_in_data,
taxa_excluded_obis, readme). WoRMS answers are cached in Filters/taxon_filter_worms_*.csv (in git) and asked again when older than
MAX_CACHE_AGE_DAYS (since 2026-12-21); --refresh asks for all again.

Limits: GBIF leaves the excluded taxa out of the download, so only their record numbers north of 62 N are known (from
gbif_taxon_keys_manual.xlsx), not their species. Check 4 is skipped when the raw OBIS files are not there. Taxa KEPT because of an
inherited benthic group are not checked: their relatives say too little (257 taxa, mostly periwinkles against one pelagic snail family).

Usage (repo root): python Filters/taxon_filter_check.py [--report-only] [--refresh] [--out FOLDER]
  --report-only  write the files but do not stop;  --out  other output and cache folder, for tests
"""
import argparse
import json
import re
import shutil
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "Filters"))
from taxon_rules import read_exceptions  # noqa: E402
from taxonomy import accepted_taxonomy  # noqa: E402

sys.path.insert(0, str(ROOT / "Validate_nomenclature"))
from taxa_decisions import curator_removed, read_nomenclature  # noqa: E402

REMOVALS = ROOT / "Filters" / "taxon_removals_manual.xlsx"
LOW_RES = ROOT / "Filters" / "low_resolution_manual.xlsx"
NOMENCLATURE = ROOT / "Validate_nomenclature" / "validated_nomenclature_manual.xlsx"
GROUPS = ROOT / "Functional_groups" / "functional_groups_manual.xlsx"
MERGED = ROOT / "All_data" / "merged_all.parquet"
OBIS_RAW = [ROOT / "OBIS" / f"occurrences_{side}.parquet" for side in ("west", "east")]
GBIF_KEYS = ROOT / "GBIF" / "gbif_taxon_keys_manual.xlsx"

WORMS = "https://www.marinespecies.org/rest/"
RANKS = ["class", "order", "family", "genus"]
LARVAL = re.compile(r"larva|planula|juvenile|zoea|ephyra|cerinula|nauplius", re.IGNORECASE)
MAX_CACHE_AGE_DAYS = 180  # WoRMS answers older than this are asked again (2026-12-21; functional groups and flags change)
PELAGIC = re.compile(r"plankton|nekton|neuston", re.IGNORECASE)
# vertebrates are outside BENTH-MARC whatever their habitat: not compared with the functional groups (lancelets until 2027-01-02)
NOT_TARGET_CLASSES = {"Teleostei", "Elasmobranchii", "Holocephali", "Petromyzonti", "Myxini", "Holostei", "Chondrostei",
                      "Coelacanthi", "Aves", "Mammalia", "Amphibia", "Reptilia"}
# what a rule's `reason` claims -> the WoRMS verdict that would confirm it; other reasons are taxon groups or
# habitats that WoRMS has no field for (fish, birds, sea-ice fauna)
CLAIMS = [(r"fossil|extinct", "extinct"), (r"not marine|terrestrial|freshwater", "not marine"),
          (r"pelagic|plankton", "pelagic"), (r"parasit|commensal", "parasitic")]
# reason when WoRMS states no parasitism but gives only "not applicable" as functional group (often parasites, but also e.g. Ligia)
NOT_APPLICABLE = "only 'not applicable' as functional group (often parasites)"

P_HARVEST_ONLY = "1 excluded at harvest, kept by decision"
P_KEPT = "2 kept, WoRMS gives a reason to remove"
P_REMOVED = "3 removed, WoRMS says benthic"
P_EXCLUDED = "4 excluded at harvest, WoRMS says benthic"
P_RULE = "5 rule contradicted by WoRMS"
P_DEAD = "6 rule cannot match"
P_INHERITED = "7 removed only by a doubtful inherited group"
# WoRMS ranks whose groups say little about one member (problem 7)
CLASS_OR_HIGHER = {"Class", "Subclass", "Infraclass", "Superclass", "Megaclass", "Subphylum", "Infraphylum", "Phylum", "Subkingdom", "Kingdom"}
NO_MATCH = "NO MATCH"  # `now` of problem 6: the rule removes nothing
KEY = ["problem", "rank", "name"]
CURATOR = ["decision", "note"]
SUGGESTION = ["suggestion", "suggestion_reason", "suggestion_source", "suggestion_confidence"]  # written by hand, kept at reruns
DECISIONS = {"keep", "remove", "later"}  # what should happen to the taxon
REVIEW_ORDER = ["status", "name", "rank", "now", "decision", "suggestion", "suggestion_reason", "how_to_change", "note", "suggestion_confidence",
                "suggestion_source", "records", "worms", "where", "reason_on_file", "phylum", "class", "AphiaID", "problem", "problem_text"]
STATUS = ["TO DECIDE", "CHANGE LIST", "LATER", "DONE"]


# ---------------------------------------------------------------- WoRMS
def ask(path, tries=5, stop=True):
    """JSON answer of the WoRMS REST API; None when WoRMS has no content; stops after repeated failures (or None: stop=False)."""
    request = urllib.request.Request(WORMS + path, headers={"User-Agent": "benth-marc-pipeline", "Accept": "application/json"})
    last = None
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                body = response.read().decode("utf-8")
            return json.loads(body) if body.strip() else None
        except urllib.error.HTTPError as error:
            if error.code in (400, 404):
                return None
            last = error
        except (urllib.error.URLError, TimeoutError, ConnectionError) as error:
            last = error
        time.sleep(2 ** attempt)
    if not stop:
        return None
    raise RuntimeError(f"WoRMS does not answer ({last}): {path}. Rerun; finished lookups are cached.")


def flatten_groups(attributes):
    """'stage: group' pairs, read like get_worms_fgrp() in functional_groups.r, and whether WoRMS says parasitic."""
    groups, parasitic = set(), False
    for item in attributes or []:
        value = str(item.get("measurementValue") or "")
        if item.get("measurementType") == "Functional group":
            stages = [c.get("measurementValue") for c in item.get("children") or [] if c.get("measurementType") == "Life stage"]
            groups.add(f"{stages[0] if stages and stages[0] else 'adult'}: {value.split('>')[-1].strip().lower()}")
        elif item.get("measurementType") == "Ecological interactions" and "parasit" in value.lower():
            parasitic = True
    return "; ".join(sorted(groups)), parasitic


def name_key(rank, name):
    """Key of the name cache: names given at species level are looked up at any rank."""
    return f"{rank if rank in RANKS else ''}|{name}"


class Worms:
    """Cached WoRMS lookups: records (by AphiaID), functional groups (by AphiaID), AphiaIDs (by rank and name)."""
    FIELDS = ["scientificname", "status", "rank", "valid_AphiaID", "valid_name", "phylum", "class", "order", "family",
              "genus", "isMarine", "isBrackish", "isFreshwater", "isTerrestrial", "isExtinct"]

    def __init__(self, folder, refresh):
        self.paths = {kind: folder / f"taxon_filter_worms_{kind}.csv" for kind in ("records", "groups", "names")}
        self.tables = {}
        oldest = (pd.Timestamp.today().normalize() - pd.Timedelta(days=MAX_CACHE_AGE_DAYS)).strftime("%Y-%m-%d")
        for kind, path in self.paths.items():
            rows = pd.read_csv(path, dtype=object).to_dict("records") if path.exists() and not refresh else []
            # answers without a date or older than MAX_CACHE_AGE_DAYS are asked again
            self.tables[kind] = {str(row["key"]): row for row in rows
                                 if isinstance(row.get("retrieved"), str) and row["retrieved"] >= oldest}

    def _fill(self, kind, keys, fetch):
        table = self.tables[kind]
        todo = [key for key in dict.fromkeys(map(str, keys)) if key not in table]
        if todo:
            print(f"WoRMS: {len(todo):,} {kind} to look up", flush=True)
        for start in range(0, len(todo), 200):  # saved after every 200, so that an interrupted run resumes
            chunk = todo[start:start + 200]
            with ThreadPoolExecutor(3) as pool:
                for key, row in zip(chunk, pool.map(fetch, chunk)):
                    table[key] = {"key": key, **row, "retrieved": time.strftime("%Y-%m-%d")}
            pd.DataFrame(table.values()).to_csv(self.paths[kind], index=False)

    def records(self, ids):
        """50 ids per request; a batch that WoRMS refuses (e.g. because of a deleted id) is asked id by id."""
        batch = {}

        def fetch_batch(keys):
            query = "&".join(f"aphiaids%5B%5D={key}" for key in keys)
            return {str(r["AphiaID"]): r for r in ask(f"AphiaRecordsByAphiaIDs?{query}", tries=1, stop=False) or [] if r}

        def fetch(key):
            record = batch.get(key) or ask(f"AphiaRecordByAphiaID/{key}") or {}
            return {field: record.get(field) for field in self.FIELDS}

        todo = [key for key in dict.fromkeys(str(int(i)) for i in ids) if key not in self.tables["records"]]
        for start in range(0, len(todo), 50):
            batch.update(fetch_batch(todo[start:start + 50]))
        self._fill("records", todo, fetch)

    def groups(self, ids):
        def fetch(key):
            text, parasitic = flatten_groups(ask(f"AphiaAttributesByAphiaID/{key}?include_inherited=true"))
            return {"groups": text, "parasitic": int(parasitic)}
        self._fill("groups", ids, fetch)

    def names(self, pairs):
        """pairs: (rank, name). WoRMS returns extinct taxa only with extant_only=false (its default is true)."""
        def fetch(key):
            rank, name = key.split("|", 1)
            found = ask(f"AphiaRecordsByName/{urllib.parse.quote(name)}?like=false&marine_only=false&extant_only=false") or []
            found = [r for r in found if r and r.get("scientificname") == name and r.get("kingdom") == "Animalia"]
            same = [r for r in found if not rank or str(r.get("rank")).lower() == rank]
            same.sort(key=lambda r: r.get("status") != "accepted")
            n_accepted = sum(r.get("status") == "accepted" for r in same)
            remark = f"{n_accepted} accepted homonyms, the first is used" if n_accepted > 1 else ""
            if not same and found:
                remark = "only at another rank: " + ", ".join(sorted({str(r.get("rank")) for r in found}))
            return {"AphiaID": same[0]["AphiaID"] if same else None, "remark": remark}
        self._fill("names", [name_key(rank, name) for rank, name in pairs], fetch)

    def id_of(self, rank, name):
        return number(self.tables["names"][name_key(rank, name)]["AphiaID"])

    def record(self, aphia_id):
        """The WoRMS record as a dict; {} for no id, an unknown id or an id without a usable record."""
        row = self.tables["records"].get(str(aphia_id), {})
        row = {k: (None if pd.isna(v) else v) for k, v in row.items()}
        return row if row.get("scientificname") else {}


def number(value):
    value = pd.to_numeric(value, errors="coerce")
    return None if pd.isna(value) else int(value)


def taxon_name(taxon, data_name=None):
    """Name of a taxon in the tables (not used to route it): WoRMS's accepted name; else the record's own name, with its status
    when it is not accepted (e.g. a nomen nudum, or an accepted record without valid_name); else, for an id that WoRMS deleted,
    the name in the data. Until 2026-12-25 only valid_name was used and such rows had no name (SOURCE_ERRORS OG-76, OG-77, WO-4)."""
    def text(value):
        return value.strip() if isinstance(value, str) and value.strip() else None
    status = text(taxon.get("status"))
    if text(taxon.get("valid_name")):
        return text(taxon.get("valid_name"))
    if text(taxon.get("scientificname")):
        name = text(taxon.get("scientificname"))
        return name if status in (None, "accepted") else f"{name} ({status})"
    if text(data_name):
        return f"{text(data_name)} ({status or 'no WoRMS record'}, name in the data)"
    return None


# ---------------------------------------------------------------- verdict and filter route of one taxon
def verdict(taxon, groups, parasitic):
    """(reasons to remove, 'benthic' / 'remove' / 'no information') from the WoRMS fields; see the module text."""
    marine, brackish, fresh, land, extinct = (number(taxon.get(k)) for k in
                                              ("isMarine", "isBrackish", "isFreshwater", "isTerrestrial", "isExtinct"))
    reasons = []
    if marine != 1 and brackish != 1 and (marine == 0 or fresh == 1 or land == 1):
        reasons.append("not marine")
    if extinct == 1:
        reasons.append("extinct")
    stages = [part.split(": ", 1) for part in str(groups or "").split("; ") if ": " in part]
    grown = [(stage, group) for stage, group in stages if not LARVAL.search(stage)]
    # the adult stage decides when WoRMS names one (jellyfish with a benthic polyp are pelagic), else the other stages
    adult = [group for stage, group in grown if stage == "adult"] or [group for _, group in grown]
    benthic = any("bentho" in group for group in adult)
    if not benthic and any(PELAGIC.search(group) for group in adult):
        reasons.append("pelagic")
    if parasitic:
        reasons.append("parasitic")
    elif adult and all(group == "not applicable" for group in adult):
        reasons.append(NOT_APPLICABLE)
    if reasons:
        return reasons, "remove"
    return reasons, "benthic" if benthic and (marine == 1 or brackish == 1) else "no information"


def evidence(taxon, groups, parasitic):
    flags = ", ".join(f"{label} {number(taxon.get(field))}" for label, field in
                      [("marine", "isMarine"), ("brackish", "isBrackish"), ("freshwater", "isFreshwater"),
                       ("terrestrial", "isTerrestrial"), ("extinct", "isExtinct")] if number(taxon.get(field)) is not None)
    return f"{flags or 'no environment flags'} | {groups or 'no functional group'}" + (" | parasitic" if parasitic else "")


class Filter:
    """The four lists of filters.ipynb, applied to one accepted taxon."""

    def __init__(self, nomenclature, groups):
        sheets = pd.read_excel(REMOVALS, sheet_name=None, dtype={"name": "string"})
        self.rules = sheets["remove"]
        for column in ("rank", "name"):
            self.rules[column] = self.rules[column].astype("string").str.strip()
        self.exceptions = {}  # rule -> the taxa it leaves alone
        for r in read_exceptions(REMOVALS, self.rules).itertuples(index=False):
            self.exceptions.setdefault((r.rule_rank, r.rule_name), set()).add((r.rank, r.name))
        self.reasons = {(r.rank, r.name): r.reason for r in self.rules.itertuples(index=False)}
        # sheet `covered`: rules moved out of `remove` because a rule for a higher group removes the same taxa
        if "covered" in sheets:
            current = {f"{rank} {name}" for rank, name in self.reasons}
            lost = sheets["covered"][~sheets["covered"]["covered_by"].astype("string").str.strip().isin(current)]
            if len(lost):
                raise SystemExit(f"{REMOVALS.name}: rules in sheet covered whose group rule (covered_by) is no longer in sheet remove: "
                                 f"{', '.join(lost['name'].astype(str).head(20))}. Move the ones still needed back to sheet remove, delete the others.")
        self.phyla = set(sheets["keep_phyla"]["phylum"].dropna().astype(str).str.strip())
        self.not_removed = {(str(r["rank"]).strip(), str(r["name"]).strip()): str(next((r[c] for c in ("decision", "why kept") if pd.notna(r.get(c))), "kept"))
                            for _, r in sheets["not_removed"].iterrows()}
        self.low_res = set(pd.read_excel(LOW_RES, sheet_name="names")["name"].dropna().astype(str).str.strip())
        self.group_x = set(groups.loc[groups["remove"].astype(str).str.strip().str.lower().eq("x"), "AphiaID"].dropna().astype(int))
        self.nomenclature_x = curator_removed(nomenclature)
        # taxa decided one by one since 2026-12-17: not asked again in the review file
        self.decided_singly = set(nomenclature.loc[nomenclature["decided_by"].eq("curator").fillna(False), "valid_AphiaID"].dropna().astype(int))

    @staticmethod
    def _pairs(aphia_id, taxon):
        yield "acceptedAphiaID", str(aphia_id)
        for rank in RANKS:
            yield rank, str(taxon.get(rank) or "").strip()
        yield "acceptedScientificName", str(taxon.get("valid_name") or "").strip()

    def route(self, aphia_id, taxon, source_ids=None):
        """(list that removes the taxon, reason); ('', '') when it is kept. Same order as filters.ipynb. source_ids: the
        ids of the records (the nomenclature list works on those, the other lists on the accepted taxon)."""
        if set(source_ids if source_ids is not None else [aphia_id]) & self.nomenclature_x:
            return "validated_nomenclature_manual: decision = remove", ""
        if aphia_id in self.group_x:
            return "functional_groups_manual: remove = x", ""
        if str(taxon.get("phylum") or "").strip() not in self.phyla:
            return "keep_phyla: phylum not listed", ""
        pairs = list(self._pairs(aphia_id, taxon))
        for pair in pairs:
            if pair in self.reasons and not self.exceptions.get(pair, set()) & set(pairs):
                return f"rule: {pair[0]} {pair[1]}", self.reasons[pair]
        return "", ""

    def kept_by_decision(self, aphia_id, taxon):
        for pair in self._pairs(aphia_id, taxon):
            if pair in self.not_removed:
                return self.not_removed[pair]
        return ""


# ---------------------------------------------------------------- input
def text_groups(table):
    """AphiaID -> ('stage: group; ...', parasitic) from functional_groups_manual.xlsx."""
    out = {}
    for aphia_id, part in table.dropna(subset=["AphiaID"]).groupby("AphiaID"):
        pairs = {f"{stage if pd.notna(stage) else 'adult'}: {group.strip()}" for stage, value in
                 zip(part["stage"], part["functional_group_normalized"]) if pd.notna(value) for group in str(value).split(";")}
        out[int(aphia_id)] = ("; ".join(sorted(pairs)), bool(part["parasitic"].notna().any()))
    return out


def adult_groups(table):
    """Per AphiaID from functional_groups_manual.xlsx, for the stages that verdict() uses: benthic, pelagic, own (a group that is not
    inherited) and source (the AphiaID the group is inherited from)."""
    t = table.dropna(subset=["AphiaID", "functional_group_normalized"]).copy()
    t["AphiaID"], t["stage"] = t["AphiaID"].astype(int), t["stage"].astype("object").fillna("adult").astype(str)
    t = t[~t["stage"].str.contains(LARVAL)]
    with_adult = t.loc[t["stage"].eq("adult"), "AphiaID"]
    t = t[t["stage"].eq("adult") | ~t["AphiaID"].isin(with_adult)]
    text = t["functional_group_normalized"].astype(str)
    t["benthic"], t["pelagic"] = text.str.contains("bentho"), text.str.contains(PELAGIC)
    inherited = pd.to_numeric(t["inherited"], errors="coerce").eq(1)
    t["source"] = pd.to_numeric(t["inherited_from_AphiaID"], errors="coerce").where(inherited)
    t["own"] = ~inherited
    return t.groupby("AphiaID").agg(benthic=("benthic", "any"), pelagic=("pelagic", "any"), own=("own", "any"), source=("source", "first"))


def doubtful_inheritance(aphia_id, taxon, adults, relatives, source):
    """Why the inherited pelagic group of a taxon is doubtful (problem 7, see the module text); "" when it is not. relatives: the taxa
    with a group of their own and their RANKS; source: the WoRMS record of the taxon that the group comes from."""
    level, benthic, pelagic = None, 0, 0
    for rank in reversed(RANKS):
        near = relatives[relatives[rank].eq(taxon.get(rank)) & (relatives.index != aphia_id)] if taxon.get(rank) else relatives.iloc[:0]
        if len(near):
            level, benthic = rank, int(near["benthic"].sum())
            pelagic = len(near) - benthic
            break
    close = level in ("genus", "family") or (level == "order" and not taxon.get("family"))
    old = source.get("status") != "accepted"
    high = source.get("rank") in CLASS_OR_HIGHER
    if not (close and benthic > pelagic) and not (benthic >= pelagic and (old or high)):
        return ""
    origin = f"{source.get('scientificname') or 'a taxon without WoRMS record'} ({str(source.get('rank') or 'no rank').lower()}, AphiaID {int(adults.at[aphia_id, 'source'])}"
    origin += f", status in WoRMS: {source.get('status') or 'none'})" if old else ")"
    return f"WoRMS: pelagic only by inheritance from {origin}; " + (
        f"{benthic} of {benthic + pelagic} taxa of the same {level} with a group of their own are benthic" if level else "no relative has a group of its own")


def harvest_exclusions(rules):
    """The rules with harvest = x: one row per harvest. OBIS matches the rule's name, GBIF the key in gbif_taxon_keys_manual.xlsx."""
    if "harvest" not in rules:
        raise SystemExit(f"{REMOVALS.name}: column `harvest` is missing in sheet remove")
    marked = rules[rules["harvest"].astype("string").str.strip().str.lower().eq("x").fillna(False)]
    obis = pd.DataFrame({"harvest": "OBIS", "rank": marked["rank"], "name": marked["name"], "key": marked["name"], "status": "ok"})
    keys = pd.read_excel(GBIF_KEYS, sheet_name="keys", dtype=object)
    keys = keys[keys["list"].eq("exclude")].set_index(["rank", "name"])
    rows = []
    for rank, name in zip(marked["rank"], marked["name"]):
        row = {"harvest": "GBIF", "rank": rank, "name": name, "status": "no row yet: run GBIF/gbif_taxon_keys.py"}
        if (rank, name) in keys.index:
            item = keys.loc[(rank, name)]
            decision = "" if pd.isna(item["decision"]) else str(item["decision"]).strip().lower()
            row.update(key=item["colxr_key_curator"] if decision == "key" else item["suggested_colxr_key"],
                       status=f"decision: {decision}" if decision else item["status"], records=item["records_colxr_N62"])
        rows.append(row)
    return pd.concat([obis, pd.DataFrame(rows)], ignore_index=True)


def obis_excluded_taxa(rules, exceptions):
    """Records of the raw download per marked rule, and the taxa among them except the NOT_TARGET_CLASSES. (None, None)
    without the raw files."""
    if not all(path.exists() for path in OBIS_RAW):
        return None, None
    columns = ["id", "aphiaID", *RANKS, "scientificName"]
    raw = pd.concat([pq.read_table(p, columns=columns).to_pandas() for p in OBIS_RAW]).drop_duplicates("id").reset_index(drop=True)
    per_rule, excluded = {}, pd.Series("", index=raw.index, dtype="object")
    column = {"acceptedScientificName": "scientificName", "acceptedAphiaID": "aphiaID"}
    for rank, part in rules.groupby("rank", sort=False):
        values = raw[column.get(rank, rank)].astype("string")
        hit = values.isin(part["name"]).fillna(False).astype(bool)
        for name in part["name"]:
            for except_rank, except_name in exceptions.get((rank, name), ()):
                hit &= ~(values.eq(name) & raw[column.get(except_rank, except_rank)].astype("string").eq(except_name)).fillna(False).astype(bool)
        per_rule.update({(rank, name): int(n) for name, n in values[hit].value_counts().items()})
        new = hit & excluded.eq("")
        excluded[new] = rank + " " + values[new].astype("object")
    taxa = (raw.assign(excluded_by=excluded)[excluded.ne("") & ~raw["class"].isin(NOT_TARGET_CLASSES)].groupby(["aphiaID", "excluded_by"])
            .agg(records=("id", "size"), data_name=("scientificName", "first")).reset_index())
    return per_rule, taxa


# ---------------------------------------------------------------- review file
def how_to_change(row):
    """What to edit when the curator wants the opposite of what happens now."""
    levels = {"class", "order", "family", "genus"}
    rank, name = str(row["rank"]).lower(), row["name"]
    if rank in ("species", "subspecies"):
        rank = "acceptedScientificName"
    elif rank not in levels:
        rank = "acceptedAphiaID"
        name = int(row["AphiaID"]) if pd.notna(row["AphiaID"]) else name
    if row["now"] == NO_MATCH:
        return (f"The rule {row['where'].removeprefix('rule: ')} removes nothing ({row['problem_text']}). To REMOVE the taxon: in "
                f"taxon_removals_manual.xlsx, sheet remove, correct its rank or name. To KEEP it: delete the row (put it in sheet "
                f"not_removed with your reason). Type later to leave the rule as it is.")
    if row["now"] == "KEPT":
        return f"To REMOVE it: in taxon_removals_manual.xlsx, sheet remove, add a row: rank = {rank}, name = {name}, reason = why."
    where = "" if pd.isna(row["where"]) else str(row["where"])
    for file in ("validated_nomenclature_manual", "functional_groups_manual"):
        if where.startswith(file):
            if file.startswith("validated"):
                return f"To KEEP it: in {file}.xlsx, find AphiaID {row['AphiaID']:.0f} and type keep in the column decision."
            return (f"To KEEP it: in {file}.xlsx, find AphiaID {row['AphiaID']:.0f} and delete the x in the column remove"
                    + (f"; then in taxon_removals_manual.xlsx, sheet not_removed, add a row: rank = {rank}, name = {name}, with your reason "
                       f"(else it comes back as problem 2)." if row["problem"] == P_INHERITED else "."))
    rule = re.search(r"rule: (\S+) ([^;]+)", where)
    if rule:
        rule_rank, rule_name = rule.group(1), rule.group(2).strip()
        harvest = " It was left out of the download too, so it comes back only after a new harvest." if row["problem"] == P_EXCLUDED else ""
        if rule_name == row["name"]:
            return (f"To KEEP it: in taxon_removals_manual.xlsx, sheet remove, delete the row {rule_rank} {rule_name} "
                    f"(put it in sheet not_removed with your reason)." + harvest)
        return (f"To KEEP it: in taxon_removals_manual.xlsx, sheet exceptions, add a row: rule_rank = {rule_rank}, rule_name = {rule_name}, "
                f"rank = {rank}, name = {name}, reason = why." + harvest)
    return f"To KEEP it: change the list named in the column where ({where})."


def update_review(problems, path):
    """(review, solved): adds new problems, keeps decision, note and the suggestion columns, moves rows that no longer occur to solved."""
    carried = [*CURATOR, *SUGGESTION]
    old = pd.DataFrame(columns=["status", *carried, *KEY])
    if path.exists():
        sheets = pd.read_excel(path, sheet_name=None)
        old = pd.concat([sheets[name].astype("object") for name in ("review", "solved") if name in sheets and len(sheets[name])] or [old])
    old = old.reindex(columns=[*old.columns, *[c for c in carried if c not in old.columns]])
    old[KEY] = old[KEY].astype("object").fillna("")
    old = old.drop_duplicates(KEY)
    new = problems.merge(old[[*KEY, *carried]], on=KEY, how="left", validate="one_to_one")
    for column in carried:
        new[column] = new[column].astype("object")
    clean = new["decision"].astype("string").str.strip().str.lower().replace("", pd.NA)
    bad = clean.notna() & ~clean.isin(DECISIONS)
    if bad.any():
        raise SystemExit(f"{path.name}: unknown decision {sorted(set(clean[bad]))}; type keep, remove or later (empty = not decided)")
    new["now"] = new["problem"].eq(P_KEPT).map({True: "KEPT", False: "REMOVED"})
    new.loc[new["problem"].eq(P_DEAD), "now"] = NO_MATCH  # keep or remove: the rule must be corrected or deleted first
    same = clean.eq(new["now"].map({"KEPT": "keep", "REMOVED": "remove"})).fillna(False).astype(bool)
    new["status"] = "CHANGE LIST"
    new.loc[same, "status"] = "DONE"
    new.loc[clean.eq("later").fillna(False).astype(bool), "status"] = "LATER"
    new.loc[clean.isna(), "status"] = "TO DECIDE"
    new["how_to_change"] = new.apply(how_to_change, axis=1) if len(new) else ""
    gone = old.merge(problems[KEY], on=KEY, how="left", indicator=True)
    gone = gone[gone["_merge"].eq("left_only")].drop(columns="_merge").assign(status="solved")

    def ordered(table):
        table = table.assign(_order=table["status"].map({s: i for i, s in enumerate(STATUS)}),
                             _records=-pd.to_numeric(table["records"], errors="coerce").fillna(0))
        return table.sort_values(["_order", "problem", "_records", "name"]).reset_index(drop=True)

    solved = ordered(gone.reindex(columns=[c for c in REVIEW_ORDER if c not in ("now", "how_to_change")])) if len(gone) else gone
    return ordered(new)[REVIEW_ORDER], solved[[c for c in REVIEW_ORDER if c in solved and c not in ("now", "how_to_change")]]


REVIEW_README = pd.DataFrame([
    ("WHAT TO DO", "For each row in sheet review: read `now`, then type in the yellow column `decision` what SHOULD happen to the taxon."),
    ("decision = keep", "this taxon should be in the database"),
    ("decision = remove", "this taxon should not be in the database"),
    ("decision = later", "not sure yet: it stays as it is now, and the pipeline can go on"),
    ("decision empty", "not decided: the pipeline stops"),
    ("", ""),
    ("AND THEN?", "If your decision is the same as `now`, you are done. If it is different, the decision alone changes nothing: "
                  "do what the column `how_to_change` says, save, and run the check again."),
    ("Example 1", "now = REMOVED, you type remove: done"),
    ("Example 2", "now = REMOVED, you type keep: follow `how_to_change`; after the next check the row moves to sheet solved"),
    ("Run the check", "python Filters/taxon_filter_check.py --report-only   (from the repository root; close the Excel files first)"),
    ("", ""),
    ("THE COLUMNS", ""),
    ("status", "TO DECIDE = type a decision (pipeline stops); CHANGE LIST = your decision differs from `now`, the list must still be "
               "changed (pipeline stops); LATER = postponed; DONE = nothing more to do. Updated when the check runs"),
    ("now", "KEPT = in the database as the lists are today; REMOVED = taken out by a list (or not downloaded at all); NO MATCH = "
            "a rule that removes nothing, because WoRMS has no taxon of that name at that rank or accepts it under another name "
            "(problem 6): keep or remove both mean changing the rule as `how_to_change` says, later leaves it"),
    ("suggestion", "Claude's suggestion, in the same words as `decision`; not a decision. New rows have none"),
    ("suggestion_reason", "why, with what our own records show"),
    ("how_to_change", "only needed if you want the opposite of `now`"),
    ("note", "yours: why (optional)"),
    ("suggestion_confidence", "high / medium / low"),
    ("suggestion_source", "literature (DOI) and data behind the suggestion; says so when only a title, abstract or database page was read"),
    ("records", "records of the taxon in All_data/merged_all.parquet (problem 4: in the raw OBIS download; 1, 5 and 6: none)"),
    ("worms", "WoRMS environment flags | functional groups per life stage"),
    ("where", "the list that removes the taxon now (empty = none)"),
    ("reason_on_file", "the reason given in taxon_removals_manual.xlsx"),
    ("problem", "why the row is here: your lists and WoRMS do not agree; numbers explained at the top of Filters/taxon_filter_check.py"),
    ("sheet solved", "rows that no longer need attention, for the record"),
], columns=["what", "meaning"])


def format_review(path):
    """Colours, wrapped text and a drop-down list for `decision` in the review file."""
    book = load_workbook(path)
    widths = {"name": 30, "rank": 11, "now": 11, "decision": 12, "suggestion": 12, "suggestion_reason": 65, "how_to_change": 55, "note": 25,
              "suggestion_source": 50, "worms": 40, "where": 30, "reason_on_file": 30, "what": 24, "meaning": 110}
    fill = {name: PatternFill("solid", start_color=colour) for name, colour in
            {"KEPT": "C6E0B4", "REMOVED": "F4B6B6", NO_MATCH: "D9D9D9", "decision": "FFF2CC", "head": "D9E1F2"}.items()}
    for sheet in book:
        head = {cell.value: cell.column for cell in sheet[1]}
        for cell in sheet[1]:
            cell.fill, cell.font = fill["head"], Font(bold=True)
            sheet.column_dimensions[cell.column_letter].width = widths.get(cell.value, 14)
        for row in sheet.iter_rows(min_row=2):
            for cell in row:
                cell.alignment = Alignment(wrap_text=True, vertical="top")
        if sheet.title == "readme":
            for row in sheet.iter_rows(min_row=2, max_col=1):
                row[0].font = Font(bold=True)
        if sheet.title != "review" or sheet.max_row < 2:
            continue
        sheet.freeze_panes = sheet.cell(2, head["rank"])
        for r in range(2, sheet.max_row + 1):
            now = sheet.cell(r, head["now"])
            now.fill = fill[now.value]
            sheet.cell(r, head["decision"]).fill = fill["decision"]
        letter = sheet.cell(1, head["decision"]).column_letter
        choice = DataValidation(type="list", formula1='"keep,remove,later"', allow_blank=True, showErrorMessage=True,
                                errorTitle="decision", error="Type keep, remove or later, or leave it empty.",
                                showInputMessage=True, promptTitle="What should happen to this taxon?",
                                prompt="keep = in the database; remove = not in the database; later = not sure yet. "
                                       "If it differs from `now`, also do what how_to_change says.")
        choice.add(f"{letter}2:{letter}{sheet.max_row}")
        sheet.add_data_validation(choice)
    book.save(path)


def write_xlsx(path, sheets):
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        for name, table in sheets.items():
            table.to_excel(writer, sheet_name=name, index=False)
            sheet = writer.sheets[name]
            sheet.freeze_panes = "A2"
            if len(table):
                sheet.auto_filter.ref = sheet.dimensions
            for i, column in enumerate(table.columns, 1):
                longest = max([len(str(column)), *table[column].dropna().astype(str).str.len().head(500)], default=10)
                sheet.column_dimensions[sheet.cell(1, i).column_letter].width = min(longest + 2, 60)


# ---------------------------------------------------------------- main
def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--report-only", action="store_true", help="do not stop on open rows")
    parser.add_argument("--refresh", action="store_true", help="look everything up in WoRMS again")
    parser.add_argument("--out", type=Path, default=ROOT / "Filters", help="output and cache folder (tests)")
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    review_path, report_path = out / "taxon_filter_manual.xlsx", out / "logs" / "taxon_filter_check.xlsx"
    report_path.parent.mkdir(exist_ok=True)
    for path in (review_path, report_path):  # stop now, not after the lookups, when a file is open in Excel
        if path.exists():
            with open(path, "r+b"):
                pass

    nomenclature, groups = read_nomenclature(NOMENCLATURE), pd.read_excel(GROUPS)
    taxon_filter, manual_groups, worms = Filter(nomenclature, groups), text_groups(groups), Worms(out, args.refresh)
    accepted_cache = ROOT / "Filters" / "accepted_taxa_worms_cache.csv"
    if out != ROOT / "Filters" and accepted_cache.exists():
        accepted_cache = Path(shutil.copy(accepted_cache, out))
    accepted = accepted_taxonomy(nomenclature, accepted_cache, out / "logs" / "accepted_taxa_from_worms.csv")
    problems = []

    def describe(aphia_id, taxon):
        """verdict and evidence; functional groups from the manual file, else from WoRMS (looked up beforehand)."""
        if aphia_id in manual_groups:
            text, parasitic = manual_groups[aphia_id]
        else:
            row = worms.tables["groups"].get(str(aphia_id), {})
            text, parasitic = row.get("groups"), str(row.get("parasitic")) == "1"
            text = "" if pd.isna(text) else text
        reasons, result = verdict(taxon, text, parasitic)
        return reasons, result, evidence(taxon, text, parasitic)

    def add(problem, aphia_id, taxon, records, where, reason, text, why, name=None):
        problems.append({"problem": problem, "rank": str(taxon.get("rank") or ""), "name": name or taxon_name(taxon),
                         "AphiaID": aphia_id, "phylum": taxon.get("phylum"), "class": taxon.get("class"), "records": records,
                         "problem_text": why, "where": where, "reason_on_file": reason, "worms": text})

    # --- taxa in the merged data (problems 2 and 3)
    ids = pd.to_numeric(pd.read_parquet(MERGED, columns=["aphiaID"])["aphiaID"], errors="coerce").dropna().astype("int64").value_counts()
    valid = nomenclature.dropna(subset=["AphiaID", "valid_AphiaID"]).drop_duplicates("AphiaID").set_index("AphiaID")["valid_AphiaID"]
    print(f"{len(ids):,} AphiaIDs in the merged data; without a row in {NOMENCLATURE.name}: "
          f"{int((~ids.index.isin(nomenclature['AphiaID'])).sum())} (not checked here; filters.ipynb stops on them)")
    data = pd.DataFrame({"aphiaID": ids.index, "records": ids.to_numpy()})
    data["removed_id"] = data["aphiaID"].isin(taxon_filter.nomenclature_x)  # this list works on the id of the record
    data["valid"] = data["aphiaID"].map(valid)
    # the name in the data, only for taxa that WoRMS gives no name at all (deleted ids)
    no_name = accepted["valid_name"].isna()
    if "scientificname" in accepted:
        no_name &= accepted["scientificname"].isna()
    record_ids = set(data.loc[data["valid"].isin(accepted.index[no_name]), "aphiaID"])
    data_names = {}
    if record_ids:
        names = pd.read_parquet(MERGED, columns=["aphiaID", "verbatimScientificName"]).dropna()
        names = names[pd.to_numeric(names["aphiaID"], errors="coerce").isin(record_ids)]
        data_names = names.drop_duplicates("aphiaID").set_index("aphiaID")["verbatimScientificName"].to_dict()
    # problem 7: taxa with an x in the functional groups whose pelagic group is only inherited
    adults = adult_groups(groups)
    relatives = adults[adults["own"] & (adults["benthic"] | adults["pelagic"])].join(accepted[RANKS])
    only_inherited = adults[adults.index.isin(taxon_filter.group_x) & adults.index.isin(data["valid"].dropna().astype(int))
                            & ~adults["own"] & adults["pelagic"] & ~adults["benthic"] & adults["source"].notna()]
    worms.records(only_inherited["source"])
    in_data = []
    for (aphia_id, _), part in data.dropna(subset=["valid"]).groupby(["valid", "removed_id"]):
        aphia_id, records = int(aphia_id), int(part["records"].sum())
        taxon = {k: (None if pd.isna(v) else v) for k, v in accepted.loc[aphia_id].items()}
        name = taxon_name(taxon, next((data_names[i] for i in part["aphiaID"] if i in data_names), None))
        where, reason = taxon_filter.route(aphia_id, taxon, part["aphiaID"])
        reasons, result, text = describe(aphia_id, taxon)
        decided = taxon_filter.kept_by_decision(aphia_id, taxon)
        if not decided and str(taxon.get("valid_name")) in taxon_filter.low_res:
            decided = "decided per dataset (low_resolution_manual.xlsx)"
        in_data.append({"AphiaID": aphia_id, "name": name, "rank": taxon.get("rank"), "phylum": taxon.get("phylum"),
                        "class": taxon.get("class"), "records": records, "removed_by": where, "reason_on_file": reason,
                        "worms_verdict": ", ".join(reasons) or result, "worms": text, "kept_by_decision": decided})
        if not decided and aphia_id in taxon_filter.decided_singly:
            decided = "decided in validated_nomenclature_manual.xlsx"
        if not where and reasons and not decided:
            add(P_KEPT, aphia_id, taxon, records, "", "", text, f"WoRMS: {', '.join(reasons)}", name)
        elif where and result == "benthic" and aphia_id not in taxon_filter.decided_singly and taxon.get("class") not in NOT_TARGET_CLASSES and taxon.get("phylum") in taxon_filter.phyla:
            add(P_REMOVED, aphia_id, taxon, records, where, reason, text, "WoRMS: benthic, marine or brackish, not extinct, not parasitic", name)
        elif where.startswith("functional_groups_manual") and aphia_id in only_inherited.index and aphia_id not in taxon_filter.decided_singly \
                and taxon.get("class") not in NOT_TARGET_CLASSES and taxon.get("phylum") in taxon_filter.phyla:
            doubt = doubtful_inheritance(aphia_id, taxon, adults, relatives, worms.record(int(adults.at[aphia_id, "source"])))
            if doubt:
                add(P_INHERITED, aphia_id, taxon, records, where, reason, text, doubt, name)
    in_data = pd.DataFrame(in_data).sort_values("records", ascending=False)

    # --- harvest exclusions = rules with harvest = x; WoRMS lookups for the rules and the taxa they exclude
    rules = taxon_filter.rules
    harvest_table = harvest_exclusions(rules)
    per_rule, excluded_taxa = obis_excluded_taxa(harvest_table[harvest_table["harvest"].eq("OBIS")], taxon_filter.exceptions)
    if per_rule is None:
        print("Raw OBIS files not found: records per excluded taxon and problem 4 are skipped")
        excluded_taxa = pd.DataFrame(columns=["aphiaID", "excluded_by", "records", "data_name"])
    else:
        obis = harvest_table["harvest"].eq("OBIS")
        harvest_table.loc[obis, "records"] = [per_rule.get(pair, 0) for pair in zip(harvest_table.loc[obis, "rank"], harvest_table.loc[obis, "name"])]
    harvest_table = harvest_table.rename(columns={"records": "records_left_out"})
    marked = set(zip(harvest_table["rank"], harvest_table["name"]))
    by_name = rules[rules["rank"].ne("acceptedAphiaID")]
    worms.names(zip(by_name["rank"], by_name["name"]))
    rule_ids = [int(name) if rank == "acceptedAphiaID" else worms.id_of(rank, name) for rank, name in zip(rules["rank"], rules["name"])]
    excluded_ids = excluded_taxa["aphiaID"].astype("int64").tolist()
    worms.records([*filter(None, rule_ids), *excluded_ids])
    rule_ids = [(number(worms.record(i).get("valid_AphiaID")) or i) if i else None for i in rule_ids]  # the accepted taxon
    worms.records(filter(None, rule_ids))
    worms.groups([i for i in [*filter(None, rule_ids), *excluded_ids] if i not in manual_groups and worms.record(i)
                  and worms.record(i).get("class") not in NOT_TARGET_CLASSES])

    # a harvest exclusion must not hit a taxon kept by decision (problem 1)
    for (rank, name), decision in taxon_filter.not_removed.items():
        if (rank, name) in marked:
            add(P_HARVEST_ONLY, None, {"rank": rank, "valid_name": name}, None, f"rule: {rank} {name} (harvest = x)", "", "",
                f"in sheet not_removed: {decision}")

    # --- taxa inside the OBIS exclusions (problem 4); added to the row of problem 3 when the taxon has one
    removed_rows = {p["AphiaID"]: p for p in problems if p["problem"] == P_REMOVED}
    rows = []
    for aphia_id, part in excluded_taxa.groupby("aphiaID"):
        aphia_id = int(aphia_id)
        taxon = worms.record(aphia_id)
        if not taxon or taxon.get("class") in NOT_TARGET_CLASSES:
            continue
        reasons, result, text = describe(aphia_id, taxon)
        where, reason = taxon_filter.route(aphia_id, taxon)
        records, by = int(part["records"].sum()), "; ".join(part["excluded_by"])
        name = taxon_name(taxon, part["data_name"].dropna().iloc[0] if part["data_name"].notna().any() else None)
        rows.append({"AphiaID": aphia_id, "name": name, "rank": taxon.get("rank"), "phylum": taxon.get("phylum"),
                     "class": taxon.get("class"), "records": records, "excluded_by": by, "filter_removes_it_by": where,
                     "reason_on_file": reason, "worms_verdict": ", ".join(reasons) or result, "worms": text})
        if aphia_id in removed_rows:
            removed_rows[aphia_id]["where"] += f"; also excluded at the OBIS harvest ({by}, {records} records)"
        elif result == "benthic":
            add(P_EXCLUDED, aphia_id, taxon, records, f"OBIS {by}" + (f"; {where}" if where else ""), reason, text,
                "WoRMS: benthic, marine or brackish, not extinct, not parasitic", name)
    obis_table = pd.DataFrame(rows)
    if len(obis_table):
        obis_table = obis_table.sort_values("records", ascending=False)

    # --- the rules themselves (problem 5)
    listed = {p["AphiaID"] for p in problems}
    removed_records = in_data.groupby("removed_by")["records"].sum()
    obis = harvest_table[harvest_table["harvest"].eq("OBIS")]
    left_out = dict(zip(zip(obis["rank"], obis["name"]), pd.to_numeric(obis.get("records_left_out"), errors="coerce")))

    def cannot_match(rule, records, text):
        """problem 6, except for harvest rules that leave records out of the OBIS download (or when that is unknown)"""
        if records == 0 and not ((rule.rank, rule.name) in marked and not left_out.get((rule.rank, rule.name)) == 0):
            add(P_DEAD, None, {"rank": rule.rank, "valid_name": rule.name}, None, f"rule: {rule.rank} {rule.name}", rule.reason, "", text)

    rows = []
    for rule, aphia_id in zip(rules.itertuples(index=False), rule_ids):
        remark = worms.tables["names"].get(name_key(rule.rank, rule.name), {}).get("remark")
        remark = [remark] if isinstance(remark, str) and remark else []
        row = {"rank": rule.rank, "name": rule.name, "reason": rule.reason, "reason_source": rule.reason_source, "AphiaID": aphia_id,
               "excluded_at_harvest": "yes" if (rule.rank, rule.name) in marked else "",
               "records_in_data": int(removed_records.get(f"rule: {rule.rank} {rule.name}", 0))}
        claims = {claim for pattern, claim in CLAIMS if re.search(pattern, str(rule.reason).lower())}
        taxon = worms.record(aphia_id)
        if not taxon:
            rows.append({**row, "result": "name not found in WoRMS (at this rank)", "remark": "; ".join(remark)})
            level = rule.rank if rule.rank in RANKS else "taxon"
            cannot_match(rule, row["records_in_data"], f"WoRMS has no {level} of this name" + (f" ({remark[0]})" if remark else ""))
            continue
        reasons, result, text = describe(aphia_id, taxon)
        if claims & {"parasitic" if r == NOT_APPLICABLE else r for r in reasons}:
            outcome = "confirmed"
        elif not claims:
            outcome = "reason has no WoRMS field (taxon group, habitat)" + (f"; WoRMS: {', '.join(reasons)}" if reasons else "")
        elif reasons:
            outcome = f"other reason in WoRMS: {', '.join(reasons)}"
        elif rule.rank in ("class", "order", "family"):
            outcome = "not testable at this rank (WoRMS flags cover all members); its members are in the other sheets"
        elif result == "benthic" or ("extinct" in claims and number(taxon.get("isExtinct")) == 0) or (
                claims == {"not marine"} and number(taxon.get("isMarine")) == 1):
            outcome = "CONTRADICTED"
            if aphia_id not in listed:
                add(P_RULE, aphia_id, {**taxon, "valid_name": rule.name}, None, f"rule: {rule.rank} {rule.name}", rule.reason, text,
                    "the reason on file does not fit WoRMS")
        else:
            outcome = "WoRMS has no information on the reason"
        accepted_name = taxon.get("valid_name")
        # an unassessed name has no accepted name in WoRMS, but keeps its own in the nomenclature file (e.g. Nucula minima): it can match
        if rule.rank == "acceptedScientificName" and accepted_name and accepted_name != rule.name:
            remark.append(f"the accepted name is now {accepted_name}: this rule no longer matches it")
            cannot_match(rule, row["records_in_data"], f"WoRMS accepts it as {accepted_name} (AphiaID {aphia_id})")
        rows.append({**row, "accepted_name": accepted_name, "result": outcome, "worms": text, "remark": "; ".join(remark)})
    rules_table = pd.DataFrame(rows)

    # --- write
    columns = ["problem", "rank", "name", "AphiaID", "phylum", "class", "records", "problem_text", "where", "reason_on_file", "worms"]
    problems = pd.DataFrame(problems, columns=columns)
    problems[KEY] = problems[KEY].astype("object").fillna("")
    rest = {c: (lambda s: s.sum(min_count=1)) if c == "records" else "first" for c in columns if c not in KEY}
    problems["records"] = pd.to_numeric(problems["records"])
    problems = problems.groupby(KEY, sort=False).agg(rest).reset_index()[columns]  # one row per problem and taxon
    review, solved = update_review(problems, review_path)
    write_xlsx(review_path, {"review": review, "readme": REVIEW_README, "solved": solved})
    format_review(review_path)
    write_xlsx(report_path, {"rules": rules_table, "harvest": harvest_table, "taxa_in_data": in_data, "taxa_excluded_obis": obis_table,
                             "readme": pd.DataFrame({"text": __doc__.splitlines()})})

    print(f"\nRules ({len(rules_table)}):\n{rules_table['result'].str.split('[;:(]').str[0].value_counts().to_string()}")
    print(f"\nLeft out at the harvest (rules with harvest = x): {len(marked)}; without a usable GBIF key: "
          f"{', '.join(harvest_table.loc[harvest_table['harvest'].eq('GBIF') & harvest_table['key'].isna(), 'name']) or 'none'}")
    print(f"\nTaxa in the data: {len(in_data):,}; kept without WoRMS information: "
          f"{int((in_data['removed_by'].eq('') & in_data['worms_verdict'].eq('no information')).sum()):,}")
    print(f"\nReview rows:\n{pd.crosstab(review['problem'], review['status']).to_string()}")
    counts = review["status"].value_counts()
    n_open, n_change = int(counts.get("TO DECIDE", 0)), int(counts.get("CHANGE LIST", 0))
    if n_change:
        print("\nYour decision differs from what happens now; change the list first (column how_to_change):")
        for row in review[review["status"].eq("CHANGE LIST")].itertuples():
            print(f"  {row.name}: now {row.now}, you want {row.decision}. {row.how_to_change}")
    if (n_open or n_change) and not args.report_only:
        print(f"\nSTOP: {n_open} rows to decide and {n_change} lists to change, see {review_path} (sheet readme explains the decisions). "
              f"Then rerun this step.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
