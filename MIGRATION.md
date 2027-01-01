# Shared notes: a-b-b and a-b-h

Loaded in EVERY chat of both repos (`@MIGRATION.md`): keep it below ~12 KB. Only the current state, decisions in force,
conventions, open items and pitfalls. a-b-b = `C:\Users\hamod4691\Code\arctic-benthic-biodiversity` (builds BENTH-MARC, owns
this file), a-b-h = `C:\Users\hamod4691\Code\arctic-benthic-hotspots`. Paths without a repo name are a-b-b paths.

- History, evidence, DOIs and test results: `MIGRATION_ARCHIVE.md`, `HARVEST_ARCHIVE.md`. SEARCH them (Grep), don't read them
  whole; parts are superseded: the code and the newest entry win.
- REPLACE the state below when it changes. Finished work: one line here at most, details at the end of the archive.

## Current state (2027-01-01)

BENTH-MARC v2 (branch `v2`) carries the cleaning that a-b-h did after the fact; all migration steps are built. AU and GINR
data must NOT be added to a-b-b.

- WHAT IS NEXT, the open questions for the user, the manuscript to-do and the release steps: `RELEASE.md` (a-b-b; read it before release work, keep it current; not loaded here).
- `Final/` = run of 2026-12-31, 22:56 (from step 9) on the harvests of 2026-12-18 (`HARVEST.md`): 2,605,162 records, 622 datasets, 77 columns. Every answer of the user is in it. Results: archive, "Questions 17-20 and the run of 22:56".
  Next: the CC BY version, then the texts (`RELEASE.md`). No new harvest before the release (user 2026-12-31).
- **IN PROGRESS (2027-01-01): decisions on the duplicate pairs, PANGAEA tables and haul areas: approved, tested, and in the code and the manual files (not committed, unless git says otherwise); NOT yet in the data: the run from step 9 is missing.** Read the last section of `MIGRATION_ARCHIVE.md` ("Pairs of shared_records_manual.xlsx gone through with the user") first. ASK the user before the real run from step 9. The CC BY version and the texts come after that run.
- Notes from before 2026-12-27: steps 19-23 are now 20-24. The wider fossil filter works from the next harvest.

## Decisions in force (user)

Dates and reasons: archive, "Moved from MIGRATION.md (2026-12-23)" and later entries.

- Gear: `gearCategory` from `Gear/gear_categories_manual.xlsx` (the source's only where the file has none); uncertain ones flagged,
  also a gear doubtful in one dataset only (step 17, `UNCERTAIN_GEAR_BY_DATASET`: "trawl" of CRITTERBASE Sirenko (c), CB-24); `dredge/sledge` is one category.
- Only marine records, lakes are not ok (user 2026-12-29): freshwater datasets and Gammarus lacustris removed.
- Taxa: metazoans only (Foraminifera removed, user 2026-12-25); subspecies keep their rank; `specificEpithet` at species rank and
  below only; species complexes -> genus. Phylum/class-only
  records (Arthropoda, Mollusca, Annelida, Cnidaria, Chordata, Tardigrada, Copepoda) only from accepted datasets. Parasites (user
  2026-12-27, "option 3"): removed when the adults live permanently in or on a living host and published sources call the group parasitic;
  also animals on pelagic hosts or floating objects. Kept: parasitic only when young, temporary feeders (fish leeches, Aegidae, all
  Pycnogonida), commensals on benthic hosts (Myzostomida), doubtful cases
  (snails Pyramidellidae, Eulimidae except Enteroxenos and Entocolax, Erebonasteridae, *Iselica*), free-living nematodes with an inherited WoRMS mark (*Rhabditis*; user 2026-12-31). Not by rule: Pasiphaeidae, Gennadas (functional groups follow WoRMS).
- Medusae: Scyphozoa/Cubozoa recorded mainly as medusae removed, polyp names kept. Medusa-dominated hydrozoan genera by ORIGINAL
  name (`Filters/hydroid_names_manual.xlsx`, step 17): medusa removed from plankton-type datasets and trawls.
- Absences removed with a log; biomass 0 is never an absence; colonial taxa with a zero in every record of a dataset kept; kept zeros flagged.
- `filledFromDocumentation` (user 2026-12-30; `documentation_entries.py`): "<document>: <columns>" for values or units from a dataset description or publication; such values are not flagged. Flags keep doubts, assumptions, corrections.
- DNV grabs (GBIF bed78790, OBIS e2c4a839; user 2026-12-30): gear and 0.1 m2 per grab from the dataset's own description (step 16, not flagged) (OG-96).
- Units: source biomass units kept; OBIS/GBIF copies win over CRITTERBASE for the unit; CRITTERBASE Gear-sheet area never used.
  CRITTERBASE quantities are written by step 6 (`CB/critterbase_quantities.py`, sheet `critterbase`; 2026-12-27), step 16 checks them.
  OBIS MoF rows without `level`: occurrence level with an occurrenceID, else event. areaSampled without unit kept, flagged (OG-69).
- Counts from densities (user 2026-12-30: count + area preferred over density): `COUNT_FROM_DENSITY` in step 16, eight datasets: `individualCount` = density x `areaSampled`; every product must be whole, else the step stops; density kept, not flagged.
- Catches per standard tow (DFO Quebec trawl surveys, OBIS ce3c5c7d, 57f47b43; user 2026-12-31): number and weight / area of the standard tow = `density` (ind/m2) and `biomass` (g/m2); count, area and trawl distance empty (`STANDARD_TOW`, step 16).
- Deduplication: the largest copy is kept and filled from the others (`filledFromDuplicate`); a copy with a non-commercial (NC) licence only when none has a freer one, and freer records are never filled from
  an NC dataset (user 2026-12-30, `Deduplicate/dataset_licenses.py`; CC0, CC BY and OGL count as equal); pairs matching < 90 % decided; a
  curator `keep` overrides. Stations: most records kept, paired one to one; contradicting and weakly supported undated stations
  stay until decided. Record stage (`Deduplicate/dedup_records.py`, 2026-12-27): only for pairs in its manual file
  (all decided 2027-01-01 but 24 without matching records left); a survey kept instead of a museum also takes in the jars of other museums; a density or biomass of a whole station is not copied to one of its grabs (`STATION_QUANTITIES`).
  Counts of museum lots (`PreservedSpecimen`) are never copied into survey records, flagged where there is a sampled area (`specimen_counts.py`). One record per specimen in NHMO Invertebrates (`SPECIMEN_PARTS`).
  Event stage (`Deduplicate/dedup_events.py`): the same sample more than once inside one dataset, decided per dataset; one stays. Runs LAST.
- PANGAEA compilations ("PANGAEA - Data from ..."; `Datasets/pangaea_tables.py`, 2027-01-01): dates of the stations from the tables' own datasets (step 14), the tables' own records kept (step 20) (PG-11). Van Gaever tables 777191-777196 = densities per 10 cm2; 803129 divided by 10 (`DENSITY_TOO_HIGH`, step 16) (PG-12).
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
- Wrong at the source (user 2026-12-31): positions of Sirenko (b) in minutes (`position_rules`, "minutes read as decimals", CB-25); depth 1 m of Chukchi Sea 1986 emptied (`NOT_A_DEPTH_BY_DATASET`, step 9, OG-105);
  102 counts of OBIS c80e637a that are densities emptied (`SURVEY_DENSITIES`, step 16, OG-104). Recorded depth range > 1,000 m from GEBCO: flagged (step 22), value kept.
- ArcOD collection 2006B1 = a filled-in table: removed everywhere (`TABLE_COLLECTIONS`, step 9, OG-109). Swept areas per haul of two Piepenburg surveys from the papers (`CB_AREA_PER_HAUL`, step 16, CB-26, CB-27).
- Dates (step 14): none later than the harvest (`harvest_date.py`); the publishers' GBIF dates come from the download (`verbatim.txt`), day-month order decided per dataset from all its records, not clear = year only (user 2026-12-31). 1 January without a time: kept, flagged, not Vannmiljø (OG-107). A range over several years: `year` = first year, flagged (step 14); a source year before 1700 or after this year:
  `eventDate` empty, flagged (step 24, OG-75).
- ArcOD plankton (P) and sea-ice (I) collections removed everywhere, also inside bundles (OG-68). Text "NA" emptied in
  `footprintWKT`, `eventRemarks`, `identificationQualifier` (step 9, OG-73). `basisOfRecord` as Darwin Core terms and
  `flagCategories` from `flaggedComment` (step 24).
- Two licence versions on Zenodo (user 2026-12-30): CC BY-NC with all datasets, CC BY with the freer ones only: `Final/cc_by_version.py` (NC records out before step 20, steps 20-24 again in `logs/cc_by_run/`). Brittle-star dataset OBIS c80e637a = CC BY 4.0, as on Zenodo (user 2026-12-31).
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
