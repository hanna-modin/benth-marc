"""eventDate (ISO 8601-1:2019, dates only) for BENTH-MARC; used by Final/final.ipynb (cell "Darwin Core names ...").

Rules (user decisions 2026-12-14): month form where the source gives only months; no times; an interval whose end
lies before its start in the same year: end in the next year, flagged.
1. verbatimDate that is already ISO 8601 (YYYY, YYYY-MM, YYYY-MM-DD, or an interval of these; a time part is
   dropped) and agrees with `year` (year empty, or within the interval's years) is taken as is: it keeps the
   source's precision and real start/end years (the single `year` column cannot hold both).
   A reversed verbatim interval (end before start; source error) is read with start and end swapped, flagged.
   A verbatim ISO date with a year outside MIN_YEAR..MAX_YEAR (the limits of Date/date.ipynb, which gives such
   records no `year`) is a source error: eventDate stays empty, flagged (user decision 2026-12-23, SOURCE_ERRORS
   OG-75: 0196-05-29). The source's text stays in verbatimDate. So is a date after the harvest (harvest_date.py; user
   decision 2027-01-01, before: after the current year).
2. Otherwise eventDate is built from year + start/endDayOfYear (day precision) or start/endMonthOfYear (month
   precision) or year alone; end day/month before start: end in the next year, flagged. A start after the harvest: eventDate and
   year empty, flagged.
"""
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.append(str(Path(__file__).resolve().parents[1]))
from harvest_date import harvest_date

PART = r"\d{4}(?:-\d{2}(?:-\d{2})?)?"
TIME = r"(?:[T ]\d{1,2}(?::\d{2}){0,2}(?:\.\d+)?(?:Z|[+-]\d{2}(?::?\d{2})?)?)?"
ISO_RE = re.compile(rf"^\s*({PART}){TIME}\s*(?:/\s*({PART}){TIME}\s*)?$")
REVERSED_COMMENT = ("eventDate: the source's date interval ends before it starts ({v}), read with start and end "
                    "swapped (assumed)")
NEXT_YEAR_COMMENT = "eventDate: end day/month before the start in the same year, so the end is assumed in the next year"
MIN_YEAR = 1700  # same limits as MIN_YEAR / MAX_YEAR in Date/date.ipynb
LAST_DATE = harvest_date()
MAX_YEAR = LAST_DATE.year
OUT_OF_RANGE_COMMENT = ("eventDate left empty: the source's date ({v}) lies outside the years {lo}-{hi} (source error, "
                        "e.g. a missing digit)")
TOO_LATE_COMMENT = "eventDate left empty: the source's date ({v}) is later than the harvest ({last}) (source error)"


def _valid(part):
    n = len(part)
    fmt = {4: "%Y", 7: "%Y-%m", 10: "%Y-%m-%d"}[n]
    try:
        pd.to_datetime(part, format=fmt)
        return True
    except ValueError:
        return False


def _bounds(part, end=False):
    """First (or last) day of a date part, as a Timestamp."""
    if len(part) == 10:
        return pd.Timestamp(part)
    if len(part) == 7:
        t = pd.Timestamp(part + "-01")
        return t + pd.offsets.MonthEnd(0) if end else t
    return pd.Timestamp(f"{part}-12-31") if end else pd.Timestamp(f"{part}-01-01")


def _out_of_range(a, b):
    return any(not MIN_YEAR <= int(p[:4]) <= MAX_YEAR or _bounds(p) > LAST_DATE for p in (a, b) if p)


def _range_comment(v):
    years = [int(p[:4]) for p in ISO_RE.match(v).groups() if p]
    if all(MIN_YEAR <= y <= MAX_YEAR for y in years):
        return TOO_LATE_COMMENT.format(v=v.strip(), last=f"{LAST_DATE:%Y-%m-%d}")
    return OUT_OF_RANGE_COMMENT.format(v=v.strip(), lo=MIN_YEAR, hi=MAX_YEAR)


def from_verbatim(v, year):
    """(eventDate or None, note): note is "reversed", "out of range" (eventDate None) or None."""
    if not isinstance(v, str):
        return None, None
    m = ISO_RE.match(v)
    if not m:
        return None, None
    a, b = m.group(1), m.group(2)
    if not _valid(a) or (b and not _valid(b)):
        return None, None
    if b:
        if len(b) < len(a) and len(b) in (2, 5):  # never happens with PART, kept for safety
            return None, None
        start, stop = _bounds(a), _bounds(b, end=True)
        if stop < start:
            a, b = b, a
            if not pd.isna(year) and not (int(a[:4]) <= int(year) <= int(b[:4])):
                return None, None
            if _out_of_range(a, b):
                return None, "out of range"
            return f"{a}/{b}", "reversed"
        if b == a:
            b = None
    y0, y1 = int(a[:4]), int((b or a)[:4])
    if not pd.isna(year) and not (y0 <= int(year) <= y1):
        return None, None  # disagrees with year: built from the columns (a year there is within the limits)
    if _out_of_range(a, b):
        return None, "out of range"
    return (f"{a}/{b}" if b else a), None


def from_columns(y, sd, ed, sm, em):
    """(eventDate or None, next_year: bool) from year + day/month of year."""
    if pd.isna(y):
        return None, False
    y = int(y)
    if not pd.isna(sd):
        ed = sd if pd.isna(ed) else ed
        start = pd.Timestamp(year=y, month=1, day=1) + pd.Timedelta(days=int(sd) - 1)
        ey = y + 1 if ed < sd else y
        stop = pd.Timestamp(year=ey, month=1, day=1) + pd.Timedelta(days=int(ed) - 1)
        if start.year != y or stop.year != ey:
            raise ValueError(f"day of year out of range: {y} {sd} {ed}")
        a, b = start.strftime("%Y-%m-%d"), stop.strftime("%Y-%m-%d")
        return (a if a == b else f"{a}/{b}"), ey != y
    if not pd.isna(sm):
        em = sm if pd.isna(em) else em
        ey = y + 1 if em < sm else y
        a, b = f"{y}-{int(sm):02d}", f"{ey}-{int(em):02d}"
        return (a if a == b else f"{a}/{b}"), ey != y
    return f"{y}", False


def add_event_date(df):
    """Return (df with eventDate after year, counts). Appends flags; does not drop columns."""
    cols = ["verbatimDate", "year", "startDayOfYear", "endDayOfYear", "startMonthOfYear", "endMonthOfYear"]
    key = df[cols].astype(object).where(df[cols].notna(), None)
    combos = key.drop_duplicates()
    out, how, too_late = {}, {}, {}
    for t in combos.itertuples(index=False, name=None):
        v, y, sd, ed, sm, em = t
        val, note = from_verbatim(v, y)
        if val is not None:
            out[t], how[t] = val, (note or "verbatim")
            continue
        if note == "out of range":
            out[t], how[t] = None, note
            continue
        val, nxt = from_columns(y, sd, ed, sm, em)
        if val and _bounds(val.split("/")[0]) > LAST_DATE:
            out[t], how[t], too_late[t] = None, "after the harvest", val
            continue
        out[t] = val
        how[t] = "next year" if nxt else ("columns" if val else "none")
    tuples = list(key.itertuples(index=False, name=None))
    ev = pd.Series([out[t] for t in tuples], index=df.index, dtype="string")
    kind = pd.Series([how[t] for t in tuples], index=df.index)
    df = df.copy()
    pos = df.columns.get_loc("year") + 1
    df.insert(pos, "eventDate", ev)
    comments = pd.Series(pd.NA, index=df.index, dtype="string")
    rev = kind == "reversed"
    comments[rev] = df.loc[rev, "verbatimDate"].map(lambda v: REVERSED_COMMENT.format(v=v))
    comments[kind == "next year"] = NEXT_YEAR_COMMENT
    oor = kind == "out of range"
    comments[oor] = df.loc[oor, "verbatimDate"].map(_range_comment)
    late = kind == "after the harvest"
    comments[late] = [TOO_LATE_COMMENT.format(v=too_late[t], last=f"{LAST_DATE:%Y-%m-%d}") for t, x in zip(tuples, late) if x]
    df.loc[late, "year"] = pd.NA
    has = comments.notna()
    old = df["flaggedComment"].astype("string")
    df.loc[has, "flaggedComment"] = np.where(old[has].notna() & (old[has] != ""), old[has] + "; " + comments[has],
                                             comments[has])
    df.loc[has, "flagged"] = True
    return df, kind.value_counts()


def check_iso(series):
    """Raise if a value is not ISO 8601 date / interval of dates."""
    bad = []
    for v in series.dropna().unique():
        m = re.fullmatch(rf"({PART})(?:/({PART}))?", v)
        if not m or not _valid(m.group(1)) or (m.group(2) and (not _valid(m.group(2))
                                                               or _bounds(m.group(2), True) < _bounds(m.group(1)))):
            bad.append(v)
    if bad:
        raise ValueError(f"{len(bad)} eventDate values are not valid ISO 8601: {bad[:10]}")
