# arctic-benthic-biodiversity (a-b-b): BENTH-MARC

Builds BENTH-MARC: one parquet file of georeferenced zoobenthic occurrence records in the Arctic LMEs
(`Final/merged_all_final.parquet`, 2,610,873 records in the run of 2027-01-02, 14:41; version 1 on Zenodo: 2,812,548) plus a dataset table, from OBIS, GBIF,
CRITTERBASE and OGSL. Published on Zenodo (https://doi.org/10.5281/zenodo.20782806); data paper in `Manuscript/`.
The sibling repo `C:\Users\hamod4691\Code\arctic-benthic-hotspots` (a-b-h) copies this file, adds two Greenland
datasets (AU, GINR), cleans it again and analyses hotspots. Its `CLAUDE.md` describes that pipeline;
what both repos share is in `MIGRATION.md` (imported below).

## Goal for the code (user, 2026-12-11)

Anyone who clones the GitHub repo must be able to rerun the whole pipeline, at intervals, with the NEWEST data from the
same sources (new GBIF/OBIS harvests, new CRITTERBASE/OGSL exports, newest GEBCO grid), not to reproduce one version
exactly. So: no absolute paths, a documented environment, scripted downloads where possible, written instructions
where not (CRITTERBASE portal; OGSL is downloaded by `OGSL/OGSL.ipynb`, the GEBCO grid of the study
area by `GEBCO/gebco_download.py` via OPeNDAP), and clear stops with review files where new datasets, names,
gear strings or count/density candidates need a curator's decision. API caches are in git (they only speed up reruns).

## Environment

- Python used here: `C:\Users\hamod4691\Code\arctic-benthic-hotspots\.conda\python.exe` (a-b-h's conda env; a-b-b's own
  `.conda/` was deleted 2026-12-17). User decision 2026-12-13: ONE shared env for a-b-b and a-b-h; a-b-b's `environment.yml` stays the
  definition of what a-b-b needs: a package a-b-b needs goes into `environment.yml` AND the shared env at the same time;
  compare the env's versions with `environment.yml` before a release. For others: `environment.yml` (env + kernel "benth-marc"), `install_R_packages.R`.
  R: `Rscript` (R 4.5.2). Notebooks and R scripts find the repo root themselves (the folder with `run_pipeline.py`;
  no absolute paths since 2026-12-11).
- Runner `run_pipeline.py` (24 steps, harvest to final; taxon filter check = step 12 (new 2026-12-16), GEBCO download = step 15 before Recovery, `Spatial_checks/` = step 19 (new 2026-12-27: later steps moved up by one, so step numbers 19-23 in older notes are now 20-24), GEBCO depth = step 22; default from step 3; `--list`, `--from`, `--to`; logs in
  `logs/pipeline/`). Here run with `BENTH_MARC_KERNEL=arctic-benthic-hotspots-conda` and the a-b-h .conda on PATH.
  First real runs 2026-12-11 (from the merge). README "Running the pipeline" = setup, inputs, review loop. Data files are gitignored;
  `*.xlsx` is in `.gitignore` too, but 19 manual xlsx files are tracked anyway. New ones (e.g.
  `Filters/low_resolution_manual.xlsx`) need `git add -f` if the user wants them in git.
- LME boundaries: not in git since 2026-12-17 (no license); `LME_boundaries_2014/lme_download.py` downloads and builds them, run by the runner before steps 6, 19 and 21 when missing.
- GSHHG coastline (land check): not in git; `Spatial_checks/coastline_download.py`, run by the runner before step 19 when missing.
- Geomorphology layers: not in git (license unclear); `Geo/geo_download.py` downloads ten layers (nine for the categories, `Abyss` for the manuscript map) and repairs `Shelf_Classification`, run by the runner before step 23 when missing.
- **User rule 2026-12-17: as automatic as possible.** A step adds new cases to its manual file itself, goes on when nothing is undecided, else stops
  with instructions (`review_stop.py`; the runner shows them; `warn()` for what does not stop, shown too, since 2026-12-25). New land positions need no decision since 2026-12-29 (rule in step 19).
- Since 2026-12-17 every step reads the previous step's file and saves its own once, at the end; rerun whole steps, not single cells. Shared column list
  of the sources: `source_columns.py`. After changing code: `python tests/sample_run.py` (15 min, writes only to `logs/sample_run/`), and
  `tests/compare_parquet.py old new` for changes that should not change the data. `Final/dataset_counts.py` (after step 24) writes
  `Final/records_per_dataset.xlsx`; at a release add the version with `--add-reference`.

## Current pipeline (from `workflow.xlsx`)

Harvest (`GBIF/GBIFharvest.R` (dataset metadata from the EML: `GBIF/gbif_dataset_metadata.R`, since 2026-12-14), `OBIS/OBISharvest.R`, AphiaID list + `east.wkt`/`west.wkt`, with MoF) →
`Datasets/datasets.ipynb` (`decision` = keep / remove per dataset (column `Keep` until 2026-12-22), `uncertain` = x, in `Datasets/datasets_GBIF_OBIS_manual.xlsx`; since 2026-12-17 new datasets are appended by `Datasets/dataset_decisions.py` and steps 3 and 9 stop while one is undecided) →
`GBIF.ipynb`, `OBIS.ipynb`, `CB.ipynb` (since 2026-12-27 also densities, areas, biomass units: `CB/critterbase_quantities.py`, stops on undecided rows of
sheet `critterbase` in `Recovery/count_density_manual.xlsx`), `OGSL.ipynb`, `GBIF/gbif_aphiaid.py` (AphiaIDs from the publisher's
scientificNameID, else the publisher's name in WoRMS (since 2026-12-20; unsettled names: stops on `GBIF/publisher_names_manual.xlsx`,
`GBIF/publisher_name_decisions.py`), else GBIF's accepted name; replaced `gbifID_to_aphiaID.R` 2026-12-12) → `All_data/merge_all.ipynb` (single records
removed or flagged: `Corrections/record_removals_manual.xlsx`, since 2026-12-20; misplaced rows of one table: `Corrections/misplaced_rows.py`, 2027-01-01; species named only in `dynamicProperties`: `Corrections/published_names.py`, 2027-01-02; end: position/depth/AphiaID corrections from `Corrections/record_corrections_manual.xlsx`) →
`Validate_nomenclature/validate_nomenclature.r` → `Functional_groups/functional_groups.r` (new ids -> `*_new.xlsx`, appended automatically; `--refresh` in both = all ids again + `Validate_nomenclature/worms_refresh_review.py` + `worms_refresh_apply.py` (2026-12-20: writes WoRMS's new names into the nomenclature file);
functional groups also write a `parasitic` column from WoRMS, 2026-12-13; since 2026-12-17 `Validate_nomenclature/taxa_decisions.py`,
run by the runner around steps 10-13, appends the new rows itself and decides what the rules settle: column `decision` = keep / remove replaced
`remove` in the nomenclature file; `decided_by` = auto rows are recomputed every run; step 11 stops on undecided taxa) →
`Filters/taxon_filter_check.py` (since 2026-12-16: compares the taxon filter with WoRMS functional groups,
environment, isExtinct, parasitism, and since 2027-01-02 groups inherited from a doubtful higher taxon (problem 7); removes nothing; stops on undecided rows of `Filters/taxon_filter_manual.xlsx`; tables in
`Filters/logs/taxon_filter_check.xlsx`; `Filters/taxon_removals_manual.xlsx` is also the list of the harvests: rules with `harvest` = x) →
`Filters/filters.ipynb` (taxonomy from the accepted taxon's own row, specificEpithet; writes
`Filters/merged_all_filtered.parquet`; the low-resolution + medusa filters moved to the gear step on 2026-12-18; plankton-type datasets: screen only,
`Filters/plankton_review.py` -> `Filters/plankton_manual.xlsx`, removals done as decision = remove in the dataset file, no step reads it) → `Date/date.ipynb` (since
2026-12-10, ported from a-b-h: fills year/day/month, dateSource; since 2027-01-01 no date after the harvest (`harvest_date.py`, also step 24) and station dates for the PANGAEA compilations (`Datasets/pangaea_tables.py`, also step 20) → `Date/merged_all_dated.parquet`) → `GEBCO/gebco_download.py` (since 2026-12-13: GEBCO grid of the study area, 49-90 N,
via OPeNDAP from CEDA when missing or of another release (`GEBCO_YEAR` in the script); before Recovery, which reads it) →
`Recovery/recovery.ipynb` (reads `Date/merged_all_dated.parquet` → `Recovery/merged_recovered.parquet`; replaced
`MoF/mof.ipynb`, now marked retired; since 2026-12-30 `COUNT_FROM_DENSITY` = counts from density x area where every product is whole; since 2026-12-31 `STANDARD_TOW` = trawl catches published per standard tow -> per m2; column
`filledFromDocumentation` (`documentation_entries.py`, also used by steps 14 and 20) = "<document>: <columns>" for values taken from a dataset description or publication: not flagged) → `Gear/gear.ipynb` (since 2026-12-10 right after Recovery: gearCategory,
uncertain-category flags, gear removals from `Gear/gear_categories_manual.xlsx`; gear doubtful in one dataset only: `UNCERTAIN_GEAR_BY_DATASET`; since 2026-12-18 also the low-resolution + medusa
filters (`Filters/low_resolution_manual.xlsx`, `Filters/medusa_manual.xlsx`, original name first: `Filters/hydroid_names_manual.xlsx`;
the reviews read `Gear/gear_review_input.parquet` with this run's gear) → `Gear/merged_all_gear.parquet`) →
`Filters/absences.ipynb` (→ `Filters/merged_all_no_absences.parquet`) → `Spatial_checks/spatial_checks.ipynb` (since 2026-12-27 its own step: GBIF and (since 2027-01-02) OBIS records whose country does not
fit their position (`country_mismatch.py`, `country_mismatch_manual.xlsx`; before: end of filters.ipynb) and positions on land (`land_positions.py`,
`unique_stations_manual.xlsx` = the marks made by hand until 2026-12-28; before: end of lme.ipynb); since 2026-12-29 a rule instead of a hand check of new
positions: > 2 km inland in both GEBCO and GSHHG = on land, exceptions `inland_positions_manual.xlsx` (`decision` keep / remove, stops while empty; no rows added);
→ `Spatial_checks/merged_all_positions_checked.parquet`) → `Deduplicate/deduplicate.ipynb` (since
2026-12-12: copies of one dataset (since 2026-12-13 found by a shared dataset title OR record-level `datasetName`, a new
column written by OBIS.ipynb/GBIF.ipynb; OBIS datasetTitle = the dataset list's title): matched per pair, joined into
groups, largest kept (since 2026-12-30 a non-commercial copy only when none has a freer licence: `Deduplicate/dataset_licenses.py`) and filled from the others (freer records never from a non-commercial dataset), `filledFromDuplicate`, `Deduplicate/dedup_fill.py`;
pairs matching < 90 % decided (keyed by the two copies; name-only pairs < 5 % = not a duplicate) in `Deduplicate/duplicate_pairs_manual.xlsx` (`copy_pairs_manual.xlsx` until 2026-12-22) (sheet `titles`: curator `keep` + `keep_why` overrides the largest copy, `kept_because`; sheet `extra_pairs`, since 2026-12-15: copies whose names differ, e.g. MAREANO OBIS/GBIF; its column `match` = "station totals" (2026-12-30): a row per grab against a row per station); then the station taxon-list stage (`Deduplicate/dedup_stations.py`, since 2026-12-15: station with the most records kept, records paired one to one, contradicting and weakly supported undated stations are kept until decided in `Deduplicate/station_duplicates_manual.xlsx`); then the record stage (`Deduplicate/dedup_records.py`, since 2026-12-27: single records shared by datasets with different titles, only for pairs decided `duplicate` in `Deduplicate/shared_records_manual.xlsx`; does not find pairs itself; settings in the script: `STATION_QUANTITIES`, `STATION_CODES`, `PRESENCE_COUNTS`, `SPECIMEN_PARTS`; counts of museum lots: `specimen_counts.py`); last the event stage (`Deduplicate/dedup_events.py`, since 2026-12-29): the same sample more than once INSIDE one dataset, decided per dataset in `Deduplicate/repeated_events_manual.xlsx` (stops on new ones); removed records are listed in column `duplicateRecords`, `Final/duplicates.parquet` and, per dataset, `duplicateDatasets` (`Final/duplicates.py`)) →
`LME_boundaries_2014/lme.ipynb` → `GEBCO/GEBCO.ipynb` (gebcoDepth from that grid; since 2026-12-13 OVERWRITES gebcoDepth;
the two GEBCO steps replaced `GEBCO/GEBCO_prep.ipynb`) → `Geo/geo.ipynb` → `Final/final.ipynb` (since 2026-12-23 also `flagCategories`:
`Final/flag_categories.py`, patterns in `Final/flag_categories_manual.xlsx`, stops on a new comment its words do not settle; warns on comments that records had in its last run and have no more:
`Final/flag_comments_disappeared.csv`, since 2026-12-25).

## New harvests (2026-12)

Everything about the new OBIS/GBIF harvests (decisions, GBIF taxonomy and occurrenceStatus changes, script changes,
after-harvest checks, taxonomy suggestions) is in `HARVEST.md`. Read it before working on the harvests; keep it current and short (history: `HARVEST_ARCHIVE.md`).

## Shared notes with a-b-h

What remains before the release of version 2, and the open questions for the user: `RELEASE.md` (not loaded here: read it before release work; keep it current).

The migration of a-b-h's clean-up into BENTH-MARC (state, decisions, pitfalls) and the
conventions both repos share:

@MIGRATION.md

## How the user wants work done

In the user's global `CLAUDE.md` (`~/.claude/CLAUDE.md`), section "How I want data work done".

Errors in the source data (CRITTERBASE, PANGAEA, OBIS, GBIF, OGSL, ...) and in publications: ALWAYS add an entry to
`SOURCE_ERRORS.md` in the same session as the error is found (records, error, evidence with DOI, what BENTH-MARC does,
status), so the user can report them to the data holders. Suspected errors go in too, marked `to check`.
