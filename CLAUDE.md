# arctic-benthic-biodiversity (a-b-b): BENTH-MARC

Builds BENTH-MARC: one parquet file of georeferenced zoobenthic occurrence records in the Arctic LMEs
(`Final/merged_all_final.parquet`, 2,812,548 records in the last run) plus a dataset table, from OBIS, GBIF,
CRITTERBASE and OGSL. Published on Zenodo (https://doi.org/10.5281/zenodo.20782806); data paper in `Manuscript/`.
The sibling repo `C:\Users\hamod4691\Code\arctic-benthic-hotspots` (a-b-h) copies this file, adds two Greenland
datasets (AU, GINR), cleans it again and analyses hotspots. Its `CLAUDE.md` describes that pipeline.

## Environment

- Python: `C:\Users\hamod4691\Code\arctic-benthic-hotspots\.conda\python.exe` (a-b-h's conda env; a-b-b has none of its own).
  R: `Rscript` (R 4.5.2). Notebooks `os.chdir` to the repo root.
- No pipeline runner yet: notebooks are run by hand in the order of `workflow.xlsx`. Data files are gitignored;
  `*.xlsx` is in `.gitignore` too, but 19 manual xlsx files are tracked anyway. New ones (e.g.
  `Filters/low_resolution_manual.xlsx`) need `git add -f` if the user wants them in git.
- Many notebooks overwrite the same file several times (MoF, Final), so rerunning one cell can apply a fix twice.

## Current pipeline (from `workflow.xlsx`)

Harvest (`GBIF/GBIFharvest.R`, `OBIS/OBISharvest.R`, AphiaID list + `east.wkt`/`west.wkt`, with MoF) →
`Datasets/datasets.ipynb` (keep/remove per dataset: `Datasets/datasets_GBIF_OBIS_manual.xlsx`) →
`GBIF.ipynb`, `OBIS.ipynb`, `CB.ipynb`, `OGSL.ipynb`, `gbifID_to_aphiaID.R` → `All_data/merge_all.ipynb` →
`Validate_nomenclature/validate_nomenclature.r` → `Functional_groups/functional_groups.r` →
`Filters/filters.ipynb` (writes `Filters/merged_all_filtered.parquet`, then, last cell, `Filters/merged_all_lowres.parquet`) →
`Recovery/recovery.ipynb` (reads `merged_all_lowres.parquet` → `Recovery/merged_recovered.parquet`; replaced
`MoF/mof.ipynb`, now marked retired) → `Filters/absences.ipynb` (→ `Filters/merged_all_no_absences.parquet`)
→ `Deduplicate/deduplicate.ipynb` → `Gear/gear.ipynb` →
`LME_boundaries_2014/lme.ipynb` → `GEBCO/GEBCO.ipynb` → `Geo/geo.ipynb` → `Final/final.ipynb`.

## Migration of a-b-h's clean-up into a-b-b (started 2026-12-07)

Goal: BENTH-MARC should already carry the cleaning that a-b-h now redoes after the fact. AU and GINR data must NOT
be added to a-b-b. Overview page (workflow of both repos, change list, new order, pitfalls, decisions):
https://claude.ai/artifact/X8sNZH3CGVNxwF4QR9ogP7 (artifact slug f40b68a9-1b54-4f4e-b9de-5223d249c56e).
Work is on branch **`low-resolution-filter`** (commits bf02479 = low-resolution filter, absences, taxon rules;
aa3dda7 = Recovery replaces MoF; don't commit unless asked).

### Rule: merge, don't swap

The a-b-h steps were written for data a-b-b had already processed, so they lack parts of the a-b-b steps they
"replace". Before an a-b-b step or cell is removed, list everything it does, port what the a-b-h step lacks, and
compare old vs new output on a scratch copy (explain every difference). Known gaps:
- `MoF/mof.ipynb` → `Recovery/recovery.ipynb`: done 2026-12-08 (see "Done: Recovery").
- `Gear/gear.ipynb` (891 strings, 54 removed, `Gear/gear_types_manual.xlsx`) → a-b-h
  `Gear_categories/gear_categories_manual.xlsx` (795 strings, built after a-b-b's removals, only 3 "remove records").
  Merge the files: every a-b-b string, the 54 removals as `remove records` = x. 'unknown'/'Ukjent metode' (set empty
  in deduplicate.ipynb) → Recovery's `EMPTY_GEAR`. Keep the original gear string in BENTH-MARC (a-b-h's gear step
  lower-cases it; match case-insensitively instead).
- `Filters/filters.ipynb`: done 2026-12-07 (see "Done: taxonomic filter rules").

### Decisions (user, 2026-12-07)

1. **Gear:** BENTH-MARC gets `gearCategory`; a-b-h's gear file becomes the one gear file in a-b-b.
2. **Subspecies/variety/forma:** keep `acceptedScientificName` and `taxonRank` at the identified rank (no lifting).
   Fill the existing DwC column `specificEpithet` from WoRMS for ALL records at species rank or below (infraspecific
   ranks: the parent species' epithet, via `parentNameUsageID` as in a-b-h `Subspecies/subspecies.ipynb`); replace
   source values that don't match the accepted name (log old values); empty above species rank (now 3.5% filled,
   and 2% of genus-rank records have one). a-b-h then groups to species with genus + specificEpithet.
3. **Low-resolution records:** see below (done).
4. **Absences:** removed in a-b-b, as in a-b-h, with a log (done, see below).
5. Defaults stated: work on a branch, test on scratch copies, one full rerun at the end; Zenodo only changes when the
   user publishes a new version.

Not yet decided (suggestions on the page): a-b-h keeps its clean-up steps for AU/GINR (run on all records, a no-op
check on BENTH-MARC); a-b-b owns the manual files and a-b-h reads them (+ AU/GINR rows); record IDs in
`final.ipynb` are row numbers in base 62 and change between versions → build from sourceDatabase + sourceID and keep
a v1→v2 lookup.

### Done: low-resolution filter (2026-12-07)

- Records whose `acceptedScientificName` is exactly Arthropoda, Mollusca, Annelida, Cnidaria, Chordata, Tardigrada
  (phylum) or Copepoda (class) are kept only from datasets the user accepted. Review file
  `Filters/low_resolution_manual.xlsx` (sheets `datasets`: decision accept/reject + `exceptions` + `note`, evidence,
  Claude's suggestion; `names`; `readme`). User decided all 164 datasets (100 accept, 64 reject, no exceptions).
- `Filters/low_resolution_review.py`: rebuilds/updates the review file from `Filters/merged_all_filtered.parquet`
  (keeps decisions by datasetKey, adds new datasets with empty decision) and holds `low_resolution_removals()`, the
  step used by both repos. The step raises while a dataset with such records has no decision. OGSL records are keyed
  `AmdBenthos` (the key `final.ipynb` gives them; per-cruise keys amd2007… before that), via `final_dataset_key()`.
- Wired in: last cell of `Filters/filters.ipynb` → `Filters/merged_all_lowres.parquet` +
  `Filters/low_resolution_removed_by_dataset.csv`; `MoF/mof.ipynb` reads `merged_all_lowres.parquet`. a-b-h step 2
  imports the function (rule 4) and stops if `taxon_removals_manual.xlsx` still has a rule for one of the names (the
  user deleted those 7 rows on 2026-12-07; `taxon_removals_manual_2.xlsx` in a-b-h still has them).
- Tested on scratch outputs only (not run for real): a-b-b removes 11,969 of 13,416 records; a-b-h keeps 509 of its
  2,006 (filter step total 4,030 removed instead of 4,539). a-b-h's BENTH-MARC copy lacks Arthropoda, Mollusca,
  Chordata (phylum) and Copepoda (class) records (removed by a-b-h `BENTH-MARC/benth-marc.ipynb`), so accepted ones
  of those only return with a new BENTH-MARC.
- `workflow.xlsx` updated (step 18) on 2026-12-07.

### Done: absences (decision 4, 2026-12-07)

- New step `Filters/absences.ipynb` (port of a-b-h's, same rules/thresholds; built from a script, papermill parameters
  cell for paths): `Recovery/merged_recovered.parquet` (was `MoF/merged_all_mof.parquet`) → `Filters/merged_all_no_absences.parquet`, which
  `Deduplicate/deduplicate.ipynb` now reads. The old zero → NaN cell is deleted from deduplicate; its gear cell got its
  own `path`. Deduplicate cells 2 and 8 still write back into their input file (old practice, to-do 8).
- Differences from a-b-h: steps 2/3 read the harvests (`OBIS/merged_OBIS.parquet`, `GBIF/merged_GBIF.parquet`:
  organismQuantity, individualCount, occurrenceStatus) instead of the APIs/verbatim. GBIF ABSENT is already left out in
  `GBIFharvest.R`. Table datasets without any count/biomass need a decision in `TABLE_DATASET_DECISIONS` (the step
  raises otherwise); user: remove the Greenlandic shelf Amphipoda dataset (GBIF 0491f582…, OBIS copy fd1d4384…). Kept
  zeros that are visible in the data get `flagged` = True + flaggedComment "zero count or biomass kept: recorded as
  present" (appended with "; "). Titles for the logs come from `Datasets/datasets_GBIF_OBIS.xlsx` (OBIS/GBIF titles
  are empty until deduplicate cell 2). `station_definition.py` copied unchanged from a-b-h into the a-b-b root.
- Scratch test (MoF rebuilt from the low-resolution output): 4,037,666 → 4,005,666 (32,000 removed: BOEM 16,240,
  POLARSTERN ARK-VIII/2 4,871, Amphipoda 8,344, Laptev Sea Piepenburg 1,050 empty cells, S. Beaufort 801, Chukchi
  1986 520, Equinor coral surveys 115, deep-sea megabenthos 25, Svalbard–Makarov 19, Kongsfjord Table 2 15); 3,897
  kept zero records flagged. Equinor (0 % cover) and Kongsfjord (0 ind./area) are new vs a-b-h. Old behaviour: 807
  count zeros → NaN, all records kept.
- Revised the same day (user decisions, after checking the taxon lists), applied in BOTH repos. Biomass 0 is never an
  absence, because it is probably below weighing precision: S. Beaufort 1971–75, Chukchi 1986 and Svalbard–Makarov
  are not tables (3/93, 1/38, 10/46 stations share a list; their smallest positive biomass is 0.01). Colonial taxa
  (`COLONIAL`: Claude's list by phylum/class/order/genus) with a zero in every record of the dataset are kept, e.g.
  BOEM "Bryozoa" (110). Colonial taxa with a non-zero value elsewhere in the dataset are still removed where zero: on
  POLARSTERN's 0/+/++/+++ scale, 0 is an absence. Flags: COLONIAL_COMMENT, ZERO_KEPT_COMMENT, BIOMASS_ZERO_COMMENT.
  Weight-type organismQuantity zeros are not zero signals. Revised scratch result: 30,549 removed (was 32,000);
  flags: 4,470 biomass 0, 166 colonial, 712 kept zero counts.
- Not run for real yet (needs the real lowres + MoF runs first). Equinor publishes each observation twice
  (%coverage and m²): a duplicate issue, not handled.

### Done: taxonomic filter rules (to-do 2, 2026-12-07)

- `Filters/taxon_removals_manual.xlsx` now lives in a-b-b (user: a-b-b owns, a-b-h reads it via
  `BIODIVERSITY_FILTERS`; a-b-h's copy deleted, still in a-b-h git; `taxon_removals_manual_2.xlsx` in a-b-h is an old
  untracked copy). Sheets `remove` (531 rules), `keep_phyla` (19), `not_removed` (35: rules deleted by decision, with why).
- `Filters/filters.ipynb`: cells 0–8 unchanged; the list cells 9–16 replaced by one rule cell (same logic as a-b-h's,
  first matching rule wins, checks for duplicate/unknown rules and low-resolution names) → `Filters/merged_all_filtered.parquet`
  + `Filters/filters_removed_by_rule.csv`. Functional groups stay in cell 6 (not in the rule log).
- The old a-b-b lists were not all in a-b-h's file: copepod orders Platycopioida, Canuelloida, Misophrioida added
  (check = x, match nothing); Paracratis minuta and Oligobrachia haakonmosbiensis NOT carried over (WoRMS: living
  marine benthic; in `not_removed`; the user had already deleted the Paracratis rule in a-b-h).
- User decisions: fish leeches (Piscicolidae), Benthimermithidae + Mermithidae, Pasiphaeidae + Gennadas are NOT
  removed (rules → `not_removed`). Pasiphaeidae marked macroplankton in WoRMS stay removed by the functional-group file
  (1,895 of 1,931 records; user: follow WoRMS).
- Functional-group files: identical on all 16,583 shared rows; a-b-h has 91 extra rows (72 AphiaIDs, AU/GINR only).
  The "114 rows disagree" noted earlier was wrong. No change needed; a-b-h keeps its superset file for now.
- Scratch test (cells 2–8 as is, then old lists vs new cell): old 110 removed, new 602 (all old ones + 492: e.g.
  Cyphocaris 100, Rhizocephala 91, freshwater ostracods 87, limno-terrestrial tardigrades 36, leeches 30,
  Myzostomida 24, Echinomermella 23). a-b-h scratch: 3,528 instead of 4,539 (−509 low-resolution, −501 decisions,
  −1 Paracratis), all explained. Neither repo rerun for real.

### Done: Recovery replaces MoF (to-do 3, 2026-12-08)

- New `Recovery/recovery.ipynb` (built from a script; papermill parameters cell; `ALLOW_UNDECIDED` only for scratch
  tests): a-b-h's Recovery + every rule of `MoF/mof.ipynb`, old MoF rules first in their old order (first fill wins,
  only empty values filled, every value logged with a `RECOVERY_SOURCES` row). Reads the harvest parquets instead of
  GBIF `occurrence.txt`. `Filters/absences.ipynb` now reads `Recovery/merged_recovered.parquet`; `workflow.xlsx`
  updated (column/step 19); `MoF/mof.ipynb` has a "retired" note (not deleted, pending the user).
- User decision 2026-12-08: Recovery runs BEFORE gear categories. Recovery fills `gear` (original case kept) and flags
  assumed gear sources, but assigns no `gearCategory`, does not flag uncertain categories and removes no records:
  that is the gear step's job (to-do 4). `Recovery/recovered_gear_strings.csv` lists the recovered strings: 133 of
  194 strings (208k of 304k records) are in a-b-b's `Gear/gear_types_manual.xlsx`, 188 in a-b-h's file.
- `EMPTY_GEAR` now also empties 'unknown' and 'Ukjent metode' (4,219 records; to-do 7 part done).
- Count/biomass from OBIS MoF only at `level` 0 (level 1 = event: e.g. "Total macrofaunal biomass" of the station).
- NEW MANUAL FILE `Recovery/observedindividualcount_manual.xlsx` (rebuilt by `Recovery/observedindividualcount_review.py`,
  keeps decisions): `observedindividualcount` in dynamicProperties is a count in some datasets and a density in others.
  22 datasets (11 OBIS/GBIF pairs, 21,588 records); only Young Sound (GBIF copy) decided (density, 1 m2, from a-b-h).
  THE STEP STOPS until the user decides the rest (count / density + reference area / leave empty). Untracked xlsx:
  needs `git add -f`.
- Old MoF bugs found and fixed (each listed in the notebook description): cell 8 discarded cell 7's 12,908
  observedindividualcount fills; density units written into areaSampledUnit (75,641 "Number per 100 square meter");
  GBIF biomass per 100 m2 labelled "g"; event-level totals taken as a taxon's count/biomass (497 + 40 records);
  first-row rule gave 181 records an abundance as biomass; ROV "square metre"/"m2" coverage read as individuals/m2
  (11); `Mass (kg)` regex never matched (and dataset 4a058eda's MoF lost decimal points: 115 kg for 11.5 kg, 623
  records); "unknown"/"undefined" sex/lifeStage filled; trawl distances "360 m" not read. Not ported:
  `SubSampleNumbers` (filled nothing; differs from the count in 479/749).
- Scratch test on `Filters/merged_all_filtered.parquet` (the input of the existing `MoF/merged_all_mof.parquet`; note
  that file was later modified in place by the old deduplicate cells: titles, zero counts → NaN, gear 'unknown'):
  every difference vs the old file explained by source. Gains: gear +304k, individualCount +249k, biomass +251k,
  areaSampled +286k (most from a-b-h's Recovery sources). Then absences on the result: 30,683 removed; 11,192 biomass
  zeros flagged (Recovery adds source zeros, as in a-b-h). Not run for real.

### Done: density columns (decision 6, user 2026-12-08; not committed)

- New columns `density` + `densityUnit` (`ind/m2`, `ind/m3`; values converted to per m2/m3). `individualCount` = whole
  counts in the sample only; `areaSampled`/`volumeSampled_m3` = area/volume actually sampled, never a density's
  reference. Replaces the v1 convention (density in individualCount, reference area in areaSampled).
- Recovery: `fill_quantity` kind "density"; new section "Densities already in the data" moves OGSL (`density_ind_m2`),
  CRITTERBASE `Abundance` and OBIS sampleSizeUnit "1000 m2" (dataset 837dff49…) and clears their reference areas;
  `SAMPLE_SIZE_REFERENCE`; new section "Count or density, by decision" (after the zero fill). Absences: density 0 is a
  zero count. Deduplicate (coverage priority) and final (check cells) include `density`. `column_data_types.xlsx`
  has both columns. Not yet: glossary.xlsx, README, manuscript, a-b-h.
- Fixed: CRITTERBASE `BiotaID` is not unique (249 IDs twice); Recovery and the review script now match on BiotaID +
  SubsetID (= sourceID + eventID). a-b-h Recovery still matches on BiotaID (bug, not fixed there).
- CRITTERBASE Abundance (user decision 2026-12-08, checked with the user against PANGAEA.877932 Renaud = counts of n
  pooled 0.1 m2 grabs / (n x 0.1 m2), and PANGAEA.967650 Kokorin = #/m2 with 3 replicate grabs per station,
  doi 10.1016/j.polar.2025.101211, while CRITTERBASE ReferenceArea = 0.1): Abundance is already per m2 → density =
  Abundance. ReferenceArea becomes areaSampled only where density × ReferenceArea gives whole animals for
  ≥ 90% of the group's values (WHOLE_* settings). Scratch: 46,938 of 164,746 get ReferenceArea, rest empty.
  The CRITTERBASE Gear-sheet area is NEVER used as areaSampled (user decision 2026-12-08: a sample can be several
  deployments); only SampledArea ("area actually sampled") and the whole-animal ReferenceArea. Scratch: 28,651
  non-Abundance records lose the gear area (MAREANO Grab 26,345, Beaufort lagoons 2,295, IceAGE 11); CB records with
  areaSampled 66,038 of 240,561. User decided: NO reference-area column, NO verbatimDensity columns.
- NEW MANUAL FILE `Recovery/count_density_manual.xlsx` (rebuilt by `Recovery/count_density_review.py`, keeps decisions;
  untracked xlsx → `git add -f`). Sheet `critterbase`: dataset × basis × ReferenceArea; empty decision = per m2;
  options per m2 / per reference area / leave empty; 16 groups flagged "check: per reference area?" (Chukchi
  Blanchard, MAREANO Grab, trawls with ReferenceArea 100/1000 m2, small grab sets with whole values) must be decided;
  `sumWetUnit` (empty = g/m2). Sheet `datasets`: dataset × Recovery source whose individualCount
  has decimals, from `Recovery/count_density_candidates.csv` (written by Recovery; the current copy comes from a
  scratch run on `Filters/merged_all_filtered.parquet`); all 12 need a decision. Recovery stops without them.
- User filled `count_density_manual.xlsx` (2026-12-08). Words used: critterbase `density` (= per m2), `count` on Count
  rows and `leave empty` on rows without Abundance/Count (no effect); Recovery accepts them. Rows with `note` = `flag`
  (all 16 CB check groups, all 12 datasets rows) → records get flagged = True + a flaggedComment naming the doubt
  (source "count or density flag (decision)"; comments say "curator's decision", user 2026-12-08); scratch: 119,510
  records (CB 113,135), now ~117,600 after DFO. DFO Quebec trawl surveys (both datasets): user changed to `count`, no
  flag: standardized counts stay in individualCount, the tow is already in samplingEffort from the source
  ("1 shrimp bottom-trawl/standardized tow (15 min)"/"(24 min)"). Units looked up and filled in the sheet (with `reference`): PANGAEA N. Atlantic 1 m2,
  Nematodes central Arctic 10 cm2, Kongsfjorden MoF 1 m2, PANGAEA.807423/807446 (Bergmann 2011) #/m**2. New Recovery
  rule (decision cell, after every fill): dynamicProperties SampleSize=% → individualCount emptied, value kept in
  flaggedComment "percentage in the source: X % (SampleSize=%)…", flagged (419 records, only dataset 1bcef367).
  CAISN: Goldsmit et al. 2014 (doi 10.3391/ai.2014.9.3.08): one core per sample; Churchill/Iqaluit/Deception Bay
  values are whole counts → decision `count`; Steensby Inlet (2012, not in the paper) only decimals (0.00001–9.69,
  possibly wet weight g) → new Recovery rule `NOT_COUNT_EVENTS`: emptied, value kept in flaggedComment, flagged.
  Density rows without referenceArea/referenceUnit (curator 2026-12-08: Deep-sea Meiobenthos, Barents Polarstern 1991)
  → value goes into density as given, densityUnit empty, flagged "density without a known reference area…". The three
  "#/m**2" rows got 1 m2. count_density_manual.xlsx is now fully decided (run passes without ALLOW_UNDECIDED for it).
- `observedindividualcount_review.py` got the "multiples" evidence (multiple_of, share_multiple_of); xlsx rebuilt
  (decisions kept).
- Scratch tests: new vs old Recovery explained (every density = old count / old area, except 201 OBIS multicorer records
  that now keep both a MoF count and a MoF density; CRITTERBASE areaSampled only from SampledArea or a whole-animal
  ReferenceArea). Backups of the notebook before the edits: none in the repo (git diff shows them).

### Resume here (state at end of session 2026-12-08)

- Open questions for the user: (a) decisions in `Recovery/observedindividualcount_manual.xlsx` (21 datasets; the OBIS
  copy 2f6e3dbd… of Young Sound should match the GBIF copy's 'density, 1 m2'); (b) delete `MoF/mof.ipynb` now or
  after the full rerun; (c) decisions in `Recovery/count_density_manual.xlsx` (16 CRITTERBASE groups + 12 datasets).
  (The Recovery work up to aa3dda7 is committed; the density work is not.)
- Next migration step: to-do 4 (gear). Inputs ready: `Recovery/recovered_gear_strings.csv` is produced by Recovery
  (scratch run only; rerun Recovery to get it). a-b-h's `Gear_categories/gear_categories_manual.xlsx` covers 188 of 194
  recovered strings. Port the uncertain-category flags (`GEAR_SUGGESTIONS`, `gear_flag_comment` in a-b-h Recovery) and
  the 'remove records' removal into the gear step, which runs after Recovery.
- Test scripts used for the old-vs-new comparison are kept in `Recovery/dev/` (`compare.py`: value-by-value diff by
  source label; `build_recovery.py`: builds the notebook — edit the notebook directly from now on, the builder is only
  a record). Scratch test: papermill with `-p DATA_PATH Filters/merged_all_filtered.parquet -p OUTPUT_PATH <scratch>
  -p RECOVERY_DIR <scratch> -p CACHE_DIR <scratch>/cache -p ALLOW_UNDECIDED True` (kernel
  `arctic-benthic-hotspots-conda`, ~8 min); seed the cache with a-b-h `Recovery/cache/pangaea_*.csv`.

### Still to do (ranked; see the page)

1. ~~Zeros/absences~~ (done). 2. ~~Taxonomic filter lists~~ (done). 3. → xlsx rules (keep cells 1–8; reconcile functional groups).
3. ~~Recovery merged with MoF~~ (done; observedindividualcount decisions pending). 4. Gear: merged manual file, corrections, categories (decision 1).
5. specificEpithet (decision 2). 6. Dates: move a-b-h `Date/date.ipynb` (no date step in a-b-b; year missing 2.9%).
7. Patches from a-b-h `BENTH-MARC/benth-marc.ipynb`: datasets 978670de-f762-11e1-a439-00145eb45e9a and
7dcacff1-4cea-4dc9-8606-064d4308c9c5 → remove in `datasets_GBIF_OBIS_manual.xlsx`; 7 freshwater/non-benthic gears
(570 records) → gear file; 'Ukjent metode' (4,000 records still in the final file) → empty.
8. One output file per step + a runner (like a-b-h `run_pipeline.py`); -999 handling at the start.
9. Shared `station_definition.py` (a-b-b owns, a-b-h imports). 10. Full rerun from the merge, new Zenodo version.

Proposed order: harvest → prepare per source → merge + dataset removals (incl. the five duplicate datasets now
removed in `final.ipynb`) → same dataset in OBIS and GBIF (title dedup) → names + specificEpithet → taxonomic
filters → low-resolution filter → gear strings → dates → Recovery (with MoF fills) → absences → station duplicates
(taxon-list dedup; needs dates, Recovery and absences first) → place (LME, land, depth, geomorphology) → final.

### Pitfalls to remember

- Moved a-b-h notebooks hard-code `ROOT`/`os.chdir` to a-b-h and a `BIODIVERSITY` path; fix per repo.
- Review each moved notebook for assumptions, e.g. a-b-h `Subspecies/subspecies.ipynb` overwrites flaggedComment
  ("changed taxonomic level") instead of appending with "; " (bug; don't copy it).
- At the Recovery stage a-b-b still has 4.05 M records (2.8 M at the end): consider LME/land removal before the API
  steps. API caches reflect today's OBIS/GBIF, not the 2026-05-05 harvest: name both dates, keep caches.
- Gear is part of the station key; recovered gear changes stations.
- Update `glossary.xlsx`, `column_data_types.xlsx`, `column_mapping.xlsx`, README numbers and the manuscript for new
  columns (gearCategory, dateSource) and the filled specificEpithet. Publish the absence and low-resolution logs.
- All a-b-h results change once it runs on the new BENTH-MARC.

## How the user wants work done

- Ask before reading or writing outside `C:\Users\hamod4691\Code` (exceptions: R library, Claude memory, scratchpad).
- Make every assumption explicit (source and confidence, flag records resting on assumptions); cite literature for
  gear/unit decisions; say plainly what could not be confirmed.
- Test on scratch copies; never overwrite pipeline data while testing. Don't commit unless asked. Keep all datasets
  unless the user decides otherwise; doubtful ones go into a review xlsx.
- Manual xlsx files are the user's: close-in-Excel matters (a step fails if the file is open); rebuild scripts must keep
  the user's decision/note columns.
