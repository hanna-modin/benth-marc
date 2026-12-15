# Manual look-ups and decisions for 2026-12-14

Written by Claude on the night of 2026-12-13/14, after the full test run (steps 18-22, land check bypassed). Delete
this file when everything is done.

State: the whole pipeline ran to the end. `Final/merged_all_final.parquet` = 2,842,323 records, 675 datasets
(GBIF 2,377,261, OBIS 307,696, CRITTERBASE 155,035, OGSL 2,331; flagged 158,585). This is a TEST final: positions
not yet reviewed for land are still in it (see 1). Logs: `logs/pipeline/2026-12-13_2123` (steps 18-19, stop at the
land check), `logs/harvest/lme_allow_unreviewed.log`, `logs/pipeline/2026-12-13_2138` (20-22), then step 22 again
with the metadata fixes (`logs/harvest/rerun_22_metadata.log`).

## 1. Land check (step 19, LME)

DONE 2026-12-14: user marked 43 positions (46 rows) remove = x in `LME_boundaries_2014/checked_land_manual.xls`;
all 26,155 rows appended to `unique_stations_manual.csv` by Claude. Next: `python run_pipeline.py --from 19`.

- 25,908 new positions (26,155 station rows; new harvest) are not in `LME_boundaries_2014/unique_stations_manual.csv`.
  List: `LME_boundaries_2014/unique_stations_unreviewed.csv` (as the step writes it, `remove` empty).
- Helper (Claude, read-only screen): `LME_boundaries_2014/unique_stations_unreviewed_gebco_screen.csv` = the same rows
  + GEBCO 2026 value at the position (`gebcoDepth`, negative = below sea level), the records' depth range and number of
  records. GEBCO >= 0 m: 346 positions; >= -5 m: 480; >= -20 m: 910. All others are well below sea level.
- DECIDE: (a) which of the 346-910 shallow/land positions are really on land (remove = x; shore and intertidal
  stations can be right); (b) whether the rest (GEBCO < -20 m) may be appended to unique_stations_manual.csv in bulk
  with remove empty (Claude can do that once you say so).
- Then the real run: `python run_pipeline.py --from 19` (no ALLOW_UNREVIEWED; it stays False by default).

## 2. Dataset metadata (DOI, license, bibliographicCitation)

NEW LAYOUT (2026-12-14 midday): `Final/datasets_metadata_manual.xlsx` has ONE ROW PER DATASET (675), pre-filled;
change values in place (they turn yellow on the next build and stay yours), `checked` = row done, `issue` = what is
missing, `suggestion` = candidate related publications etc. (copy into the column to accept). Readme sheet explains.
The items below are still the open look-ups (now: rows with an `issue`). Older text:
Review file: `Final/datasets_metadata_manual.xlsx` (135 rows: OBIS 117, CRITTERBASE 15, GBIF 3). Fill the curator
columns (DOI, license, bibliographicCitation, ... + curatorSource); step 22 applies them on the next run.
Every dataset now HAS a bibliographicCitation. Still empty: DOI 127 (OBIS 115, CB 10, GBIF 2), license 16 (CB 15,
OBIS 1).

PANABIO check (2026-12-14, PANGAEA 10.1594/PANGAEA.963640, 27 child datasets, all CC-BY-4.0): only the two Archambault &
Cusson datasets of this file are PANABIO datasets: filled (Megabenthos 964258: DOI, license, citation; Macrobenthos
964260: citation added to your DOI/license). The other 13 CB rows are not in PANABIO. OPEN QUESTION: Carroll,
Wlodarska-Kowalczuk and Sirenko (b) carry 10.1594/pangaea.910004 (Hansen et al. 2019 compilation), Renaud 877932 and
Degen 828348 (both CC-BY-3.0 originals); PANABIO has its own exports: 964128, 964119, 964105, 964121, 962760.
DONE (user: yes): these 5 rows added to the manual file with the PANABIO DOIs.

### 2a. CRITTERBASE licences (15 datasets: no source states one)
CRITTERBASE's export says only AccessLevelData = "free"; the CRITTERBASE paper (Teschke et al. 2022, Sci Data 9, 483,
doi 10.1038/s41597-022-01590-1) and critterbase.awi.de could not be read from here. Please look up the CRITTERBASE
terms of use (or ask the CRITTERBASE team / J. Dannheim) and give a licence per dataset:
- Dataset DOI exists, but its DataCite record has no licence: AMBON 2015 (10.25921/jxyb-c019, NCEI), AMBON 2017
  (10.25921/py0j-mz96, NCEI), ANIMIDA III Benthos-Fish (10.7289/v5vq30r3, NCEI), BLE-LTER 2024
  (10.6073/pasta/39096adb..., EDI portal; EDI data are usually CC-BY-4.0 or CC0, check the package page).
- TUNU 2015 / 2017 (Zenodo 10.5281/zenodo.10716116): Zenodo lists TWO licences (CC-BY-4.0 and CC-BY-SA-4.0): choose.
- No dataset DOI (digitized from a paper): see 2b.

### 2b. CRITTERBASE datasets without a dataset DOI (10)
Only the paper's DOI is known (in relatedPublicationDOI). Ask CRITTERBASE / the authors whether a dataset DOI exists,
or leave DOI empty (the constructed citation stays):
Chikina et al. 2023 (10.3390/d15060754), HLY1601 ROV-images + HLY1601 TRAWL (10.1016/j.dsr.2019.06.011), HLY1601_macro
(no DOI; MBON portal link in the export), Vedenin et al 2015 (10.1007/s00300-014-1642-3), Vedenin et al 2020 Methane
Seeps (10.7717/peerj.9018), Vedenin et al 2022 (10.1016/j.pocean.2022.102764), Charrier et al. 2023
(10.3354/meps14397), Macro- and Megabenthos Canadian Arctic Archipelago Archambault Cusson (10.3354/meps331291).

### 2c. CRITTERBASE citations: authors (8 datasets)
New in `Final/dataset_metadata.py` (`critterbase_citation`): datasets with no citation from a DOI get one constructed
from the export: "PI (n.d.). Title [CRITTERBASE dataset "Name", version V]. Publisher. Dataset.
https://critterbase.awi.de (exported 2026-02-06). In: Teschke et al. (2022) ...". Where the export gives the PI only as
a user name, the citation has NO author: Chikina et al. 2023 (mchikina), HLY1601 ROV-images + TRAWL (izhulay),
HLY1601_macro (shardy), Vedenin 2015 / 2020 / 2022 (avedenin), Charrier et al. 2023 (bcharrier). Give the full
citation (or author names) in the manual file's bibliographicCitation column. Check the wording of the constructed
form too (year "n.d." because CRITTERBASE gives no publication date).

### 2d. OBIS datasets without a DOI (115)
NO GBIF-minted DOI is used for OBIS datasets (your rule). Searched for each: OBIS API citation_id, DOIs in the IPT's
EML file, DataCite search by identical title. Most are IPT resources (VLIZ 32, iobis 19, ABDS 14, GBIF Norway 11, ...)
that seem to have no DOI of their own. Options: check the IPT/OBIS pages of the larger ones, or accept "no DOI".
Special cases:
- "Marine data from the Bernice P. Bishop Museum" and "SOMBASE BIOCONSTRUCTORS": the source's own citation text
  (kept as bibliographicCitation) quotes a GBIF DOI; DOI column empty. Keep the text as is, or shorten it?
- "Scale worm diversity in abyssal and hadal environments": citation is the paper, with a broken DOI
  ("10.1016/ j.dsr.2025.104490").
- 5 OBIS datasets whose licence differs between OBIS, accessRights, the GBIF registration or DataCite (the `issue`
  column says which): choose.
- "Catalogue of Squat Lobsters" (OBIS e72b87e0): no licence anywhere.

### 2e. GBIF datasets without a DOI (2)
Plazi treatment datasets whose DOI field is the article: ba754b2f (Acanthochitona discrepans, BDJ 10.3897/bdj.11.e109554)
and 7b30ad76 (Ocean Species Discoveries 1-12, BDJ 10.3897/bdj.12.e128431). GBIF lists no own dataset DOI for them:
leave empty?

### Fixed tonight in Final/dataset_metadata.py (no decision needed)
- DOIs found in a text followed by ")" kept the ")" (e.g. "10.6084/m9.figshare.c.6884167)"): now stripped.
- Licence written "CC_BY_4_0" was not recognized: now CC-BY-4.0.
- Funding DOIs (Crossref type grant, e.g. FCT 10.54499/...) in EML files are ignored (were reported as unknown).

## 3. Still open from before (unchanged)
- French deep-sea cruises (OG-24): OBIS copy b0a7add2 has truncated positions; offer: fill OBIS depths into the kept
  GBIF copy by position-free matching.
- Eumida / COL XR AphiaID fix; 61 duplicate rows in gbif_missing_aphiaID_manual.xlsx; APPLY step for
  worms_refresh_review (see HARVEST_ARCHIVE.md START HERE).
- Report OG-24 (and the older OG/CB entries) to the data holders.
- Commit when you want (nothing committed tonight).

## Plankton-type datasets (added 2026-12-14)

DONE: user reviewed, 80 keep, WOD 2009 remove (Keep = R). Rerun from step 3/4 still to do.

`Filters/plankton_manual.xlsx` (built by `python Filters/plankton_review.py`; rerun keeps `decision`/`note`): 81 datasets,
evidence columns + Claude's suggestion. Fill `decision` = remove dataset / remove pelagic stages / keep. No pipeline
step reads it yet: once decided, Claude wires it into the filter step (or 'remove dataset' as Keep = R). World Ocean
Database 2009 is already Keep = R: needs a rerun from step 3/4.
