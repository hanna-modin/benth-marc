# OBIS and GBIF harvests

How to harvest, what was decided, and what to do at the next harvest. Logs, evidence and test results up to 2026-12-15:
`HARVEST_ARCHIVE.md` (search it, don't read it whole; parts are outdated). Pipeline state and next steps: `MIGRATION.md`.

## Current harvest (2026-12-18; compared with 2026-12-17; NOT yet in the final file)

- Started 01:05 local = 00:05 UTC, so GBIF (UTC) and OBIS (local) both date it 18 December. The harvest of 2026-12-17 started at 00:05 local
  and GBIF cites it as 16 December. Next time: start after 01:00 local in winter (00:00 UTC).
- GBIF: west 10.15468/dl.8ruzrq (676,835 records), east 10.15468/dl.956jpu (2,556,680); 3,103,567 after the filters, 992 datasets (73.5 min).
- OBIS: west 3,837,578, east 4,044,814 downloaded; 1,780,249 in `merged_OBIS.parquet`, 360 datasets (179 min).
- First harvest with the 28 marked rules, the 10 km coordinatePrecision limit and the exception *Stephanoscyphistoma* (its COL XR key 84MTR was
  looked up by the runner). Against 2026-12-17: OBIS +47,631 (precision), GBIF +9,393; the 16 OBIS and 33 GBIF datasets that vanished were all
  `remove` (lampreys, hagfish, chimaeras, sturgeons, salps). 11 new datasets, decided by the user 2026-12-17 (6 keep, 5 remove).
- `PREVIOUS_FILTERED_RECORDS` set to this harvest (accepted by the user 2026-12-18).
- Real run stopped at step 11 (38 new taxa). Trial run on a scratch copy with test values reached the end: open decisions in
  `Review_2026-12-18/open_decisions.xlsx`; state in `MIGRATION.md`.
- Previous harvest (2026-12-17: GBIF 10.15468/dl.f9zzrp and dl.wcdfh9, 3,094,174; OBIS 1,732,618): copies in `GBIF/harvest_2026-12-17/` and
  `OBIS/harvest_2026-12-17/`.
- Previous harvest (2026-12-12: GBIF 10.15468/dl.kkesqf and dl.sfad8q, 3,049,743; OBIS 1,700,662): copies in
  `GBIF/`, `OBIS/` and `Final/harvest_2026-12-12/`.
- Not left out at the harvest: chordates without a class (2026-12-17: GBIF 14,716, OBIS 8,043, e.g. Actinopterygii; Tunicata holds sea squirts
  too, so it must not be left out); step 13 removes them.
- 22 phyla: those of the May 2026 harvest plus Gastrotricha (WoRMS 2078) and, since 2027-01-02, Xenacoelomorpha (WoRMS 592916). GBIF also records without a phylum, in kept datasets.
- May 2026 harvest (2026-05-05, for comparison): GBIF 2,746,900 and OBIS 1,533,558 records; processed files in
  `GBIF/harvest_2026-05/` and `OBIS/harvest_2026-05/`; raw files in the user's local backup. Its two GBIF DOIs are
  10.15468/dd.a8vs9g and dd.qvy3m6 (both resolve); the README has them with a citation number stuck to the end (404).

## Decisions and how the scripts work

- GBIF taxonomy: COL XR (Catalogue of Life eXtended Release; user 2026-12-12), because the legacy Backbone is frozen since 2023.
  Keys are translated in `GBIF/gbif_taxon_keys_manual.xlsx` (built by `GBIF/gbif_taxon_keys.py`; 22 phyla).
- Taxa left out at both harvests (since 2026-12-16): the rules with `harvest` = x in `Filters/taxon_removals_manual.xlsx`, sheet
  `remove`: the ONLY list to edit. Every rule there is applied by the filter (step 13); mark only large groups, because a marked
  taxon comes back only with a new harvest. 28 marked now. OBIS matches the names (`Filters/harvest_exclusions.R`); for GBIF
  `gbif_taxon_keys.py` finds the COL XR key (run by the runner before step 1) and stops only on an uncertain match.
  Sheet `exceptions` = taxa inside a marked group that are downloaded anyway (Halacaridae, benthic Cyclopoida).
  Cyclopoida has no COL XR key: downloaded from GBIF, removed by the filter.
- With COL XR, every taxonomic predicate needs its OWN checklistKey, or it matches almost nothing. rgbif 3.8.5.1 does not
  send it, so `colxr_download()` in `GBIFharvest.R` adds it.
- Fossils (since 2026-12-27, first used at the next harvest): FOSSIL_SPECIMEN or FossilSpecimen, or the word "fossil" anywhere in `preparations`. On the
  harvests of 2026-12-18: all 14,478 of the old filter, and 58 (GBIF) + 4 (OBIS) more; two of them were in the final file (SOURCE_ERRORS OG-87).
- coordinatePrecision (degrees): positions coarser than 10 km are dropped, the same distance as for coordinateUncertaintyInMeters
  (`precise_enough()` in `Filters/harvest_exclusions.R`, both harvests; 2026-12-17). Before: 0.01 degrees (not intended, user), in OBIS
  compared as text. Takes effect at the next harvest: about +47,600 OBIS and +9,400 GBIF records (new filters on the saved downloads).
- Both scripts read the study area from `west.wkt` / `east.wkt` and write `harvest_filter_counts.csv` in their folder: records per dataset
  before and after each filter (2026-12-17). Known loss: Issungnak 1981-1982 (SOURCE_ERRORS OG-40; no exception for now, user 2026-12-17).
- E-mail addresses are removed from the dataset JSONs and the metadata cache when they are written (2026-12-17).
- occurrenceStatus can be PRESENT or DETECTED: both are accepted.
- AphiaIDs: `GBIF/gbif_aphiaid.py` takes the publisher's WoRMS id from scientificNameID, else looks up the publisher's own name in WoRMS
  (since 2026-12-20; same phylum only), else GBIF's accepted name. It replaced `gbifID_to_aphiaID.R` (wrong ids from homonyms).
- OBIS: `OBISharvest.R` uses its own `flatten_mof()`, because robis 2.11.3 fails on MoF without `level`, and keeps the raw
  download (`*_raw.rds`) until it finishes, so a failed run can continue.
- Dataset metadata comes from the EML (`GBIF/gbif_dataset_metadata.R`).

## How to run

Credentials GBIF_USER, GBIF_PWD and GBIF_EMAIL in `~/.Renviron`. From the repo root:
- `python GBIF/gbif_taxon_keys.py`, then `Rscript GBIF/GBIFharvest.R` (took about 1.5 h)
- `Rscript OBIS/OBISharvest.R` (took about 3.5 h)

They are independent and can run at the same time. Then `python run_pipeline.py --from 3` (kernel/PATH: CLAUDE.md).

## After a harvest

1. Read `GBIF/harvest_west.txt`, `harvest_east.txt`, the logs and both `harvest_filter_counts.csv` (sorted by what the coordinate and fossil
   filters removed); set `PREVIOUS_FILTERED_RECORDS` in `GBIFharvest.R` and `OBISharvest.R` to the new totals (a harvest below 80 % of
   them stops).
2. Before harvesting, copy the old processed files (also `mof_OBIS.parquet`, which was forgotten in 2026-12). Compare old and
   new: records per phylum and dataset, new and vanished datasets. Explain large changes.
3. Expect stops or review files for: new datasets (appended to `Datasets/datasets_GBIF_OBIS_manual.xlsx`, step 3 stops), publisher's names that WoRMS does not settle
   (`GBIF/publisher_names_manual.xlsx`, step 8), names without AphiaID
   (`GBIF/gbif_missing_aphiaID_manual.xlsx`), new AphiaIDs (steps 10-13), taxon filter and harvest exclusions against WoRMS (step 12), low-resolution and medusa datasets, gear
   strings, count/density, observedindividualcount, individuals-per-area, absences, country and land check (step 19), copy pairs (step 20).
4. Rerun `Filters/plankton_review.py` (screen only; removals are decision = remove in the dataset file).
5. WoRMS refresh of all ids (about 15 min; step 10 prints a note when it is needed): `--refresh` in `validate_nomenclature.r` (and `functional_groups.r`), then
   `Validate_nomenclature/worms_refresh_review.py`, look at the xlsx, then `Validate_nomenclature/worms_refresh_apply.py` (since 2026-12-20; commands at its top).
   Last done 2026-12-20.

## Open, for the next harvest

- Lancelets (Leptocardii) are no longer left out (user 2027-01-02) and come in: about 50 GBIF records, mostly Vannmiljø. Check that plankton samples with their larvae are removed.
- **New harvest: started 2027-01-02** (user; replaces the decision of 2026-12-31). Logs: `logs/harvest_2027-01-02/`. The files of the harvest of 2026-12-18 are in `GBIF/harvest_2026-12-18/` and `OBIS/harvest_2026-12-18/` (not in git). New in it, after a review of the harvests (live at GBIF and OBIS):
  - **GBIF finished 2027-01-02 19:18**: 3,218,330 records after the filters (3,103,567 before), 997 datasets (none gone); DOIs 10.15468/dl.79ztxq (west), 10.15468/dl.wcqrmh (east). 995 old record ids gone (925 of them INSDC Sequences, removed anyway), 115,758 new: 105,177 without a phylum
    (Vannmiljø 65,477), 331 Xenacoelomorpha, 50 lancelets, 10,200 others, mostly UiB collections (3,622), the Russian museum dbd8a5e8 (3,265) and Artsobservasjoner (1,744, removed dataset). Both measurement tables are in the download. Two new datasets: historical oyster records (GBIF d7ed5bac, 5 records; OBIS 16a8e1d0): keep, records flagged (user 2027-01-02, rows are in `Corrections/record_removals_manual.xlsx`); *Mesobiotus* water bears (0702d88b, 4): collected on land
    (lichen on a stone in a swamp, moss from soil; Tumanov 2026, doi 10.5852/ejt.2026.1131.3367): remove (user 2027-01-02). Lancelets: two *B. bermudae* (and their OBIS copies) and one *B. belcheri* removed (user; OG-115, OG-118).
    Step 8 in a test folder: stops on 66 new names, then runs through; also type `gbif` for "salix sp." (144 willow records of edb656a0, else the sea squirt genus *Salix*).
  - **OBIS finished 2027-01-02 19:35**: 1,783,577 records after the filters (1,780,249 before), 360 datasets. New ids for all records of some museum collections (NTNU, UiB, CAS and five small ones), so 123,644 old ids are gone; without these the changes are small. 181 Xenacoelomorpha; measurements 1,139,781 rows (1,139,771).
    Gone: 52076a40 (mackerel eggs, was removed). New: 1cb3bf76 (11 deep-sea isopods, Aleutian Trench 2022): keep (user 2027-01-02).
  - Xenacoelomorpha (WoRMS 592916, Backbone 7190138, COL XR 7NF2K) added to the phyla (user): acoels, *Xenoturbella*. Placozoa, Cycliophora, Platyctenida, Gnathostomulida: looked for, nothing relevant.
  - GBIF records without a phylum (OG-116) are requested in the datasets decided `keep` (elsewhere mostly bacteria); a new dataset gets them at the harvest after its decision. Step 8 finds their taxon from the publisher's id or name (`unplaced` in `GBIF/gbif_aphiaid.py`; `SAMPLE_WORDS`: samples of plants, algae and freshwater left out).
  - GBIF table ExtendedMeasurementOrFact is requested too and read by Recovery. rgbif 3.8.5.1 cannot convert such nested conditions, so the script builds them itself (`colxr_request`).
  - OBIS drops records whose name it cannot match: up to 7,698 not in our GBIF data (OG-117); left out of version 2 (user 2027-01-02).
  - In order: record counts of both downloads, duplicates, OBIS measurements (115 of 115 sampled records complete), groups left out (only 12 names that our data hold, 330 records north of 50 N, mostly Acari), names under plants or other phyla (a handful), search area (strips along straight LME edges, 0.06 % of the area, 1,869 OBIS records, mostly copepods and birds;
    step 21 draws the edges the same way, so they would not be assigned).
- State before this decision: checked 2026-12-27 with live counts. Growth since 2026-12-18: GBIF +10,731 (+7,783 in kept datasets), OBIS
  +2,113 before filters. Own changes since then: only the fossil filter. Details: `HARVEST_ARCHIVE.md`, end.
- OBIS MoF rows fell from 4.57 M (May) to 1.44 M: unexplained; needs the user's backup of the May `mof_OBIS.parquet`.
- `worms_refresh_apply.py` updates the nomenclature file only; changed functional groups of known taxa are still typed by hand.
- README (checked 2026-12-15, NOT done): document COL XR; line 21 still has the two May DOIs, replace with the new ones above.
- 61 duplicate rows in `GBIF/gbif_missing_aphiaID_manual.xlsx`.
