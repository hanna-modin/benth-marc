# Shared notes: a-b-b and a-b-h

Loaded in EVERY chat of both repos (`@MIGRATION.md`): keep it below ~12 KB. Only the current state, decisions in force,
conventions, open items and pitfalls. a-b-b = `C:\Users\hamod4691\Code\arctic-benthic-biodiversity` (builds BENTH-MARC, owns
this file), a-b-h = `C:\Users\hamod4691\Code\arctic-benthic-hotspots`. Paths without a repo name are a-b-b paths.

- History, evidence, DOIs and test results: `MIGRATION_ARCHIVE.md`, `HARVEST_ARCHIVE.md`. SEARCH them (Grep), don't read them
  whole; parts are superseded: the code and the newest entry win.
- REPLACE the state below when it changes. Finished work: one line here at most, details at the end of the archive.

## Current state (2026-12-23)

BENTH-MARC v2 (branch `v2`) carries the cleaning that a-b-h did after the fact; all migration steps are built. AU and GINR
data must NOT be added to a-b-b. Committed up to 82f8ba7 (2026-12-23 21:06: the run below, workflow.xlsx Overview, a-b-h
references removed from code and manual files). NOT committed: the archive note on that sample run; the taxon-filter audit
(item 3: `Filters/taxon_filter_audit.py` + `_manual.xlsx`, 2 cells in `manuscript_figures.ipynb`, the draft). a70ef30 holds
`Manuscript/~WRL0005.tmp` (Word temp file, 10.6 MB; untracked since, `~*` in `.gitignore`): out in the history rewrite.

- `Final/` = full run of 2026-12-23 from step 3 on the harvests of 2026-12-18 (`HARVEST.md`; logs `logs/pipeline/2026-12-23_1824`):
  2,801,144 records, 641 datasets, 76 columns (`flagCategories` on every flagged record). Results: archive, end.

## Next

1. User looks over `Final/flag_categories_manual.xlsx` (36 rows, all decided_by claude).
2. `workflow.xlsx`: Sheet1 replaced by sheet `Overview` 2026-12-23 (phases and colours of the pipeline flowchart; user looks it
   over); steps 13 and 23 stops in Steps, Files, Assumptions; OG-75 in Assumptions. Records and minutes in Overview are from the
   run of 2026-12-23: update them after a release run (formulas do the rest). Flowchart phases or colours change: change
   Overview too. Edit cell by cell.
3. Manuscript revision: text in `Manuscript/data_paper_manuscript.ipynb`, figures and numbers in `Manuscript/manuscript_figures.ipynb`
   (run it first); every change for the editor in `Manuscript/manuscript_change_log.xlsx`. `BENTH-MARC_original_version.docx` = submitted
   version: never edit; the user moves the edits of `BENTH-MARC_edited.docx` by hand. To do: REMIND the user of the usage notes on
   `flaggedComment` + `flagCategories` (row 72); Methods on deduplication still describes the old rule (`Manuscript/draft_methods_deduplication.md`;
   reviewer reply numbers changed too); `Manuscript/draft_counts_density_biomass.md`; the rest: change log. Flowchart = Figure 2
   (`Manuscript/pipeline_flowchart.py`; update its boxes when steps change). Reviewer: false-inclusion/exclusion rates of the
   taxon filter (row 74): user does the blind audit `Filters/taxon_filter_audit_manual.xlsx` (471 taxa), then fills in
   `Manuscript/draft_reply_taxon_filter_rates.md`.
4. The open items below.

## Decisions in force (user)

Dates and reasons: archive, "Moved from MIGRATION.md (2026-12-23)" and later entries.

- Gear: `gearCategory` from `Gear/gear_categories_manual.xlsx` (the source's only where the file has none); uncertain ones flagged;
  `dredge/sledge` is one category.
- Taxa: metazoans only (Foraminifera removed, user 2026-12-25); subspecies keep their rank; `specificEpithet` at species rank and
  below only; species complexes -> genus. Phylum/class-only
  records (Arthropoda, Mollusca, Annelida, Cnidaria, Chordata, Tardigrada, Copepoda) only from accepted datasets. Parasites removed,
  also Piscicolidae; not by rule: Benthimermithidae, Mermithidae, Pasiphaeidae, Gennadas (functional groups follow WoRMS).
- Medusae: Scyphozoa/Cubozoa taxa recorded mainly as medusae removed, polyp names kept (*Stephanoscyphistoma*). Medusa-dominated
  hydrozoan genera by ORIGINAL name (`Filters/hydroid_names_manual.xlsx`): hydroid kept, medusa removed from plankton-type datasets
  and trawls, both = per dataset (step 17, which adds new names and stops).
- Absences removed with a log; biomass 0 is never an absence; colonial taxa with a zero in every record of a dataset kept; kept zeros flagged.
- Units: source biomass units kept (also in v2); OBIS/GBIF copies win over CRITTERBASE for the unit; CRITTERBASE Gear-sheet area
  never used. OBIS MoF rows without `level`: occurrence level with an occurrenceID, else event level. areaSampled without unit kept,
  flagged (Megabenthos Greenland, OG-69).
- Deduplication: the largest copy is kept and filled from the others (`filledFromDuplicate`); pairs matching < 90 % decided; a
  curator `keep` overrides. Stations: most records kept, paired one to one; contradicting and weakly supported undated stations
  stay until decided.
- Dataset table: the dataset's own DOI (OBIS datasets never GBIF's); no DOI is accepted; license as SPDX; PANGAEA licence = GBIF's
  value (PG-4). Per record: `datasetID` = DOI, else url; `license` = the stricter of record and dataset; `rightsHolder` = the
  record's, else the dataset's; `bibliographicCitation` = the dataset's.
- PANGAEA: six fossil-ostracod datasets removed (PG-6); depths below 20 % of `gebcoDepth` (GEBCO deeper than 20 m) kept and
  flagged in step 21 (PG-5).
- Depth: `verbatimDepth` = the publisher's own text only; never filled from GEBCO (GEBCO only checks and flags); 0 m standing for a
  missing depth emptied and flagged (RSMP); minimum = -maximum: both = maximum, flagged (step 9, OG-72).
- Positions: OGSL needs no land check. GBIF records with COUNTRY_COORDINATE_MISMATCH and a country outside the region: decided per
  record (step 13, `Filters/country_mismatch.py`; remove also removes OBIS copies at the same position; OG-23).
- Dates: a range over several years: `year` = first year, flagged (step 14); a source year before 1700 or after this year:
  `eventDate` empty, flagged (step 23, OG-75).
- ArcOD plankton (P) and sea-ice (I) collections removed everywhere, also inside bundles (OG-68). Text "NA" emptied in
  `footprintWKT`, `eventRemarks`, `identificationQualifier` (step 9, OG-73). `basisOfRecord` as Darwin Core terms and
  `flagCategories` from `flaggedComment` (step 23).
- One shared conda env for both repos. GEBCO 2026, study area only, `gebcoDepth` overwritten. The 2013 LME boundaries.

## Shared data conventions

- v2: `individualCount` = whole animals in the sample only; densities in `density` + `densityUnit` (`ind/m2`, `ind/m3`; empty and
  flagged without a known reference area); `areaSampled`/`volumeSampled_m3` = what was actually sampled, never a density's
  reference. AU and GINR already follow this. v1 (a-b-h until it runs on v2): densities stored as `individualCount` + the
  reference area in `areaSampled`/`areaSampledUnit`.
- `biomass` + `biomassUnit` (a unit without area = per sample) + `biomassType` (wet / dry / AFDM, empty = not stated).
- Depth: `minimumDepthInMeters`, `maximumDepthInMeters`, `verbatimDepth`.
- `flagged` + `flaggedComment`: always append with "; ", never overwrite. Never "; " inside one comment (user 2026-12-23: step 23
  splits there; text from a manual file or a source gets ", "); a new comment text needs a row in `Final/flag_categories_manual.xlsx`
  (auto when its words point to one category).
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
- Low-resolution file: keep / remove since 2026-12-22 (was accept / reject); a-b-h's code works, its texts say "not accepted".
- Suggested, not decided: a-b-h keeps its clean-up steps for AU/GINR and reads a-b-b's manual files (gear too).
- v2 final file has `flagCategories` (2026-12-23); flags that a-b-h adds later get none unless a-b-h runs `Final/flag_categories.py` again.

## Open items

User decides:
- Dataset metadata look-ups in `Final/datasets_metadata_manual.xlsx` (`MANUAL_LOOKUPS_2026-12-14.md`): licence conflicts first (9 + TUNU),
  then the 13 with only a paper's DOI and 5 CRITTERBASE user names. No DOI alone is accepted (user 2026-12-23).
- MAREANO RP-sledge: `biomassType` stays empty until the publisher confirms wet weight (user asks IMR; SOURCE_ERRORS OG-46).
- Deleted AphiaIDs (OG-76): "deleted" into `LSID_SKIP_STATUS` of `GBIF/gbif_aphiaid.py` (10 *Euchone* records back; rerun from
  step 8)? Blank names in the taxon filter check (WoRMS gives no valid_name): fall back to scientificname? Archive, 2026-12-25.
- Email to PAME (pame@pame.is) on the LME boundaries: permission, citation, which version.
- Old files (user 2026-12-23): after the v2 release delete `*/harvest_2026-05/` and `Zenodo upload_v1/` (check it against Zenodo v1 first);
  keep `OBIS/harvest_2026-12-12/` until the next harvest (a-b-h Recovery reads it). Three more not decided (archive).

To do or remember:
- Syomin multicorer tube area: ask Syomin / Dannheim / Piepenburg. Report `SOURCE_ERRORS.md` to the data holders.
- Recovery questions to IMR, BIOICE, ICES, RBINS (`troubleshoot.md`, "Review of Recovery").
- OGSL server answered 503 on 2026-12-21: the new download in `OGSL/OGSL.ipynb` was tested with local zips only; test it online.
- A later OGSL export may add the box cores of CRITTERBASE Archambault Beaufort 2009-2011: check for duplicates then (none in v1).
- A new CRITTERBASE export would bring back Vedenin 2015 and 2022 (no licence; removed by hand from `CB/original.xlsx`).

**Git history rewrite: LAST, when the manuscript and everything else are ready and committed, before the v2 release. Remind the
user then.** What goes out (Vedenin 2015/2022, Person emails, old GBIF password, old versions of these notes, the LME files unless
PAME agrees, old files with e-mail addresses, `Manuscript/~WRL0005.tmp`; the Zenodo v1 question) and the steps: archive, "Git history rewrite" and "Moved from
MIGRATION.md (2026-12-23)".

At release: the checklist in the archive ("Release checklist and old files"): README, glossary, manuscript, licence answers,
IsDerivedFrom links, software DOI, new Zenodo version.

## Pitfalls

- Files a user of the repo sees (code, notebooks, readme sheets, workflow.xlsx, README) never name a-b-h, arctic-benthic-hotspots
  or a-b-b (user 2026-12-23). So the code no longer says that a-b-h imports `Filters/taxon_rules.py` and
  `low_resolution_removals()` and keeps a copy of `station_definition.py` (keep the two identical): change these with a-b-h in mind.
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
