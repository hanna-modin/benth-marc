"""Complete and standardize the dataset table of BENTH-MARC (Final/datasets.xlsx).

Called by the last dataset cell of Final/final.ipynb (after the dataset removals). The earlier cells fill the table
from the harvest metadata (Datasets/datasets_GBIF_OBIS.xlsx), the GBIF/OBIS records, the CRITTERBASE export
(CB/original.xlsx, sheet Dataset) and OGSL/dataset_info.xlsx. This step:

1. fills EMPTY values from the APIs (values already there are kept, only standardized):
   - GBIF datasets: GBIF dataset API (abstract, DOI, license, citation, publication date) and the publishing
     organization (publisher, publishingCountry);
   - OBIS datasets: OBIS dataset API (DOI only from OBIS's citation_id, user decision 2026-12-11: no GBIF-minted DOI
     for OBIS datasets; abstract, citation, date, license from the rights statement); license, publisher and
     publishingCountry from the GBIF registration of the same dataset (OBIS gbif_uuid) where OBIS has none; publisher
     else from OBIS institutes;
   - every dataset DOI (all sources): DataCite (license from rightsList, publication date, landing page, related
     publications: IsSupplementTo / IsDescribedBy / IsDocumentedBy);
   - citations of dataset DOIs without one, and of related publications: doi.org content negotiation (APA);
     PANGAEA dataset DOIs: PANGAEA's own citation (format=citation_text; since 2026-12-22, user decision).
   CRITTERBASE datasets without a dataset DOI cited by their paper: the output citation is followed by
   'Data: CRITTERBASE dataset "Name", version V, https://critterbase.awi.de (exported DATE).' (user decision 2026-12-22).
2. CRITTERBASE: DOIs of journal articles (Crossref) are moved from DOI to relatedPublicationDOI (user decision
   2026-12-11); DOI keeps only dataset DOIs (DataCite). A URL in the DOI column goes to url.
3. standardizes: license = SPDX code (CC-BY-4.0, CC0-1.0, CC-BY-NC-4.0, ...) + licenseURL (user decision
   2026-12-11); accessRights keeps the source's rights statement; DOI bare and lowercase (no https://doi.org/);
   published = YYYY-MM-DD (YYYY where only the year is known); publishingCountry = ISO 3166-1 alpha-2 (GBIF's
   ZZ = unknown -> empty); HTML tags and repeated whitespace removed from text.
   Since 2026-12-14 (user decisions): datasetTitle = the registry title of the whole dataset (GBIF/OBIS API; the
   harvest list joins project/collection names onto GBIF titles); OBIS publishingCountry, where empty, from the IPT
   EML (country of the creator's address, else the contact's); candidate related publications (GBIF
   bibliographicCitations, EML bibliography, DOIs in the abstract, DataCite References/IsReferencedBy) are only
   SUGGESTED in the manual file, never filled. Since 2026-12-22 (user decision): CRITTERBASE datasetTitle = the DataCite
   title of the dataset DOI; without one the export's title without a final "." or " [dataset]".
4. applies the curator's values from Final/datasets_metadata_manual.xlsx (they win over everything) and rebuilds that
   file: since 2026-12-14 ONE ROW PER DATASET (user: every dataset is curated), the editable columns pre-filled with
   the automatic values. A cell whose value differs from the automatic value of the previous run is the curator's
   (listed in sheet curator_cells, highlighted, kept on every rebuild); a row with `checked` filled is the curator's
   as a whole. Writing `auto` in a cell hands it back to the automatic value.
5. writes Final/datasets.xlsx with the sheets datasets, sources (where each filled or changed value comes from) and
   readme.

API answers are cached in Final/dataset_metadata_cache.json (in git; entries older than MAX_CACHE_AGE_DAYS are
fetched again, so a rerun at intervals gets current metadata).

Fixed 2026-12-21 (review, troubleshoot.md): rows of datasets that left the data keep their last automatic values in sheet
`automatic` (before, the next run took all their cells as the curator's); a curator DOI that is not a dataset DOI gets an issue
text; rightsHolderBasis "stated by the source" for values from the CRITTERBASE or OGSL tables; cache age 90 days.
"""

from __future__ import annotations

import html
import json
import re
import time
from datetime import date, datetime
from pathlib import Path

import xml.etree.ElementTree as ET

import pandas as pd
import requests

CACHE_PATH = Path("Final/dataset_metadata_cache.json")
MANUAL_PATH = Path("Final/datasets_metadata_manual.xlsx")
# Values found by hand (strong evidence, but not by an exact rule): shown in the manual file's column `suggestion`;
# the curator accepts one by copying it into the curator column. Columns: datasetKey, column, value, evidence.
SUGGESTIONS_PATH = Path("Final/datasets_metadata_suggestions.csv")
MAX_CACHE_AGE_DAYS = 90  # 365 until 2026-12-21: a rerun within a year missed changed licences and new DOIs
USER_AGENT = "BENTH-MARC dataset metadata (https://doi.org/10.5281/zenodo.20782806)"

COLUMNS = [
    "datasetKey", "datasetTitle", "sourceDatabase", "numberOfRecords", "publisher", "publishingCountry",
    "abstract", "DOI", "bibliographicCitation", "license", "licenseURL", "accessRights", "rightsHolder", "url",
    "published", "relatedPublication", "relatedPublicationDOI",
]
CHECKED_COLUMNS = ["DOI", "license", "bibliographicCitation"]  # a dataset without one of these goes to the manual file
NOT_AN_ISSUE_WHEN_EMPTY = {"DOI"}  # user 2026-12-23: datasets without a DOI are accepted as they are (not listed in `issue`)
# Final/datasets.xlsx: the user's columns first, in the user's order (2026-12-14), then the other columns.
OUTPUT_COLUMNS = [
    "datasetKey", "datasetTitle", "DOI", "url", "license", "bibliographicCitation", "published", "numberOfRecords",
    "publisher", "publishingCountry", "rightsHolder", "rightsHolderBasis", "relatedPublication", "relatedPublicationDOI",
    "curatorSource", "curatorNote", "sourceDatabase", "abstract", "licenseURL", "accessRights",
]
# Manual file: columns the curator may change (pre-filled with the automatic values) ...
EDITABLE_COLUMNS = [
    "datasetTitle", "DOI", "url", "license", "bibliographicCitation", "publisher", "publishingCountry",
    "rightsHolder", "relatedPublication", "relatedPublicationDOI", "abstract", "published",
]
# ... columns that are always the curator's ...
# remove = x: the dataset is removed from BENTH-MARC in All_data/merge_all.ipynb (user 2026-12-14: e.g. no licence).
NOTE_COLUMNS = ["curatorSource", "curatorNote", "checked", "remove"]
# ... and information columns, rebuilt each run.
INFO_COLUMNS = ["sourceDatabase", "issue", "rightsHolderBasis", "suggestion"]
# order as the user arranged the file (2026-12-14): remove first, abstract last
MANUAL_COLUMNS = ["remove", "datasetKey", "datasetTitle", "DOI", "url", "license", "bibliographicCitation",
                  "published", "numberOfRecords", "publisher", "publishingCountry", "rightsHolder", "relatedPublication",
                  "relatedPublicationDOI", "curatorSource", "curatorNote", "checked", "sourceDatabase", "issue",
                  "rightsHolderBasis", "suggestion", "abstract"]
CURATOR_COLUMNS = EDITABLE_COLUMNS + NOTE_COLUMNS[:2]  # kept for older callers
AUTO_KEYWORD = "auto"
CHECKED_MARKER = "(row checked)"  # curator_cells entry: the row's filled cells were taken when it was checked  # written in a curator cell: hand the cell back to the automatic value
RELATION_TYPES = ("IsSupplementTo", "IsDescribedBy", "IsDocumentedBy")
# rightsHolder (dcterms: "a person or organization owning or managing rights over the resource"; the reviewer asks
# for one per dataset). User decision 2026-12-14: where the source states none, take the first of
#   1 stated in the records (rightsHolder) -> 2 owner named in the metadata (GBIF contact OWNER, OBIS/EML role owner)
#   -> 3 owner institution (ownerInstitutionCode, one value in all records of the dataset; CRITTERBASE export
#   Institution, given with OwnerCountry) -> 4 dataset creators (organizations, else persons: GBIF ORIGINATOR, OBIS
#   creators, DataCite creators, CRITTERBASE PrincipalInvestigator) -> 5 publisher, without hosting nodes;
# the basis is written to rightsHolderBasis (manual file) and the sources sheet.
RIGHTS_HOLDER_BASIS = {1: "stated in the records", 2: "owner named in the dataset metadata",
                       3: "owner institution", 4: "dataset creators", 5: "publisher"}
# level 1 for CRITTERBASE and OGSL: the value comes from their dataset tables, not from records (2026-12-21)
STATED_BY_SOURCE = "stated by the source"
# Publishers that host data for others (OBIS nodes, data services): never taken as rightsHolder.
HOSTING_PUBLISHERS = (
    "vlaams instituut voor de zee", "flanders marine institute", "intergovernmental oceanographic commission",
    "csiro national collections and marine infrastructure data centre", "conservation of arctic flora and fauna",
    "u.s. geological survey", "ocean biodiversity information system", "obis",
)
OWNER_RECORD_FILES = {"GBIF": ("GBIF/merged_GBIF.parquet", "datasetKey"),
                      "OBIS": ("OBIS/merged_OBIS.parquet", "dataset_id")}
# Abstracts (user 2026-12-14: "fill in all the abstracts you can find"): where the dataset has none, the abstract of
# its parent dataset (DataCite IsPartOf, e.g. PANGAEA tables), else of its source publication (DataCite References/
# IsSupplementTo/IsDescribedBy/IsDocumentedBy or relatedPublicationDOI; Crossref, else OpenAlex), each with a prefix
# naming it. Publication abstracts can be the publisher's copyright: set False to leave them out.
PUBLICATION_ABSTRACTS = True
BOILERPLATE_ABSTRACT = re.compile(r"^This dataset is about:", re.I)  # PANGAEA's generated text, not an abstract

# DataCite relations shown only as suggestions for relatedPublication (they can point to other datasets or to
# papers that merely use the data): user decision 2026-12-14, suggestions only.
SUGGESTION_RELATION_TYPES = ("References", "IsReferencedBy")

COUNTRY_NAMES = {
    "germany": "DE", "usa": "US", "united states": "US", "united states of america": "US", "russia": "RU",
    "russian federation": "RU", "canada": "CA", "norway": "NO", "poland": "PL", "denmark": "DK", "greenland": "GL",
    "sweden": "SE", "finland": "FI", "france": "FR", "united kingdom": "GB", "uk": "GB", "iceland": "IS",
    "netherlands": "NL", "belgium": "BE", "switzerland": "CH",
}

LICENSE_URLS = {
    "CC0-1.0": "https://creativecommons.org/publicdomain/zero/1.0/",
    "PDM-1.0": "https://creativecommons.org/publicdomain/mark/1.0/",
    # Open Government Licence - Canada (user 2026-12-18; DFO NL trawl surveys, OBIS f1a11336). The source links to
    # data.gc.ca/eng/open-government-licence-canada, the current version, 2.0 (inferred, not confirmed by DFO)
    "OGL-Canada-2.0": "https://open.canada.ca/en/open-government-licence-canada",
}


# ---------------------------------------------------------------------------------------------------------------
# cache and API access
# ---------------------------------------------------------------------------------------------------------------
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@ ?[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")


def strip_emails(value):
    """E-mail addresses out of a fetched answer before it is cached: the cache is in git and nothing reads them
    (2026-12-17). Same pattern as strip_emails() in OBIS/OBISharvest.R."""
    if isinstance(value, str):
        return EMAIL.sub("[e-mail removed]", value)
    if isinstance(value, list):
        return [strip_emails(v) for v in value]
    if isinstance(value, dict):
        return {k: strip_emails(v) for k, v in value.items()}
    return value


class Fetcher:
    def __init__(self, cache_path: Path = CACHE_PATH, max_age_days: int = MAX_CACHE_AGE_DAYS):
        self.path = Path(cache_path)
        self.max_age = max_age_days
        self.cache = json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else {}
        self.session = requests.Session()
        self.session.headers["User-Agent"] = USER_AGENT
        self.fetched = 0
        self.failed = []  # optional URLs that could not be fetched this run

    def _fresh(self, key):
        entry = self.cache.get(key)
        if entry is None:
            return False
        age = (date.today() - date.fromisoformat(entry["fetched"])).days
        return age <= self.max_age

    def get(self, key, url, trim=None, accept=None, text=False, optional=False):
        """Return the cached value for key, fetching url if needed. 404 is cached as None. optional=True: a server
        that cannot be reached gives None with a warning (not cached: tried again next run) instead of an error."""
        if not self._fresh(key):
            headers = {"Accept": accept} if accept else {}
            value, last = None, None
            for attempt in range(2 if optional else 4):
                try:
                    r = self.session.get(url, headers=headers, timeout=60, allow_redirects=True)
                except requests.RequestException as err:
                    last = err
                    time.sleep(2 * (attempt + 1))
                    continue
                if r.status_code == 200:
                    r.encoding = "utf-8"
                    value = r.text.strip() if text else r.json()
                    if trim and value is not None:
                        value = trim(value)
                    break
                if r.status_code in (400, 401, 403, 404, 406, 410):
                    value = None
                    break
                last = f"HTTP {r.status_code}"
                time.sleep(2 * (attempt + 1))
            else:
                if optional:
                    print(f"  WARNING: could not fetch {url} ({str(last)[:120]}); skipped, tried again next run")
                    self.failed.append(url)
                    return None
                raise RuntimeError(f"Could not fetch {url} ({last}); rerun later (cached answers are kept).")
            self.cache[key] = {"fetched": date.today().isoformat(), "value": strip_emails(value)}
            self.fetched += 1
            if self.fetched % 50 == 0:
                self.save()
                print(f"  fetched {self.fetched} ...")
            time.sleep(0.1)
        return self.cache[key]["value"]

    def require(self, key, field):
        """Drop a cached dict that lacks `field` (written by an older trim function), so get() fetches it again."""
        entry = self.cache.get(key)
        if entry and isinstance(entry.get("value"), dict) and field not in entry["value"]:
            del self.cache[key]

    def fetched_on(self, key):
        entry = self.cache.get(key)
        return entry["fetched"] if entry else ""

    def save(self):
        self.path.write_text(json.dumps(self.cache, ensure_ascii=False, indent=0, sort_keys=True), encoding="utf-8")


def _trim_gbif(d):
    keep = ["key", "doi", "title", "description", "license", "pubDate", "homepage", "publishingOrganizationKey"]
    out = {k: d.get(k) for k in keep}
    out["citation"] = (d.get("citation") or {}).get("text")
    out["dois"] = [i.get("identifier") for i in d.get("identifiers") or [] if i.get("type") == "DOI"]
    out["biblio"] = [{"text": b.get("text"), "identifier": b.get("identifier")}
                     for b in d.get("bibliographicCitations") or [] if b.get("text") or b.get("identifier")]
    out["contacts"] = [{"type": c.get("type"), "organization": c.get("organization"), "first": c.get("firstName"),
                        "last": c.get("lastName")} for c in d.get("contacts") or []
                       if c.get("type") in ("OWNER", "ORIGINATOR")]
    return out


def _trim_org(d):
    return {k: d.get(k) for k in ["key", "title", "country"]}


def _trim_obis(d):
    res = (d.get("results") or [None])[0]
    if not res:
        return None
    keep = ["id", "url", "published", "title", "citation", "citation_id", "license", "abstract",
            "intellectualrights", "gbif_uuid"]
    out = {k: res.get(k) for k in keep}
    out["institutes"] = [i.get("name") for i in (res.get("institutes") or []) if i.get("name")]
    out["creators"] = [{"given": c.get("givenname"), "surname": c.get("surname"), "organization": c.get("organization")}
                       for c in res.get("contacts") or [] if c.get("type") == "creator"]
    out["owners"] = [{"given": c.get("givenname"), "surname": c.get("surname"), "organization": c.get("organization")}
                     for c in res.get("contacts") or [] if "owner" in str(c.get("role") or c.get("type") or "").lower()]
    return out


def constructed_citation(obis, publisher):
    """Citation in GBIF's form from OBIS metadata, for OBIS datasets that give none:
    'Surname G, Surname G (year). Title. Publisher. Dataset. URL'."""
    names = []
    for c in obis.get("creators") or []:
        if c.get("surname"):
            initials = "".join(x[0] for x in re.split(r"[\s.-]+", c.get("given") or "") if x)
            names.append(f"{c['surname']} {initials}".strip())
        elif c.get("organization"):
            names.append(c["organization"])
    names = list(dict.fromkeys(names))
    year = (normalize_date(obis.get("published")) or "")[:4]
    if not names or not year or not obis.get("title"):
        return None
    parts = [f"{', '.join(names)} ({year}). {obis['title'].strip().rstrip('.').strip()}."]
    if not is_empty(publisher):
        parts.append(f"{publisher}.")
    parts.append("Dataset.")
    if obis.get("url"):
        parts.append(obis["url"])
    return " ".join(parts)


# CRITTERBASE datasets without a dataset DOI (e.g. digitized from a paper) have no citation anywhere: one is
# constructed from the export's sheet Dataset (user request 2026-12-13: every dataset needs a citation). Update
# CB_EXPORT_DATE with every new export (README: "downloaded ... on 2026-02-06").
PANGAEA_DOI_PREFIX = "10.1594/pangaea."  # DOIs are stored bare and lowercase
CB_EXPORT_PATH = Path("CB/original.xlsx")
CB_EXPORT_DATE = "2026-02-06"
CRITTERBASE_REFERENCE = ("Teschke, K., et al. (2022). CRITTERBASE, a science-driven data warehouse for marine biota. "
                         "Scientific Data, 9, 483. https://doi.org/10.1038/s41597-022-01590-1")


# CRITTERBASE PrincipalInvestigator given only as a user name (not in the export's sheet Person): the author for the
# constructed citation, APA form, with where the name was found.
CB_PERSON_NAMES = {
    # HLY1601_macro: Research Workspace metadata of the dataset (link in the export's DOI column; = "Macrofaunal
    # Invertebrate Abundance from box cores", Hidden Ocean 2016, NCEI 16arctic landing page): "Responsible Parties:
    # Sarah Hardy" (looked up by the user 2026-12-22)
    "shardy": "Hardy, S.",
}


def read_critterbase_datasets(path: Path = CB_EXPORT_PATH) -> dict:
    """Name -> row of the CRITTERBASE export's sheet Dataset (empty dict if the file is missing)."""
    if not Path(path).exists():
        return {}
    cb = pd.read_excel(path, sheet_name="Dataset", dtype=str)
    return {str(r["Name"]).strip(): r.to_dict() for _, r in cb.dropna(subset=["Name"]).iterrows()}


def critterbase_citation(cb_row, publisher=None):
    """Citation for a CRITTERBASE dataset from the export: 'PI (n.d.). Title [CRITTERBASE dataset "Name", version V].
    Publisher. Dataset. https://critterbase.awi.de (exported DATE). In: <CRITTERBASE paper>'. Returns (citation,
    issue); the PI is left out when the export gives only a user name (no space), with an issue."""
    if not cb_row:
        return None, None
    title = clean_text(cb_row.get("Title"))
    name = clean_text(cb_row.get("Name"))
    if not title and not name:
        return None, None
    pi = clean_text(cb_row.get("PrincipalInvestigator"))
    issue = None
    if pi in CB_PERSON_NAMES:
        pi = CB_PERSON_NAMES[pi]
    elif pi and " " not in pi:
        issue = f"CRITTERBASE PrincipalInvestigator is a user name ('{pi}'): constructed citation has no author"
        pi = None
    version = clean_text(cb_row.get("Version"))
    head = f"{pi} (n.d.). " if pi else ""
    label = f'CRITTERBASE dataset "{name}"' + (f", version {version}" if version else "")
    parts = [f"{head}{(title or name).rstrip('.')} [{label}]."]
    if not is_empty(publisher):
        parts.append(f"{publisher}.")
    parts.append(f"Dataset. https://critterbase.awi.de (exported {CB_EXPORT_DATE}). In: {CRITTERBASE_REFERENCE}")
    return " ".join(parts), issue


# CRITTERBASE datasets without a dataset DOI whose citation is their paper (curator): the citation in Final/datasets.xlsx
# (and so in every record) is followed by where BENTH-MARC took the records from (user decision 2026-12-22, option B:
# the paper keeps the credit, the CRITTERBASE dataset is named, and datasets from one paper become distinguishable, e.g.
# HLY1601 ROV-images / HLY1601 TRAWL). Added to the output only: the manual file keeps the curator's own text.
DATA_NOTE_RE = re.compile(r"\s*Data: CRITTERBASE dataset \".*$")


def critterbase_data_note(cb_row):
    """'Data: CRITTERBASE dataset "Name", version V, https://critterbase.awi.de (exported DATE).' or None"""
    name = clean_text((cb_row or {}).get("Name"))
    if not name:
        return None
    version = clean_text(cb_row.get("Version"))
    return (f'Data: CRITTERBASE dataset "{name}"' + (f", version {version}" if version else "")
            + f", https://critterbase.awi.de (exported {CB_EXPORT_DATE}).")


def add_data_note(citation, note):
    """citation + ' ' + note (a full stop is added to the citation where it has none); unchanged if already there"""
    if is_empty(citation) or not note:
        return citation
    base = DATA_NOTE_RE.sub("", str(citation)).rstrip()
    return f"{base}{'' if base.endswith('.') else '.'} {note}"


def _trim_datacite(d):
    a = d["data"]["attributes"]
    issued = [x.get("date") for x in a.get("dates") or [] if x.get("dateType") == "Issued"]
    return {
        "type": (a.get("types") or {}).get("resourceTypeGeneral"),
        "title": (a.get("titles") or [{}])[0].get("title"),
        "publisher": a["publisher"] if isinstance(a.get("publisher"), str) else (a.get("publisher") or {}).get("name"),
        "publicationYear": a.get("publicationYear"),
        "issued": issued[0] if issued else None,
        "url": a.get("url"),
        "rights": [{"id": x.get("rightsIdentifier"), "uri": x.get("rightsUri"), "text": x.get("rights")}
                   for x in a.get("rightsList") or []],
        "related": [{"type": x.get("relationType"), "id": x.get("relatedIdentifier")}
                    for x in a.get("relatedIdentifiers") or []
                    if x.get("relatedIdentifierType") == "DOI" and x.get("relationType") in RELATION_TYPES],
        "related_all": [{"type": x.get("relationType"), "id": x.get("relatedIdentifier")}
                        for x in a.get("relatedIdentifiers") or [] if x.get("relatedIdentifierType") == "DOI"],
        "abstract": next((x.get("description") for x in a.get("descriptions") or []
                          if x.get("descriptionType") == "Abstract"), None),
        "creators": [{"name": c.get("name"), "type": c.get("nameType"),
                      "affiliation": [x.get("name") if isinstance(x, dict) else x for x in c.get("affiliation") or []]}
                     for c in a.get("creators") or []],
    }


def _trim_crossref(d):
    m = d["message"]
    return {"type": m.get("type"), "title": (m.get("title") or [""])[0], "abstract": m.get("abstract")}


def _trim_openalex(d):
    """Abstract text rebuilt from OpenAlex's inverted index."""
    inv = d.get("abstract_inverted_index") or {}
    pos = sorted((i, w) for w, idx in inv.items() for i in idx)
    return {"abstract": " ".join(w for _, w in pos) or None}


GBIF_DOI_PREFIX = "10.15468/"     # DOIs minted by GBIF
REGISTRY_DOI_PREFIXES = ("10.17616/",)  # re3data: repositories, not datasets
DATASET_TYPES = ("Dataset", "Collection")
# Old PANGAEA datasets: DataCite (PANGAEA) gives CC-BY-3.0, GBIF CC-BY-4.0 (GBIF's 2016 import script, comment on
# 107 of 108 GBIF records). "gbif" keeps GBIF's value, "datacite" takes PANGAEA's. User decision 2026-12-23: "gbif"
# (SOURCE_ERRORS PG-4; the sources sheet of Final/datasets.xlsx names PANGAEA's value).
PANGAEA_LICENSE_FROM = "gbif"
MIN_TITLE_SEARCH_LENGTH = 40      # shorter titles (e.g. "CephBase") match unrelated records: suggestions only
SUGGESTIONS = {}                  # datasetKey -> text, filled by datacite_title_match, shown in the manual file


def classify_doi(f, doi):
    """('dataset', DataCite record) | ('publication', text) | (None, None)."""
    dc = f.get(f"datacite:{doi}", f"https://api.datacite.org/dois/{doi}", _trim_datacite)
    if dc is not None:
        if dc.get("type") in DATASET_TYPES and not doi.startswith(REGISTRY_DOI_PREFIXES):
            return "dataset", dc
        return "publication", f"DataCite type {dc.get('type')}"
    cr = f.get(f"crossref:{doi}", f"https://api.crossref.org/works/{doi}", _trim_crossref)
    if cr is not None:
        if cr.get("type") == "grant":  # funding DOIs (e.g. FCT 10.54499/...) in EML files: neither dataset nor publication
            return "grant", f"Crossref type grant"
        return "publication", f"Crossref type {cr.get('type')}"
    return None, None


def ipt_eml_url(url):
    if is_empty(url):
        return None
    m = re.search(r"(https?://\S+?/)resource(?:\.do)?\?r=([\w.-]+)", str(url))
    return f"{m.group(1)}eml.do?r={m.group(2)}" if m else None


def eml_info(text):
    """From an IPT EML document: countries of the creators' and contacts' addresses (in order) and the citations of
    its <bibliography> (text, identifier). metadataProvider is left out: in OBIS IPTs it is often the node's staff."""
    out = {"creator": [], "contact": [], "biblio": [], "owner": []}
    if not text:
        return out
    try:
        root = ET.fromstring(text.encode("utf-8"))
    except ET.ParseError:
        return out
    for e in root.iter():
        if isinstance(e.tag, str) and "}" in e.tag:
            e.tag = e.tag.split("}", 1)[1]
    ds = root.find("dataset")
    if ds is not None:
        for role in ("creator", "contact"):
            for p in ds.findall(role):
                for c in p.iter("country"):
                    v = normalize_country(c.text)
                    if v and v not in out[role]:
                        out[role].append(v)
        for p in ds.findall("associatedParty"):
            if (p.findtext("role") or "").strip().lower() == "owner":
                name = clean_text(p.findtext("organizationName")) or clean_text(
                    " ".join(filter(None, [p.findtext("individualName/givenName"), p.findtext("individualName/surName")])))
                if name and name not in out["owner"]:
                    out["owner"].append(name)
    for b in root.iter("bibliography"):
        for c in b.iter("citation"):
            t = clean_text("".join(c.itertext()))
            if t or c.get("identifier"):
                out["biblio"].append((t, c.get("identifier")))
    return out


def _trim_search(d):
    out = []
    for h in d.get("data") or []:
        a = h["attributes"]
        pub = a.get("publisher")
        out.append({"doi": h["id"].lower(), "title": (a.get("titles") or [{}])[0].get("title", ""),
                    "type": (a.get("types") or {}).get("resourceTypeGeneral"),
                    "publisher": pub if isinstance(pub, str) else (pub or {}).get("name")})
    return out


def _norm_title(t):
    return re.sub(r"[^a-z0-9]+", " ", str(t).lower()).strip()


def datacite_title_match(f, title, key=None):
    """DOI of the one DataCite dataset with the identical title (>= MIN_TITLE_SEARCH_LENGTH characters)."""
    if is_empty(title):
        return None
    query = 'titles.title:"' + str(title).replace('"', " ").replace("\\", " ") + '"'
    hits = f.get(f"dctitle:{title}", "https://api.datacite.org/dois?page[size]=10&query="
                 + requests.utils.quote(query), _trim_search) or []
    hits = [h for h in hits if not h["doi"].startswith((GBIF_DOI_PREFIX, *REGISTRY_DOI_PREFIXES))]
    same = [h for h in hits if _norm_title(h["title"]) == _norm_title(title) and h["type"] in DATASET_TYPES]
    if len(same) > 1 and all(h["doi"].startswith("10.5281/zenodo.") for h in same):
        # one Zenodo record: concept DOI + version DOI(s); take the newest version (highest number)
        same = [max(same, key=lambda h: int(re.sub(r"\D", "", h["doi"].split("zenodo.")[1]) or 0))]
    if len(same) == 1 and len(str(title)) >= MIN_TITLE_SEARCH_LENGTH:
        return same[0]["doi"]
    if same and key:
        SUGGESTIONS[key] = "DataCite dataset(s) with the same title (not taken: title short or several): " + \
            "; ".join(f"{h['doi']} ({h['publisher']})" for h in same)
    return None


# ---------------------------------------------------------------------------------------------------------------
# standardization
# ---------------------------------------------------------------------------------------------------------------
def is_empty(v):
    return v is None or (isinstance(v, float) and pd.isna(v)) or v is pd.NA or (isinstance(v, str) and not v.strip())


def clean_text(v):
    if is_empty(v):
        return None
    s = str(v)
    if re.search(r"<\s*/?\s*(p|br|div|a|i|b|em|strong|ul|li|span)\b", s, re.I):
        s = re.sub(r"<[^>]+>", " ", s)
    s = html.unescape(s)
    s = re.sub(r"\s+", " ", s).strip()
    return s or None


DOI_RE = re.compile(r"(10\.\d{4,9}/[^\s;,\"<>]+)", re.I)


def normalize_doi(v):
    """Bare lowercase DOI, or None if v holds no DOI."""
    if is_empty(v):
        return None
    m = DOI_RE.search(str(v))
    if not m:
        return None
    d = m.group(1).rstrip(".")
    while d.endswith(")") and d.count(")") > d.count("("):  # "(doi 10.x/y)" in a text
        d = d[:-1].rstrip(".")
    return d.lower()


def license_code(text):
    """SPDX-style code for a Creative Commons statement or the Open Government Licence - Canada (name, URL, code or rights
    text), else None."""
    if is_empty(text):
        return None
    t = re.sub(r"\s+", " ", str(text)).strip().lower().replace("licences", "licenses")  # \s includes no-break spaces
    # "waived all rights ... dedicated them to the" alone says nothing: OBIS cuts off the licence link behind it, and the InvertEBase
    # portal uses the same sentence with a link to CC0 (Delaware) and to CC BY-NC (Philadelphia); SOURCE_ERRORS.md, licence conflicts
    if "publicdomain/zero" in t or re.search(r"\bcc[ _-]?0(?![0-9.])|cc-zero|creative commons zero", t):
        return "CC0-1.0"
    if "publicdomain/mark" in t:
        return "PDM-1.0"
    if re.search(r"open[ -]government[ -]licen[cs]e[ -]+(?:-[ -]*)?canada|ogl-canada", t):
        return "OGL-Canada-2.0"
    m = re.search(r"licenses/(by(?:-nc)?(?:-sa|-nd)?)/(\d\.\d)", t)
    if m:
        return f"CC-{m.group(1).upper()}-{m.group(2)}"
    m = re.search(r"\bcc[ _-]?(by(?:[ _-]?nc)?(?:[ _-]?(?:sa|nd))?)[ _-]?(\d)[._](\d)", t)  # 4.0 or 4_0 (CC_BY_4_0)
    if m:
        parts = re.split(r"[ _-]", m.group(1))
        parts = [p for p in re.findall(r"by|nc|sa|nd", "".join(parts))]
        return "CC-" + "-".join(p.upper() for p in parts) + "-" + m.group(2) + "." + m.group(3)
    if "creative commons" in t and "attribution" in t:
        v = re.search(r"(\d\.\d)", t)
        if not v:
            return None
        parts = ["BY"]
        if re.search(r"non[ -]?commercial", t):
            parts.append("NC")
        if re.search(r"share[ -]?alike", t):
            parts.append("SA")
        if re.search(r"no[ -]?deriv", t):
            parts.append("ND")
        return "CC-" + "-".join(parts) + "-" + v.group(1)
    return None


def license_url(code):
    if not code:
        return None
    if code in LICENSE_URLS:
        return LICENSE_URLS[code]
    m = re.match(r"CC-((?:BY)(?:-NC)?(?:-SA|-ND)?)-(\d\.\d)$", code)
    return f"https://creativecommons.org/licenses/{m.group(1).lower()}/{m.group(2)}/" if m else None


def normalize_date(v):
    """YYYY-MM-DD; YYYY for a year alone."""
    if is_empty(v):
        return None
    if isinstance(v, (datetime, pd.Timestamp, date)):
        return pd.Timestamp(v).strftime("%Y-%m-%d")
    s = str(v).strip()
    if re.fullmatch(r"\d{4}", s):
        return s
    m = re.match(r"(\d{4}-\d{2}-\d{2})", s)
    if m:
        return m.group(1)
    try:
        return pd.Timestamp(s).strftime("%Y-%m-%d")
    except (ValueError, TypeError):
        return s


def normalize_country(v):
    if is_empty(v):
        return None
    s = str(v).strip()
    if s.upper() == "ZZ":
        return None
    if re.fullmatch(r"[A-Za-z]{2}", s):
        return s.upper()
    return COUNTRY_NAMES.get(s.lower().replace("_", " "), s)


# ---------------------------------------------------------------------------------------------------------------
# the step
# ---------------------------------------------------------------------------------------------------------------
def complete_datasets(datasets_df: pd.DataFrame, fetcher: Fetcher | None = None, manual_path: Path = MANUAL_PATH,
                      suggestions_path: Path = SUGGESTIONS_PATH):
    """Return (datasets, sources, manual_rows). datasets_df = the table built by the earlier cells."""
    f = fetcher or Fetcher()
    df = datasets_df.copy()
    if "citation" in df.columns:  # was always empty; user decision 2026-12-11: becomes relatedPublication
        if df["citation"].notna().any():
            raise ValueError("Column 'citation' is no longer empty: decide where its values go before renaming it.")
        df = df.drop(columns="citation")
    for c in COLUMNS:
        if c not in df.columns:
            df[c] = None
    df = df[COLUMNS].astype(object).where(df[COLUMNS].notna(), None)

    sources = []  # (datasetKey, column, source)
    issues = {}   # datasetKey -> list of issue texts

    def note_issue(key, text):
        issues.setdefault(key, []).append(text)

    def earlier_source(src_db, col):
        if src_db in ("GBIF", "OBIS"):
            if col in ("publishingCountry", "rightsHolder") or (src_db == "GBIF" and col == "publisher"):
                return f"{src_db} records"
            if src_db == "OBIS" and col == "license":
                return "OBIS records (license) or harvest metadata (Datasets/datasets_GBIF_OBIS.xlsx)"
            return "harvest metadata (Datasets/datasets_GBIF_OBIS.xlsx)"
        if src_db == "CRITTERBASE":
            return "CRITTERBASE export (CB/original.xlsx, sheet Dataset)"
        if src_db == "OGSL":
            return "OGSL/dataset_info.xlsx; abstract in Final/final.ipynb"
        return "earlier cells of Final/final.ipynb"

    manual = read_manual(manual_path)
    owned, notes, prev_auto = curator_cells(manual)
    cb_datasets = read_critterbase_datasets()
    owner_codes = record_owner_codes()
    curator_doi = {k: (normalize_doi(v), clean_text(notes.get(k, {}).get("curatorSource")))
                   for (k, c), v in owned.items() if c == "DOI" and not is_empty(v)}
    out_rows = []
    for _, row in df.iterrows():
        r = row.to_dict()
        key, src_db = r["datasetKey"], r["sourceDatabase"]
        origin = {c: (earlier_source(src_db, c) if not is_empty(r[c]) else None) for c in COLUMNS[4:]}

        def fill(col, value, source):
            if is_empty(r[col]) and not is_empty(value):
                r[col] = value
                origin[col] = source

        # --- API records -------------------------------------------------------------------------------------
        gbif = obis = org = None
        if src_db == "GBIF":
            f.require(f"gbif:{key}", "contacts")
            gbif = f.get(f"gbif:{key}", f"https://api.gbif.org/v1/dataset/{key}", _trim_gbif)
        elif src_db == "OBIS":
            f.require(f"obis:{key}", "owners")
            obis = f.get(f"obis:{key}", f"https://api.obis.org/v3/dataset/{key}", _trim_obis)
            if obis and obis.get("gbif_uuid"):
                f.require(f"gbif:{obis['gbif_uuid']}", "contacts")
                gbif = f.get(f"gbif:{obis['gbif_uuid']}", f"https://api.gbif.org/v1/dataset/{obis['gbif_uuid']}",
                             _trim_gbif)
        # datasetTitle = the registry title of the whole dataset (user decision 2026-12-14): the harvest list joins
        # project/collection names (EML) onto GBIF titles, e.g. "Invertebrate collections, UiB; Invertebrate ...".
        reg = gbif if src_db == "GBIF" else obis
        reg_title = clean_text((reg or {}).get("title"))
        if reg_title and reg_title != clean_text(r["datasetTitle"]):
            r["datasetTitle"] = reg_title
            origin["datasetTitle"] = f"{src_db} API title (whole dataset) ({f.fetched_on(f'{src_db.lower()}:{key}')})"
        if gbif and gbif.get("publishingOrganizationKey"):
            ok = gbif["publishingOrganizationKey"]
            org = f.get(f"gbiforg:{ok}", f"https://api.gbif.org/v1/organization/{ok}", _trim_org)
        gday = f.fetched_on(f"gbif:{gbif['key']}") if gbif else ""
        oday = f.fetched_on(f"obis:{key}")

        # --- DOI ----------------------------------------------------------------------------------------------
        # Candidates in order: the DOI column, the API's DOI (GBIF doi; OBIS citation_id only, never the DOI GBIF
        # mints for an OBIS dataset: user decision 2026-12-11), DOIs in the IPT's EML, a DataCite title search.
        # The first candidate that DataCite knows as a dataset becomes DOI; publications (Crossref, or DataCite
        # types other than Dataset/Collection) go to relatedPublicationDOI (user decision 2026-12-11).
        raw_doi = r["DOI"]
        candidates_doi = []
        if key in curator_doi and curator_doi[key][0]:
            # the curator's DOI first, so that its license, citation etc. are looked up (and win over other DOIs)
            src = curator_doi[key][1]
            candidates_doi.append((curator_doi[key][0], f"curator ({Path(manual_path).as_posix()})"
                                   + (f": {src}" if src else "")))
        if not is_empty(raw_doi):
            if normalize_doi(raw_doi) is None:
                # not a DOI (e.g. a portal URL in the CRITTERBASE export): move it to url
                if is_empty(r["url"]) and str(raw_doi).strip().lower().startswith("http"):
                    r["url"], origin["url"] = str(raw_doi).strip(), origin["DOI"] + " (DOI column, not a DOI)"
            else:
                candidates_doi.append((normalize_doi(raw_doi), origin["DOI"]))
        r["DOI"], origin["DOI"] = None, None
        if src_db == "OBIS":
            candidates_doi.append((normalize_doi((obis or {}).get("citation_id")), f"OBIS API citation_id ({oday})"))
        if src_db == "GBIF":
            candidates_doi.append((normalize_doi((gbif or {}).get("doi")), f"GBIF API ({gday})"))
            # Plazi treatment datasets: doi = the article; the dataset's own DOI (minted by GBIF) is in identifiers
            candidates_doi += [(normalize_doi(x), f"GBIF API identifiers ({gday})") for x in (gbif or {}).get("dois") or []]
        related = []  # (doi, source)

        def take(cands):
            for d, s in cands:
                if not d or r["DOI"] == d:
                    continue
                kind, info = classify_doi(f, d)
                if s.startswith("curator") and kind != "dataset":
                    # the curator's value is applied anyway (below); say that it breaks the rule (user decision 2026-12-11)
                    note_issue(key, f"the curator's DOI {d} is not a dataset DOI ({info or 'known to neither DataCite nor Crossref'}): "
                                    "DOI should be the dataset's own, a paper's DOI belongs in relatedPublicationDOI")
                if kind == "dataset" and not r["DOI"]:
                    r["DOI"], origin["DOI"] = d, s
                elif kind == "publication":
                    related.append((d, f"{s}; {info}"))
                elif kind is None:
                    note_issue(key, f"DOI {d} ({s}) is known to neither DataCite nor Crossref")

        take(candidates_doi)
        # the IPT address (OBIS API url, else the url column) leads to the EML; the url column of OBIS datasets
        # becomes the OBIS dataset page below
        url_for_eml = (obis or {}).get("url") if src_db == "OBIS" and (obis or {}).get("url") else r["url"]
        if not r["DOI"] and src_db in ("OBIS", "GBIF") and ipt_eml_url(url_for_eml):
            eml_url = ipt_eml_url(url_for_eml)
            eml = f.get(f"eml:{eml_url}", eml_url, text=True, optional=True) or ""
            found = sorted({normalize_doi(x) for x in DOI_RE.findall(eml)} - {None})
            take([(d, f"IPT EML ({f.fetched_on('eml:' + eml_url)}): {eml_url}") for d in found
                  if not d.startswith(GBIF_DOI_PREFIX)])
        if not r["DOI"] and src_db in ("OBIS", "CRITTERBASE", "OGSL"):
            hit = datacite_title_match(f, r["datasetTitle"], key)
            if hit:
                take([(hit, f"DataCite title search, identical title ({f.fetched_on('dctitle:' + r['datasetTitle'])})")])
        for d, s in related:
            have = [] if is_empty(r["relatedPublicationDOI"]) else str(r["relatedPublicationDOI"]).split("; ")
            if d not in have:
                r["relatedPublicationDOI"] = "; ".join(have + [d])
                origin["relatedPublicationDOI"] = "; ".join(filter(None, [origin["relatedPublicationDOI"], s]))

        if r["DOI"]:
            f.require(f"datacite:{r['DOI']}", "creators")
        datacite = classify_doi(f, r["DOI"])[1] if r["DOI"] else None
        dday = f.fetched_on(f"datacite:{r['DOI']}") if r["DOI"] else ""

        # CRITTERBASE titles (user decision 2026-12-22, like the registry title for GBIF/OBIS): the title registered with
        # the dataset DOI (DataCite); without a dataset DOI the export's title, without a final "." or " [dataset]". The
        # export's titles have typos and wrong years (SOURCE_ERRORS CB-15) and differ from the citations.
        if src_db == "CRITTERBASE":
            dc_title = clean_text(datacite.get("title")) if isinstance(datacite, dict) else None
            if dc_title:
                new_title, title_src = dc_title, f"DataCite title of the dataset DOI ({dday})"
            else:
                new_title = re.sub(r"\s*\[dataset\]\s*$", "", clean_text(r["datasetTitle"]) or "", flags=re.I).rstrip(" .")
                title_src = "CRITTERBASE export (CB/original.xlsx, sheet Dataset: Title), final '.' / '[dataset]' removed"
            if new_title and new_title != clean_text(r["datasetTitle"]):
                r["datasetTitle"], origin["datasetTitle"] = new_title, title_src

        # --- other columns from the APIs ---------------------------------------------------------------------
        if gbif:
            label = f"GBIF API ({gday})" if src_db == "GBIF" else f"GBIF API, same dataset registered in GBIF " \
                f"{gbif['key']} ({gday})"
            if src_db == "GBIF":
                fill("abstract", clean_text(gbif.get("description")), label)
                fill("bibliographicCitation", clean_text(gbif.get("citation")), label)
                fill("published", normalize_date(gbif.get("pubDate")), label)
                fill("url", gbif.get("homepage"), label)
            if org:
                fill("publisher", clean_text(org.get("title")), label + ": publishing organization")
                fill("publishingCountry", normalize_country(org.get("country")), label + ": publishing organization")
        if obis:
            label = f"OBIS API ({oday})"
            fill("abstract", clean_text(obis.get("abstract")), label)
            fill("bibliographicCitation", clean_text(obis.get("citation")), label)
            fill("published", normalize_date(obis.get("published")), label)
            fill("url", obis.get("url"), label)
            fill("accessRights", clean_text(obis.get("intellectualrights")), label + ": intellectualrights")
            if obis.get("institutes"):
                fill("publisher", "; ".join(obis["institutes"]), label + ": institutes")
            fill("bibliographicCitation", constructed_citation(obis, r["publisher"]),
                 f"constructed from {label} (creators, published, title) + publisher + url: no citation in the source")
        if datacite:
            label = f"DataCite API ({dday})"
            fill("published", normalize_date(datacite.get("issued") or datacite.get("publicationYear")), label)
            fill("url", f"https://doi.org/{r['DOI']}", "DOI link")
            fill("abstract", clean_text(datacite.get("abstract")), label)
            have = [] if is_empty(r["relatedPublicationDOI"]) else str(r["relatedPublicationDOI"]).split("; ")
            rel = [x for x in sorted({normalize_doi(x["id"]) for x in datacite.get("related") or []} - {None})
                   if x not in have]
            if rel:
                r["relatedPublicationDOI"] = "; ".join(have + rel)
                origin["relatedPublicationDOI"] = "; ".join(filter(None, [
                    origin["relatedPublicationDOI"], label + ": relatedIdentifiers (" + "/".join(RELATION_TYPES) + ")"]))

        # --- IPT EML (OBIS): publishingCountry, bibliography ----------------------------------------------------
        eml = {"creator": [], "contact": [], "biblio": [], "owner": []}
        eml_label = None
        if src_db == "OBIS" and ipt_eml_url(url_for_eml):
            eu = ipt_eml_url(url_for_eml)
            eml = eml_info(f.get(f"eml:{eu}", eu, text=True, optional=True))
            eml_label = f"IPT EML ({f.fetched_on('eml:' + eu)}): {eu}"
            # user decision 2026-12-14: OBIS publishingCountry from the EML where GBIF gives none
            for role in ("creator", "contact"):
                if eml[role]:
                    fill("publishingCountry", eml[role][0], f"{eml_label}: country of the {role}'s address"
                         + (f" (other {role}s: {', '.join(eml[role][1:])})" if len(eml[role]) > 1 else ""))
                    break

        # --- abstract: parent dataset, else source publication (user 2026-12-14) ------------------------------
        if is_empty(r["abstract"]) or BOILERPLATE_ABSTRACT.match(str(r["abstract"])):
            r["abstract"], origin["abstract"] = None, None
            text, src = borrowed_abstract(f, r, datacite)
            fill("abstract", text, src)

        # --- related publications: candidates, shown as suggestions only (user decision 2026-12-14) -------------
        cands = []  # (doi or None, text or None, source)
        for b in (gbif or {}).get("biblio") or []:
            cands.append((normalize_doi(b.get("identifier")) or normalize_doi(b.get("text")), clean_text(b.get("text")),
                          "GBIF API bibliographicCitations" + ("" if src_db == "GBIF" else " (GBIF registration)")))
        for t, i in eml["biblio"]:
            cands.append((normalize_doi(i) or normalize_doi(t), t, "IPT EML bibliography"))
        for d in DOI_RE.findall(r["abstract"] or ""):
            cands.append((normalize_doi(d), None, "DOI in the abstract"))
        for x in (datacite or {}).get("related_all") or []:
            if x.get("type") in SUGGESTION_RELATION_TYPES:
                cands.append((normalize_doi(x.get("id")), None, f"DataCite relatedIdentifiers ({x['type']})"))
        r["_pub_candidates"] = cands

        # --- license -----------------------------------------------------------------------------------------
        candidates = []  # (code, source)
        if not is_empty(r["license"]):
            candidates.append((license_code(r["license"]), origin["license"]))
            if candidates[-1][0] is None:
                note_issue(key, f"license '{r['license']}' not recognized")
        if not is_empty(r["accessRights"]):
            candidates.append((license_code(r["accessRights"]), "derived from accessRights (" + origin["accessRights"]
                               + ")"))
        if gbif and gbif.get("license"):
            candidates.append((license_code(gbif["license"]), f"GBIF API ({gday})" if src_db == "GBIF" else
                               f"GBIF API, same dataset registered in GBIF {gbif['key']} ({gday})"))
        if datacite:
            codes = sorted({c for c in (license_code(x.get("id") or x.get("uri") or x.get("text"))
                                        for x in datacite.get("rights") or []) if c})
            if len(codes) > 1:
                note_issue(key, "DataCite lists several licenses: " + ", ".join(codes))
            elif codes:
                candidates.append((codes[0], f"DataCite API ({dday}): rightsList"))
        known = [(c, s) for c, s in candidates if c]
        if known:
            r["license"], origin["license"] = known[0]
            others = [(c, s) for c, s in known if c != known[0][0]]
            if others:
                other_text = "; ".join(sorted({f"{c} ({s})" for c, s in others}))
                pangaea = (r["DOI"] or "").startswith("10.1594/pangaea") and known[0][0] == "CC-BY-4.0" \
                    and {c for c, _ in others} == {"CC-BY-3.0"}
                if pangaea and PANGAEA_LICENSE_FROM == "datacite":
                    r["license"], origin["license"] = "CC-BY-3.0", [s for c, s in others][0]
                    origin["license"] += "; GBIF lists CC-BY-4.0 (set by GBIF's 2016 licence import script)"
                elif pangaea:
                    origin["license"] += "; PANGAEA (DataCite) gives CC-BY-3.0: GBIF's 2016 licence import " \
                        "script set CC-BY-4.0 (PANGAEA_LICENSE_FROM = 'gbif')"
                else:
                    origin["license"] += "; other sources: " + other_text
                    note_issue(key, f"license {known[0][0]} ({known[0][1]}) but {other_text}")
        else:
            r["license"], origin["license"] = None, None
        r["licenseURL"] = license_url(r["license"])
        origin["licenseURL"] = "from license" if r["licenseURL"] else None

        # --- citations (doi.org content negotiation, APA) ------------------------------------------------------
        # PANGAEA datasets: PANGAEA's own recommended citation, which names the collection a dataset belongs to
        # ("In: ... PANABIO ..."); user decision 2026-12-22, one form for all CRITTERBASE exports on PANGAEA (was
        # APA from doi.org for 18 of the 24 PANABIO datasets). APA stays the fallback when PANGAEA cannot be reached.
        if r["DOI"] and is_empty(r["bibliographicCitation"]) and r["DOI"].startswith(PANGAEA_DOI_PREFIX):
            cit = f.get(f"pangaea_citation:{r['DOI']}", f"https://doi.pangaea.de/{r['DOI']}?format=citation_text",
                        text=True, optional=True)
            fill("bibliographicCitation", clean_text(cit),
                 f"PANGAEA citation (format=citation_text) ({f.fetched_on('pangaea_citation:' + r['DOI'])})")
        if r["DOI"] and is_empty(r["bibliographicCitation"]):
            cit = f.get(f"apa:{r['DOI']}", f"https://doi.org/{r['DOI']}",
                        accept="text/x-bibliography; style=apa; locale=en-US", text=True)
            fill("bibliographicCitation", clean_text(cit), f"doi.org citation, APA ({f.fetched_on('apa:' + r['DOI'])})")
        if r["relatedPublicationDOI"] and is_empty(r["relatedPublication"]):
            cits = []
            for d in str(r["relatedPublicationDOI"]).split("; "):
                cit = f.get(f"apa:{d}", f"https://doi.org/{d}", accept="text/x-bibliography; style=apa; locale=en-US",
                            text=True)
                if cit:
                    cits.append(clean_text(cit))
            fill("relatedPublication", " | ".join(cits), "doi.org citation of relatedPublicationDOI, APA")
        if src_db == "CRITTERBASE" and is_empty(r["bibliographicCitation"]):
            cit, cit_issue = critterbase_citation(cb_datasets.get(str(key).strip()), r["publisher"])
            fill("bibliographicCitation", cit, f"constructed from the CRITTERBASE export ({CB_EXPORT_PATH.as_posix()}, "
                 f"sheet Dataset: PrincipalInvestigator, Title, Name, Version; exported {CB_EXPORT_DATE}) + publisher: "
                 "no dataset DOI with a citation"
                 + ("; author from CB_PERSON_NAMES (user name in the export)"
                    if clean_text((cb_datasets.get(str(key).strip()) or {}).get("PrincipalInvestigator")) in CB_PERSON_NAMES
                    else ""))
            if cit_issue:
                note_issue(key, cit_issue)

        # --- standardize what came from the earlier cells ------------------------------------------------------
        for col in ("abstract", "bibliographicCitation", "accessRights", "rightsHolder", "publisher", "url"):
            r[col] = clean_text(r[col])
        r["published"] = normalize_date(r["published"])
        r["publishingCountry"] = normalize_country(r["publishingCountry"])
        if r["publishingCountry"] and not re.fullmatch(r"[A-Z]{2}", r["publishingCountry"]):
            note_issue(key, f"publishingCountry '{r['publishingCountry']}' is not an ISO code")
        if not r["publishingCountry"]:
            origin["publishingCountry"] = None

        # --- url: OBIS datasets link to their OBIS dataset page (user decision 2026-12-14), not the IPT --------
        if src_db == "OBIS":
            r["url"], origin["url"] = f"https://obis.org/dataset/{key}", "OBIS dataset page (user decision 2026-12-14)"

        # --- rightsHolder: ranked sources (user decision 2026-12-14) -------------------------------------------
        r["rightsHolderBasis"] = None
        if r["rightsHolder"]:
            r["rightsHolderBasis"] = RIGHTS_HOLDER_BASIS[1] if src_db in ("GBIF", "OBIS") else STATED_BY_SOURCE
        else:
            for level, value, src in rights_holder_candidates(r, src_db, gbif, obis, datacite, eml, eml_label,
                                                             owner_codes, cb_datasets.get(str(key).strip())):
                if value:
                    r["rightsHolder"], origin["rightsHolder"] = value, f"rightsHolder basis {level} " \
                        f"({RIGHTS_HOLDER_BASIS[level]}): {src}"
                    r["rightsHolderBasis"] = RIGHTS_HOLDER_BASIS[level]
                    break
            else:
                note_issue(key, "no rightsHolder: no source names one (publisher is a hosting node or empty)")

        r["_origin"] = origin
        out_rows.append(r)

    # --- curator's values ---------------------------------------------------------------------------------------
    by_key = {r["datasetKey"]: r for r in out_rows}
    auto_values = {k: {c: r[c] for c in EDITABLE_COLUMNS} for k, r in by_key.items()}  # before the curator's values
    changed_auto = {}  # datasetKey -> texts: automatic value changed since the last run in a curator cell
    for (key, col), v in owned.items():
        r = by_key.get(key)
        if r is None or col == CHECKED_MARKER:
            continue
        if key in prev_auto and _norm(prev_auto[key].get(col)) != _norm(auto_values[key][col]) \
                and _norm(v) != _norm(auto_values[key][col]):
            changed_auto.setdefault(key, []).append(
                f"automatic {col} changed since the last run, now: {_short(auto_values[key][col]) or '(empty)'}")
        if is_empty(v):
            r[col] = None
            r["_origin"].pop(col, None)
            if col == "license":
                r["licenseURL"] = None
                r["_origin"]["licenseURL"] = None
            continue
        if col == "license":
            code = license_code(v) or (v if license_url(v) else None)
            if not code:
                raise ValueError(f"{manual_path}: license '{v}' for {key} is not a known code "
                                 "(use e.g. CC-BY-4.0, CC0-1.0, CC-BY-NC-4.0)")
            r["license"], r["licenseURL"] = code, license_url(code)
            r["_origin"]["licenseURL"] = "from license"
        elif col == "DOI":
            r["DOI"] = normalize_doi(v) or v
        elif col == "relatedPublicationDOI":
            r[col] = "; ".join(filter(None, (normalize_doi(x) for x in str(v).split(";"))))
        elif col == "publishingCountry":
            r[col] = normalize_country(v)
        elif col == "published":
            r[col] = normalize_date(v)
        elif col == "bibliographicCitation":
            r[col] = clean_text(DATA_NOTE_RE.sub("", str(v)))  # the note is added below, never kept in the manual file
        else:
            r[col] = clean_text(v)
        src = clean_text(notes.get(key, {}).get("curatorSource"))
        r["_origin"][col] = f"curator ({Path(manual_path).as_posix()})" + (f": {src}" if src else "")
        if col == "rightsHolder":
            r["rightsHolderBasis"] = "curator" if r[col] else None
    # curator_cells lists the value as applied (normalized), the value the datasets sheet shows
    owned = {(k, c): (by_key[k][c] if k in by_key and c != CHECKED_MARKER else v) for (k, c), v in owned.items()}
    for key, r in by_key.items():
        for c in NOTE_COLUMNS[:2]:
            r[c] = clean_text(notes.get(key, {}).get(c))
    # CRITTERBASE datasets without a dataset DOI cited by their paper: + where the records come from (DATA_NOTE_RE);
    # the constructed CRITTERBASE citation ("[CRITTERBASE dataset ...") names it already
    data_notes = {}
    for key, r in by_key.items():
        cit = r["bibliographicCitation"]
        if r["sourceDatabase"] == "CRITTERBASE" and is_empty(r["DOI"]) and not is_empty(cit) \
                and "[CRITTERBASE dataset" not in cit:
            note = critterbase_data_note(cb_datasets.get(str(key).strip()))
            if note:
                data_notes[key] = note
                r["_origin"]["bibliographicCitation"] = (
                    f"{r['_origin'].get('bibliographicCitation') or 'citation'} + 'Data: ...' from the CRITTERBASE export "
                    f"({CB_EXPORT_PATH.as_posix()}, sheet Dataset: Name, Version; exported {CB_EXPORT_DATE}); user decision 2026-12-22")

    # --- outputs ------------------------------------------------------------------------------------------------
    for r in out_rows:
        for col, s in r.pop("_origin").items():
            if s and not is_empty(r.get(col)):
                sources.append((r["datasetKey"], col, s))
    result = pd.DataFrame(out_rows)[OUTPUT_COLUMNS]
    for key, note in data_notes.items():  # output only: manual_rows below keep the citation without the note
        m = result["datasetKey"] == key
        result.loc[m, "bibliographicCitation"] = result.loc[m, "bibliographicCitation"].map(lambda c: add_data_note(c, note))
    sources_df = pd.DataFrame(sources, columns=["datasetKey", "column", "source"])

    suggested = {}
    if Path(suggestions_path).exists():
        sg = pd.read_csv(suggestions_path, dtype=str)
        for k, g in sg.groupby("datasetKey"):
            suggested[k] = [f"{x.column} = {x.value} ({x.evidence})" for x in g.itertuples()]
    manual_rows = []
    for r in out_rows:
        key = r["datasetKey"]
        missing = [c for c in CHECKED_COLUMNS if is_empty(r[c])]
        # a missing DOI alone is no issue (user 2026-12-23): many datasets have none; datasetID then is the url
        shown = [c for c in missing if c not in NOT_AN_ISSUE_WHEN_EMPTY]
        texts = ([f"no {', no '.join(shown)}"] if shown else []) + issues.get(key, []) + changed_auto.get(key, [])
        if "DOI" in missing and r["relatedPublicationDOI"]:
            texts.append("only a publication DOI is known (relatedPublicationDOI)")
        if not is_empty(notes.get(key, {}).get("remove")):
            texts.insert(0, "remove = x: still in this final file; removed in All_data/merge_all.ipynb on the next "
                            "run from the merge")
        sugg = list(suggested.get(key, []))
        if key in SUGGESTIONS:
            sugg.append(SUGGESTIONS[key])
        sugg += publication_suggestions(f, r)
        manual_rows.append({**{c: r.get(c) for c in MANUAL_COLUMNS if c in r},
                            "checked": notes.get(key, {}).get("checked"),
                            "remove": notes.get(key, {}).get("remove"),
                            "issue": "; ".join(texts) or None, "suggestion": " || ".join(sugg) or None})
    manual_df = pd.DataFrame(manual_rows)
    # rows of datasets no longer in the data: kept while they hold curator values
    gone = sorted(({k for k, _ in owned} | {k for k, n in notes.items() if any(not is_empty(v) for v in n.values())})
                  - set(by_key))
    if gone:
        old_rows = manual["rows"].set_index("datasetKey") if len(manual["rows"]) else pd.DataFrame()
        extra = []
        for k in gone:
            row = {c: (old_rows.at[k, c] if k in old_rows.index and c in old_rows.columns else None)
                   for c in MANUAL_COLUMNS if c != "datasetKey"}
            row.update({c: v for (kk, c), v in owned.items() if kk == k})
            removed = not is_empty(notes.get(k, {}).get("remove"))
            row.update({"datasetKey": k, "suggestion": None,
                        "issue": "removed from the data (remove = x)" if removed else
                        "not in the current final data (curator values kept)"})
            extra.append(row)
        manual_df = pd.concat([manual_df, pd.DataFrame(extra)], ignore_index=True)
    for c in MANUAL_COLUMNS:
        if c not in manual_df.columns:
            manual_df[c] = None
    manual_df = manual_df[MANUAL_COLUMNS]
    # rows of datasets that left the data keep their last automatic values: without them the next run would take every
    # filled cell of the row as the curator's (bug found 2026-12-21)
    carried = {k: prev_auto[k] for k in gone if k in prev_auto}
    manual_df.attrs["automatic"] = pd.DataFrame([{"datasetKey": k, **v} for k, v in {**auto_values, **carried}.items()],
                                                columns=["datasetKey", *EDITABLE_COLUMNS])
    manual_df.attrs["curator_cells"] = pd.DataFrame(
        [{"datasetKey": k, "column": c, "value": v} for (k, c), v in sorted(owned.items())],
        columns=["datasetKey", "column", "value"])
    f.save()
    return result, sources_df, manual_df


def _norm(v):
    """Value as compared between runs: text, whitespace collapsed, empty -> ''."""
    if is_empty(v):
        return ""
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return re.sub(r"\s+", " ", str(v)).strip()


def _short(v, n=150):
    s = _norm(v)
    return s if len(s) <= n else s[:n] + " ..."


def _person(given, surname):
    return clean_text(" ".join(filter(None, [given, surname])))


# Texts publishers write where they have no name (GBIF c1492854: creator organization "n/a", SOURCE_ERRORS OG-28)
NO_NAME = {"n/a", "na", "n.a.", "none", "null", "nan", "unknown", "not available", "-"}


def _orgs_else_persons(orgs, persons):
    orgs, persons = ([n for n in dict.fromkeys(filter(None, (clean_text(x) for x in names)))
                      if n.lower() not in NO_NAME] for names in (orgs, persons))
    return "; ".join(orgs) if orgs else ("; ".join(persons) if persons else None)


def strip_hosting(publisher):
    """The publisher without hosting nodes/data services (HOSTING_PUBLISHERS); None if nothing is left."""
    if is_empty(publisher):
        return None
    parts = [p.strip() for p in str(publisher).split(";") if p.strip()]
    kept = [p for p in parts if not any(h == p.lower() or p.lower().startswith(h) for h in HOSTING_PUBLISHERS)]
    return "; ".join(kept) or None


def record_owner_codes():
    """{datasetKey: ownerInstitutionCode} for datasets whose records (harvest files) give exactly one value."""
    out = {}
    for src, (path, key_col) in OWNER_RECORD_FILES.items():
        if not Path(path).exists():
            continue
        x = pd.read_parquet(path, columns=[key_col, "ownerInstitutionCode"])
        v = x["ownerInstitutionCode"].astype("string").str.strip().replace("", pd.NA)
        g = v.groupby(x[key_col].astype(str)).agg(lambda s: list(s.dropna().unique()))
        out.update({k: clean_text(vals[0]) for k, vals in g.items() if len(vals) == 1})
    return out


def rights_holder_candidates(r, src_db, gbif, obis, datacite, eml, eml_label, owner_codes, cb_row):
    """(level, value, source) in the order of RIGHTS_HOLDER_BASIS, levels 2-5."""
    key = r["datasetKey"]
    gl = "GBIF API contacts" + ("" if src_db == "GBIF" else " (GBIF registration of the same dataset)")
    gc = (gbif or {}).get("contacts") or []
    owners = [x for x in gc if x["type"] == "OWNER"]
    yield 2, _orgs_else_persons([x["organization"] for x in owners], [_person(x["first"], x["last"]) for x in owners]), \
        gl + " (type OWNER)"
    ob = (obis or {}).get("owners") or []
    yield 2, _orgs_else_persons([x["organization"] for x in ob], [_person(x["given"], x["surname"]) for x in ob]), \
        "OBIS API contacts (role owner)"
    yield 2, "; ".join(eml.get("owner") or []) or None, f"{eml_label}: associatedParty role owner"
    yield 3, owner_codes.get(str(key)), f"{src_db} records: ownerInstitutionCode (one value in all records)"
    if cb_row:
        inst = clean_text(cb_row.get("Institution"))
        yield 3, inst, "CRITTERBASE export (CB/original.xlsx, sheet Dataset): Institution (data owner, with OwnerCountry)"
    orig = [x for x in gc if x["type"] == "ORIGINATOR"]
    creators_gbif = (_orgs_else_persons([x["organization"] for x in orig], [_person(x["first"], x["last"]) for x in orig]),
                     gl + " (type ORIGINATOR = EML creator; organizations, else persons)")
    cr = (obis or {}).get("creators") or []
    creators_obis = (_orgs_else_persons([x["organization"] for x in cr], [_person(x["given"], x["surname"]) for x in cr]),
                     "OBIS API contacts (type creator; organizations, else persons)")
    dc = (datacite or {}).get("creators") or []
    creators_dc = (_orgs_else_persons([c["name"] for c in dc if c.get("type") == "Organizational"]
                                      + [a for c in dc for a in c.get("affiliation") or []],
                                      [c["name"] for c in dc if c.get("type") != "Organizational"]),
                   "DataCite API creators (organizations and affiliations, else persons)")
    order = {"GBIF": [creators_gbif, creators_dc], "OBIS": [creators_obis, creators_gbif, creators_dc]}.get(
        src_db, [creators_dc])
    for value, src in order:
        yield 4, value, src
    if cb_row:
        pi = clean_text(cb_row.get("PrincipalInvestigator"))
        yield 4, pi if pi and " " in pi else None, "CRITTERBASE export: PrincipalInvestigator"
    yield 5, strip_hosting(r["publisher"]), "publisher (hosting nodes left out)"


def borrowed_abstract(f, r, datacite):
    """(text, source) for a dataset without an abstract: its parent dataset's abstract, else (PUBLICATION_ABSTRACTS)
    its source publication's; the text starts with a prefix naming where it comes from."""
    rel = (datacite or {}).get("related_all") or []
    for x in rel:
        d = normalize_doi(x.get("id"))
        if x.get("type") != "IsPartOf" or not d:
            continue
        f.require(f"datacite:{d}", "creators")
        kind, dc = classify_doi(f, d)
        a = clean_text((dc or {}).get("abstract")) if kind == "dataset" else None
        if a and not BOILERPLATE_ABSTRACT.match(a):
            return (f"Abstract of the parent dataset (https://doi.org/{d}): {a}",
                    f"DataCite API: abstract of the parent dataset {d} (IsPartOf)")
    if not PUBLICATION_ABSTRACTS:
        return None, None
    pubs = [normalize_doi(x.get("id")) for x in rel if x.get("type") in ("References", *RELATION_TYPES)]
    pubs += str(r.get("relatedPublicationDOI") or "").split("; ")
    for d in dict.fromkeys(filter(None, (normalize_doi(p) for p in pubs))):
        f.require(f"crossref:{d}", "abstract")
        cr = f.get(f"crossref:{d}", f"https://api.crossref.org/works/{d}", _trim_crossref)
        a, src = clean_text(re.sub(r"<[^>]+>", " ", (cr or {}).get("abstract") or "")), "Crossref API"
        if not a:
            oa = f.get(f"openalex:{d}", f"https://api.openalex.org/works/doi:{d}", _trim_openalex)
            a, src = clean_text((oa or {}).get("abstract")), "OpenAlex API"
        if a:
            a = re.sub(r"^abstract\s*[:.]?\s*", "", a, flags=re.I)
            return (f"Abstract of the source publication (https://doi.org/{d}): {a}",
                    f"{src}: abstract of the source publication {d} (PUBLICATION_ABSTRACTS = True)")
    return None, None


MAX_PUBLICATION_SUGGESTIONS = 10


def publication_suggestions(f, r):
    """Candidate related publications of a dataset (r['_pub_candidates']) that are not yet in relatedPublicationDOI:
    publications only (DOIs that DataCite knows as datasets are left out), with their APA citation."""
    have = set(filter(None, str(r.get("relatedPublicationDOI") or "").split("; "))) | {r.get("DOI")}
    out, seen = [], set()
    for d, text, src in r.pop("_pub_candidates", []):
        if d:
            if d in have or d in seen or d.startswith(GBIF_DOI_PREFIX):
                continue
            seen.add(d)
            kind, _ = classify_doi(f, d)
            if kind != "publication":
                continue
            cit = clean_text(f.get(f"apa:{d}", f"https://doi.org/{d}",
                                   accept="text/x-bibliography; style=apa; locale=en-US", text=True)) or text
            out.append(f"relatedPublicationDOI {d}: {_short(cit, 300)} [{src}]")
        elif text:
            if text in seen:
                continue
            seen.add(text)
            out.append(f"relatedPublication (no DOI): {_short(text, 300)} [{src}]")
    if len(out) > MAX_PUBLICATION_SUGGESTIONS:
        out = out[:MAX_PUBLICATION_SUGGESTIONS] + [f"... {len(out) - MAX_PUBLICATION_SUGGESTIONS} more"]
    return out


def read_manual(path: Path = MANUAL_PATH) -> dict:
    """Sheets of the manual file: rows (datasets), automatic (hidden: the automatic values of the last run),
    curator_cells; old = True for the file before 2026-12-14 (only datasets with an issue, curator columns empty
    unless filled by the curator)."""
    empty = {"rows": pd.DataFrame(columns=MANUAL_COLUMNS), "automatic": None, "curator_cells": None, "old": False}
    if not Path(path).exists():
        return empty
    # keep_default_na=False: "NA" (Namibia) and other texts stay text; empty cells come as "" (is_empty)
    sheets = pd.read_excel(path, sheet_name=None, dtype=object, keep_default_na=False, na_values=[""])
    rows = sheets.get("datasets", empty["rows"])
    return {"rows": rows, "automatic": sheets.get("automatic"), "curator_cells": sheets.get("curator_cells"),
            "old": "automatic" not in sheets}


def curator_cells(manual: dict):
    """Return (owned, notes, prev_auto): owned = {(datasetKey, column): value} cells that are the curator's;
    notes = {datasetKey: {curatorSource, curatorNote, checked}}; prev_auto = {datasetKey: {column: value}} of the
    last run (empty for the old file)."""
    rows = manual["rows"]
    owned, notes, prev_auto = {}, {}, {}
    if rows is None or not len(rows):
        return owned, notes, prev_auto
    for _, m in rows.iterrows():
        notes[m["datasetKey"]] = {c: (None if is_empty(m.get(c)) else m.get(c)) for c in NOTE_COLUMNS}
    if manual["old"]:
        # file before 2026-12-14: every filled curator column is the curator's value
        for _, m in rows.iterrows():
            for c in EDITABLE_COLUMNS:
                if c != "datasetTitle" and c in rows.columns and not is_empty(m.get(c)):
                    owned[(m["datasetKey"], c)] = m.get(c)
        return owned, notes, prev_auto
    auto = manual["automatic"]
    if auto is not None and len(auto):
        prev_auto = {a["datasetKey"]: {c: a.get(c) for c in EDITABLE_COLUMNS} for _, a in auto.iterrows()}
    recorded = {}
    if manual["curator_cells"] is not None and len(manual["curator_cells"]):
        recorded = {(x["datasetKey"], x["column"]): x["value"] for _, x in manual["curator_cells"].iterrows()}
    in_sheet = set()
    for _, m in rows.iterrows():
        key = m["datasetKey"]
        checked = not is_empty(m.get("checked"))
        for c in EDITABLE_COLUMNS:
            if c not in rows.columns:
                continue
            in_sheet.add((key, c))
            v = None if is_empty(m.get(c)) else m.get(c)
            if _norm(v).lower() == AUTO_KEYWORD:
                continue  # handed back to the automatic value
            changed = _norm(v) != _norm(prev_auto.get(key, {}).get(c))
            # a row checked since the last run takes its filled cells once; columns added or cells emptied later
            # stay automatic unless the curator changes them (marker CHECKED_MARKER in sheet curator_cells)
            newly_checked = checked and (key, CHECKED_MARKER) not in recorded
            if (key, c) in recorded or changed or (newly_checked and v is not None):
                owned[(key, c)] = v
        if checked:
            owned[(key, CHECKED_MARKER)] = "x"
    for kc, v in recorded.items():  # rows the curator deleted from the sheet: the recorded value stays
        if kc not in in_sheet and kc[1] != CHECKED_MARKER:
            owned[kc] = None if is_empty(v) else v
    return owned, notes, prev_auto


MANUAL_README = [
    ("purpose", "Curated dataset metadata for Final/datasets.xlsx: one row per dataset of the final data (user "
                "decision 2026-12-14: every dataset is curated). Rebuilt by the dataset cell of Final/final.ipynb "
                "(Final/dataset_metadata.py)."),
    ("editable columns", ", ".join(EDITABLE_COLUMNS) + ": pre-filled with the automatic values (APIs, harvest "
                         "metadata). Change a value in place; Final/datasets.xlsx takes the value of this file."),
    ("which cells are yours", "A cell whose value differs from the automatic value of the previous run is the "
                              "curator's: it is listed in sheet curator_cells, shown yellow, and kept on every rebuild "
                              "(also an emptied cell: the value stays empty). A row with 'checked' filled (e.g. date "
                              "or initials) takes all its filled cells the first run after it was checked (entry "
                              "'(row checked)' in curator_cells); empty cells and columns added later stay automatic. Write 'auto' in a cell to hand it back to the "
                              "automatic value."),
    ("remove", "x = remove the dataset from BENTH-MARC (All_data/merge_all.ipynb, right after the decision = remove removal of Datasets/datasets_GBIF_OBIS_manual.xlsx; "
               "user decision 2026-12-14, e.g. datasets without a licence). The row stays in this file."),
    ("abstract", "Where the dataset has no abstract of its own: the abstract of its parent dataset, else of its source "
                 "publication, starting with 'Abstract of the parent dataset (DOI):' / 'Abstract of the source "
                 "publication (DOI):' (PUBLICATION_ABSTRACTS in Final/dataset_metadata.py)."),
    ("rightsHolder", "Where the source states none: 2 owner named in the metadata, 3 owner institution "
                     "(ownerInstitutionCode, CRITTERBASE Institution), 4 dataset creators (organizations, else "
                     "persons), 5 publisher without hosting nodes; column rightsHolderBasis says which (user decision "
                     "2026-12-14)."),
    ("curatorSource, curatorNote, checked", "Always the curator's. curatorSource = where your values come from (URL, "
                                            "DOI, e-mail from the data holder, ...), shown in the sources sheet of "
                                            "Final/datasets.xlsx; curatorSource and curatorNote are also columns of "
                                            "Final/datasets.xlsx."),
    ("license", "SPDX code: CC-BY-4.0, CC-BY-NC-4.0, CC-BY-SA-4.0, CC0-1.0, CC-BY-3.0, ... (licenseURL is derived)."),
    ("DOI", "Only a DOI of the dataset itself; a DOI of a paper goes to relatedPublicationDOI (user decision "
            "2026-12-11). OBIS datasets: only a DOI of the publisher, not the DOI GBIF mints (user decision "
            "2026-12-11)."),
    ("published", "Publication date of the dataset (version): YYYY-MM-DD, or YYYY where only the year is known."),
    ("datasetTitle", "Title of the whole dataset as registered in GBIF/OBIS (user decision 2026-12-14); record-level "
                     "names (datasetName) are not used. CRITTERBASE: the title registered with the dataset DOI "
                     "(DataCite), else the export's title (user decision 2026-12-22). The records take this title."),
    ("information columns", "numberOfRecords, sourceDatabase, issue, suggestion: rebuilt each run. issue = what is "
                            "missing or conflicts, and where a source now gives another value for one of your cells. "
                            "suggestion = candidates found by Claude or the step, e.g. related publications (GBIF "
                            "bibliographicCitations, IPT EML bibliography, DOIs in the abstract, DataCite "
                            "References/IsReferencedBy): copy one into the column to accept it."),
    ("automatic (hidden sheet)", "The automatic values of the last run, used to tell your changes from them. Do not "
                                 "edit."),
]


def write_manual(manual_rows: pd.DataFrame, path: Path = MANUAL_PATH):
    from openpyxl.styles import PatternFill

    out = manual_rows.sort_values(["sourceDatabase", "datasetTitle"], na_position="last").reset_index(drop=True)
    cells = manual_rows.attrs.get("curator_cells", pd.DataFrame(columns=["datasetKey", "column", "value"]))
    auto = manual_rows.attrs.get("automatic", pd.DataFrame(columns=["datasetKey", *EDITABLE_COLUMNS]))
    with pd.ExcelWriter(path, engine="openpyxl") as w:
        out.to_excel(w, sheet_name="datasets", index=False)
        cells.to_excel(w, sheet_name="curator_cells", index=False)
        pd.DataFrame(MANUAL_README, columns=["topic", "text"]).to_excel(w, sheet_name="readme", index=False)
        auto.to_excel(w, sheet_name="automatic", index=False)
        ws = w.sheets["datasets"]
        yellow = PatternFill("solid", fgColor="FFF2CC")
        col_idx = {c: i + 1 for i, c in enumerate(out.columns)}
        row_idx = {k: i + 2 for i, k in enumerate(out["datasetKey"])}
        for _, x in cells.iterrows():
            if x["datasetKey"] in row_idx and x["column"] in col_idx:
                ws.cell(row=row_idx[x["datasetKey"]], column=col_idx[x["column"]]).fill = yellow
        ws.freeze_panes = "C2"
        w.sheets["automatic"].sheet_state = "hidden"
    return out


DATASETS_README = [
    ("datasets", "One row per dataset in Final/merged_all_final.parquet (datasetKey)."),
    ("sources", "Where each value comes from: earlier cells of Final/final.ipynb (harvest metadata, CRITTERBASE "
                "export, OGSL/dataset_info.xlsx, GBIF/OBIS records), the GBIF, OBIS, DataCite and Crossref APIs "
                "(fetch date in brackets), doi.org citations, or the curator (Final/datasets_metadata_manual.xlsx)."),
    ("license", "SPDX code (CC-BY-4.0, CC0-1.0, CC-BY-NC-4.0, ...); licenseURL = the licence's Creative Commons page. "
                "accessRights = the rights statement as the source gives it."),
    ("DOI", "DOI of the dataset (bare, lowercase). DOIs of papers are in relatedPublicationDOI; relatedPublication "
            "holds their citations (APA, from doi.org), several separated by ' | '."),
    ("published", "Publication date of the dataset version, YYYY-MM-DD (YYYY where only the year is known)."),
    ("publishingCountry", "ISO 3166-1 alpha-2 code of the publishing organization."),
    ("url", "OBIS datasets: their OBIS dataset page https://obis.org/dataset/<datasetKey> (user decision 2026-12-14)."),
    ("rightsHolder", "As the source states it; else (user decision 2026-12-14) the owner named in the dataset metadata, "
                     "the owner institution (ownerInstitutionCode, CRITTERBASE Institution), the dataset creators, or "
                     "the publisher (hosting nodes excluded), in that order. Records that name their own rights holder keep it in the "
                     "occurrence file."),
    ("rightsHolderBasis", "Where rightsHolder comes from: stated in the records (GBIF, OBIS), stated by the source (the "
                          "CRITTERBASE export or the OGSL dataset table), owner named in the dataset metadata, owner "
                          "institution, dataset creators, publisher, or curator. All but the first two and the last are "
                          "assumptions of BENTH-MARC."),
    ("abstract", "The dataset's abstract; where it has none, the abstract of its parent dataset or source publication, "
                 "marked by a prefix."),
    ("duplicateDatasets", "Datasets whose records were removed as duplicates of this dataset: whole copies of the dataset, "
                          "records at the same stations, single records that both datasets hold, or events that the dataset itself holds more than once. "
                          "Record by record: Final/duplicates.parquet."),
]


def write_datasets(datasets: pd.DataFrame, sources: pd.DataFrame, path: Path):
    with pd.ExcelWriter(path) as w:
        datasets.to_excel(w, sheet_name="datasets", index=False)
        sources.to_excel(w, sheet_name="sources", index=False)
        pd.DataFrame(DATASETS_README, columns=["topic", "text"]).to_excel(w, sheet_name="readme", index=False)
