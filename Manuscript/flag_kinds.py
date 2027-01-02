"""How many flagged records were corrected, have an open issue, or rest on an assumption: numbers for the Flags paragraph of the Methods.

    python Manuscript/flag_kinds.py        # reads Final/merged_all_final.parquet, writes nothing

Run it after every run of the pipeline. Each comment of flaggedComment (separated by "; ") belongs to one of three groups, by the words it
starts with (regular expressions below):
  corrected  a value of the source was wrong and was replaced, converted or removed
  open       a known or suspected problem of the source; the value is kept, because there is nothing to correct it with
  assumed    nothing wrong at the source: a value rests on an assumption, or the comment adds information
A record can have comments of several groups. The groups are Claude's proposal of 2027-01-02, not decided one by one by the curator. Cases that
could go elsewhere: counts moved to density although the reading is uncertain (corrected), counts of CRITTERBASE divided by 10 (corrected), station
means given for single grabs (assumed), gear without a certain category (assumed). The script stops when a comment fits no group or more than one.
"""
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
GROUPS = {
    "corrected": [
        r"decimal(Latitude|Longitude)(Start|Stop) corrected", r"footprintWKT corrected", r"the publisher's position is used",
        r"depth multiplied by", r"depth: (minimum|maximum)DepthInMeters", r"depth \d+ m emptied", r"minimum and maximum depth swapped",
        r"(minimum|maximum)DepthInMeters corrected", r"eventDate", r"date of the station, from the same PANGAEA", r"gear corrected",
        r"aphiaID corrected", r"species taken from the publisher's own name", r"the publisher's WoRMS id", r"areaSampled removed",
        r"individualCount [\d.]+ emptied", r"percentage in the source", r"value in the source:", r"value in CRITTERBASE",
        r"count assumed: the CRITTERBASE value / 10", r"density corrected", r"density: CRITTERBASE Abundance read as individuals per",
        r"density uncertain: values recorded as individualCount", r"biomass corrected", r"biomassUnit corrected"],
    "open": [
        r"The locality in the source is", r"GBIF's position is kept, uncertain", r"the depth and land check cannot tell",
        r"recorded depth and gebcoDepth differ", r"depth much shallower", r"1 January", r"date may be wrong", r"gear uncertain: this dataset gives",
        r"areaSampled without a unit", r"area sampled uncertain", r"individualCount uncertain", r"count doubtful", r"count extrapolated",
        r"position and year approximate", r"density 0.01 ind/m2 probably", r"density uncertain: CRITTERBASE", r"density doubtful", r"density without a known reference area",
        r"biomass unit uncertain", r"biomass doubtful", r"biomass [\d.]+ g AFDM/m2 as in", r"source values contradict",
        r"individualCount 1 may mean presence"],      # Vannmiljø, in the files before the harvest of 2027-01-02
    "assumed": [
        r"GBIF changed the sign", r"GBIF's position is kept (\(|by)", r"depth parsed from verbatimDepth", r"depth from the publisher",
        r"depth read from sampling_elevation", r"date range", r"gear assumed", r"gear category", r"gear '", r"GBIF has no taxon for the publisher's name", r"manual lookup", r"aphiaID not findable",
        r"areaSampled [\d.]+ m2 and individualCount", r"station mean", r"count of a museum lot", r"zero count kept", r"count 0 in every record",
        r"entries in observedindividualcount", r"individuals per m2 from observed", r"biomass 0: ", r"biomass from the dataset's SampleSize",
        r"biomass of a taxon not counted", r"biomass = whole weight", r"dead coral", r"living and fossil", r"possibly subfossil", r"empty shells"],
}


def group_of(comments):
    """{comment: (group, pattern)}"""
    found, wrong = {}, []
    for comment in sorted(comments):
        hits = [(group, pattern) for group, patterns in GROUPS.items() for pattern in patterns if re.match(pattern, comment)]
        if len({group for group, _ in hits}) == 1:
            found[comment] = hits[0]
        else:
            wrong.append(f"{[group for group, _ in hits] or 'no group'}: {comment[:200]}")
    if wrong:
        sys.exit("Comments that fit no group or more than one; change GROUPS in Manuscript/flag_kinds.py:\n" + "\n".join(wrong))
    return found


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    comments = pd.read_parquet(ROOT / "Final" / "merged_all_final.parquet", columns=["flaggedComment"])["flaggedComment"]
    total, comments = len(comments), comments.dropna()
    texts = {text: text.split("; ") for text in comments.unique()}
    found = group_of({part for parts in texts.values() for part in parts})
    groups = comments.map({text: frozenset(found[part][0] for part in parts) for text, parts in texts.items()})
    corrected, open_, assumed = (groups.map(lambda g, name=name: name in g).astype(bool) for name in GROUPS)
    print(f"{len(comments):,} of {total:,} records are flagged ({len(comments) / total:.1%})")
    for label, rows in (("corrected", corrected), ("open issue", open_), ("  both", corrected & open_), ("only an assumption or information", ~corrected & ~open_)):
        print(f"  {label}: {int(rows.sum()):,} ({rows.mean():.1%} of the flagged)")
    counts = comments.value_counts()
    reasons = pd.DataFrame([(*reason, n) for text, n in counts.items() for reason in {found[part] for part in texts[text]}], columns=["group", "comment", "records"])
    reasons = reasons.groupby(["group", "comment"])["records"].sum().reset_index().sort_values("records", ascending=False)
    for group in GROUPS:
        print(f"\n{group}:\n" + reasons.loc[reasons["group"].eq(group), ["records", "comment"]].head(8).to_string(index=False, header=False))


if __name__ == "__main__":
    main()
