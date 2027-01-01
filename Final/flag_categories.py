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

Used by Final/final.ipynb (step 24) after every flag is written.

Flags that disappear (since 2026-12-25, user): a flag goes when the step that wrote it no longer does, e.g. a correction row that
finds the value already right (46 Dacrydium vitreum, when step 8 began to skip deleted WoRMS ids), and nothing said so. Every run
keeps each comment with its records in LAST_RUN_PATH (not in git); the next run lists the comments that records had then and have
no more in DISAPPEARED_PATH and gives a WARNING (shown by run_pipeline.py; the run goes on). Exact texts are compared, not
patterns: the Dacrydium comment fell under the pattern "aphiaID corrected from" (419 records), which would not have shown it.
To start the list from an existing final file: python Final/flag_categories.py --save-last-run
"""
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
MANUAL_PATH = ROOT / "Final" / "flag_categories_manual.xlsx"
LAST_RUN_PATH = ROOT / "Final" / "flag_comments_last_run.csv"           # comment, records, run (the date)
# the comments that disappeared in the last run where any did (column found = that run; kept until a run finds new ones, so a
# rerun of step 24 does not lose the list before it is looked at)
DISAPPEARED_PATH = ROOT / "Final" / "flag_comments_disappeared.csv"
FINAL_PATH = ROOT / "Final" / "merged_all_final.parquet"
STEP = 24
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
    "dead": "no living animal, or perhaps none: dead coral, empty shells, possibly subfossil",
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
    "dead": r"\bdead\b|fossil",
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
    # rstrip: a space at the end is escaped too, and would be lost (not its backslash) when the file is read again
    return re.sub(r"\d+", lambda m: r"\d+", re.escape(piece[:80].rstrip()))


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
                "Records with a comment that this row matched, in the last run of step 24.",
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
    folder = Path(path).parent      # the lists go next to the manual file used
    compare_with_last_run(comment_counts(comments), table, folder / LAST_RUN_PATH.name, folder / DISAPPEARED_PATH.name)
    return df


def comment_counts(comments):
    """Records per comment (a record's flaggedComment split at "; ")."""
    counts = comments.dropna().value_counts()
    rows = [(piece, int(n)) for text, n in counts.items() for piece in split(text)]
    return pd.DataFrame(rows, columns=["comment", "records"]).groupby("comment")["records"].sum()


def save_last_run(per_comment, last_path=LAST_RUN_PATH, run=None):
    run = run or pd.Timestamp.today().strftime("%Y-%m-%d")
    (per_comment.rename("records").reset_index().assign(run=run)
     .sort_values(["records", "comment"], ascending=[False, True]).to_csv(last_path, index=False))


def compare_with_last_run(per_comment, table, last_path=LAST_RUN_PATH, gone_path=DISAPPEARED_PATH):
    """Warns about comments that records had in the last run and have no more (DISAPPEARED_PATH); then saves this run's list."""
    last_path, gone_path = Path(last_path), Path(gone_path)
    if not last_path.exists():
        print(f"{last_path.name}: no list of an earlier run, nothing to compare (the list of this run is saved)")
    else:
        last = pd.read_csv(last_path, dtype={"comment": str}, keep_default_na=False)
        gone = last[~last["comment"].isin(per_comment.index) & last["records"].gt(0)].copy()
        new = int((~per_comment.index.isin(last["comment"])).sum())
        if len(gone):
            compiled = [(re.compile(p), c) for p, c in zip(table["pattern"], table["category"])]
            gone["category"] = [next((c for rx, c in compiled if rx.match(t)), pd.NA) for t in gone["comment"]]
            gone = gone.rename(columns={"records": "records_last_run", "run": "last_run"})
            gone = gone.sort_values("records_last_run", ascending=False).assign(found=pd.Timestamp.today().strftime("%Y-%m-%d"))
            gone[["comment", "category", "records_last_run", "last_run", "found"]].to_csv(gone_path, index=False)
            sys.path.insert(0, str(ROOT))
            from review_stop import warn
            shown = gone_path.resolve()
            shown = shown.relative_to(ROOT).as_posix() if shown.is_relative_to(ROOT) else shown.as_posix()
            examples = "\n".join(f"    {r.records_last_run:>8,}  {r.comment[:150]}" for r in gone.head(8).itertuples())
            warn(f"{len(gone)} flag comments that {int(gone['records_last_run'].sum()):,} records had in the last run of step 24 "
                 f"({gone['last_run'].iloc[0]}) are on no record now ({new} comment texts are new).", shown,
                 "Check that this is meant (a correction no longer needed, records removed, a comment reworded). A flag that should "
                 "stay needs a step that writes it.", STEP, "  Records in the last run, comment:\n" + examples)
        else:
            print(f"{last_path.name}: every comment of the last run is still there ({new} comment texts are new)")
    save_last_run(per_comment, last_path)


if __name__ == "__main__":
    if sys.argv[1:] != ["--save-last-run"]:
        sys.exit("Usage: python Final/flag_categories.py --save-last-run   (the comments of Final/merged_all_final.parquet "
                 "become the list that the next run of step 24 compares with)")
    final = pd.read_parquet(FINAL_PATH, columns=["flaggedComment"])
    counts = comment_counts(final["flaggedComment"].astype("string"))
    save_last_run(counts, run=pd.Timestamp(FINAL_PATH.stat().st_mtime, unit="s").strftime("%Y-%m-%d"))
    print(f"{LAST_RUN_PATH}: {len(counts):,} comments of {FINAL_PATH.name}")
