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
   - citations of dataset DOIs without one, and of related publications: doi.org content negotiation (APA).
2. CRITTERBASE: DOIs of journal articles (Crossref) are moved from DOI to relatedPublicationDOI (user decision
   2026-12-11); DOI keeps only dataset DOIs (DataCite). A URL in the DOI column goes to url.
3. standardizes: license = SPDX code (CC-BY-4.0, CC0-1.0, CC-BY-NC-4.0, ...) + licenseURL (user decision
   2026-12-11); accessRights keeps the source's rights statement; DOI bare and lowercase (no https://doi.org/);
   published = YYYY-MM-DD (YYYY where only the year is known); publishingCountry = ISO 3166-1 alpha-2 (GBIF's
   ZZ = unknown -> empty); HTML tags and repeated whitespace removed from text.
4. applies the curator's values from Final/datasets_metadata_manual.xlsx (they win over everything) and rebuilds that
   file: one row per dataset still without DOI, license or bibliographicCitation, or with a conflict; the curator's
   columns are kept.
5. writes Final/datasets.xlsx with the sheets datasets, sources (where each filled or changed value comes from) and
   readme.

API answers are cached in Final/dataset_metadata_cache.json (in git; entries older than MAX_CACHE_AGE_DAYS are
fetched again, so a rerun at intervals gets current metadata).
"""

from __future__ import annotations

import html
import json
import re
import time
from datetime import date, datetime
from pathlib import Path

import pandas as pd
import requests

CACHE_PATH = Path("Final/dataset_metadata_cache.json")
MANUAL_PATH = Path("Final/datasets_metadata_manual.xlsx")
# Values found by hand (strong evidence, but not by an exact rule): shown in the manual file's column `suggestion`;
# the curator accepts one by copying it into the curator column. Columns: datasetKey, column, value, evidence.
SUGGESTIONS_PATH = Path("Final/datasets_metadata_suggestions.csv")
MAX_CACHE_AGE_DAYS = 365
USER_AGENT = "BENTH-MARC dataset metadata (https://doi.org/10.5281/zenodo.20782806)"

COLUMNS = [
    "datasetKey", "datasetTitle", "sourceDatabase", "numberOfRecords", "publisher", "publishingCountry",
    "abstract", "DOI", "bibliographicCitation", "license", "licenseURL", "accessRights", "rightsHolder", "url",
    "published", "relatedPublication", "relatedPublicationDOI",
]
CHECKED_COLUMNS = ["DOI", "license", "bibliographicCitation"]  # a dataset without one of these goes to the manual file
CURATOR_COLUMNS = [
    "DOI", "license", "bibliographicCitation", "url", "published", "publisher", "publishingCountry",
    "relatedPublicationDOI", "relatedPublication", "curatorSource", "curatorNote",
]
INFO_COLUMNS = ["datasetKey", "datasetTitle", "sourceDatabase", "numberOfRecords", "issue", "current_DOI",
                "current_license", "current_accessRights", "current_url", "hint", "suggestion"]
RELATION_TYPES = ("IsSupplementTo", "IsDescribedBy", "IsDocumentedBy")

COUNTRY_NAMES = {
    "germany": "DE", "usa": "US", "united states": "US", "united states of america": "US", "russia": "RU",
    "russian federation": "RU", "canada": "CA", "norway": "NO", "poland": "PL", "denmark": "DK", "greenland": "GL",
    "sweden": "SE", "finland": "FI", "france": "FR", "united kingdom": "GB", "uk": "GB", "iceland": "IS",
    "netherlands": "NL", "belgium": "BE", "switzerland": "CH",
}

LICENSE_URLS = {
    "CC0-1.0": "https://creativecommons.org/publicdomain/zero/1.0/",
    "PDM-1.0": "https://creativecommons.org/publicdomain/mark/1.0/",
}


# ---------------------------------------------------------------------------------------------------------------
# cache and API access
# ---------------------------------------------------------------------------------------------------------------
class Fetcher:
    def __init__(self, cache_path: Path = CACHE_PATH, max_age_days: int = MAX_CACHE_AGE_DAYS):
        self.path = Path(cache_path)
        self.max_age = max_age_days
        self.cache = json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else {}
        self.session = requests.Session()
        self.session.headers["User-Agent"] = USER_AGENT
        self.fetched = 0

    def _fresh(self, key):
        entry = self.cache.get(key)
        if entry is None:
            return False
        age = (date.today() - date.fromisoformat(entry["fetched"])).days
        return age <= self.max_age

    def get(self, key, url, trim=None, accept=None, text=False):
        """Return the cached value for key, fetching url if needed. 404 is cached as None."""
        if not self._fresh(key):
            headers = {"Accept": accept} if accept else {}
            value, last = None, None
            for attempt in range(4):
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
                raise RuntimeError(f"Could not fetch {url} ({last}); rerun later (cached answers are kept).")
            self.cache[key] = {"fetched": date.today().isoformat(), "value": value}
            self.fetched += 1
            if self.fetched % 50 == 0:
                self.save()
                print(f"  fetched {self.fetched} ...")
            time.sleep(0.1)
        return self.cache[key]["value"]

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
CB_EXPORT_PATH = Path("CB/original.xlsx")
CB_EXPORT_DATE = "2026-02-06"
CRITTERBASE_REFERENCE = ("Teschke, K., et al. (2022). CRITTERBASE, a science-driven data warehouse for marine biota. "
                         "Scientific Data, 9, 483. https://doi.org/10.1038/s41597-022-01590-1")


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
    if pi and " " not in pi:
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
        "abstract": next((x.get("description") for x in a.get("descriptions") or []
                          if x.get("descriptionType") == "Abstract"), None),
    }


def _trim_crossref(d):
    m = d["message"]
    return {"type": m.get("type"), "title": (m.get("title") or [""])[0]}


GBIF_DOI_PREFIX = "10.15468/"     # DOIs minted by GBIF
REGISTRY_DOI_PREFIXES = ("10.17616/",)  # re3data: repositories, not datasets
DATASET_TYPES = ("Dataset", "Collection")
# Old PANGAEA datasets: DataCite (PANGAEA) gives CC-BY-3.0, GBIF CC-BY-4.0 (GBIF's 2016 import script, comment on
# 107 of 108 GBIF records). "gbif" keeps GBIF's value, "datacite" takes PANGAEA's. USER TO DECIDE (asked 2026-12-11).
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
    """SPDX-style code for a Creative Commons statement (name, URL, code or rights text), else None."""
    if is_empty(text):
        return None
    t = re.sub(r"\s+", " ", str(text)).strip().lower().replace("licences", "licenses")  # \s includes no-break spaces
    if "publicdomain/zero" in t or re.search(r"\bcc[ _-]?0\b|cc-zero|creative commons zero|waived all rights", t):
        return "CC0-1.0"
    if "publicdomain/mark" in t:
        return "PDM-1.0"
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
    return COUNTRY_NAMES.get(s.lower(), s)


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
    cb_datasets = read_critterbase_datasets()
    curator_doi = {m["datasetKey"]: (normalize_doi(m["DOI"]), clean_text(m.get("curatorSource")))
                   for _, m in manual.iterrows() if not is_empty(m.get("DOI"))}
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
            gbif = f.get(f"gbif:{key}", f"https://api.gbif.org/v1/dataset/{key}", _trim_gbif)
        elif src_db == "OBIS":
            obis = f.get(f"obis:{key}", f"https://api.obis.org/v3/dataset/{key}", _trim_obis)
            if obis and obis.get("gbif_uuid"):
                gbif = f.get(f"gbif:{obis['gbif_uuid']}", f"https://api.gbif.org/v1/dataset/{obis['gbif_uuid']}",
                             _trim_gbif)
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
                if kind == "dataset" and not r["DOI"]:
                    r["DOI"], origin["DOI"] = d, s
                elif kind == "publication":
                    related.append((d, f"{s}; {info}"))
                elif kind is None:
                    note_issue(key, f"DOI {d} ({s}) is known to neither DataCite nor Crossref")

        take(candidates_doi)
        url_for_eml = r["url"] if not is_empty(r["url"]) else (obis or {}).get("url")
        if not r["DOI"] and src_db in ("OBIS", "GBIF") and ipt_eml_url(url_for_eml):
            eml_url = ipt_eml_url(url_for_eml)
            eml = f.get(f"eml:{eml_url}", eml_url, text=True) or ""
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

        datacite = classify_doi(f, r["DOI"])[1] if r["DOI"] else None
        dday = f.fetched_on(f"datacite:{r['DOI']}") if r["DOI"] else ""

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
                 "no dataset DOI with a citation")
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

        r["_origin"] = origin
        out_rows.append(r)

    # --- curator's values ---------------------------------------------------------------------------------------
    by_key = {r["datasetKey"]: r for r in out_rows}
    for _, m in manual.iterrows():
        r = by_key.get(m["datasetKey"])
        if r is None:
            continue
        for col in CURATOR_COLUMNS[:-2]:
            v = m.get(col)
            if is_empty(v):
                continue
            if col == "license":
                code = license_code(v) or (v if license_url(v) else None)
                if not code:
                    raise ValueError(f"{manual_path}: license '{v}' for {m['datasetKey']} is not a known code "
                                     "(use e.g. CC-BY-4.0, CC0-1.0, CC-BY-NC-4.0)")
                r["license"], r["licenseURL"] = code, license_url(code)
                r["_origin"]["licenseURL"] = "from license"
            elif col == "DOI":
                r["DOI"] = normalize_doi(v) or v
            elif col == "relatedPublicationDOI":
                r[col] = "; ".join(filter(None, (normalize_doi(x) for x in str(v).split(";"))))
            elif col == "published":
                r[col] = normalize_date(v)
            elif col == "publishingCountry":
                r[col] = normalize_country(v)
            else:
                r[col] = clean_text(v)
            src = clean_text(m.get("curatorSource"))
            r["_origin"][col] = f"curator ({manual_path.as_posix()})" + (f": {src}" if src else "")

    # --- outputs ------------------------------------------------------------------------------------------------
    for r in out_rows:
        for col, s in r.pop("_origin").items():
            if s and not is_empty(r[col]):
                sources.append((r["datasetKey"], col, s))
    result = pd.DataFrame(out_rows)[COLUMNS]
    sources_df = pd.DataFrame(sources, columns=["datasetKey", "column", "source"])

    suggested = {}
    if Path(suggestions_path).exists():
        sg = pd.read_csv(suggestions_path, dtype=str)
        for k, g in sg.groupby("datasetKey"):
            suggested[k] = " | ".join(f"{x.column} = {x.value} ({x.evidence})" for x in g.itertuples())
    manual_rows = []
    for r in out_rows:
        missing = [c for c in CHECKED_COLUMNS if is_empty(r[c])]
        texts = ([f"no {', no '.join(missing)}"] if missing else []) + issues.get(r["datasetKey"], [])
        if texts or r["datasetKey"] in suggested:
            hints = []
            if "DOI" in missing and r["relatedPublicationDOI"]:
                hints.append("only a publication DOI is known (relatedPublicationDOI)")
            if r["datasetKey"] in SUGGESTIONS:
                hints.append(SUGGESTIONS[r["datasetKey"]])
            hint = "; ".join(hints)
            manual_rows.append({"datasetKey": r["datasetKey"], "datasetTitle": r["datasetTitle"],
                                "sourceDatabase": r["sourceDatabase"], "numberOfRecords": r["numberOfRecords"],
                                "issue": "; ".join(texts), "current_DOI": r["DOI"], "current_license": r["license"],
                                "current_accessRights": r["accessRights"], "current_url": r["url"], "hint": hint,
                                "suggestion": suggested.get(r["datasetKey"])})
    f.save()
    return result, sources_df, pd.DataFrame(manual_rows, columns=INFO_COLUMNS)


def read_manual(path: Path = MANUAL_PATH) -> pd.DataFrame:
    if not Path(path).exists():
        return pd.DataFrame(columns=INFO_COLUMNS + CURATOR_COLUMNS)
    return pd.read_excel(path, sheet_name="datasets", dtype=object)


MANUAL_README = [
    ("purpose", "Dataset metadata that no API gives, for Final/datasets.xlsx. Rebuilt by the dataset cell of "
                "Final/final.ipynb (Final/dataset_metadata.py); the curator's columns are kept."),
    ("rows", "One row per dataset still without DOI, license or bibliographicCitation, or with a conflict (column "
             "issue). Rows where a curator column is filled stay, also when the issue is gone."),
    ("curator columns", ", ".join(CURATOR_COLUMNS) + ". A filled value REPLACES the value in Final/datasets.xlsx."),
    ("license", "SPDX code: CC-BY-4.0, CC-BY-NC-4.0, CC-BY-SA-4.0, CC0-1.0, CC-BY-3.0, ... (licenseURL is derived)."),
    ("DOI", "Only a DOI of the dataset itself; a DOI of a paper goes to relatedPublicationDOI (user decision "
            "2026-12-11). OBIS datasets: only a DOI of the publisher, not the DOI GBIF mints (user decision "
            "2026-12-11)."),
    ("curatorSource", "Where the value comes from (URL, DOI, e-mail from the data holder, ...); shown in the sources "
                      "sheet of Final/datasets.xlsx."),
    ("information columns", "datasetKey ... hint: rebuilt each run (current_* = value before the curator's values)."),
]


def write_manual(manual_rows: pd.DataFrame, path: Path = MANUAL_PATH):
    old = read_manual(path)
    curator = [c for c in CURATOR_COLUMNS if c in old.columns]
    decided = old[old[curator].notna().any(axis=1)] if curator and len(old) else old.iloc[0:0]
    new = manual_rows.merge(old[["datasetKey", *curator]], on="datasetKey", how="left") if curator else manual_rows
    kept = decided[~decided["datasetKey"].isin(new["datasetKey"])].copy()
    if len(kept):
        kept["issue"] = "resolved (curator values kept)"
    out = pd.concat([new, kept], ignore_index=True)
    for c in INFO_COLUMNS + CURATOR_COLUMNS:
        if c not in out.columns:
            out[c] = None
    out = out[INFO_COLUMNS + CURATOR_COLUMNS].sort_values(["sourceDatabase", "datasetTitle"])
    with pd.ExcelWriter(path) as w:
        out.to_excel(w, sheet_name="datasets", index=False)
        pd.DataFrame(MANUAL_README, columns=["topic", "text"]).to_excel(w, sheet_name="readme", index=False)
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
]


def write_datasets(datasets: pd.DataFrame, sources: pd.DataFrame, path: Path):
    with pd.ExcelWriter(path) as w:
        datasets.to_excel(w, sheet_name="datasets", index=False)
        sources.to_excel(w, sheet_name="sources", index=False)
        pd.DataFrame(DATASETS_README, columns=["topic", "text"]).to_excel(w, sheet_name="readme", index=False)
