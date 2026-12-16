"""Exceptions to the taxon rules (sheet `exceptions` of Filters/taxon_removals_manual.xlsx; since 2026-12-16).

Used by Filters/filters.ipynb, Filters/taxon_filter_check.py and arctic-benthic-hotspots Filters/filters.ipynb; the harvests
read the same sheet (Filters/harvest_exclusions.R, GBIF/gbif_taxon_keys.py).

One row = "the rule (`rule_rank`, `rule_name`) does not remove this taxon (`rank`, `name`)", e.g. rule class Arachnida, except
family Halacaridae. An exception lifts only the rule it names: another rule, or remove = x in the manual files, still applies.
"""
import pandas as pd

RANKS = ["acceptedAphiaID", "class", "order", "family", "genus", "acceptedScientificName"]
COLUMNS = ["rule_rank", "rule_name", "rank", "name", "reason"]


def read_exceptions(path, rules):
    """The sheet `exceptions`, checked against the rules (columns rank, name); raises on a row that cannot work."""
    table = pd.read_excel(path, sheet_name="exceptions", dtype="string")
    missing = [column for column in COLUMNS if column not in table]
    if missing:
        raise ValueError(f"{path}, sheet exceptions: columns missing: {missing}")
    table = table.dropna(how="all")
    for column in COLUMNS:
        table[column] = table[column].str.strip()
    problems = []
    if table[COLUMNS].isna().any().any():
        problems.append("rows without rule_rank, rule_name, rank, name or reason")
    if set(table["rank"].dropna()) - set(RANKS):
        problems.append(f"unknown rank: {sorted(set(table['rank'].dropna()) - set(RANKS))}")
    known = set(zip(rules["rank"], rules["name"]))
    unknown = [pair for pair in zip(table["rule_rank"], table["rule_name"]) if pair not in known]
    if unknown:
        problems.append(f"no such rule in sheet remove: {sorted(set(unknown), key=str)}")
    if table.duplicated(COLUMNS[:4]).any():
        problems.append("duplicate rows")
    if problems:
        raise ValueError(f"{path}, sheet exceptions: " + "; ".join(problems))
    return table


def exception_mask(values, exceptions, rule_rank, rule_name):
    """True for the records that the rule must leave alone. values: rank -> column of the data (acceptedAphiaID as numbers)."""
    index = next(iter(values.values())).index
    mask = pd.Series(False, index=index)
    rows = exceptions[exceptions["rule_rank"].eq(rule_rank) & exceptions["rule_name"].eq(rule_name)]
    for rank, name in zip(rows["rank"], rows["name"]):
        target = pd.to_numeric(name) if rank == "acceptedAphiaID" else name
        mask |= values[rank].eq(target).fillna(False).astype(bool)
    return mask
