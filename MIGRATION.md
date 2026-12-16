# Shared notes: a-b-b and a-b-h

Loaded in EVERY chat of both repos (`@MIGRATION.md`), so keep it below ~12 KB. It holds only the current state, decisions
in force, conventions, open items and pitfalls. Repos: a-b-b = `C:\Users\hamod4691\Code\arctic-benthic-biodiversity`
(builds BENTH-MARC, owns this file), a-b-h = `C:\Users\hamod4691\Code\arctic-benthic-hotspots`. Paths without a repo
name are a-b-b paths.

**Rules for these notes (2026-12-15):**
- History, evidence and test results are in `MIGRATION_ARCHIVE.md` and `HARVEST_ARCHIVE.md` (complete copies of the
  notes up to 2026-12-15). SEARCH them (Grep) for a dataset, DOI or setting; don't read them whole. They contain outdated and
  superseded statements: the code and the newest entry win.
- REPLACE the state below when it changes; don't add a new "START HERE" on top. Finished work: one line here at most,
  details appended to the end of the archive file.

## Goal

BENTH-MARC v2 (branch `v2`) carries the cleaning that a-b-h did after the fact. AU and GINR data must NOT be added to
a-b-b. Harvests of 2026-12-12 (OBIS, GBIF with COL XR, Gastrotricha added): `HARVEST.md`.

## Current state (2026-12-15)

- Last real run: `--from 4`, 2026-12-15 17:30: final 2,792,551 records, 658 datasets, 75 columns, `benthmarcID` first and
  unique. Compared with the run of 12:05: every difference explained (archive, "Real run 2026-12-15 17:30").
- NOT committed, but run for real: Equinor pairs (SOURCE_ERRORS OG-13), `sieveFraction_um`, record-level `datasetID`, `license`,
  `rightsHolder`, `bibliographicCitation` (`Final/record_rights.py`), and the notebooks and review files of that run.
- All migration steps are built: low-resolution filter, taxon rules, absences, Recovery (replaced MoF), gear, dates,
  specificEpithet, record corrections, deduplication with filling, eventDate, dataset table.

## Next

1. Commit and push the code and the results of the run of 2026-12-15 17:30 (when the user asks).
   Then run `--from 15`: Recovery flags Vannmiljø counts of 1 (`COUNT_ONE_DOUBTS`) and MAREANO
   densities of 0.01 (`DENSITY_PLACEHOLDER_DOUBTS`); both tested on scratch 2026-12-16, not run.
   `CB/original.xlsx`: Vedenin 2015 and 2022 removed by hand 2026-12-16 (no licence; not a pipeline step); old versions are
   still in the public git history. A new CRITTERBASE export would bring them back.
2. `workflow.xlsx`: see "Workflow description".
3. Manuscript revision (review process): text in `Manuscript/data_paper_manuscript.ipynb`, figures and numbers in
   `Manuscript/manuscript_figures.ipynb` (split 2026-12-16; run it first, it writes `Figures/` and `manuscript_numbers.json`).
   Submitted version = `BENTH-MARC_original_version.docx`: never edit; Word Compare against it for the editor. The user moves the
   edits of `BENTH-MARC_edited.docx` by hand. To do: REMIND the user to tell readers in the usage notes to look at `flaggedComment`; Methods on deduplication describes the old rule; 56,102,941
   downloaded records is the May harvest; submitted gear 89.8 % was wrong (empty text counted); `draft_counts_density_biomass.md`. Change log for the editor: `Manuscript/manuscript_change_log.xlsx`.
4. The other open items below.

## Workflow description (plan agreed 2026-12-15, NOT started)

Goal: a new person can run the whole pipeline from `workflow.xlsx` alone. It is the one full description; README "Running
the pipeline" stays the short start guide and points to it. Keep the existing sheet and its layout, update its steps,
and add the new sheets:
- **Steps:** per step of `run_pipeline.py`: what it does, how to run it, input and output files, where it can stop and
  what to do then.
- **Files:** every input, manual, cache and output file: origin, who edits it, which steps use it.
- **Assumptions:** step, assumption, datasets, source/DOI, confidence, whether records are flagged.
- **Setup:** environment, accounts, downloads by hand.

How: work from the CODE (runner, notebooks, scripts, settings cells, manual files), step by step in runner order, saving
after each step. Use the archives only for the why and the DOIs. Extract code cells with a script; don't load notebook outputs.
Last check: every file a step reads or writes, and every setting that holds an assumption, is in the workbook. Back
up the xlsx first; it must be closed in Excel.

## Decisions in force (user)

- Gear: `gearCategory` from `Gear/gear_categories_manual.xlsx`; the source's category only where the file has none;
  uncertain categories flagged. `dredge/sledge` is one category.
- Subspecies keep their identified rank; `specificEpithet` is filled at species rank and below, empty above.
- Absences are removed with a log. Biomass 0 is never an absence (probably below weighing precision). Colonial taxa with a zero
  in every record of a dataset are kept. Kept zeros are flagged.
- Phylum/class-only records (Arthropoda, Mollusca, Annelida, Cnidaria, Chordata, Tardigrada, Copepoda) are kept only from
  accepted datasets. Fish leeches, Benthimermithidae, Mermithidae, Pasiphaeidae and Gennadas are not removed by rule
  (functional groups still follow WoRMS).
- Source biomass units are kept (conversion to a fixed list postponed). OBIS/GBIF copies win over CRITTERBASE for the unit.
  The CRITTERBASE Gear-sheet area is never used.
- OBIS MoF rows without `level`: occurrence level if they have an occurrenceID, else event level.
- Deduplication: the copy with the most records is kept and filled from the others (`filledFromDuplicate`); pairs matching
  < 90 % need a decision; a curator `keep` overrides. Stations: most records kept, paired one to one; contradicting and weakly
  supported undated stations stay until decided. `duplicateRecords`, `duplicateDatasets`, `Final/duplicates.parquet`.
- Dataset table: DOI = the dataset's own DOI, not a paper's; OBIS datasets never get the DOI GBIF mints; license as SPDX code.
- Per record: `datasetID` = the dataset's DOI, else its url; `license` = the stricter of record and dataset; `rightsHolder` =
  the record's, else the dataset's; `bibliographicCitation` = always the dataset's.
- `verbatimDepth` holds only the publisher's own text. OGSL positions need no land check.
- One shared conda env for both repos. GEBCO 2026, study area only, `gebcoDepth` overwritten.

## Shared data conventions

- Counts and densities, BENTH-MARC v2: `individualCount` = whole animals in the sample only; densities in `density` +
  `densityUnit` (`ind/m2`, `ind/m3`; empty for a few datasets without a known reference area, flagged);
  `areaSampled`/`volumeSampled_m3` = what was actually sampled, never a density's reference. AU and GINR already follow
  this. Old convention (v1, until a-b-h runs on v2): densities stored as `individualCount` + the reference area in
  `areaSampled`/`areaSampledUnit`.
- `biomass` + `biomassUnit` (a unit without area = per sample) + `biomassType` (wet / dry / AFDM, empty = not stated).
- Depth: `minimumDepthInMeters`, `maximumDepthInMeters`, `verbatimDepth`.
- `flagged` + `flaggedComment`: always append with "; ", never overwrite.
- Final names: `occurrenceID`, `acceptedNameUsage` and `verbatimIdentification` (renamed only at the end of
  `Final/final.ipynb`; earlier steps use acceptedScientificName / verbatimScientificName), `eventDate` (replaces the
  day and month columns), `benthmarcID` first, the other columns alphabetical.

## Manual files a-b-b owns and a-b-h reads

- `Filters/taxon_removals_manual.xlsx`: sheets `remove` (one rule per row), `keep_phyla`, `not_removed` (rules deleted
  by decision, with why). a-b-h step 2 reads it (`REMOVALS_PATH` via `BIODIVERSITY_FILTERS`).
- `Filters/low_resolution_manual.xlsx`: decision per dataset + `exceptions`; OGSL key `AmdBenthos`. Function
  `low_resolution_removals()` in `Filters/low_resolution_review.py`, imported by a-b-h step 2. Both repos stop while a dataset
  has no decision, or while the taxon file has a rule for one of these names.

## a-b-h aligned with the density convention (2026-12-09)

- a-b-h `Recovery/recovery.ipynb`, switch `QUANTITIES_RECOVERED_UPSTREAM`: with a `density` column in the input (v2), the
  count, biomass, sampled area and unit sections are skipped. A v1 input runs as before. a-b-h `Filters/absences.ipynb`
  treats `density` = 0 as a zero count.

## Consequences for a-b-h

- Moving to v2: column names must be updated (to-do in a-b-h's `CLAUDE.md`); derive startDayOfYear from `eventDate` for
  `station_definition.py`; group to species with genus + `specificEpithet`. All results change.
- a-b-h `Subspecies/subspecies.ipynb` overwrites `flaggedComment` instead of appending (bug to fix there).
- a-b-h `Filters/absences.ipynb` changed 2026-12-07: step 5 and later must be rerun.
- Suggested, not decided: a-b-h keeps its clean-up steps for AU/GINR and reads a-b-b's manual files (gear too).

## Open items

User decides:
- `Deduplicate/station_duplicates_manual.xlsx`: 88 stations, 39 dataset pairs (optional; undecided = kept). Then `--from 18`.
- Dataset metadata look-ups (licences, DOIs): `MANUAL_LOOKUPS_2026-12-14.md`, `Final/datasets_metadata_manual.xlsx`. Some CB
  rows have a paper's DOI in `DOI` (Charrier, Chikina, HLY1601 ROV/TRAWL, Vedenin 2020), against the rule above.
- areaSampled without unit: Falk 1976, Megabenthos Greenland. `PANGAEA_LICENSE_FROM` gbif or datacite (SOURCE_ERRORS PG-4).
- Flag categories (user: wait). Biomass unit conversion (postponed).
- OGSL box cores vs CRITTERBASE Archambault Beaufort 2009-2011: checked 2026-12-15, no duplicates in OGSL v1 (archive). A later
  OGSL export may add those stations: check again then (a stop in `OGSL.ipynb` is suggested).
- Syomin multicorer tube area: ask Syomin / Dannheim / Piepenburg.
- The old GBIF password is still in the public git history (password changed, so it is useless); rewriting history is optional.
- Delete `GBIF/gbifID_to_aphiaID.R` + `gbif_aphiaid_cache.csv` (retired)?
- Report the entries of `SOURCE_ERRORS.md` to the data holders.

Workflow improvements suggested: one new output file per step; records-per-dataset report against the previous release; runner
checks for open Excel files; R scripts delete an old `*_new.xlsx` when nothing is new.

At release: README (numbers, OGSL source sentence, harvest DOIs, GEBCO 2026 citation), glossary coverage %, manuscript (OGSL
now the public Darwin Core export, box cores, assumed 0.125 m2, doi 10.26071/805a32b6-347b-49e0; counts/density draft in
`Manuscript/draft_counts_density_biomass.md`); answers of UiT, Bodil Bluhm and Jannik Schnier on license and citation;
DataCite IsDerivedFrom links for all source datasets + GBIF derived dataset; software DOI; new Zenodo version.

## Pitfalls

- Several notebooks overwrite their input (LME, GEBCO, Geo, final; deduplicate writes into the absences output): don't rerun
  single cells. If deduplicate failed, restart from step 18; if a later step failed, from 19.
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
