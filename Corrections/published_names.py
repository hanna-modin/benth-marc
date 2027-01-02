"""Species that a publisher names only in dynamicProperties: the record gets that species (step 9; user decision 2027-01-02; SOURCE_ERRORS
OG-113). Used by All_data/merge_all.ipynb.

DFO Newfoundland and Labrador multispecies trawl surveys (OBIS f1a11336): every shrimp of the genus *Pandalus* is published as "Pandalus" with
the AphiaID of the genus (15,637 records), but the publisher's own name stands in dynamicProperties, with sex and stage, e.g.
"presence info only; verbatimName=PANDALUS BOREALIS(FEE OVIG.)". All 15,637 name *P. borealis* (12,100) or *P. montagui* (3,537). The other
taxa of the dataset were compared too: only spelling, sex, "SP." or an English name differ, no other species is lost.
What changes: aphiaID (later steps take names and ranks from it). verbatimScientificName stays as published. The records are flagged.

A record without such a name, or with another species, stays as the genus. The step goes on and warns then, and also when no record of
the genus is left (the publisher may have corrected the dataset: delete the rule).
"""
import pandas as pd

from review_stop import warn

# datasetKey -> AphiaID of the published genus, and the start of the publisher's own name -> AphiaID of the species (WoRMS, accepted names)
NAMES_IN_DYNAMIC_PROPERTIES = {
    "f1a11336-64b8-46f4-ba10-5095d150039f": (107044, {"PANDALUS BOREALIS": 107649, "PANDALUS MONTAGUI": 107651}),
}
OWN_NAME = r"verbatimName=\s*([^;|]+)"
COMMENT = ("species taken from the publisher's own name in dynamicProperties (verbatimName), scientificName gives only the genus "
           "(SOURCE_ERRORS OG-113)")


def apply_published_names(data):
    """data (changed in place and returned) with the species' aphiaID in the records of NAMES_IN_DYNAMIC_PROPERTIES, flagged."""
    data["flagged"] = data["flagged"].astype("boolean")
    data["flaggedComment"] = data["flaggedComment"].astype("string")
    for key, (genus_id, species) in NAMES_IN_DYNAMIC_PROPERTIES.items():
        rows = (data["datasetKey"].eq(key) & pd.to_numeric(data["aphiaID"], errors="coerce").eq(genus_id)).fillna(False).astype(bool)
        own = data.loc[rows, "dynamicProperties"].astype("string").str.extract(OWN_NAME, expand=False).str.strip().str.upper()
        new = pd.Series(pd.NA, index=own.index, dtype="Int64")
        for name, aphia_id in species.items():
            new[own.str.match(rf"{name}\b").fillna(False).astype(bool)] = aphia_id
        found = new.dropna()
        data.loc[found.index, "aphiaID"] = found.astype("int64")
        old = data.loc[found.index, "flaggedComment"].str.strip().replace("", pd.NA)
        data.loc[found.index, "flaggedComment"] = (old + "; " + COMMENT).fillna(COMMENT)
        data.loc[found.index, "flagged"] = True
        print(f"{key}: {int(rows.sum()):,} records of AphiaID {genus_id}; species from the publisher's own name: "
              f"{ {int(i): int(n) for i, n in found.value_counts().items()} }")
        left = own[new.isna()]
        if len(left) or not rows.any():
            what = (f"{key}: {len(left):,} records stay at the genus (AphiaID {genus_id}), their own names are "
                    f"{left.fillna('missing').value_counts().head(5).to_dict()}" if len(left) else
                    f"{key}: no record of AphiaID {genus_id} any more; the publisher may have corrected the dataset")
            warn(what, "Corrections/published_names.py", "Add the species to the rule, or delete the rule.", 9)
    return data
