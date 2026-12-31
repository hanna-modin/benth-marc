"""Column filledFromDocumentation: which values (or their units) come from a dataset description or a publication and not from the
record itself (user decision 2026-12-30). Text: "<document>: <column>, <column> (<how>)", several documents separated by " | ", e.g.
"publication (Feder et al. 2005, doi 10.1007/s00300-004-0683-4): eventDate, gear, biomassType".

Not a sign of doubt: doubts, assumptions and corrections are in flagged / flaggedComment. Written by Date/date.ipynb (step 14) and
Recovery/recovery.ipynb (step 16); the deduplication (step 20, Deduplicate/dedup_fill.py) copies the entry of a value that it fills from a
duplicate. Column names are those of the final file (eventDate: the date columns until step 24).
"""
import re

import pandas as pd

COLUMN = "filledFromDocumentation"
SEPARATOR = " | "
DATE_COLUMNS = {"year", "startMonthOfYear", "startDayOfYear", "endMonthOfYear", "endDayOfYear"}


def read_entries(text):
    """text -> {document: [columns, with their remark]}"""
    out = {}
    for entry in str(text).split(SEPARATOR):
        document, columns = entry.rsplit(": ", 1)
        out.setdefault(document, []).extend(c for c in re.split(r", (?![^()]*\))", columns) if c not in out.get(document, []))
    return out


def write_entries(entries):
    """{document: [columns]} -> text (NA when empty)"""
    return SEPARATOR.join(f"{d}: {', '.join(c)}" for d, c in entries.items() if c) or pd.NA


def check_document(document):
    """stops at a document name that would break the text"""
    if any(mark in document for mark in (": ", SEPARATOR, "; ")):
        raise ValueError(f"document name with ': ', ' | ' or '; ': {document}")
    return document


def add_entries(old, new):
    """old and new: Series of texts, same index -> their entries together (a column that is already there is not repeated)"""
    pairs = pd.DataFrame({"old": old.astype("object").where(old.notna(), ""), "new": new.astype("object").where(new.notna(), "")})
    known = {}
    for a, b in pairs.drop_duplicates().itertuples(index=False):
        entries = read_entries(a) if a else {}
        for document, columns in (read_entries(b) if b else {}).items():
            have = entries.setdefault(document, [])
            have += [c for c in columns if c not in have]
        known[a, b] = write_entries(entries)
    return pd.Series([known[p] for p in zip(pairs["old"], pairs["new"])], index=old.index, dtype="string")


def entries_for(text, columns):
    """the part of text about these columns (names of the data columns)"""
    names = set(columns) | ({"eventDate"} if DATE_COLUMNS & set(columns) else set())
    return write_entries({d: [c for c in cs if c.split(" (", 1)[0] in names] for d, cs in read_entries(text).items()})
