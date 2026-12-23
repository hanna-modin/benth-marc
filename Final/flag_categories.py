"""flagCategories: what a record's flags are about, from its flaggedComment (since 2026-12-23, user decision).

About a third of the records are flagged, most for soft doubts (821,198 records: "individualCount 1 may mean presence"), so
`flagged` alone says little. flagCategories lists the subjects of the record's comments, in the order of CATEGORIES, joined with
"; ", so that users can filter, e.g. drop records with a position flag but keep those with an abundance flag.

The comments are split at "; ": the steps write "; " only between comments, never inside one (user decision 2026-12-23;
text from a manual file or a source gets ", " instead). Each comment is matched against the patterns of
Final/flag_categories_manual.xlsx (sheet `patterns`, regular expressions matched at the start of the piece, first match wins;
the user owns the file):
  pattern      regular expression
  category     one or more of CATEGORIES, joined with ", "
  decided_by   curator (you), claude (Claude's proposal of 2026-12-23, kept like yours) or auto (the pipeline, from the words of
               the comment: worked out again on every run; to change one, type your category and write curator here)
  records      records with a comment that this row matched, in the last run (written by the step)
  example      one matched comment (written by the step)
A comment that matches no row is added as a new row: decided automatically when the words of KEYWORDS point to exactly one
category, else with an empty category, and the step stops until it is filled in.

Used by Final/final.ipynb (step 23) after every flag is written.
"""
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
MANUAL_PATH = ROOT / "Final" / "flag_categories_manual.xlsx"
STEP = 23
CATEGORIES = {
    "position": "coordinates or footprint corrected, negated or kept against a doubt; locality and position disagree",
    "depth": "depth corrected, converted, parsed from text, swapped, or doubtful against GEBCO",
    "date": "date filled from a publication, a range over several years, or a date emptied as impossible",
    "gear": "gear or gear category recovered, assumed, corrected or uncertain",
    "taxonomy": "AphiaID corrected or chosen at a higher level, name looked up by hand",
    "abundance": "individualCount or density: uncertain reading (count, density, presence), recovered, assumed or doubtful; "
                 "zero counts kept; percentages",
    "biomass": "biomass value, unit or type uncertain, recovered or doubtful; zero biomass kept",
    "area": "areaSampled assumed, removed, uncertain or without unit",
}
# words that point to a category, for comments the file does not know yet (auto rows)
KEYWORDS = {
    "position": r"latitude|longitude|position|coordinate|footprint|locality",
    "depth": r"depth",
    "date": r"\bdate|\byear|eventDate|\bday\b",
    "gear": r"\bgear",
    "taxonomy": r"aphiaID|\bname\b|\btaxon\b|WoRMS",
    "abundance": r"individualCount|\bcount|density|densities|abundance|percentage|individuals",
    "biomass": r"biomass|weight",
    "area": r"areaSampled|area sampled|sampled area",
}
COLUMNS = ["pattern", "category", "decided_by", "records", "example", "note"]


def split(text):
    """The comments of a flaggedComment ("; " separates them; a ";" without a space belongs to a comment, e.g. a
    quoted gear string)."""
    return [p.strip() for p in text.split("; ") if p.strip()]


def keyword_category(piece):
    hits = [c for c, words in KEYWORDS.items() if re.search(words, piece, flags=re.IGNORECASE)]
    return hits[0] if len(hits) == 1 else None


def new_pattern(piece):
    """A pattern for a new comment: its first words, numbers left open."""
    return re.sub(r"\d+", lambda m: r"\d+", re.escape(piece[:80]))


def read_patterns(path=MANUAL_PATH):
    if not Path(path).exists():   # e.g. a fresh clone without the file: every comment is new
        print(f"{Path(path).name} not found: starting with no patterns")
        return pd.DataFrame(columns=COLUMNS, dtype=object)
    table = pd.read_excel(path, sheet_name="patterns", dtype=object)
    missing = [c for c in COLUMNS if c not in table.columns]
    if missing:
        raise ValueError(f"{Path(path).name}: sheet 'patterns' lacks columns {missing}")
    table = table.dropna(how="all").reset_index(drop=True)
    for column in ["pattern", "category", "decided_by", "example", "note"]:
        table[column] = table[column].astype("string").str.strip().replace("", pd.NA).astype(object)
    problems = []
    for i, r in table.iterrows():
        try:
            re.compile(r["pattern"])
        except (re.error, TypeError) as error:
            problems.append(f"row {i + 2}: pattern {r['pattern']!r} is no regular expression ({error})")
        if pd.notna(r["category"]):
            unknown = [c for c in str(r["category"]).split(", ") if c not in CATEGORIES]
            if unknown:
                problems.append(f"row {i + 2}: unknown category {unknown} (allowed: {', '.join(CATEGORIES)})")
    if table["pattern"].duplicated().any():
        problems.append(f"patterns listed twice: {table.loc[table['pattern'].duplicated(), 'pattern'].tolist()}")
    if problems:
        raise ValueError(f"{Path(path).name}: " + "; ".join(problems))
    return table


def _categorize(pieces, compiled, categories):
    """(categories of a flaggedComment, numbers of the rows that matched, comments matched by no row)."""
    found, rows, unknown = [], [], []
    for piece in pieces:
        number = next((n for n, rx in compiled if rx.match(piece)), None)
        if number is None:
            unknown.append(piece)
            continue
        rows.append((number, piece))
        if pd.notna(categories[number]):
            found += str(categories[number]).split(", ")
    return found, rows, unknown


def add_flag_categories(df, path=MANUAL_PATH):
    """df with flagCategories (string); updates the manual file; stops while a comment piece has no category."""
    table = read_patterns(path)
    comments = df["flaggedComment"].astype("string")
    counts = comments.dropna().value_counts()
    pieces = {text: split(text) for text in counts.index}

    # new comments: add rows (auto when the words point to one category)
    compiled = [(n, re.compile(p)) for n, p in table["pattern"].items()]
    new_rows = {}
    for text, ps in pieces.items():
        for piece in _categorize(ps, compiled, table["category"])[2]:
            pattern = new_pattern(piece)
            if pattern not in new_rows and not any(rx.match(piece) for _, rx in compiled):
                category = keyword_category(piece)
                new_rows[pattern] = {"pattern": pattern, "category": category, "example": piece,
                                     "decided_by": "auto" if category else pd.NA}
    if new_rows:
        table = pd.concat([table, pd.DataFrame(new_rows.values())], ignore_index=True)
        print(f"{len(new_rows)} new comment texts added to {Path(path).name} "
              f"({sum(1 for r in new_rows.values() if r['category'])} decided by their words)")
    auto = table["decided_by"].eq("auto") & table["example"].notna()   # worked out again from the words
    table.loc[auto, "category"] = table.loc[auto, "example"].map(keyword_category)
    table.loc[auto & table["category"].isna(), "decided_by"] = pd.NA

    # categories per comment, records and an example per row
    compiled = [(n, re.compile(p)) for n, p in table["pattern"].items()]
    result, records, examples = {}, {n: 0 for n in table.index}, {}
    for text, ps in pieces.items():
        found, rows, unknown = _categorize(ps, compiled, table["category"])
        if unknown:
            raise RuntimeError(f"comments still without a pattern: {unknown[:3]}")
        result[text] = "; ".join(c for c in CATEGORIES if c in found) or pd.NA
        for number, piece in rows:
            records[number] += int(counts[text])
            examples.setdefault(number, piece)
    table["records"] = pd.Series(records)
    table["example"] = pd.Series(examples).reindex(table.index).fillna(table["example"])
    try:
        with pd.ExcelWriter(path) as writer:
            table[COLUMNS].to_excel(writer, sheet_name="patterns", index=False)
            pd.DataFrame({"category": list(CATEGORIES), "meaning": list(CATEGORIES.values())}).to_excel(
                writer, sheet_name="categories", index=False)
            pd.DataFrame({"column": COLUMNS, "meaning": [
                "Regular expression, matched at the start of each comment of flaggedComment (comments are separated by "
                "'; '). The first row that matches decides.",
                "One or more of the categories (sheet categories), joined with ', '.",
                "curator = you; claude = Claude's proposal (2026-12-23), kept like yours; auto = the pipeline, from the words "
                "of the comment, worked out again on every run (to change one: type your category and write curator).",
                "Records with a comment that this row matched, in the last run of step 23.",
                "One matched comment.", "Yours.",
            ]}).to_excel(writer, sheet_name="readme", index=False)
    except PermissionError as error:
        raise RuntimeError(f"{Path(path).name} could not be written: it is open in Excel. Close it and run the step again.") from error

    undecided = table[table["category"].isna()]
    if len(undecided):
        sys.path.insert(0, str(ROOT))
        from review_stop import stop
        shown = Path(path).resolve()
        shown = shown.relative_to(ROOT).as_posix() if shown.is_relative_to(ROOT) else shown.as_posix()
        stop(f"{len(undecided)} flag comments have no category.", shown,
             f"Type the category ({', '.join(CATEGORIES)}, several joined with ', ') in column category of "
             f"sheet patterns, and curator in decided_by.", STEP)
    df = df.copy()
    df["flagCategories"] = comments.map(result).astype("string")
    print(f"{Path(path).name}: {len(table)} patterns; records per category:",
          {c: int(df["flagCategories"].str.contains(rf"\b{c}\b", regex=True, na=False).sum()) for c in CATEGORIES})
    return df
