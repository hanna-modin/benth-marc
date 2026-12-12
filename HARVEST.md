# New OBIS and GBIF harvests (started 2026-12-12)

Everything about the new harvests: decisions, findings, script changes, how to run, what to check afterwards, and the
suggestions about GBIF's taxonomy. Keep it up to date in every session that works on the harvests. MIGRATION.md has a
pointer here.

## Goal and decisions (user)

- New harvests from OBIS and GBIF (2026-12-12), same phyla as the 2026-05-05 harvest **plus Gastrotricha** (WoRMS
  AphiaID 2078, GBIF Backbone key 22).
- The May raw downloads (`GBIF/east_data`, `GBIF/west_data`, `OBIS/occurrences_*.parquet`, `OBIS/mof_east/west.parquet`)
  and the processed May files are deleted from the repo; **the user has a local backup** of all of them (for the
  old-vs-new comparison). `OBIS/dataset_east.json` / `dataset_west.json` show as deleted in git: the OBIS harvest
  writes them again (the May versions are in git).
- GBIF credentials: the user changed the GBIF password (the old one is in the public git history). They are now in
  `C:\Users\hamod4691\.Renviron` (GBIF_USER, GBIF_PWD, GBIF_EMAIL; plain text file, no extension). Checked 2026-12-12:
  `Rscript` sees all three.
- Taxonomy: **COL XR for this harvest** (user decision 2026-12-12, after Claude's revised advice; see "Taxonomy:
  suggestions"). Steps: see "State and to-do". GBIFharvest.R is STILL set to the Backbone until step 2 is done.

## State and to-do (keep this list current)

Nothing committed yet; harvests NOT run. In order:
1. DONE (code, tested on the May data): new AphiaID step `GBIF/gbif_aphiaid.py` + merge_all name key (section "AphiaID
   step"). Paracratis minuta taken off merge_all cell 22 (user).
2. DONE (user OK 2026-12-12: Claude's recommendations filled in): keys translated: `GBIF/gbif_taxon_keys.py` -> `GBIF/gbif_taxon_keys_manual.xlsx`
   (493 keys; `--resuggest` rebuilds suggestions/review from the file without the ~10 min API run; curator columns
   decision / colxr_key_curator / note are kept). Result 2026-12-12:
   - All 21 phyla: exact matches, record counts N of 62 within 1 % (Gastrotricha B8V3M 2,063 = 2,063).
   - 74 of 472 exclusion keys flagged. 9 have NO SAFE SUGGESTION (COL XR match is a higher rank or another name;
     excluding it would drop far more): Stylommatophora -> Gastropoda, Leperditicopida -> Ostracoda, Siphonostomatoida
     -> Copepoda, Cyclopoida -> Cyclopida (suborder, half the records: Oithonidae sit directly under Podoplea),
     Ceratitida/Prolecanitida/Agoniatitida -> a family of the same name (fossils), Sphenodontia -> Sphenodontida, and
     Nuculana minima -> Nuculana MINUTA (a common Arctic benthic bivalve: must NOT be excluded). COL XR has no copepod
     orders and no Stylommatophora. Hand-checked equivalents put in as suggestions: Calanoida = superorder Gymnoplea
     7NF5Y (332,880 vs 341,980 records), Arguloida = class Branchiura V9X8L (138 vs 137).
   - Other flags are mostly harmless: species that are synonyms in COL XR (accepted key suggested, so records under
     both names are excluded: e.g. Oncaea borealis -> Triconia borealis 2,916 vs 8,388), fish orders reshuffled
     between excluded orders (Scorpaeniformes -> Perciformes), small count differences.
   - Every flagged taxon is ALSO removed downstream by `Filters/taxon_removals_manual.xlsx` (WoRMS-based; checked for
     the 17 problem names), so a dropped exclusion only makes the download a little bigger, it lets nothing through.
     Claude's recommendation: `drop` for the 7 without an equivalent (and Nuculana minima), accept the rest.
   Decisions in the file (user OK 2026-12-12): `drop` for the 9 rows without a suggestion (Sphenodontia,
   Stylommatophora, Ceratitida, Prolecanitida, Agoniatitida, Leperditicopida, Cyclopoida, Siphonostomatoida, Nuculana
   minima); all other rows use suggested_colxr_key. Result: 21 phylum keys, 445 unique exclusion keys.
3. DONE: GBIFharvest.R switched to COL XR (2026-12-12; backup scratchpad 669811773194 `backup/GBIFharvest_before_colxr.R`):
   - `GBIF_CHECKLIST <- COL_XR`. The Backbone vectors stay in the script as the source of the translation;
     `read_colxr_keys()` reads the COL XR keys from `GBIF/gbif_taxon_keys_manual.xlsx` (decision empty = suggestion,
     drop, key = colxr_key_curator) and STOPS on a Backbone key without a row, an unknown decision, or a kept row
     without a key.
   - !! FOUND IN THE TEST: with COL XR, a request-level checklistKey only sets the taxonomy of the OUTPUT columns. A
     TAXON_KEY (or phylumKey/classKey) predicate without its OWN checklistKey matches almost nothing: Calanus
     finmarchicus PFM4 + country SJ = 0 records (search API 11,245); Chordata CH2 in a box = 0; the full request = 2
     records (two Nemertea identified to phylum only). rgbif 3.8.5.1 does not send a predicate checklistKey. With
     `"checklistKey"` inside the predicate: 11,881 (incl. absences). Downloads (user's account) 0016276, 0016280,
     0016282-86, 0016289-94 (-261203113834103). New `colxr_download()`: rgbif builds the request (occ_download_prep),
     the script adds checklistKey to every taxonomic predicate (also inside the NOT) and posts it with crul;
     `request_harvest(wkt)` = the harvest predicates.
   - check_numeric_keys() replaced by `check_phylum_keys()`: every record's phylumKey must be one of the 21 requested
     COL XR phyla (COL XR keys can be purely numeric, e.g. Sipuncula "63", so a numeric test would not work).
   - Filter after the download: `not_excluded()` drops records with an excluded key in classKey, orderKey,
     familyKey, genusKey, speciesKey, taxonKey or acceptedTaxonKey (safety net; groups without a standard rank,
     e.g. Gymnoplea, are excluded by the request only).
   - TEST PASSED (2026-12-12, box 18-20 E 74-75 N): Chordata minus Aves 1,906 records = search API 20,719 - 18,813
     exactly (0016293); the full harvest request (DWCA + MoF; 0016294, DOI via occ_download_meta) 3,201 records, all
     DETECTED, all in the requested phyla (check_phylum_keys passes), 0 records with an excluded key, no calanoids;
     Copepoda left 66 (harpacticoids, Cyclopidae 20, Oithonidae 2, Caligidae 1: removed downstream by
     Filters/taxon_removals_manual.xlsx). 231 columns as in the earlier test (taxonKey ... speciesKey hold COL XR
     keys, e.g. Eucratea loricata 3BYGZ); MoF extension present.
   - Downstream: `acceptedTaxonKey` was Int64 in column_data_types.xlsx -> now `string` (COL XR keys are text);
     glossary.xlsx description + type updated (backups scratchpad `backup/`). gbif_aphiaid.py does not use keys.
4. rgbif update NOT needed (the script adds the predicate checklistKey itself and works with 3.8.5.1; with a newer
   rgbif it only overwrites the same value). Still to do: document COL XR + the predicate checklistKey in the README.
5. Run both harvests (GBIF with the user's account; OBIS). Copy the processed May files aside first if not done.
6. Pipeline rerun: expect review stops (new datasets, new AphiaIDs incl. gastrotrichs, the 4 undecided names of the
   manual missing-aphiaID file, gear strings, ...; see "After the harvest").
7. SUGGESTED, not decided: refresh valid_AphiaID / valid_name of `Validate_nomenclature/validated_nomenclature_manual.xlsx`
   from WoRMS during this rerun (WoRMS renames: OBIS and GBIF would otherwise disagree; see "AphiaID step").
8. Later / open: commit (when the user asks); delete the retired `GBIF/gbifID_to_aphiaID.R` + `gbif_aphiaid_cache.csv`
   (user decides); correct May DOIs in the README; README/manuscript at release.

## May 2026 harvest (reference)

- Date 2026-05-05. GBIF filtered records (east + west, after the script's filters): **2,746,900** (`merged_GBIF.parquet`;
  all occurrenceStatus PRESENT). Raw GBIF downloads 96 GB unzipped (east 75 GB, west 21 GB).
- The two GBIF download DOIs in README line 21 (10.15468/dd.a8vs9g26, 10.15468/dd.qvy3m627) return 404 at doi.org and
  DataCite: probably mistyped. Find the right ones in the user's GBIF download history; fix the README at release.
- GBIF requests then: no checklistKey (= legacy Backbone), 20 phylum keys, polygon, hasCoordinate, DWCA + MoF extension.

## Findings (2026-12-12)

Checked on two public GBIF downloads (0013010-261203113834103, made 2026-12-10 without checklistKey;
0016113-261203113834103, with COL XR) and with the GBIF occurrence search API. Sources: GBIF techdocs "API downloads"
(https://techdocs.gbif.org/en/data-use/api-downloads); GBIF data blog 2026-06-23
(https://data-blog.gbif.org/post/catalogue-of-life-taxonomic-backbone/) and 2026-10-14
(https://data-blog.gbif.org/post/sql-downloads-col-xr/); rgbif NEWS 3.9.0 (https://github.com/ropensci/rgbif).

1. **occurrenceStatus changed.** DwC-A `occurrence.txt` now has `DETECTED` (was `PRESENT`) and `NOT_DETECTED` (was
   `ABSENT`), with either taxonomy; the occurrence API too. The old filter `occurrenceStatus == "PRESENT"` would have
   dropped EVERY record without an error. As a download/search filter the API treats PRESENT, DETECTED and present
   alike (same counts).
2. **Two taxonomies.** Since June 2026 GBIF classifies every occurrence against the legacy GBIF Backbone (checklist
   `d7dddbf4-2cf0-4f39-9b2a-bb099caae36c`, numeric keys, frozen since 2023, kept "for backwards compatibility") and the
   Catalogue of Life eXtended Release (COL XR, `7ddf754f-d193-4cc9-b351-99906754a03b`, alphanumeric keys). The
   download's `checklistKey` decides both the taxonomic filter (taxonKey predicate) and the output columns (taxonKey,
   acceptedTaxonKey, kingdomKey ... speciesKey, scientificName, acceptedScientificName): no checklistKey -> numeric keys
   (e.g. phylumKey 54); COL XR -> e.g. taxonKey `66RHC`, phylumKey `RT`. A download holds one taxonomy only.
   Checked: both test downloads have the same 231 columns with one set of taxonomy keys; nothing from the other
   taxonomy. Both classifications are visible per record only in the occurrence API (`classifications` block). To have
   both: two downloads (double size), or an SQL download (the GBIF blog mentions an `occurrence.gbif_classification`
   field with the Backbone next to COL XR; not tested), or look up the other taxonomy afterwards per name. The
   publisher's own name (verbatim scientificName, scientificNameID) is in every download, independent of the taxonomy.
3. **rgbif.** Installed: 3.8.5.1 (`checklistKey` argument, default NULL = API default = Backbone). rgbif 3.9.0 (CRAN
   2026-10-05) makes COL XR the default for occ_download(), occ_search(), name_backbone(); deprecates name_usage(),
   name_lookup(), name_suggest() (Backbone only); adds gbif_to_col() (Backbone key -> COL XR key); detects numeric keys in
   predicates and then adds the Backbone checklist to the predicate with a warning. Updating rgbif without setting the
   checklist would have broken the harvest (exclusion lists) and gbifID_to_aphiaID.R (as.integer of "Q2M4" = NA).
4. **Backbone vs COL XR, records north of 62 N** (occurrence search, no polygon, before the script's filters; script
   scratchpad 669811773194 `cmp_checklists.py`, output `cmp_checklists.json`):

   | Phylum | Backbone | COL XR | Difference |
   |---|---:|---:|---:|
   | Annelida | 1,302,507 | 1,307,071 | +4,564 |
   | Mollusca | 789,150 | 789,494 | +344 |
   | Arthropoda | 10,200,058 | 10,217,589 | +17,531 |
   | Echinodermata | 186,078 | 186,240 | +162 |
   | Cnidaria | 25,541,906 | 23,593,249 | -1,948,657 |
   | Porifera | 125,016 | 124,836 | -180 |
   | Sipuncula | 50,258 | 52,816 | +2,558 |
   | Bryozoa | 40,599 | 40,441 | -158 |
   | Brachiopoda | 18,411 | 18,529 | +118 |
   | Platyhelminthes | 23,523 | 24,559 | +1,036 |
   | Hemichordata | 3,072 | 3,159 | +87 |
   | Nematoda, Nemertea, Priapulida, Phoronida | | | < +50 |
   | Tardigrada, Kinorhyncha, Loricifera, Entoprocta, Gastrotricha | | | 0 |

   The Cnidaria difference is the petroleum dataset below (its taxa placed elsewhere in COL XR). Conclusion: the
   Backbone loses well under 1 % for our phyla today; the gap grows as names are added after 2023.
5. **Absences dominate the download.** North of 62 N, 25.7 M of 38.4 M records of our phyla (without Chordata) are
   NOT_DETECTED. 34.6 M of them are in one dataset: "Visuelle undersøkelser - petroleumsvirksomhet" (GBIF
   b6b4502f-ffc8-4048-a91b-af502288faa8, Norwegian Environment Agency, doi 10.15468/9evqzx; 34,665,023 records, 61,939
   detected; mostly 2016-2026; already in `Datasets/datasets_GBIF_OBIS_manual.xlsx`). This is why the May downloads
   were 96 GB: the script dropped these records only after downloading.
6. **Excluded taxa dominate too.** North of 62 N, 44.3 M of the 50.2 M PRESENT records of our phyla are in the 40
   classes GBIFharvest.R excludes (Aves 33.9 M via Chordata, Insecta 8.5 M, Mammalia 1.2 M, Arachnida 0.3 M,
   Collembola 0.15 M). They were downloaded and dropped afterwards. A download request can exclude them: predicates
   have a `not` type, and a taxonKey predicate matches every record below the taxon.
7. **DwC-A columns:** `projectId` -> `projectID`; new column `environments`. Neither is used downstream (checked code,
   column_mapping.xlsx, column_data_types.xlsx, glossary.xlsx).
8. **OBIS is not affected** by the GBIF changes (robis occurrence() by WoRMS phylum AphiaIDs). All 20 OBIS AphiaIDs
   checked against WoRMS 2026-12-12: accepted phyla (2078 = Gastrotricha).

## Changes made (2026-12-12, NOT committed)

`GBIF/GBIFharvest.R`:
- `taxon_keys` + 22 (Gastrotricha); each key commented with its phylum name (checked against the GBIF API).
- `GBIF_CHECKLIST <- LEGACY_BACKBONE`, passed as `checklistKey` to both occ_download() calls (works with rgbif 3.8.5.1
  and 3.9). `check_download()` stops if a download used another checklist; `check_numeric_keys()` stops if taxonKey /
  acceptedTaxonKey / phylumKey hold non-numeric keys.
- `pred("occurrenceStatus", "PRESENT")` in both requests (GBIF leaves the absences out; ~2/3 smaller downloads).
- `pred_not(pred_in("taxonKey", exclude_keys))` in both requests: the 472 exclusion keys (classes, orders, families,
  genera, species) are left out by GBIF; the exclusion lists moved above the requests; the filter after the download
  still applies them (safety net). With the status filter, the downloads should be roughly a tenth of the May size.
  GBIF's validate endpoint does not check predicate downloads ("not implemented"), so it was TESTED with a real
  download (user's account, 2026-12-12, key 0016211-261203113834103, DOI 10.15468/dl.6eyv83): polygon 18-20 E,
  74-75 N, Chordata (44), hasCoordinate, occurrenceStatus PRESENT, NOT taxonKey in (212 Aves, 359 Mammalia), Backbone
  checklist, DWCA + MoF. Expected from the search API 20,719 - 18,813 - 492 = 1,414; got exactly 1,414 records:
  Ascidiacea 112, Elasmobranchii 53, no class 1,249 (fish have no class in the Backbone), no Aves/Mammalia; all
  DETECTED; phylumKey numeric (44). GBIF stored the status predicate as DETECTED. Prepared in under 2 minutes.
- `STATUS_KEEP` PRESENT/DETECTED, `STATUS_DROP` ABSENT/NOT_DETECTED; any other value stops (a new vocabulary must be
  looked at, not dropped). Value counts printed.
- Stops if the filtered total is < `MIN_SHARE_OF_PREVIOUS` (0.8) x `PREVIOUS_FILTERED_RECORDS` (2,746,900 = May);
  update the number after each accepted harvest.
- Both downloads are requested first, then waited for (GBIF prepares them in parallel). `harvest_west.txt` /
  `harvest_east.txt` record download key, DOI, records in the download, checklist, rgbif version, date.
- Bugs fixed: the east chunk loop read the header line as a data row (skip 0, header FALSE), and fread stopped with
  an error after the last chunk (now breaks after a short chunk).
- Test (scratch, filter part only, on download 0013010 copied as west and east, chunk size 5,000): east (chunked) =
  west (one read) = 15,732 records, no duplicate gbifIDs; the COL XR download stops at check_numeric_keys; an unknown
  status stops. occ_download_prep() shows the intended request (TAXON_KEY in, HAS_COORDINATE, OCCURRENCE_STATUS
  PRESENT, checklistKey Backbone). The downloads themselves are not tested (need the account).

Elsewhere:
- `OBIS/OBISharvest.R`: `aphia_ids` + 2078.
- `Filters/taxon_removals_manual.xlsx` sheet `keep_phyla` + Gastrotricha (backup scratchpad 669811773194
  `backup/taxon_removals_manual_before_gastrotricha.xlsx`). a-b-h reads this file too: it keeps gastrotrichs as well.
- `Filters/absences.ipynb`: `ABSENT_STATUS` + not_detected / notdetected (reads the GBIF harvest's status).
- `OGSL/OGSL.ipynb`: accepts occurrenceStatus detected.

## AphiaID step (new, 2026-12-12; NOT committed; tested on the May data)

`GBIF/gbif_aphiaid.py` replaces `GBIF/gbifID_to_aphiaID.R` (runner step 8; the R script and its key cache
`GBIF/gbif_aphiaid_cache.csv` are no longer used: kept until the user decides to delete them). Independent of GBIF's
taxonomy: it uses only what every downloaded record holds. Per record:
1. **Publisher's WoRMS id** from `scientificNameID` (LSID or marinespecies.org URL; read from `GBIF/merged_GBIF.parquet`
   by gbifID = sourceID) -> its valid_AphiaID. Not used when the id's own status or the status of the record it points
   to is junior homonym, unreplaced junior homonym, quarantined, misapplication, nomen nudum, unavailable name, or the
   id is not in WoRMS (`LSID_SKIP_STATUS`; e.g. Themisto Goodsir 1842, a junior homonym, resolved to Siriella).
2. Else **GBIF's accepted name without author** (GBIF name parser; varieties/forms also with the marker as WoRMS
   writes them, "spec"/"sp." dropped) matched exactly in WoRMS with the homonym-safe rule (accepted in the record's
   phylum first, as in the R script since 2026-12-12); if no exact record: WoRMS taxamatch, used only in the same phylum
   and only for match types exact / exact_subgenus / near_1, or phonetic / near_2 when the genus is identical and the
   epithet differs by <= 2 letters (`TAXAMATCH_ACCEPT`, `TAXAMATCH_SAME_GENUS`). `LSID_FIRST = True` (publisher first).
3. Outputs: `aphiaID` in `GBIF/gbif_final.parquet` (in place, as before); `GBIF/gbif_aphiaid_log.csv` (per name/id:
   source, both routes, rule) and `GBIF/gbif_aphiaid_conflicts.csv` (routes disagree). Caches in git:
   `GBIF/name_parser_cache.csv`, `GBIF/worms_name_cache.csv` (misses retried after 30 days),
   `GBIF/worms_aphiaid_cache.csv`; seeded from the May test (17,473 names, 15,007 name/phylum pairs, 8,395 ids).
   First run ~25 min uncached, reruns a few minutes. Also parses the names of `GBIF/gbif_missing_aphiaID_manual.xlsx`.

Test on the May GBIF data (2,746,900 records; clone scratchpad 850089635808; scripts/outputs scratchpad 669811773194
`aphia_test/`, `compare_aphia.py`), vs the current method (key cache, homonym-fixed):
- 43.7 % of records carry a WoRMS id in scientificNameID (7,899 ids). Source of the new aphiaID: name 1,515,674,
  scientificNameID 1,199,330, none 31,896 (4,407 names; current method: 37,017 empty).
- Same aphiaID 2,671,720 (97.3 %). Different 37,617: WoRMS renames since June 27,396 (Thyasira obsoleta -> Thyasirella
  obsoleta 10,460, Parathyasira equalis -> Rhombaxinus equalis 9,270, Parathyasira dunbari -> Cryothyas dunbari 1,258,
  Thyasira succisa -> Odontothyas succisa 351; the "41 WoRMS renames" of the homonym check); finer 8,851 (publisher ids
  GBIF could not place: Chordata -> Appendicularia 2,336, Clitellata -> Oligochaeta 1,591, Maldanidae -> Euclymeninae
  1,090, Isopoda -> Asellota 966); coarser 1,357 (publisher id at a higher rank, often where GBIF fuzzy-matched a
  similar finer name: Echinidea vs Echinidae 126, Lysianassoidea vs Lysianassidae 492; Hippolyte vs Caridea 281).
  Limopsis minuta: WoRMS has no such name; old cache said L. angusta, new = publisher id Paracratis minuta (3,440).
- New fills 5,667 (subgenus names via taxamatch: Aceroides (Aceroides) latipes 1,018, Leucon (Leucon) nathorsti 265;
  varieties/forms via the marker: Paragorgia arborea var. pacifica 446, Primnoa pacifica var. willeyi 177; spellings:
  Gnathia oxyurea -> oxyuraea 406). New leaves empty 546: fossil genera not in WoRMS (Camptonectes 143, Grammatodon 92,
  Trigonia, Inoceramus, Rhynchonella, Pentacrinites) and old fuzzy errors (Cytherissa genus -> C. lacustris 79,
  Limopsis minuta -> L. angusta 51): they go to the manual file (fossils are remove = x there).
- Records where publisher id and name differ: 10,658 (241 combinations), publisher id used.

**Consequence: nomenclature refresh.** The new step gives today's valid AphiaIDs (WoRMS renames), while OBIS records
get theirs from `Validate_nomenclature/validated_nomenclature_manual.xlsx`, which still holds the valid ids of the
June lookup (e.g. Thyasira obsoleta). Until that file is refreshed, the same taxon can end up under two accepted ids.
SUGGESTED: refresh valid_AphiaID / valid_name of the whole nomenclature file from WoRMS during this rerun (review file
of the changes), before functional groups.

`All_data/merge_all.ipynb` (manual missing-aphiaID file): key changed from acceptedTaxonKey (changes with the taxonomy)
to name without author + phylum (`name_key`, canonical names from `GBIF/name_parser_cache.csv`). Bug fixed at the same
time (cell 15): the manual file's flagged/flaggedComment REPLACED existing flags and comments of every record with that
key, and its aphiaID was merged into non-GBIF records with the same key; now only GBIF records, existing flags kept,
comments appended. Backup scratchpad 669811773194 `backup/merge_all_before_namekey.ipynb`.
Clone test of runner steps 8-9 with the new code (2026-12-12): passed. merged_all vs the clone's previous one: GBIF
aphiaID differs in 44,984 records (new step + 74 records where the manual file overrides the automatic id); 154 GBIF
records without aphiaID = 4 names without a decision in the manual file (they would stop step 12); flags +507 = the
OG-20 Jivaluk correction (newer corrections file copied in), so no flags lost; Limopsis minuta 3,440 records REMOVED
because merge_all cell 22 (old hard-coded list of AphiaIDs to remove, now 432) held 1765892 Paracratis minuta, which
these records now get (old cache: Limopsis angusta). User 2026-12-12: take 1765892 off the list (as in the taxon filters,
sheet not_removed: living marine bivalve). Checked the rest of the list against the new aphiaIDs: only 826205 Oxyuridae
newly hits 112 records (GBIF "Heteroxynematidae", parasitic pinworms: removal intended); nothing hit before is missed.
`run_pipeline.py`: step 8 = `GBIF/gbif_aphiaid.py` (runs .py steps with the runner's Python). `.gitignore`: the three
new caches.

## How to run

From the repo root (credentials in `~/.Renviron`, see above):
- `Rscript GBIF/GBIFharvest.R`: two downloads (west, east), unzip, filter, `merged_GBIF.parquet`, dataset tables. Hours.
- `Rscript OBIS/OBISharvest.R`: pages through the OBIS API incl. MoF. Hours.
They are independent and can run at the same time. Then the pipeline: `python run_pipeline.py --from 3` (see README
"Running the pipeline"; kernel/PATH as in CLAUDE.md).

## After the harvest (checklist)

1. GBIF: read `harvest_west.txt` / `harvest_east.txt` (DOIs, record counts); status counts and the filtered total in
   the log; then set `PREVIOUS_FILTERED_RECORDS` to the new total.
2. Compare old (user's local backup of the May processed files) vs new: records per phylum, per dataset, per source;
   new and vanished datasets; gastrotrich records. Explain large changes.
3. Expected review stops in the pipeline: new datasets (`Datasets/datasets_new.xlsx`), new AphiaIDs (nomenclature and
   functional groups, steps 10-12; gastrotrichs among them), low-resolution datasets, new gear strings, count/density
   candidates, observedindividualcount, individuals-per-area datasets, absences table decisions, Recovery orphan
   decisions, dedup copy pairs (step 17), land check (step 18), dataset metadata review. Hard-coded datasetKeys are
   checked by `dataset_keys.py`. Expect 1-3 days of curator work (estimate of 2026-12-11).
4. gbifID_to_aphiaID.R: new keys are looked up (~0.8 s each, uncached keys without AphiaID ~1-2 s); keys already in
   `GBIF/gbif_aphiaid_cache.csv` are reused (homonym fix of 2026-12-12 applied to the cache).
5. Release: README line 21 (phyla incl. Gastrotricha, harvest date, the new DOIs, fix the May DOIs), manuscript.

## Taxonomy: suggestions (Claude, 2026-12-12; NOT decided: the user is weighing it)

**Revised recommendation (later on 2026-12-12): switch to COL XR BEFORE this harvest**, unless the data is needed within
a day or two. (First recommendation the same day: Backbone now, COL XR later.) What changed the advice:
1. The taxonomy is fixed at download time: switching later means a NEW harvest + full pipeline rerun + review again.
   Done now, it rides on the rerun and review that happen anyway.
2. The AphiaID step must be rebuilt anyway: it depends on rgbif::name_usage(), deprecated in rgbif 3.9 (Backbone only;
   may stop working when GBIF retires that service). After the rebuild, the GBIF taxonomy only matters for the phylum
   filter and the exclusion keys; everything downstream is WoRMS.

Pros of switching now: done once; future-proof (GBIF default, Backbone frozen 2023); names added since 2023 classified
(< 1 % for our phyla today, growing); the v2 data paper describes the current GBIF setup.
Cons: ~1-2 days of work before harvesting; ~470 exclusion keys to translate, some not 1:1 (merged/split taxa: review);
COL XR places some taxa differently (e.g. ~2 M cnidarian records of the petroleum dataset), so exclusions can behave
slightly differently; the key-based AphiaID cache (12,875) cannot be reused directly (translate to a name cache from the
May data); old-vs-new comparison mixes new data and new taxonomy (fix: test the new AphiaID step on the May data first,
so the method change is measured on its own); new code in a step everything depends on (guarded by that comparison).
Order if switching: (1) rebuild the AphiaID step, run it on the May GBIF data (user's backup), compare with the current
AphiaIDs; (2) translate phylum + exclusion keys, review non-1:1 cases; (3) small COL XR test download (incl. pred_not),
then the harvest. Backbone now remains a valid choice when speed matters (tested end to end, little loss today).

Moving to COL XR would take about a day plus review:
1. **Phylum keys:** look up the 21 COL XR keys (small). Set `GBIF_CHECKLIST <- COL_XR`; `check_numeric_keys()` must
   then check for COL XR keys instead.
2. **Exclusion lists** in GBIFharvest.R (~400 Backbone keys: classes, orders, families, genera, species of non-benthic
   taxa): translate with `gbif_to_col()` (rgbif >= 3.9) and check the ones that do not map 1:1 (merged/split taxa);
   or replace them by name lists, or rely on the downstream WoRMS-based filters (`taxon_removals_manual.xlsx`,
   functional groups) and compare what changes. Part of a day.
3. **AphiaID step (main part; worth doing WHATEVER the taxonomy; DONE 2026-12-12, see "AphiaID step"):** `GBIF/gbifID_to_aphiaID.R` asks GBIF's Backbone
   service (rgbif::name_usage, deprecated in rgbif 3.9 and Backbone only) for each acceptedTaxonKey's canonical name
   and phylum, then matches the name in WoRMS (homonym-safe rule of 2026-12-12: accepted record in GBIF's phylum
   first). Both the name and the phylum are already in every downloaded record, under either taxonomy, so:
   a. take the AphiaID from `scientificNameID` where the publisher gives a WoRMS LSID (43.7 % of May GBIF records,
      7,909 AphiaIDs);
   b. match the rest by name (accepted name without author, else verbatim scientificName) + phylum in WoRMS (batches,
      wm_records_taxamatch 50 names per call), cached by name + phylum instead of by GBIF key;
   c. reuse the current cache by translating its keys to names (the May data has key -> name);
   d. compare old vs new AphiaIDs on the same records before switching (expected differences: homonyms, rank).
   This removes the GBIF taxonomy (and the slow per-key look-ups, ~1 h per run) from the AphiaID step: OBIS records
   already come with WoRMS AphiaIDs.
4. **Comparison and review:** old vs new records and AphiaIDs; new AphiaIDs go through the nomenclature and
   functional-group review (steps 10-12) as after any harvest.
5. Then update rgbif to >= 3.9 (environment.yml / install_R_packages.R) and document the checklist in the README.

With COL XR the exclusion keys of the request (pred_not) must be translated too (item 2).

## Open questions

- Right DOIs of the May GBIF downloads (user's GBIF download history).
- Backbone or COL XR for this harvest (user deciding; suggestion above).
