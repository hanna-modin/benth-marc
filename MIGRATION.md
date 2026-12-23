# Shared notes: a-b-b and a-b-h

Loaded in EVERY chat of both repos (`@MIGRATION.md`): keep it below ~12 KB. Only the current state, decisions in force,
conventions, open items and pitfalls. a-b-b = `C:\Users\hamod4691\Code\arctic-benthic-biodiversity` (builds BENTH-MARC, owns
this file), a-b-h = `C:\Users\hamod4691\Code\arctic-benthic-hotspots`. Paths without a repo name are a-b-b paths.

- History, evidence, DOIs and test results: `MIGRATION_ARCHIVE.md`, `HARVEST_ARCHIVE.md`. SEARCH them (Grep), don't read them
  whole; parts are superseded: the code and the newest entry win.
- REPLACE the state below when it changes. Finished work: one line here at most, details at the end of the archive.

## Current state (2026-12-22)

BENTH-MARC v2 (branch `v2`) carries the cleaning that a-b-h did after the fact; all migration steps are built. AU and GINR
data must NOT be added to a-b-b. Committed up to cb185eb (2026-12-22 22:10: station duplicates decided, pipeline flowchart, the review fixes of steps 9, 14, 23 and
the runner; decisions below; SOURCE_ERRORS OG-72 to OG-74). NOT committed: Date parser fix ("1992/1993-07-05" read as a range),
tests/sample_run.py + compare_parquet.py (UTF-8 output), OG-75, these notes, and the outputs of the runs below.

- `Final/` = run of 2026-12-22 (from step 9 at 22:22, then from step 14 at 23:07 for a Date parser fix; logs `logs/pipeline/2026-12-22_2222`,
  `_2307`) on the harvests of 2026-12-18 (`HARVEST.md`): 2,801,207 records, 645 datasets, 75 columns (19:34 run: 2,801,374, 648;
  -167 = the station duplicates decided on 2026-12-22 and station matches of OBIS/GBIF copies that now share the first year of a range).
  Earlier runs and what changed: archive, end.

## Next

1. User: check the review fixes and the reruns of 2026-12-22 evening, then commit. Decide on OG-75 (eventDate 0196-05-29, taken as given).
2. `workflow.xlsx` = the one full description for a new person (sheets Setup, Steps, Files, Assumptions; 73897e2; user to check). Edit it
   cell by cell (no build script).
3. Manuscript revision (review process): text in `Manuscript/data_paper_manuscript.ipynb`; figures and numbers in
   `Manuscript/manuscript_figures.ipynb` (run it first). Change log for the editor: `Manuscript/manuscript_change_log.xlsx`.
   `BENTH-MARC_original_version.docx` = submitted version: never edit. The user moves the edits of `BENTH-MARC_edited.docx` by hand.
   To do: REMIND the user to tell readers in the usage notes to look at `flaggedComment`; Methods on deduplication describes the
   old rule (draft of the new paragraph: `Manuscript/draft_methods_deduplication.md`, 2026-12-21; the reviewer reply's numbers changed too);
   56,102,941 downloaded records is the May harvest; submitted gear 89.8 % was wrong (empty text counted);
   `Manuscript/draft_counts_density_biomass.md`. Pipeline flowchart (2026-12-22, not yet in the text; user decides manuscript or
   supplement): `Manuscript/pipeline_flowchart.py` -> `Figures/pipeline_flowchart.png/.pdf/.svg`; update its boxes when steps change.
4. The open items below.

## Decisions in force (user)

- Gear: `gearCategory` from `Gear/gear_categories_manual.xlsx`; the source's category only where the file has none; uncertain
  categories flagged. `dredge/sledge` is one category.
- Subspecies keep their identified rank; `specificEpithet` is filled at species rank and below, empty above.
- Species complexes are reduced to the genus.
- Absences are removed with a log. Biomass 0 is never an absence (probably below weighing precision). Colonial taxa with a zero
  in every record of a dataset are kept. Kept zeros are flagged.
- Phylum/class-only records (Arthropoda, Mollusca, Annelida, Cnidaria, Chordata, Tardigrada, Copepoda): only from accepted datasets.
- Parasites are removed, also fish leeches (Piscicolidae). Not removed by rule: Benthimermithidae, Mermithidae, Pasiphaeidae,
  Gennadas (functional groups still follow WoRMS).
- Jellyfish with a benthic polyp: taxa recorded mainly as medusae are removed (Scyphozoa, Cubozoa), because the record shows a
  drifting animal, not one on the seabed; names used for the polyp are kept (*Stephanoscyphistoma*). Medusa-dominated hydrozoan
  genera go by ORIGINAL name first (`Filters/hydroid_names_manual.xlsx`): hydroid = kept everywhere, medusa = removed from
  plankton-type datasets and trawls (step 17), both = per dataset. Step 13 adds new names and stops.
- Source biomass units are kept. OBIS/GBIF copies win over CRITTERBASE for the unit. The CRITTERBASE Gear-sheet area is never used.
- OBIS MoF rows without `level`: occurrence level if they have an occurrenceID, else event level.
- Deduplication: the copy with the most records is kept and filled from the others (`filledFromDuplicate`); pairs matching
  < 90 % need a decision; a curator `keep` overrides. Stations: most records kept, paired one to one; contradicting and weakly
  supported undated stations stay until decided.
- Dataset table: DOI = the dataset's own, not a paper's; OBIS datasets never get the DOI GBIF mints; license as SPDX code.
- Per record: `datasetID` = the dataset's DOI, else its url; `license` = the stricter of record and dataset; `rightsHolder` =
  the record's, else the dataset's; `bibliographicCitation` = always the dataset's.
- PANGAEA: six datasets with fossil ostracods from sediment cores are removed (decision = remove; SOURCE_ERRORS PG-6). PANGAEA depths below 20 % of
  `gebcoDepth` (GEBCO deeper than 20 m) are kept and flagged in step 21, probably depths in the sediment (PG-5).
- `verbatimDepth` holds only the publisher's own text. OGSL positions need no land check.
- One shared conda env for both repos. GEBCO 2026, study area only, `gebcoDepth` overwritten. Keep the 2013 LME boundaries.
- Depths are never filled from GEBCO (user 2026-12-21); GEBCO only checks and flags. A depth of 0 m that stands for a missing depth is
  emptied and flagged (record corrections; RSMP, user 2026-12-22).
- ArcOD plankton (P) and sea-ice (I) collections are removed in every dataset, also inside bundles (user 2026-12-21, OG-68).
- User 2026-12-22: minimum depth = -maximum is one depth: both = maximum, flagged (step 9, OG-72). Text "NA" emptied in `footprintWKT`,
  `eventRemarks`, `identificationQualifier` (step 9, OG-73). Date range over several years: `year` = first year, flagged with the range
  (step 14; OBIS gave the middle year, GBIF none). `basisOfRecord` as Darwin Core terms (step 23).

## Shared data conventions

- v2: `individualCount` = whole animals in the sample only; densities in `density` + `densityUnit` (`ind/m2`, `ind/m3`; empty and
  flagged without a known reference area); `areaSampled`/`volumeSampled_m3` = what was actually sampled, never a density's
  reference. AU and GINR already follow this. v1 (a-b-h until it runs on v2): densities stored as `individualCount` + the
  reference area in `areaSampled`/`areaSampledUnit`.
- `biomass` + `biomassUnit` (a unit without area = per sample) + `biomassType` (wet / dry / AFDM, empty = not stated).
- Depth: `minimumDepthInMeters`, `maximumDepthInMeters`, `verbatimDepth`.
- `flagged` + `flaggedComment`: always append with "; ", never overwrite.
- Decision words in manual files (user 2026-12-22): keep / remove = stays or goes (datasets, low resolution, tables, taxa);
  apply / skip = a row is used or not (corrections, GBIF taxon keys); duplicate / not a duplicate = deduplication; x = yes. Choices
  between options keep their own words (count / density, hydroid / medusa, ...). "copy" = one source's version of a dataset, never a decision.
- Final names `occurrenceID`, `acceptedNameUsage`, `verbatimIdentification` are set only at the end of `Final/final.ipynb` (earlier:
  acceptedScientificName / verbatimScientificName). `eventDate` replaces the day and month columns. `benthmarcID` first, then
  alphabetical.

## Manual files a-b-b owns and a-b-h reads (a-b-h step 2)

- `Filters/taxon_removals_manual.xlsx` (`REMOVALS_PATH` via `BIODIVERSITY_FILTERS`): sheets `remove` (one rule per row; `harvest` = x is
  for the a-b-b harvests only), `exceptions` (taxa a rule leaves alone; read by `Filters/taxon_rules.py`), `covered` (a higher rule
  removes the same), `keep_phyla`, `not_removed` (rules deleted by decision, with why).
- `Filters/low_resolution_manual.xlsx`: decision per dataset + `exceptions`; OGSL key `AmdBenthos`; function
  `low_resolution_removals()` in `Filters/low_resolution_review.py`. Both repos stop while a dataset has no decision, or while the
  taxon file has a rule for one of these names.

## Consequences for a-b-h

- Moving to v2: update column names (to-do in a-b-h's `CLAUDE.md`); derive startDayOfYear from `eventDate` for
  `station_definition.py`; group to species with genus + `specificEpithet`. All results change.
- a-b-h Recovery skips counts, biomass, areas and units when the input has a `density` column (`QUANTITIES_RECOVERED_UPSTREAM`);
  its `Filters/absences.ipynb` treats `density` = 0 as a zero count. That notebook changed 2026-12-07: rerun from step 5.
- Before a-b-h Recovery runs on v2: unpack `occurrence.txt` from the two zips in `GBIF/` into `GBIF/west_data/` and `GBIF/east_data/`
  (which zip: `GBIF/harvest_*.txt`). Keep the zips, `OBIS/occurrences_*`, `OBIS/mof_east` and `mof_west`: it reads them.
- Fixed 2026-12-21 (a-b-h, NOT committed): `Subspecies/subspecies.ipynb` now appends to `flaggedComment` (cells for forma and variety).
- a-b-b's low-resolution file says keep / remove since 2026-12-22 (was accept / reject); a-b-h's code works unchanged, only its texts in
  `Filters/filters.ipynb` ("not accepted") use the old word.
- Suggested, not decided: a-b-h keeps its clean-up steps for AU/GINR and reads a-b-b's manual files (gear too).

## Open items

User decides:
- Dataset metadata look-ups (licences, DOIs): `MANUAL_LOOKUPS_2026-12-14.md`, `Final/datasets_metadata_manual.xlsx`.
- MAREANO RP-sledge: `biomassType` stays empty until the publisher confirms wet weight (user asks IMR; SOURCE_ERRORS OG-46).
- areaSampled without unit (SOURCE_ERRORS OG-69): Megabenthos Greenland (one value per station; m2 of video?).
- `PANGAEA_LICENSE_FROM` gbif or datacite (SOURCE_ERRORS PG-4).
- Flag categories (user: wait). Biomass unit conversion (postponed).
- Email to PAME (pame@pame.is) on the LME boundaries: permission, citation, which version.
- Old files: user 2026-12-21: keep the harvests (`*/harvest_2026-05/`, `OBIS/harvest_2026-12-12/`) and `Zenodo upload_v1/` until the v2
  release; then decide (archive, "Clean-up of old files").

To do or remember:
- Syomin multicorer tube area: ask Syomin / Dannheim / Piepenburg. Report `SOURCE_ERRORS.md` to the data holders.
- Recovery questions to IMR, BIOICE, ICES, RBINS (`troubleshoot.md`, "Review of Recovery").
- OGSL server answered 503 on 2026-12-21: the new download in `OGSL/OGSL.ipynb` was tested with local zips only; test it online.
- A later OGSL export may add the box cores of CRITTERBASE Archambault Beaufort 2009-2011: check for duplicates then (none in v1).
- A new CRITTERBASE export would bring back Vedenin 2015 and 2022 (no licence; removed by hand from `CB/original.xlsx`).

**Git history rewrite: LAST, when the manuscript and everything else are ready and committed, before the v2 release. Remind the
user then.** Steps: archive, "Git history rewrite".
- Out of the public history: Vedenin 2015/2022 (permission will not be asked), the Person emails, the old GBIF password (already
  changed), old versions of these notes (pushed in 256dbc1 and later), and `LME_boundaries_2014/LME_2013_*` (no license found)
  unless PAME gives permission; a-b-h's history was not checked for them.
- Also old versions with e-mail addresses (seven json and xlsx files, listed in the archive; cleaned 2026-12-17).
- Same time: the Zenodo v1 file also holds the two datasets (user to decide).

At release: README (numbers, OGSL source sentence, harvest DOIs, GEBCO 2026 citation), glossary coverage %, manuscript (OGSL now
the public Darwin Core export, box cores, assumed 0.125 m2, doi 10.26071/805a32b6-347b-49e0); answers of UiT, Bodil Bluhm and
Jannik Schnier on license and citation; DataCite IsDerivedFrom links for all source datasets + GBIF derived dataset; software
DOI; new Zenodo version.

## Pitfalls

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
