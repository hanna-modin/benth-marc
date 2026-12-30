# Shared notes: a-b-b and a-b-h

Loaded in EVERY chat of both repos (`@MIGRATION.md`): keep it below ~12 KB. Only the current state, decisions in force,
conventions, open items and pitfalls. a-b-b = `C:\Users\hamod4691\Code\arctic-benthic-biodiversity` (builds BENTH-MARC, owns
this file), a-b-h = `C:\Users\hamod4691\Code\arctic-benthic-hotspots`. Paths without a repo name are a-b-b paths.

- History, evidence, DOIs and test results: `MIGRATION_ARCHIVE.md`, `HARVEST_ARCHIVE.md`. SEARCH them (Grep), don't read them
  whole; parts are superseded: the code and the newest entry win.
- REPLACE the state below when it changes. Finished work: one line here at most, details at the end of the archive.

## Current state (2026-12-29)

BENTH-MARC v2 (branch `v2`) carries the cleaning that a-b-h did after the fact; all migration steps are built. AU and GINR
data must NOT be added to a-b-b. The run below is committed (ad8c466).

- `Final/` = run of 2026-12-28, from step 6 (steps 3-5: run of 2026-12-23) on the harvests of 2026-12-18 (`HARVEST.md`): 2,763,873 records,
  636 datasets, 76 columns; first run with `Spatial_checks/` and the CRITTERBASE quantities of step 6. A run from step 9 (or 6) is waiting: "Next", item 0. Results: archive, end.
- STEP NUMBERS: since 2026-12-27 step 19 = `Spatial_checks/` (country and land check together, before the deduplication); the old steps 19-23 are now
  20-24. Older notes, logs and the archives use the old numbers.
- The wider fossil filter works from the next harvest.

## Next

0. ONE RUN FROM STEP 6 is next (user starts or approves it). Every open point of the readiness check of 2026-12-28 is decided (user 2026-12-30) and entered in the files the steps read; nothing of it is in `Final/` yet.
   Evidence: archive, sections "Land rule and lakes", "Repeated events inside a dataset", "Density flags and open decisions", "Decisions entered". After the run: recount the numbers in the manuscript drafts.
   - Before: the user commits and pushes (changed after f160914: `Deduplicate/`, `Recovery/recovery.ipynb`, `workflow.xlsx`, `SOURCE_ERRORS.md`, README, deduplication draft, notes) and closes all xlsx files in Excel. Command: `python run_pipeline.py --from 6` (kernel and PATH: `CLAUDE.md`, Environment).
   - Test: sample run of 2026-12-30 20:33 (steps 3-24, 17 min) with everything below PASSED and checked: 660,384 records.
   - Licence rules in step 20 and DNV gear/area in step 16 (both under "Decisions in force"; numbers: archive, "Licences in the deduplication, DNV grabs"). NEXT TO BUILD (user 2026-12-30, before the run): column
     `filledFromDocumentation` ("<document>: columns", like `filledFromDuplicate`) for values or units taken from a dataset description or publication; flags keep only doubts, assumptions, corrections; DNV gear and area then unflagged.
     Waiting for the user's marks in `Recovery/filled_from_documentation_review.xlsx` (empty = suggestion). OPEN: licence of OBIS c80e637a (OBIS NC, Zenodo CC BY).
   - Last corrections (user 2026-12-30), all in that sample run: OG-95 (decimal minutes read as seconds): the whole dataset is corrected by rule in step 9 (`apply_position_rules()` in `Corrections/record_corrections.py`, new sheet
     `position_rules` in its manual file; stations 5c and 5f have twelve single rows). OG-19 (c) and (d): depths of five stations and one longitude of OBIS ad96e7c9 / GBIF f2fefe8b, seventeen rows.
     The same errors in three records of OBIS c80e637a (seven rows): check after the run that they are listed as duplicates (Ophiocten sericeum, stations 74-548, 74-550, 74-551).
   - Check after the run: no record of a `remove` row left; records flagged `dead` (199 rows, copies included; one dead coral, OBIS 90f94cc0, goes by the land rule); mesh sizes 38 and 88.9; ARMS-MBON gone; pairs 37, 190, 354 joined; `Final/flag_comments_disappeared.csv`; no freer record filled from an NC dataset; OBIS 8ea620e9 kept for the
     Philadelphia shells: 98 records exist only in its NC copy and go unless the user types `keep` in sheet `unmatched` of `Deduplicate/duplicate_pairs_manual.xlsx`.
   - TWO VERSIONS (user 2026-12-30), both on Zenodo: CC BY-NC with all datasets, and CC BY with only the datasets of a freer licence. NOT BUILT. Do not just filter the final file by `license` (archive, "Two licence versions"):
     suggested: take the NC records out BEFORE step 20 and run steps 20-24 a second time. Then: README (still version 1), "Data records" and "Data availability" in the manuscript, `CITATION.cff`, release checklist.
1. User looks over `Final/flag_categories_manual.xlsx` (new category `dead` since 2026-12-30: dead coral, empty shells, possibly subfossil).
2. `workflow.xlsx`: user looks over sheet `Overview`; records and minutes are those of 2026-12-28: update after a release run. Edit cell by cell. Its phase
   names are older than those the user gave the flowchart ("Filter taxa"; "Complete, clean and deduplicate records"): ask whether to change them.
3. Manuscript revision: text in `Manuscript/data_paper_manuscript.ipynb`, numbers in `Manuscript/manuscript_figures.ipynb` (run it
   first), number of source errors live from `SOURCE_ERRORS.md` (`Manuscript/source_errors.py`); changes for the editor in `Manuscript/manuscript_change_log.xlsx`. `BENTH-MARC_original_version.docx`: never edit.
   REMIND the user of the usage notes on `flaggedComment` + `flagCategories` (row 72); section "Adding spatial context and removing stations on land": the check now
   comes before the deduplication, with the country check, and is a rule (> 2 km inland in GEBCO and GSHHG; the text argues for a manual check instead: rewrite; Dai et al. water maps only as validation). Open: the three drafts `Manuscript/draft_*.md`
   (deduplication, counts/density/biomass, taxon filter = row 74), all with the numbers of 2026-12-28; Data filtering still says ">0.01 degrees"
   (now 0.0898 degrees = 10 km, `coordinatePrecision`); export again for the new flowchart (drawn 2026-12-28; `python Manuscript/pipeline_flowchart.py` again after a new run);
   caption: add "Numbers in the lower right corners (n) are the records obtained from each source or left after each step; boxes without a number do not
   remove records."; the filtering section names the 28 groups left out for GBIF only: they are also removed from OBIS, right after the download; the rest: change log.
4. The open items below.

## Decisions in force (user)

Dates and reasons: archive, "Moved from MIGRATION.md (2026-12-23)" and later entries.

- Gear: `gearCategory` from `Gear/gear_categories_manual.xlsx` (the source's only where the file has none); uncertain ones flagged;
  `dredge/sledge` is one category.
- Only marine records, lakes are not ok (user 2026-12-29): freshwater datasets and Gammarus lacustris removed; no automatic lake check (many "lakes" are salt water).
- Taxa: metazoans only (Foraminifera removed, user 2026-12-25); subspecies keep their rank; `specificEpithet` at species rank and
  below only; species complexes -> genus. Phylum/class-only
  records (Arthropoda, Mollusca, Annelida, Cnidaria, Chordata, Tardigrada, Copepoda) only from accepted datasets. Parasites (user
  2026-12-27, "option 3"): removed when the adults live permanently in or on a living host and published sources call the group parasitic;
  also animals on pelagic hosts or floating objects. Kept: parasitic only when young, temporary feeders (fish leeches, Aegidae, all
  Pycnogonida), commensals on benthic hosts (Myzostomida), doubtful cases
  (snails Pyramidellidae, and Eulimidae except Enteroxenos and Entocolax). Not by rule: Pasiphaeidae, Gennadas (functional groups follow WoRMS).
- Medusae: Scyphozoa/Cubozoa recorded mainly as medusae removed, polyp names kept. Medusa-dominated hydrozoan genera by ORIGINAL
  name (`Filters/hydroid_names_manual.xlsx`, step 17): medusa removed from plankton-type datasets and trawls.
- Absences removed with a log; biomass 0 is never an absence; colonial taxa with a zero in every record of a dataset kept; kept zeros flagged.
- DNV grabs (GBIF bed78790, OBIS e2c4a839; user 2026-12-30: 0.1 m2 accepted, flags go to `filledFromDocumentation` when it is built): gear and 0.1 m2 per grab from the dataset's own description (step 16, flagged); stations with a single grab number get no area (OG-96).
- Units: source biomass units kept; OBIS/GBIF copies win over CRITTERBASE for the unit; CRITTERBASE Gear-sheet area never used.
  CRITTERBASE quantities are written by step 6 (`CB/critterbase_quantities.py`, sheet `critterbase`; 2026-12-27), step 16 checks them.
  OBIS MoF rows without `level`: occurrence level with an occurrenceID, else event. areaSampled without unit kept, flagged (OG-69).
- Counts from densities (user 2026-12-30: count + area preferred over density): `COUNT_FROM_DENSITY` in step 16: `individualCount` = density x `areaSampled` in eight datasets (CRITTERBASE Renaud, Rijpfjorden, ANIMIDA III, Cold seep, Beaufort 2010
  and 2011, HLY1601; Aurora in OBIS and GBIF); every product must be whole, else the step stops; density kept, not flagged. OBIS 877a23ca, f7328e9a, b99832a1 and GBIF 0c245bb7, adb5e2ad, 92ad30f5 are duplicates of CRITTERBASE Renaud (kept):
  sheet `extra_pairs`, new column `match` = "station totals" (a row per grab against a row per station; nothing is filled).
- Deduplication: the largest copy is kept and filled from the others (`filledFromDuplicate`); a copy with a non-commercial (NC) licence only when none has a freer one, and freer records are never filled from
  an NC dataset (user 2026-12-30, `Deduplicate/dataset_licenses.py`; CC0, CC BY and OGL count as equal); pairs matching < 90 % decided; a
  curator `keep` overrides. Stations: most records kept, paired one to one; contradicting and weakly supported undated stations
  stay until decided. Record stage (`Deduplicate/dedup_records.py`, 2026-12-27): only for pairs in its manual file.
  Event stage (`Deduplicate/dedup_events.py`, 2026-12-29): the same sample more than once inside one dataset, decided per dataset; one event stays. It runs LAST: OBIS and
  GBIF copies repeat the same events, and other datasets need both for their one-to-one match.
- Dataset table: the dataset's own DOI (OBIS datasets never GBIF's); no DOI is accepted; license as SPDX; PANGAEA licence = GBIF's
  value (PG-4). Per record: `license` = the stricter of record and dataset (`Final/record_rights.py`).
- PANGAEA: six fossil-ostracod datasets removed (PG-6); depths below 20 % of `gebcoDepth` (GEBCO deeper than 20 m) kept and
  flagged in step 22 (PG-5).
- Depth: `verbatimDepth` = the publisher's own text only; never filled from GEBCO (GEBCO only checks and flags); 0 m standing for a
  missing depth emptied and flagged (RSMP); minimum = -maximum: both = maximum, flagged (step 9, OG-72).
- GBIF AphiaIDs (step 8): publisher's ids with a status of `LSID_SKIP_STATUS` (also deleted) are not used, and their records
  are flagged (user 2026-12-25).
- Positions on land (step 19, user 2026-12-29): > 2 km inland in both GEBCO and GSHHG = removed, new positions are not checked by hand; the marks x made until 2026-12-28 stay valid
  (also for positions < 1 m away); exceptions = keep in `Spatial_checks/inland_positions_manual.xlsx`. OGSL needs no land check. GBIF records with COUNTRY_COORDINATE_MISMATCH and a country outside the region: decided per
  record (step 19, `Spatial_checks/country_mismatch.py`; remove also removes OBIS copies at the same position; OG-23).
- Dates: a range over several years: `year` = first year, flagged (step 14); a source year before 1700 or after this year:
  `eventDate` empty, flagged (step 24, OG-75).
- ArcOD plankton (P) and sea-ice (I) collections removed everywhere, also inside bundles (OG-68). Text "NA" emptied in
  `footprintWKT`, `eventRemarks`, `identificationQualifier` (step 9, OG-73). `basisOfRecord` as Darwin Core terms and
  `flagCategories` from `flaggedComment` (step 24).
- One shared conda env for both repos. GEBCO 2026, study area only, `gebcoDepth` overwritten. The 2013 LME boundaries.

## Shared data conventions

- v2: `individualCount` = whole animals in the sample only; densities in `density` + `densityUnit` (`ind/m2`, `ind/m3`; empty and
  flagged without a known reference area); `areaSampled`/`volumeSampled_m3` = what was actually sampled, never a density's
  reference. AU and GINR already follow this. v1 (a-b-h until it runs on v2): densities stored as `individualCount` + the
  reference area in `areaSampled`/`areaSampledUnit`.
- `biomass` + `biomassUnit` (a unit without area = per sample) + `biomassType` (wet / dry / AFDM, empty = not stated).
- Depth: `minimumDepthInMeters`, `maximumDepthInMeters`, `verbatimDepth`.
- `flagged` + `flaggedComment`: always append with "; ", never overwrite. Never "; " inside one comment (user 2026-12-23: step 24
  splits there; text from a manual file or a source gets ", "); a new comment text needs a row in `Final/flag_categories_manual.xlsx`
  (auto when its words point to one category). Step 24 WARNS when a comment that records had in its last run is on none
  (`Final/flag_comments_disappeared.csv`; since 2026-12-25): a flag goes silently when its step stops writing it.
- Decision words in manual files (user 2026-12-22): keep / remove = stays or goes (datasets, low resolution, tables, taxa);
  apply / skip = a row is used or not (corrections, GBIF taxon keys); duplicate / not a duplicate = deduplication; x = yes. Choices
  between options keep their own words (count / density, hydroid / medusa, ...). "copy" = one source's version of a dataset, never a decision.
- Final names `occurrenceID`, `acceptedNameUsage`, `verbatimIdentification` are set only at the end of `Final/final.ipynb` (earlier:
  acceptedScientificName / verbatimScientificName). `eventDate` replaces the day and month columns. `benthmarcID` first, then
  alphabetical.

## Manual files a-b-b owns and a-b-h reads (a-b-h step 2)

- `Filters/taxon_removals_manual.xlsx` (`REMOVALS_PATH` via `BIODIVERSITY_FILTERS`): sheets `remove` (`harvest` = x: a-b-b
  harvests only), `exceptions` (read by `Filters/taxon_rules.py`), `covered`, `keep_phyla`, `not_removed` (with why).
- `Filters/low_resolution_manual.xlsx`: decision per dataset + `exceptions`; OGSL key `AmdBenthos`; function
  `low_resolution_removals()` in `Filters/low_resolution_review.py`. Both repos stop while a dataset has no decision, or while the
  taxon file has a rule for one of these names.

## Consequences for a-b-h

- Moving to v2: update column names (to-do in a-b-h's `CLAUDE.md`); derive startDayOfYear from `eventDate` for
  `station_definition.py`; group to species with genus + `specificEpithet`. All results change.
- a-b-h Recovery skips counts, biomass, areas and units when the input has a `density` column (`QUANTITIES_RECOVERED_UPSTREAM`);
  its `Filters/absences.ipynb` treats `density` = 0 as a zero count.
- Before a-b-h Recovery runs on v2: unpack `occurrence.txt` from the two zips in `GBIF/` into `GBIF/west_data/` and `GBIF/east_data/`
  (which zip: `GBIF/harvest_*.txt`). Keep the zips, `OBIS/occurrences_*`, `OBIS/mof_east` and `mof_west`: it reads them.
- Suggested, not decided: a-b-h keeps its clean-up steps for AU/GINR and reads a-b-b's manual files (gear too).
- v2 final file has `flagCategories` (2026-12-23); flags that a-b-h adds later get none unless a-b-h runs `Final/flag_categories.py` again.

## Open items

User decides:
- Undetected duplicate datasets (user 2026-12-27): the 92 high-confidence pairs, 37, 190 and the new 354 count as duplicates. The other 252 (medium
  first) are undecided in `Deduplicate/shared_records_manual.xlsx`, with evidence and examples; decide any time, then run from step 20 (the
  Methods draft names their number).
- Renaud duplicates (decided, see "Decisions in force"): 246 station x taxon pairs (1,878 animals) are only in the removed OBIS/GBIF copies, 212 of them "indeterminata"-type names that CRITTERBASE lacks (CB-23). To keep them:
  `keep` for that copy in sheet `unmatched` of `Deduplicate/duplicate_pairs_manual.xlsx` after the run. Suggested: leave them out.
- Dataset metadata look-ups in `Final/datasets_metadata_manual.xlsx` (`MANUAL_LOOKUPS_2026-12-14.md`): licence conflicts first,
  then the 13 with only a paper's DOI and 5 CRITTERBASE user names.
- MAREANO RP-sledge: `biomassType` stays empty until the publisher confirms wet weight (user asks IMR; SOURCE_ERRORS OG-46).
- Email to PAME (pame@pame.is) on the LME boundaries: permission, citation, which version.
- Old files (user 2026-12-23): after the v2 release delete `*/harvest_2026-05/` and `Zenodo upload_v1/` (check against Zenodo v1
  first); keep `OBIS/harvest_2026-12-12/` until the next harvest. Three more not decided (archive).

To do or remember:
- Syomin multicorer tube area: ask Syomin / Dannheim / Piepenburg. Report `SOURCE_ERRORS.md` to the data holders.
- Biomass zeros of Benthos Chukchi Sea Blanchard (CRITTERBASE; 2,941 kept as "below precision"): compare with the original data, CRITTERBASE
  writes 0 for missing values (CB-12). Ask IMR for the missing king crab weights (OG-4).
- Recovery questions to IMR, BIOICE, ICES, RBINS (`troubleshoot.md`, "Review of Recovery").
- OGSL server answered 503 on 2026-12-21: the new download in `OGSL/OGSL.ipynb` was tested with local zips only; test it online.
- New exports: OGSL may add the box cores of CRITTERBASE Archambault Beaufort 2009-2011 (check duplicates); CRITTERBASE would
  bring back Vedenin 2015 and 2022 (no licence; removed by hand from `CB/original.xlsx`).

**Git history rewrite: LAST, when the manuscript and everything else are ready and committed, before the v2 release. Remind the
user then.** What goes out and the steps: archive, "Git history rewrite" and "Moved from MIGRATION.md" (2026-12-23, 2026-12-25).

At release: the checklist in the archive ("Release checklist and old files").

## Pitfalls

- Files a repo user sees (code, notebooks, readme sheets, workflow.xlsx, README) never name a-b-h, arctic-benthic-hotspots or
  a-b-b (user 2026-12-23). a-b-h imports `Filters/taxon_rules.py` and `low_resolution_removals()` and copies
  `station_definition.py` (keep identical); the code does not say so.
- Rerun whole steps, not single cells. Every step can be restarted (since 2026-12-17 none overwrites its input).
- Don't run Recovery on its own output: flags and comments are appended twice.
- Count/density decisions are keyed by dataset|source LABEL: changing a label or rule order in Recovery orphans them (it
  stops, except for the `critterbase` sheet).
- Hard-coded datasetKeys (Recovery, Date, absences, final) break when a dataset is republished; `dataset_keys.py` checks
  them. List both the OBIS and the GBIF key.
- OBIS and GBIF copies of a dataset can be treated differently: look at `copy_pair_quantities.csv`.
- API caches reflect the day they were filled, not the harvest date.
- Gear and dates are part of the station key: changing them changes stations.
- Merge, don't swap: before replacing a step, list everything it does and explain every difference on a scratch copy.
- New columns: also update `glossary.xlsx`, `column_data_types.xlsx`, `column_mapping.xlsx`, README.
- Notebook edits by script: write JSON with json.dumps, check for backspace characters (`\b`) and clashing variable names. Test
  with papermill on scratch paths, one papermill per background command.
