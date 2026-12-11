"""Build and update the gear decision file `Gear/gear_categories_manual.xlsx` (a-b-b owns it).

One row per gear string (matched case-insensitively, after stripping spaces). The gear step `Gear/gear.ipynb` reads it:
`remove records` = x removes the records, `not a gear` = x empties the string (done by Recovery), `gearCategory` is the category of the gear, `uncertain` = x flags the
records (flaggedComment from the `flaggedComment` column, else generated). The step stops while a gear string in the
data has no row, or a row with `status` = new.

Usage (repo root; Excel must not have the file open):
    python Gear/gear_review.py [data parquet]      default: Recovery/merged_recovered.parquet

- First run (file absent): seeds the file from a-b-h `Gear_categories/gear_categories_manual.xlsx` (categories), a-b-b
  `Gear/gear_types_manual.xlsx` (the 54 removals) and the gears a-b-h's `BENTH-MARC/benth-marc.ipynb` removed (2026-12-10).
- Every run: keeps all rows and the curator's columns (DECISION_COLUMNS, `status`, `origin`); adds gear strings of the
  data that have no row (status = new, decision columns empty, Claude's suggestion in the `suggested_*` columns);
  refreshes the information columns (records, sources, datasets, source categories of CRITTERBASE/OGSL) and the
  suggestions of rows that are still new.
"""
import difflib
import re
import sys
from pathlib import Path

import pandas as pd

MANUAL_PATH = Path("Gear/gear_categories_manual.xlsx")
DATA_PATH = Path("Recovery/merged_recovered.parquet")
TITLES_PATH = Path("Datasets/datasets_GBIF_OBIS.xlsx")
# only for seed() (the file's first version, 2026-12-10): the sibling repo arctic-benthic-hotspots next to this one
ABH_GEAR_FILE = Path(__file__).resolve().parents[2] / "arctic-benthic-hotspots" / "Gear_categories" / "gear_categories_manual.xlsx"
ABB_OLD_GEAR_FILE = Path("Gear/gear_types_manual.xlsx")

DECISION_COLUMNS = ["remove records", "not a gear", "translation", "gearCategory", "uncertain", "environmentalPosition",
                    "flaggedComment", "note"]
SUGGESTION_COLUMNS = ["suggested_remove records", "suggested_translation", "suggested_gearCategory",
                      "suggested_uncertain", "suggested_environmentalPosition", "suggestion_note"]
INFO_COLUMNS = ["records", "sourceDatabases", "datasets", "source_gearCategory"]
COLUMNS = ["gear", "status", *DECISION_COLUMNS, "origin", *SUGGESTION_COLUMNS, *INFO_COLUMNS]

# gears removed by a-b-h BENTH-MARC/benth-marc.ipynb (cell 2) that are not removed in a-b-b's old file
ABH_PATCH_REMOVALS = {
    "Miljøgifter i utplasserte blåskjell (Mytilus spp.)":
        "Vannmiljø method 'contaminants in deployed blue mussels': mussels placed out for contaminant monitoring, not a "
        "benthic sample (removed in a-b-h BENTH-MARC/benth-marc.ipynb, to-do 7)",
}
# rows of the a-b-h file whose decision is reopened (user decision 2026-12-10): status new + suggestion
REOPENED = {
    "marin bløtbunnsfauna (tilbaketrukket)":
        "user 2026-12-10: remove (marine soft-bottom fauna, method withdrawn in Vannmiljø; a-b-h's BENTH-MARC patch "
        "removed it too)",
}

# ICES VME survey-method codes and their meaning in the ICES vocabulary (as in Recovery GEAR_CORRECTIONS)
ICES_CODES = {
    "bot": "bottom trawl",
    "nct": "Norwegian Campell Trawl 1800/96",
    "sirov": "Seabed imagery - ROV system",
    "rot": "Rock hopper otter trawl",
    "jdt": "Jackson Trawl, modified otter trawl",
    "sitc": "Seabed imagery – towed camera system (photo/video)",
}

# Claude's suggestions for strings without a row: (regex on the lower-case string, remove records, gearCategory,
# uncertain, environmentalPosition, note). First match wins. Ported from a-b-h Recovery GEAR_SUGGESTIONS, extended.
GEAR_SUGGESTIONS = [
    (r"cylinder to the bottom and spooned", "x", None, "x", None,
     "freshwater: datasets 'Benthic biodiversity in four pairs of Norwegian lakes' / '... Norwegian reservoirs'; "
     "better removed as datasets in Datasets/datasets_GBIF_OBIS_manual.xlsx"),
    (r"bløtbunnsfauna", None, "grab", "x", "infauna",
     "Vannmiljø marine soft-bottom fauna: NS-EN ISO 16665 prescribes grabs (0.1 m2 van Veen) or box corers; the "
     "dated method variants in this file are grab or corer"),
    (r"plankton|bongo|juday|neuston|multinet|wp-?\d|ring net|midwater|ikmt|pelagic|norpac|vmps", "x", "net", "x", None,
     "plankton or pelagic net (a-b-b removed such gears)"),
    (r"pump", None, None, "x", None, "pump: no category in the list"),
    (r"nettype=.*gear=44|83-112 eastern otter trawl", None, "trawl", None, "epibenthic",
     "RACE gear 44 = 83-112 Eastern otter trawl (BOEM Beaufort Sea 2008; Rand & Logerwell 2011, Polar Biol 34:475-488, "
     "doi 10.1007/s00300-010-0900-2)"),
    (r"box corer/grab", None, "corer; grab", None, "infauna", "PANGAEA geartype: box corer or grab"),
    (r"camera deep tow/dredge", None, "image", "x", "epibenthic", "camera tow with dredge"),
    (r"grab|grabb", None, "grab", None, "infauna", None),
    (r"boxcor|box ?cor|multicorer|multi corer|multiple corer|\bmuc\b|push corer|syringe corer|gravity corer|\bcore\b|corer",
     None, "corer", None, "infauna", None),
    (r"campelen|alfredo|cosmos 2600|demersal trawl|beam trawl|otter trawl|blake trawl|agassiz ?trawl|scampi|bottom trawl|trål",
     None, "trawl", None, "epibenthic", None),
    (r"^trawl\b", None, "trawl", None, "epibenthic", None),
    (r"teine|trap|ruse", None, "trap", None, "epibenthic", None),
    (r"photo sledge|video|camera|photo|imagery|ocean floor observation|mosaicking|remote operated vehicle|multi frame|vid-drop",
     None, "image", None, "epibenthic", None),
    (r"sled", None, "dredge/sledge", None, "epibenthic", None),
    (r"sirov|submersible", None, "ROV", "x", "epibenthic", None),
    (r"diver|scuba|dykk", None, "dive", None, "epibenthic", None),
    (r"dredge|skrape|scrap", None, "dredge/sledge", None, "epibenthic", None),
    (r"håv|net", None, "net", "x", None, "net, type unknown"),
    (r"sediment tray", None, None, "x", None, "colonisation experiment (sediment trays)"),
    (r"^note: |vessel name", None, None, "x", None, "a note on the collector/vessel, not a gear"),
    (r"^method\d+$", None, None, "x", None, "not a gear (in Recovery NOT_GEAR; could go to Recovery EMPTY_GEAR)"),
]


def key(values):
    return pd.Series(values, dtype="string").str.strip().str.casefold()


def loose(text):
    """Key without punctuation and spaces, to find near-identical strings (e.g. 'Agassiztrawl' / 'Agassiz trawl')."""
    return re.sub(r"[\W_]+", "", str(text).casefold())


def is_x(series):
    return series.astype("string").str.strip().str.lower().eq("x").fillna(False)


def seed():
    """First version of the file from the old a-b-h and a-b-b gear files."""
    abh = pd.read_excel(ABH_GEAR_FILE)
    abh = abh[["gear", *[c for c in DECISION_COLUMNS if c in abh.columns]]].copy()
    abh["status"] = pd.NA
    abh["origin"] = "a-b-h Gear_categories/gear_categories_manual.xlsx (2026-12-10)"
    rows = [abh]
    known = set(key(abh["gear"]))

    old = pd.read_excel(ABB_OLD_GEAR_FILE).dropna(subset=["gear"])
    old["k"] = key(old["gear"]).values
    old = old[old["k"].ne("") & ~old["k"].isin(known)].drop_duplicates("k")
    removed = old[is_x(old["remove"])]
    rows.append(pd.DataFrame({"gear": removed["gear"].values, "remove records": "x",
                              "origin": "a-b-b Gear/gear_types_manual.xlsx, remove = x (2026-12-10)"}))
    known |= set(removed["k"])

    for gear, note in ABH_PATCH_REMOVALS.items():
        if gear.casefold() not in known:
            rows.append(pd.DataFrame({"gear": [gear], "remove records": ["x"], "note": [note],
                                      "origin": ["a-b-h BENTH-MARC/benth-marc.ipynb gear removal (2026-12-10)"]}))
            known.add(gear.casefold())
    table = pd.concat(rows, ignore_index=True)
    reopen = key(table["gear"]).isin(REOPENED).values
    table.loc[reopen, "status"] = "new"
    table.loc[reopen, "note"] = key(table.loc[reopen, "gear"]).map(REOPENED).values
    return table


def suggest(gear, decided):
    """Claude's suggestion for one string: a near-identical decided row, an ICES code, or a GEAR_SUGGESTIONS rule."""
    lower = str(gear).strip().casefold()
    empty = dict.fromkeys(SUGGESTION_COLUMNS)
    if lower in ICES_CODES:
        meaning = ICES_CODES[lower]
        row = decided[decided["k"].eq(meaning.casefold())]
        result = dict(empty, **{"suggested_translation": meaning,
                                "suggestion_note": f"ICES VME survey-method code '{gear}' = '{meaning}' (ICES vocabulary)"})
        if len(row):
            row = row.iloc[0]
            result.update({"suggested_gearCategory": row["gearCategory"], "suggested_uncertain": row["uncertain"],
                           "suggested_environmentalPosition": row["environmentalPosition"]})
            result["suggestion_note"] += f"; category as the row '{row['gear']}'"
        return result
    matches = decided[decided["loose"].eq(loose(gear))]
    if len(matches):
        row = matches.iloc[0]
        return dict(empty, **{"suggested_remove records": row["remove records"], "suggested_gearCategory": row["gearCategory"],
                              "suggested_uncertain": row["uncertain"],
                              "suggested_environmentalPosition": row["environmentalPosition"],
                              "suggestion_note": f"same as the row '{row['gear']}' except spaces/punctuation"})
    for pattern, remove, category, uncertain, position, note in GEAR_SUGGESTIONS:
        if re.search(pattern, lower):
            return dict(empty, **{"suggested_remove records": remove, "suggested_gearCategory": category,
                                  "suggested_uncertain": uncertain, "suggested_environmentalPosition": position,
                                  "suggestion_note": note})
    close = difflib.get_close_matches(lower, list(decided["k"]), n=1, cutoff=0.85)
    note = f"no rule; closest decided row '{decided.loc[decided['k'].eq(close[0]), 'gear'].iloc[0]}'" if close else "no suggestion"
    return dict(empty, **{"suggested_uncertain": "x", "suggestion_note": note})


def information(data_path):
    """Records, sources, datasets and CRITTERBASE/OGSL categories per gear string (case-insensitive key)."""
    data = pd.read_parquet(data_path, columns=["gear", "gearCategory", "sourceDatabase", "datasetKey", "datasetTitle"])
    data["k"] = key(data["gear"]).values
    data = data[data["k"].notna() & data["k"].ne("")]
    titles = pd.read_excel(TITLES_PATH, usecols=["datasetKey", "title"]).drop_duplicates("datasetKey").set_index("datasetKey")["title"]
    title = data["datasetTitle"].astype("string").str.strip().replace("", pd.NA)
    data["title"] = title.fillna(data["datasetKey"].astype("string").map(titles)).fillna(data["datasetKey"].astype("string"))
    category = data["gearCategory"].astype("string").str.strip().replace("", pd.NA)

    def counts(values, top=None):
        counted = values.dropna().value_counts()
        text = "; ".join(f"{name} ({n:,})" for name, n in counted.head(top).items())
        return text + (f"; ... {len(counted)} in all" if top and len(counted) > top else "")

    grouped = data.assign(category=category).groupby("k")
    info = pd.DataFrame({
        "records": grouped.size(),
        "sourceDatabases": grouped["sourceDatabase"].agg(counts),
        "datasets": grouped["title"].agg(lambda t: counts(t.str[:70], top=3)),
        "source_gearCategory": grouped.apply(lambda g: counts(g["sourceDatabase"] + ": " + g["category"]), include_groups=False),
        "first_spelling": grouped["gear"].first(),
    })
    info["source_gearCategory"] = info["source_gearCategory"].replace("", pd.NA)
    return info


README = [
    ("purpose", "One row per gear string. Read by Gear/gear.ipynb (runs after Recovery). Matching is case-insensitive, "
                "spaces at both ends ignored. a-b-b owns this file (merged 2026-12-10 from a-b-h "
                "Gear_categories/gear_categories_manual.xlsx and a-b-b Gear/gear_types_manual.xlsx)."),
    ("gear", "The gear string as in the data (one spelling; other case variants use the same row)."),
    ("status", "new = added by Gear/gear_review.py and not checked yet: fill the decision columns (Claude's suggestion "
               "is in the suggested_* columns) and clear status. The gear step stops while a string in the data has "
               "status new or no row."),
    ("remove records", "x = the records with this gear are removed (logged in Gear/gear_removed_records.csv)."),
    ("not a gear", "x = the string is not a gear (vessel name, note, protocol version, reference): Recovery/recovery.ipynb "
                   "empties it and fills a real gear where another source has one; no other decision on the row. "
                   "The gear step stops if such a string still reaches it."),
    ("translation", "English meaning of the string (information)."),
    ("gearCategory", "Category written to the gearCategory column (empty = no category)."),
    ("uncertain", "x = the category (or the lack of one) is uncertain: records get flagged = True and a flaggedComment."),
    ("environmentalPosition", "epibenthic / infauna / meiofauna: used by a-b-h, not written to BENTH-MARC."),
    ("flaggedComment", "Comment for the records of an uncertain row; empty = generated from the category and note."),
    ("note", "Curator's note: why, sources."),
    ("origin", "Where the row came from."),
    ("suggested_*", "Claude's suggestion for new rows (Gear/gear_review.py: a near-identical row, an ICES code or a rule). "
                    "Not used by the gear step."),
    ("records ... source_gearCategory", "Information, rebuilt on every run from the data file named in the script call: "
                                        "records, records per source, largest datasets, gearCategory given by the "
                                        "source (CRITTERBASE, OGSL) with record counts."),
]


def update(data_path=DATA_PATH, manual_path=MANUAL_PATH):
    if manual_path.exists():
        table = pd.read_excel(manual_path, sheet_name=0, dtype="string")
    else:
        table = seed().astype("string")
    for column in COLUMNS:
        if column not in table.columns:
            table[column] = pd.NA
    table["k"] = key(table["gear"]).values
    duplicated = table["k"].duplicated(keep=False)
    if duplicated.any():
        raise ValueError(f"Gear strings that differ only in case/spaces: {sorted(table.loc[duplicated, 'gear'])}")

    info = information(data_path)
    new = info[~info.index.isin(table["k"])]
    table = pd.concat([table, pd.DataFrame({"gear": new["first_spelling"].values, "status": "new",
                                            "origin": f"Gear/gear_review.py from {Path(data_path).name}"}, dtype="string")],
                      ignore_index=True)
    table["k"] = key(table["gear"]).values
    table["loose"] = table["gear"].map(loose)

    decided = table[table["status"].isna()]
    is_new = table["status"].eq("new").fillna(False)
    suggestions = pd.DataFrame([suggest(g, decided) for g in table.loc[is_new, "gear"]], index=table.index[is_new])
    table.loc[is_new, SUGGESTION_COLUMNS] = suggestions[SUGGESTION_COLUMNS].astype("string")
    table.loc[~is_new, SUGGESTION_COLUMNS] = pd.NA

    for column in INFO_COLUMNS:
        table[column] = table["k"].map(info[column])
    table["records"] = pd.to_numeric(table["records"]).fillna(0).astype(int)
    table = table.assign(_decided=~is_new).sort_values(["_decided", "records"], ascending=[True, False], kind="stable")

    try:
        with pd.ExcelWriter(manual_path) as writer:
            table[COLUMNS].to_excel(writer, sheet_name="gears", index=False)
            pd.DataFrame(README, columns=["column", "meaning"]).to_excel(writer, sheet_name="readme", index=False)
    except PermissionError:
        sys.exit(f"{manual_path} is open (Excel?): close it and run again.")
    print(f"{manual_path}: {len(table)} rows; new (to check): {int(is_new.sum())}; added now: {len(new)}; "
          f"strings in the data: {len(info)} ({int(info['records'].sum()):,} records)")
    return table


if __name__ == "__main__":
    update(Path(sys.argv[1]) if len(sys.argv) > 1 else DATA_PATH)
