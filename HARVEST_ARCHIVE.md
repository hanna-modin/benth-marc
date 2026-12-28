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

## START HERE (2026-12-14 ~10:00; details in the last log bullets below)

NEXT STEPS (end of 2026-12-15; everything below is explained further down):
1. REAL RUN `python run_pipeline.py --from 4` (~95 min; asked, the user has not answered yet; close all xlsx files;
   BENTH_MARC_KERNEL=arctic-benthic-hotspots-conda; a-b-h .conda, .conda/Scripts and .conda/Library/bin on PATH). Needed for
   benthmarcID and the 35 GBIF records that are twice in the final (code committed c1476d7, tested on copies, not run).
   The final on disk (2026-12-15, 2,792,867 records) still has the column benth-marcID with row-number IDs.
2. After it: expect ~2,792,832 records, 658 datasets, 71 columns, benthmarcID first and unique; compare with the final before
   the run; recount the station numbers for the reviewer reply; log it here; commit the outputs when the user asks.
3. Methods paragraph on deduplication in Manuscript/BENTH-MARC.docx still describes the old rule (offered, not drafted).
4. Optional, user: Deduplicate/station_duplicates_manual.xlsx (88 stations, 39 dataset pairs undecided = kept in the data).
5. Open question: rename sieveFraction_µm to sieveFraction_um in the data (glossary.xlsx already says _um; several steps).
6. v2 was pushed on 2026-12-15 up to c1476d7 (not by Claude), so LICENSE, CITATION.cff and the README credits are on GitHub (v2, not
   main). Answers of UiT (MIT license), Bodil Bluhm and Jannik Schnier still to come: adapt the files to them before the release. a-b-h/CLAUDE.md has uncommitted notes on the new column names.

COLUMN NAMES AND verbatimDepth (2026-12-15, user decisions; committed 7024ef8, real run DONE). Changed where the columns are
made, so the pipeline is easy to follow for others:
- verbatimID -> occurrenceID (Darwin Core) in GBIF.ipynb, OBIS.ipynb, CB.ipynb (empty), OGSL.ipynb (now FILLED with the
  export's occurrenceID; was empty) and dedup_fill.py.
- filledFrom -> filledFromDuplicate in Deduplicate/dedup_fill.py + deduplicate.ipynb.
- verbatimDepth holds only the publisher's own text: CB.ipynb, OGSL.ipynb and Recovery (MOF_DEPTH) no longer build texts
  ("DepthStart X", "depth X", "sampling_depth X"). In the final of 2026-12-14 these were 182,023 of the 323,508 texts
  (28,944 of them copied into OBIS/GBIF records by deduplication). min/max depth unchanged.
- column_data_types.xlsx, column_mapping.xlsx, glossary.xlsx updated. acceptedNameUsage / verbatimIdentification are still
  renamed at the end of Final/final.ipynb.
- Needs `python run_pipeline.py --from 4`. a-b-h (AU, GINR, gear_categories, image_transects, subspecies) uses the old
  names: change when it moves to v2.
- Open: 4,657 OBIS records whose verbatimDepth and min/max disagree: not looked into.

DUPLICATES REMOVED BY HAND IN final.ipynb (2026-12-15, user: make the changes; committed 7024ef8, real run DONE):
- Found: the final of 2026-12-14 lost ~4,085 records because deduplication kept one copy and Final/final.ipynb then removed
  that copy by key: DFO Quebec MLI museum collection 2,061 (the dataset has NO records in that final), MAREANO grab 1,828,
  MAREANO beam trawl 196. The DNV removal did nothing any more (stage 1 finds that copy).
- Changed: the section "Manually remove duplicated datasets" deleted from Final/final.ipynb (DNV and DFO Quebec are found by
  title); NEW sheet `extra_pairs` (copy_a, copy_b, why) in Deduplicate/copy_pairs_manual.xlsx for copies whose titles and
  datasetNames differ: MAREANO grab, beam trawl, RP-sledge (OBIS older version, GBIF newer). dedup_fill.py matches and
  decides them like other pairs, stops when a copy named there is not in the data.
- DFO Quebec is a tie (2,289 both): the rule keeps OBIS (the hand removal had kept GBIF).
- SCRATCH TEST PASSED (2026-12-15, steps 4-22 in a copy of the repo, renames + this change): final 2,787,759 -> 2,792,079
  records (+4,320: DFO Quebec 2,274, MAREANO grab 1,842, beam trawl 204; no record lost), 653 -> 654 datasets, 70 columns.
  Otherwise changed only: verbatimDepth 182,023 emptied; OGSL occurrenceID filled (2,331); MAREANO grab GBIF filled from
  its CRITTERBASE copy (remarks 38,378, sieveFraction 38,362); density filled in 3 beam trawl records.
- Station stage checked (final of 2026-12-14: 66,998 removed): 46,551 are MAREANO OBIS/GBIF pairs (now stage 1); of the other
  20,446, 11,648 have no year (missing = missing matches), 348 contradict the kept record in count/density/biomass/depth,
  1,627 have nothing to compare. Suggested, user has NOT decided: review file for contradicting stations, confidence levels.

DUPLICATE COLUMNS + STATION RULES (2026-12-15, user decisions; committed 7024ef8, real run DONE 2026-12-15):
- User decisions: station stage stays; stations whose values contradict the kept one go to a review file and are NOT removed
  until decided; stations with one taxon and no year are removed only when the two datasets share >= 10 better-supported
  stations (3+ taxa, or 2+ taxa and a full date; the cut-off 10 is Claude's, with 1 only 37 more records), else review;
  all station duplicates are listed, with a confidence label. Names chosen: duplicateRecords, duplicateDatasets.
- NEW Deduplicate/dedup_stations.py (station rules, links, review file); dedup_fill.py returns the links of stage 1 (6th
  return value); deduplicate.ipynb cell 11 (temporary column record_row, dataset_copy_links.parquet) and cells 17-18.
  Output Deduplicate/duplicates.parquet: one row per removed record.
- NEW manual file Deduplicate/station_duplicates_manual.xlsx, made by the step: sheets stations (duplicate / not a duplicate)
  and undated_pairs (copy / not a copy). The step does not stop on open rows: those stations stay in the data.
- NEW Final/duplicates.py + section "Duplicates" in Final/final.ipynb (before the dataset table): Final/duplicates.parquet
  (only duplicates of what is in the final), column duplicateRecords (OGSL key AmdBenthos), duplicateDatasets in
  Final/datasets.xlsx. Docs: glossary.xlsx (2 rows + sheet Duplicates), column_data_types.xlsx, README, CLAUDE.md.
- Contradiction tolerances (Claude's choice): count/density/biomass 1 %, depth ranges overlap within 1 m or 2 %; stations sharing
  >= 90 % of their occurrenceIDs are the same records whatever their values.
- Evidence for the 2,794 undated one-taxon records: 2,250 come from pairs with >= 10 better-supported stations (Alaska Ocean
  Observing System / Arctic Ocean Diversity / ZINRAS); 544 not, of which 409 Lophelia pertusa reefs in Norwegian seawaters /
  Vulnerable Marine Ecosystems (origin to be checked in the dataset descriptions).
- STATION RULE FIXED (2026-12-15, user: yes; found because a record had 24 entries in duplicateRecords): the rule compares the
  LIST of taxa, not the number of records, and kept the station with the best coverage, so a station with 1 specimen could
  replace one with 12-16 (Ophiura robusta White Sea 1940, Lebbeus groenlandicus 1985 Canadian Museum of Nature, Mysis
  segerstralei 1987 Luomus). 64 kept records affected, >= 165 records wrongly removed; the old rule did the same, so the final of
  2026-12-14 has it too. Now: (1) the station with the MOST RECORDS is kept, coverage breaks ties (deduplicate.ipynb cell 14);
  (2) records are paired ONE TO ONE (_link_records, LINK_LEVELS: occurrenceID, then values/depth, then order), records without
  their own counterpart stay in the data; (3) the step stops when a kept record gets two duplicates from one dataset.
- First test of step 18 (FAULTY rule, for comparison): stations removed 6,802 (19,745 records), kept because values contradict
  89 (180), undated without support 494 (522; 409 of them Lophelia reefs / Vulnerable Marine Ecosystems); duplicates table
  1,448,460 rows, 14,210 without a matching record (whole copies). Steps 19-22 of that test were aborted.
- SCRATCH TEST OF THE FIXED RULE PASSED (2026-12-15 10:33, steps 18-22 in scratchpad 270987802875 `clone/`, log run18b.log; steps
  4-17 had passed there before). Step 18: stations removed 6,803 (19,631 records); kept because values contradict 88 (170),
  undated one-taxon without support 494 (498); at most 4 duplicates per record (was 24).
  Final: 2,792,867 records (+788 vs the test before, final_test1.parquet; +5,108 vs the real final of 2026-12-14), 658 datasets,
  71 columns (new: duplicateRecords, filled in 1,346,507). 1,270 records came back, 482 left; all 482 are in
  Final/duplicates.parquet with a counterpart in the final (mostly "Natural history museum data on Canadian Arctic marine
  benthos" -> Canadian Museum of Nature, because the station with the most records now wins). Final/duplicates.parquet:
  1,446,098 rows, 14,210 without a matching record, every other one points to a record in the final; duplicateDatasets filled
  for 250 of 658 datasets. Built verbatimDepth texts left: 0.
- REVIEWER COMMENT ON UNDATED STATIONS (2026-12-15; numbers of step 18, station stage only, the real run of 2026-12-15 gave the same): old rule
  (real run 2026-12-14): 8,159 stations removed (66,998 records), 4,406 of them without year (11,648 records; 2,360 with one taxon,
  3,324 with one phylum). New rule (scratch): 3,908 without year (11,119 records; 1,862 one taxon, 2,826 one phylum), 498 undated
  stations now kept. Depth comparable in ~10,400 of the 11,648 records, > 99 % agree. The count for the version the reviewer read
  cannot be recovered (stations.parquet overwritten). Only datasets with different titles are compared in this stage. Draft reply
  given in the chat; the Methods paragraph in Manuscript/BENTH-MARC.docx still describes the old rule and must be rewritten.
- REAL RUN `--from 4` DONE (2026-12-15 12:05, code of commit 7024ef8): no stop; final 2,792,867 records, 658 datasets, 71 columns;
  every value equal to the scratch test, also Final/duplicates.parquet (only the position of isMarine, isBrackish and
  duplicateRecords among the columns differs). Station numbers as in the scratch test, so the reviewer numbers below/above stand.
  Deduplicate/station_duplicates_manual.xlsx exists now: 88 contradicting stations, 39 undated pairs, all undecided (they stay in
  the data; after decisions rerun `--from 18`, and update the reviewer numbers).
- COLUMN ORDER (user, 2026-12-15): ID renamed benth-marcID and first; the other columns in alphabetical order (upper/lower case
  alike), set in the ID cell of Final/final.ipynb (the earlier steps keep an empty placeholder `ID`). glossary.xlsx: names
  aphiaID, geomorphologicalCategory, hasGeospatialIssues corrected, same order; column_mapping.xlsx renamed. Applied to merged_all_final.parquet, the CSV files per LME and column_coverage.csv; all values unchanged.
- RECORD ID (user, 2026-12-15; code changed, NEEDS A REAL RUN `--from 4`): benthmarcID (not benth-marcID: hyphen awkward in R/SQL) =
  "<sourceDatabase>:<sourceID>" instead of row numbers; Final/final.ipynb stops on missing or repeated IDs. sourceDatabase and
  sourceID are filled in 100 % of the records.
- BUG FOUND BY THAT CHECK: GBIF records exactly on the 0 degree meridian were downloaded twice (east.wkt and west.wkt share
  that edge): 64 records in merged_GBIF.parquet, 35 in the final of 2026-12-15 (35 surplus rows, identical values). Fixed in
  GBIF/GBIF.ipynb (drop_duplicates on gbifID). OBIS: none. Expected after the run: about 2,792,832 records.
- LICENSE (MIT; Hanna Modin and UiT), CITATION.cff and README section "License and citation" added; the OGSL contact list is no
  longer tracked (user commits 23d2a02, 77227a4; not pushed). UiT's answer on MIT still to come.
- STILL OPEN: rewrite the Methods paragraph on deduplication in the manuscript; a-b-h names (in its CLAUDE.md).
- Backups of files before today's edits: scratchpad 270987802875 backup/, backup2/, backup3/, backup4/ (and git HEAD 7d41fc2).

AFTERNOON 2026-12-14 (user away; Claude; NOT committed). Order of work: (1) dataset table finished + written for real,
(2) Darwin Core renames, (3) FULL RERUN `python run_pipeline.py --from 3` started (see RUN LOG below).
- Dataset table (user requests, all done; Final/datasets.xlsx + Final/datasets_metadata_manual.xlsx written ~15:51 from
  the scratch test test4, which passed twice: second run identical; backups scratchpad 412798448663
  `backup/before_real_1600/`):
  - `remove` column (user): x = dataset removed in NEW cells 8-9 of All_data/merge_all.ipynb (right after Keep = R;
    log All_data/datasets_removed_by_curator.csv). Now Vedenin et al 2015 (1,283 records) + Vedenin et al 2022 (Subset
    Quantitative Samples) (357): no licence. The manual row stays (issue "removed from the data (remove = x)").
  - `abstract` column (user): filled where the dataset has none: parent dataset's abstract (DataCite IsPartOf, 49) or
    the source publication's (Crossref/OpenAlex, 32; switch PUBLICATION_ABSTRACTS: publisher abstracts may be
    copyrighted), prefixed "Abstract of the parent dataset (DOI): ..." / "... source publication ...". 20 without any.
    The user's 42 own abstracts kept (only whitespace/HTML normalized).
  - rightsHolder (user: "go ahead with your suggested workflow"): ranked, basis in column rightsHolderBasis (manual
    file) and the sources sheet: 1 stated in the records (71), 2 owner in the dataset metadata (2), 3 owner institution
    (ownerInstitutionCode single value / CRITTERBASE Institution, 79), 4 dataset creators (organisations/affiliations,
    else persons; 523), 5 publisher without hosting nodes (0). All 675 filled.
  - "" FIX (user: "fix the \"\" problem"): GBIF/merged_GBIF.parquet blank strings -> null (172 columns, 416 M values;
    original in scratchpad `backup/merged_GBIF_with_blanks.parquet`, delete after a good run); GBIFharvest.R and
    OBISharvest.R write blank_to_na() from now on (OBIS files had none).
  - OBIS url = https://obis.org/dataset/<datasetKey> (user), except the CHECKED row e72b87e0 (Malaysia; keeps its IPT
    url: checked rows keep their values; write `auto` in the cell to take the new url).
  - `published` column (user: full date is fine): YYYY-MM-DD, editable.
  - Ownership fix: a `checked` row now takes its FILLED cells once (marker "(row checked)" in curator_cells); empty
    cells and columns added later stay automatic (before: the 14 checked rows blocked rightsHolder/published).
  - The user typed paper DOIs into DOI for some CB datasets (Charrier, Chikina, HLY1601 ROV/TRAWL, Vedenin 2015/2020):
    their value wins (the 2026-12-11 rule says DOI = dataset DOI only): TELL THE USER.
- Darwin Core renames (reviewer: dwc:acceptedScientificName deprecated since 2009 -> dwc:acceptedNameUsage; user: also
  verbatimScientificName -> dwc:verbatimIdentification). CHECKED: both terms exist in the downloads but the PUBLISHERS
  rarely fill them (GBIF acceptedNameUsage 21,893 / verbatimIdentification 71,325 of 3,049,743; OBIS 43,369 / 31,703 of
  1,700,662); BENTH-MARC's value is OUR WoRMS accepted name, so no "smooth transition" from source columns: RENAMED.
  How (Claude's choice, user away): renamed ONCE at the end, Final/final.ipynb cell 50 ("Darwin Core names ... and ID",
  DWC_RENAMES; stops if both or neither name exist; rerun-safe; tested on the current final in memory). All steps
  before keep the old internal names (25 files + manual xlsx; a-b-h imports Filters/low_resolution_review.py), and
  column_data_types.xlsx keeps them (read by merge_all). Updated: glossary.xlsx (rows + 5 descriptions),
  column_mapping.xlsx (column A only), Manuscript/data_paper_manuscript.ipynb (2 x taxon_col). a-b-h CONSEQUENCE:
  a-b-h reads the final file with the old names: rename back on load (or update a-b-h) when it moves to v2.
  Backups scratchpad 412798448663 `backup/rename/`.
- RUN LOG: `python run_pipeline.py --from 3` started ~16:00 (Claude; env as in CLAUDE.md; console log scratchpad
  412798448663 `run_from3.log`, step logs logs/pipeline/<date_time>/). Expected stops: 3 (new datasets?), 10-12 (new
  AphiaIDs), 18 (deduplicate: new copy groups from the fixed GBIF titles), 19 (land check).
  Progress (logs/pipeline/2026-12-14_1553): steps 3-17 PASSED by 16:20 (no new datasets, no new AphiaIDs; merge
  removed the 2 Vedenin datasets: 1,289 + 357 records, All_data/datasets_removed_by_curator.csv; Recovery 17.8 min).
  STOPPED 16:30 at step 18 (deduplicate) as designed: 1 NEW copy pair < 90 % without decision in
  Deduplicate/copy_pairs_manual.xlsx (sheet pairs; 32 pairs < 90 %, 197 copy groups): "Macrobenthos of the Nansen and
  Amundsen Basins ... JC2-2 ..." CRITTERBASE "Nansen Legacy (AeN) - JC2-2" vs GBIF 7476db25 (27 vs 27 records, 6
  matched = 22 %; linked now because the fixed GBIF title = the CB title). Claude's check: SAME samples (same 5
  stations/dates/depths, taxa, counts, biomass 0.0001); CB gives one position per station, GBIF each box core's own
  position (0.01-0.3 deg apart), and CB names differ in 3 (Ampharetinae vs Ampharetidae, Nephtyidae vs Micronephthys).
  SUGGESTION: decision = copy (as the user's Nansen Legacy NW Barents pair 2026-12-12: GBIF kept for per-core
  positions; here GBIF is already the kept copy). USER decides; then `python run_pipeline.py --from 18` (~20 min;
  land check step 19 may stop for new positions).
  USER decided "copy" (evening); `--from 18` started 18:51 (log scratchpad 412798448663 `run_from18.log`): 18 dedup
  12.0 min, 19 LME, 20 GEBCO passed ...
- eventDate (user decisions 2026-12-14 evening): NEW column eventDate, ISO 8601-1:2019, dates only (no times), month
  form where the source gives months only (DNV MOD "2012-05/2012-06"); interval end before start -> next year +
  flag (never needed: all 882 such records carry a valid cross-year interval in verbatimDate, e.g. ARMS-MBON
  2019-08-05/2020-08-01 with year = 2020); DROPPED from the published file: startDayOfYear, endDayOfYear,
  startMonthOfYear, endMonthOfYear, dateSource (year kept). NEW Final/event_date.py (rules in its docstring): ISO
  verbatimDate that agrees with year taken as is (time dropped), else built from year + day/month of year; reversed
  source interval swapped + flagged (2 Lophelia records, SOURCE_ERRORS OG-25). Test on the previous final (scratchpad
  `final_before_eventdate.parquet`): verbatim 2,744,887, columns 35,436, empty 61,735 (year empty; 205 records
  without year get an interval from verbatimDate), ISO check passed; verbatim single days = startDayOfYear 100 %.
  Applied in Final/final.ipynb cell 50 by scratchpad `patch_final_eventdate.py` (AFTER step 22 of the running run:
  papermill writes the notebook in place) + cell 56 station table keyed by eventDate instead of startDayOfYear; then
  `--from 22`. glossary.xlsx: eventDate row replaces the 5 rows, year note; column_mapping.xlsx: eventDate row
  replaces start/endDayOfYear. Backups scratchpad `backup/eventdate/`. NOT changed: Manuscript/data_paper_manuscript.ipynb
  (station keys use startDayOfYear with to_numeric: needs eventDate or the date step's file), a-b-h
  (station_definition.py uses startDayOfYear: derive it from eventDate on load when a-b-h moves to v2).
- RUN RESULT (2026-12-14 evening): `--from 18` passed 18:51-19:25; then final.ipynb patched (eventDate) and `--from 22`
  (first try FAILED: df.attrs held a Series, to_parquet cannot store it; line removed from Final/event_date.py) passed
  19:41 (logs/pipeline/2026-12-14_1926 failed, the rerun's log is the next folder). FINAL: 2,787,759 records, 653
  datasets, 70 columns (acceptedNameUsage, verbatimIdentification, eventDate after year; the 4 day/month columns and
  dateSource gone); eventDate 97.79 % (= year 97.78 % + 205 intervals without year; 2 swapped, flagged); flagged
  157,524; Final/all_stations.parquet keyed by eventDate (222,581 rows); datasets.xlsx 653 rows. vs the previous final
  (2,842,060 / 675): WOD 2009 -41,523, Vedenin x2 -1,615, and 19 copies now recognised through the fixed GBIF titles
  (92,760 -> 81,591 records: 11,169 duplicates gone, e.g. NOAA Deep-Sea Coral OBIS 66,060 + GBIF 6,076 -> GBIF 66,062;
  table scratchpad 412798448663 `final_compare_by_dataset_2026-12-14.csv`). Nansen Legacy GBIF double registrations:
  SOURCE_ERRORS OG-26. NOT committed. NEXT: user reviews; commit when asked; Final/datasets_metadata_manual.xlsx
  curation goes on.
- Manuscript/data_paper_manuscript.ipynb UPDATED (user, evening): station keys (cells 6, 20, 33, 35) use `startDate` =
  eventDate before '/' instead of startDayOfYear (tested on the new final: 2,787,759 records, 211,332 stations; on the
  previous final startDate gives 217,263 vs 217,384 stations: the 121 merged are same-month records of which only some
  had days, e.g. MOD "1982-08"). Not rerun as a whole. a-b-h CLAUDE.md: to-do "COLUMN NAMES MUST BE UPDATED" with the
  file list (15 a-b-h files use the old names).

DATASET TABLE (2026-12-14 midday chat; user decisions; NOT committed; Final/datasets.xlsx and the manual file written
for real from the old Final/datasets.xlsx, identical to the scratch test; backups scratchpad 412798448663 `backup/`):
- Final/datasets_metadata_manual.xlsx is now ONE ROW PER DATASET (675; user: "I will need to curate every dataset
  first"): columns in the user's order datasetKey, datasetTitle, DOI, url, license, bibliographicCitation,
  numberOfRecords, publisher, publishingCountry, rightsHolder, relatedPublication, relatedPublicationDOI, curatorSource,
  curatorNote, then checked, sourceDatabase, issue, suggestion. Editable cells pre-filled with the automatic values; a
  cell that differs from the last run's automatic value (hidden sheet `automatic`) becomes the curator's (sheet
  `curator_cells`, yellow, kept forever; `auto` hands it back); `checked` filled = whole row the curator's; issue says
  when a source changed under a curator cell. The 136 filled cells of the old file (122 licences, 7 DOIs, 7 citations)
  migrated as curator cells. Final/datasets.xlsx: the same 14 columns first, then sourceDatabase, abstract,
  licenseURL, accessRights, published (nothing dropped).
- datasetTitle = registry title of the whole dataset (GBIF/OBIS API; 168 changed). OBIS publishingCountry from the
  IPT EML (creator, else contact): 617 -> 638 filled. Related publications only as SUGGESTIONS (186 datasets: DataCite
  References/IsReferencedBy, GBIF bibliographicCitations, IPT EML bibliography, DOIs in abstracts). rightsHolder: no
  further source (DataCite RightsHolder contributors: 1 of 548 DOIs); not inferred. No new DOIs possible (OBIS GBIF
  registrations only have GBIF-minted DOIs). Optional EML fetches no longer stop the step (JAMSTEC IPT unreachable).
- ROOT CAUSE FIXED (user: "fix it"): GBIF/GBIFharvest.R joined every <title>/<citation>/<url> in the EML ("; "), so
  386 of 988 GBIF titles had project/collection titles appended, 109 citations the bibliography, 609 urls every link.
  Extraction moved to NEW GBIF/gbif_dataset_metadata.R (dataset element only; sourced by GBIFharvest.R, runs alone);
  GBIF/datasets_GBIF.parquet + east/west_data_metadata.parquet rebuilt from the EML files on disk (titles now = GBIF
  API title for all 587 checked; 264 abstracts filled). Takes effect in `--from 3` (Datasets step -> GBIF.ipynb record
  titles -> deduplicate): GBIF copies now carry the same title as their OBIS copies more often, so deduplicate may find
  NEW copy groups and stop for decisions in Deduplicate/copy_pairs_manual.xlsx (titles sheet keyed by title).

NEWEST (end of the 2026-12-14 morning chat): REAL RUN `--from 19` DONE 08:19 (logs/pipeline/2026-12-14_0752): land
check with the user's review (43 positions remove = x; all 26,155 rows appended to unique_stations_manual.csv) ->
FINAL 2,842,060 records, 675 datasets. Since then, decided but NOT YET RUN:
- World Ocean Database 2009 (OBIS 80479e14, 41,523 final records, plankton tows) Keep = R in
  Datasets/datasets_GBIF_OBIS_manual.xlsx (user).
- Plankton screen: NEW Filters/plankton_review.py -> Filters/plankton_manual.xlsx (81 datasets; user reviewed: 80 keep,
  WOD 2009 remove = the Keep R). No pipeline step reads it (none needed); rerun the script after a new harvest.
- Final/datasets_metadata_manual.xlsx: 7 PANABIO rows (PANGAEA collection 10.1594/PANGAEA.963640): Archambault & Cusson
  Megabenthos 964258 + Macrobenthos 964260 citations; NEW rows Carroll 964128, Wlodarska-Kowalczuk 964119, Sirenko (b)
  964105 (were 910004), Renaud 964121 (was 877932), Degen 962760 (was 828348); all CC-BY-4.0 + PANGAEA citation.
NEXT: (1) real run `python run_pipeline.py --from 3` (step 3 rebuilds Datasets/datasets_GBIF_OBIS.xlsx from the Keep
codes; OBIS.ipynb (5) and merge (9) read it; ~2 h; close all xlsx; kernel/PATH as in CLAUDE.md); expect the final
about 41.5k records lower (WOD 2009) and possible stops at the usual review points; (2) after the run: check that WOD
2009 is gone and the 7 PANABIO DOIs are in Final/datasets.xlsx (sources sheet); (3) still open in
MANUAL_LOOKUPS_2026-12-14.md section 2: metadata of the 13 other CB datasets (licences, DOIs) + OBIS DOIs;
(4) commit when the user asks (NOTHING committed today: unique_stations_manual.csv, datasets_GBIF_OBIS_manual.xlsx,
datasets_metadata_manual.xlsx, Filters/plankton_review.py + plankton_manual.xlsx (tracked via !*_manual.xlsx), notebook
outputs 19-22, md files; LME_boundaries_2014/checked_land_manual.xls = the user's GIS export, ask whether to keep it).
Reading .xls needs xlrd, which is NOT in the shared env (installed only in a scratchpad for this chat).

## OLDER START HERE (2026-12-13 ~21:30)

NEWEST (2026-12-13 ~22:10, before a computer restart): steps 18-22 RUN as a TEST with the land check bypassed
(lme.ipynb ALLOW_UNREVIEWED = True via papermill only; default False): test final 2,842,323 records, 675 datasets.
WHAT THE USER DOES NEXT: everything is listed in MANUAL_LOOKUPS_2026-12-14.md (repo root): (1) land review of 25,908
new positions (helper LME_boundaries_2014/unique_stations_unreviewed_gebco_screen.csv: GEBCO >= 0 m 346 positions);
(2) dataset metadata look-ups in Final/datasets_metadata_manual.xlsx (CB licences, CB authors, DOIs; no GBIF DOIs for
OBIS). Then the real run `python run_pipeline.py --from 19`. Uncommitted changes tonight: LME_boundaries_2014/lme.ipynb
(switch), Final/dataset_metadata.py (CB citations + DOI/licence parsing fixes), HARVEST.md, MIGRATION.md, the new
md/csv files. Scratchpad backups (670221734528 backup/) may be gone after the restart: git HEAD has the older versions.

STATE: all reviews of the new harvest data done. GEBCO split: download = runner step 14 (GEBCO/gebco_download.py),
GEBCO 2026 grid INSTALLED in GEBCO/ (old 2025 grid kept as gebco_merged_2025.tif); runner 22 steps. datasetName: OBIS/
GBIF record-level datasetName in its own column, OBIS datasetTitle = dataset list title; copy pairs by shared dataset
title OR datasetName (dedup_fill.py; scratch comparison of the whole step PASSED). Real run: steps 4-17 PASSED;
step 18 deduplicate stopped for 10 new pairs: USER HAS DECIDED ALL (copy: GBIF 3220-4-24K, MAREANO grab CB/OBIS, French
deep-sea GBIF 96309e26 / OBIS b0a7add2 (OBIS positions truncated to whole degrees: SOURCE_ERRORS OG-24); not a copy:
7 Scalidophora-project pairs). Deduplicate/copy_pairs_manual.xlsx: 0 undecided, file saved and closed by the user.
IN PROGRESS: dedup_fill.py change "one question per PAIR OF GROUPS" (user found GBIF 5861500b listed as "kept" twice:
the sheet's kept/donor meant larger/smaller of the pair, and the 7 Scalidophora rows were 2 questions between 3
datasets (HHUMTKT25 OBIS 87628b19 + GBIF 5861500b; TSZY GBIF b5a4d944 + OBIS 7a635fdf; HHUMLT24 GBIF b658be04 + OBIS
b7201d95)). Done in code (backup scratchpad backup/dedup_fill_before_grouppairs.py): a curator's "not a copy" for any
pair between two groups holds for all pairs between them ("not a copy (as decided for ...)"); of several open pairs
between two groups only one is listed (pair of the groups' largest copies, else best share), the others "waits for the
decision on ..." (no stop, not in the sheet); sheet columns kept/kept_records/donor/donor_records RENAMED larger/
larger_records/smaller/smaller_records + NEW column also_copies (other copies of each side's group); readme texts
updated. Scratch test RUNNING: scratchpad 670221734528 grouppairs/t.py -> t.log (real Filters/merged_all_no_absences.parquet,
copy of the manual file taken BEFORE the user's decisions): PASSED (10 open rows -> 4, one per dataset pair; 3 rows
"not a copy (as decided ...)", 3 "waits ..."). Real run `--from 18` STARTED ~21:45 (log logs/harvest/rerun_from18.log).

NEXT:
1. Check grouppairs/t.log (pass = readme length OK, undecided rows one per dataset pair). Then real run
   `python run_pipeline.py --from 18` (kernel/PATH as in CLAUDE.md): deduplicate should pass with the user's decisions
   (sheet rewritten in the new layout, decisions kept: keyed by the two copies), expected stop at LME land check (19),
   then GEBCO depth 2026 (20), geo, final.
2. After the run: compare the final file with the previous real final (2026-12-11): records per dataset, gebcoDepth
   2025 -> 2026, "1,250"-type depths; datasets.xlsx titles (real dataset titles for OBIS now).
3. Offered to the user, not decided: French pair: match without position for decided pairs so the OBIS depths can fill
   GBIF; Eumida/COL XR coarse names (gbif_aphiaid.py); 61 duplicate rows in GBIF/gbif_missing_aphiaID_manual.xlsx;
   APPLY step for worms_refresh_review.xlsx.
4. At release: DataCite IsDerivedFrom + GBIF derived dataset; README/manuscript numbers; GEBCO 2026 citation; report
   OG-24 to OBIS/Ifremer.

datasetTitle/datasetName: DONE (see STATE), the paragraph that described the problem is in the log below.

DECISIONS OPEN (user): COL XR exclusions for the next harvest (Teleostei 33,874, UAM dinosaur fossils); May
mof_OBIS.parquet was overwritten (user's backup: path?) to explain 4.57 M -> 1.44 M MoF rows; datasets.ipynb could
write datasets_new.xlsx in the manual layout; LATER: COUNTRY_COORDINATE_MISMATCH review list (item 8, SOURCE_ERRORS
OG-23).
DONE today (decided): OBIS MoF without level = occurrence level with occurrenceID, else event (Recovery); GEBCO 2026,
study area only, own download step before Recovery, gebcoDepth overwritten; one shared env for a-b-b + a-b-h.

NOT COMMITTED (since 8b92b83): Functional_groups/functional_groups.r (reuse of the refresh, parasitic column),
All_data/merge_all.ipynb (non-breaking spaces in manual aphiaIDs), Recovery/recovery.ipynb (MoF level rule + decimal
levels, GBIF MoF file name, GEBCO comment), GEBCO/gebco_download.py (NEW) + GEBCO/gebco_merged.tif.json (NEW, not
gitignored), GEBCO/GEBCO.ipynb (extract + overwrite), GEBCO/GEBCO_prep.ipynb (deleted), OBIS/OBIS.ipynb + GBIF/GBIF.ipynb
(datasetName), Deduplicate/dedup_fill.py (grouping by title or datasetName) + deduplicate.ipynb (comments),
column_data_types.xlsx + glossary.xlsx (datasetName), run_pipeline.py (22 steps), environment.yml (xarray, netCDF4),
README.md, CLAUDE.md, MIGRATION.md, HARVEST.md, workflow.xlsx, the manual xlsx files the user and Claude updated
(validated_nomenclature, functional_groups, gbif_missing_aphiaID, low_resolution, medusa, count_density,
gear_categories, copy_pairs_manual), notebook outputs. Backups of every file Claude changed: scratchpad 670221734528
backup/. Don't commit unless the user asks.

## Log 2026-12-13 (review loop after the harvests; newest at the end)

- Harvests DONE and committed (1efd03e). User labelled the 142 new datasets (Keep F/P/U/R; U and R are removed by
  merge_all) and committed them (8b92b83). KEEP CODES documented in All_data/merge_all.ipynb cell 4 + README.
- RERUN `--from 3` (2026-12-13 10:42-10:48, logs/pipeline/2026-12-13_1042): steps 3-11 passed, merge 4,413,388
  records; STOPPED at step 12 as expected (Filters/taxa_without_decision.csv). WoRMS was NOT asked again: step 10 used
  validated_nomenclature_cache.rds; step 11 had 0 new accepted ids.
- USER REVIEWS NOW: (1) 34 GBIF names / 350 records without aphiaID: All_data/gbif_missing_aphiaID.xlsx (rows with
  aphiaID and remove empty) -> resolve in GBIF/gbif_missing_aphiaID_manual.xlsx (e.g. Chaetocirratulus abranchiatus
  89, Cytherissa 79); (2) 1,055 new AphiaIDs / 57,862 records: Validate_nomenclature/validated_nomenclature_new.xlsx ->
  append to validated_nomenclature_manual.xlsx. NOTE: All_data/gbif_missing_aphiaID.xlsx is REWRITTEN by every merge
  (step 9) and only lists the names; decisions must go into GBIF/gbif_missing_aphiaID_manual.xlsx (columns
  acceptedScientificName + phylum = key, aphiaID, remove = x, flagged, flaggedComment), which step 9 applies. So after
  the names review the rerun must start at step 9 (`--from 9`; step 10 then lists the AphiaIDs the names add), not 11.
  THEN `python run_pipeline.py --from 9` (was: --from 11) (functional_groups.r writes
  functional_groups_new.xlsx for the new accepted ids: review, append to functional_groups_manual.xlsx), then
  `--from 12` (if the names fix touches step 8's file, use `--from 8`). Run settings: BENTH_MARC_KERNEL=
  arctic-benthic-hotspots-conda, a-b-h .conda + .conda/Scripts on PATH; close all xlsx first.
- NEW (not committed): Functional_groups/functional_groups.r normal mode REUSES Functional_groups/functional_groups_refresh.csv
  (else functional_groups_refresh_checkpoint.csv), max 30 days old, failed queries excluded; WoRMS only for the rest.
  Tested on 3 refresh ids + 1 fake id. Backup scratchpad 670221734528 backup/functional_groups_before_reuse.r.
- FG REFRESH DONE 11:19 (17,030 rows, 0 failed). Review file BUILT: Validate_nomenclature/worms_refresh_review.xlsx
  (13,647 ids of the data, all in WoRMS): nomenclature_changes 268 (36 "WoRMS gives NO valid id now: keep old?"),
  nomenclature_new_ids 1,055 (= validated_nomenclature_new.xlsx), functional_group_changes 2,707 (changed 1,490, e.g.
  many polychaetes adult benthos -> benthopelagic, macrobenthos -> + meiobenthos; new accepted ids 1,217; NOTE the
  remove column shows old 0 vs new empty in all 1,490 = no real difference, cosmetic bug in the review script),
  removal_rules 3 now matching (Lymnaeidae, Bryocamptus, Stylommatophora), merge ids 0. USER fills `decision`; the
  APPLY step (decisions -> manual files, keep the old valid id for the 36) is NOT written yet.
- 2026-12-13 ~12:00: user finished GBIF/gbif_missing_aphiaID_manual.xlsx (540 rows). FOUND: 48 aphiaID cells end in a
  non-breaking space (pasted from WoRMS) -> merge_all read them as EMPTY, silently (incl. older rows; 5 new non-removed
  names affected: Latrunculia (Latrunculia), Aricidea (Strelzovia), Pleuroprion, Apionsoma misakianum, Tubiluchus).
  FIX in All_data/merge_all.ipynb (fill cell): all whitespace removed from the manual aphiaID, STOPS on a value that is
  still not a number (user's file unchanged; backup scratchpad 670221734528 backup/merge_all_before_nbsp.ipynb; tested
  on the real file: 393 ids read). Duplicate name rows in the manual file all agree (no conflicts). Rerun `--from 9`
  started (log logs/harvest/rerun_from9.log); expect stop at 12 (new AphiaIDs not yet appended).
- RERUN `--from 9` RESULT (12:02-12:05, logs/pipeline/2026-12-13_1202): names DONE (0 records without aphiaID; merge
  filled 811 blanks, 643 automatic ids replaced by the manual file, 155 names removed); stopped at 12 on 1,059 new
  AphiaIDs / 58,474 records (Validate_nomenclature/validated_nomenclature_new.xlsx; +4 from the names). NEXT (user):
  review + append, then `--from 11` (functional groups of the new accepted ids, mostly from the refresh), then `--from 12`.
  OFFERED, waiting for the user: delete the 61 duplicate name rows of gbif_missing_aphiaID_manual.xlsx (old legacy key
  vs new COL XR key; all agree or are remove = x) + make merge_all stop on conflicting duplicates.
- 2026-12-13 afternoon: user reviewed validated_nomenclature_new.xlsx (1,059: remove x 253, kept 806); Claude
  appended it to validated_nomenclature_manual.xlsx (user's OK; now 14,425 rows, 0 duplicate AphiaIDs; backup
  scratchpad 670221734528 backup/validated_nomenclature_manual_before_new1059.xlsx). Run `--from 11` started (log
  logs/harvest/rerun_from11.log): expect functional_groups_new.xlsx (mostly from the refresh) and a stop at 12.
  FOUND (not fixed, user to decide): GBIF COL XR gives coarser accepted names than the publisher's verbatim name, e.g.
  verbatim Eumida 1,547 / Pseudomystides 191 -> "Eteoninae", Gammaridea 47 -> "Gammaroidea"; gbif_aphiaid.py's name
  route matches GBIF's acceptedScientificName, so these records lose the genus. Suggested fix: also match
  verbatimScientificName when GBIF's accepted name is of a coarser rank, use it if WoRMS accepts it, log the cases
  (rerun from step 8). Offered first: a read-only count of affected records.
- `--from 11` RESULT (13:01-13:04, logs/pipeline/2026-12-13_1301): 788 new accepted ids, 784 reused from the refresh,
  4 from WoRMS -> Functional_groups/functional_groups_new.xlsx; stopped at 12 on 49,061 records without a functional-
  group row (nomenclature and aphiaID checks now 0). NEXT (user): review (remove = x), append to
  functional_groups_manual.xlsx, then `--from 12` (decide OBIS MoF without level before step 14 Recovery).
- PARASITIC (user 2026-12-13): Functional_groups/functional_groups.r writes a new last column `parasitic` for every taxon
  (WoRMS "Ecological interactions" containing "parasit", from the same wm_attr_data_ call: kind + "this taxon" /
  "inherited from <id>"; empty = WoRMS states none; no hosts, user). Refresh/checkpoint files without the column are no
  longer reused. Tested on 3 ids; NOT committed; backup scratchpad 670221734528 backup/functional_groups_before_parasitic.r.
  `parasitic` header added as the last column of functional_groups_manual.xlsx (user's OK; data unchanged; backup
  backup/functional_groups_manual_before_parasitic.xlsx). For THIS review: parasitism of the 132 "not applicable" taxa
  of functional_groups_new.xlsx (122 copepods) fetched (scratchpad parasites2.py -> parasites_result.csv); first written into `note`, then MOVED (user) to a new
  last column `parasitic` of functional_groups_new.xlsx (same format as the R script; notes restored; columns now equal
  to the manual file's) -- earlier format in note ("WoRMS (2026-12-13): parasitic (<kind>; this taxon | inherited from <id>)"): 130 parasitic, 2 not
  (Aphotopontius mammillatus, vent copepod; Loxana alabastrites, land snail); other cells unchanged; backup
  backup/functional_groups_new_before_parasitic_notes.xlsx. User still reviewing the file.
- 13:47 `--from 12 --to 13`: functional groups appended by the user (17,550 rows, 0 duplicate id+stage). Step 12
  STOPPED at the low-resolution filter: 29 datasets with phylum-only records without a decision. Claude reran
  Filters/low_resolution_review.py (backup scratchpad backup/low_resolution_manual_before_harvest2.xlsx): 182 datasets,
  all old decisions/exceptions/notes kept, 29 undecided (suggestion accept 9, check 20), 11 old rows DROPPED by the
  script (datasets without phylum-only records now; decisions only in the backup). USER decides, then `--from 12`.
  OBIS MoF level NA: 830k of 865k rows are in removed (R) datasets; 34,076 rows in 7 kept datasets; every quantity row
  there has an occurrenceID and one value per record -> Claude suggests: level NA + occurrenceID = occurrence level,
  else event level. DONE (user OK) in Recovery/recovery.ipynb cell 14 (backup scratchpad backup/recovery_before_levelNA.ipynb).
  !! FOUND while testing: the new mof_OBIS.parquet holds level as decimals ("0.0", "1.0"); Recovery's `level != "0"`
  would have made EVERY OBIS MoF row event level (no counts/biomass from OBIS MoF at all). FIXED in the same cell: level
  -> whole number first. Tested on the real MoF (read only): levels 0 1,054,599 / 1 379,471 / 2 117 / 3 26; NA rows
  687,074 -> 0, 177,888 -> 1; count/abundance/biomass rows at occurrence level 159,716, event 32,021. Full Recovery not
  yet run (needs steps 12-13 first). The harvest script writes level as integer; where it becomes float: not checked.
- Low-resolution decisions done by the user (182: accept 114, reject 68). `--from 12` started (log
  logs/harvest/rerun_from12.log); first real Recovery run with the level fix. Possible stops: Recovery (new
  count/density candidates, observedindividualcount, individuals-per-area datasets, orphan decisions), gear (new
  strings), absences (TABLE_DATASET_DECISIONS), deduplicate (copy pairs < 90 %), LME land check.
- 13:58 `--from 12` STOPPED again in step 12, medusa filter: 15 datasets with medusa-dominated genera without a
  decision. Claude reran Filters/medusa_review.py (backup scratchpad backup/medusa_manual_before_harvest2.xlsx): 79
  datasets, old decisions/notes kept, 15 undecided (suggestion keep 2, remove 1 COMARGIS, check 12), 1 old row dropped
  (50c9509d, no such records now). USER decides (sheet datasets + taxa sheet), then `--from 12`.
- 14:05 `--from 12` (medusa decided by the user: keep 40, remove 39): steps 12-13 passed; step 14 Recovery FAILED:
  GBIF/*_data/verbatim/dwc_measurementorfact.txt missing: the 2026-12 GBIF downloads name it measurementorfact.txt
  (same columns). FIX: Recovery GBIF_MOF takes whichever name exists per download, stops if none (backup scratchpad
  backup/recovery_before_mofname.ipynb). `--from 14` started (log logs/harvest/rerun_from14.log).
- 14:31 Recovery stopped on 1 count/density candidate: Mollusca (Luomus) GBIF e5d2aed2, "GBIF organismQuantity
  (individuals)", 1 record with 4.5 (probably valves / 2). count_density_review.py rerun (backup scratchpad
  backup/count_density_manual_before_harvest2.xlsx; critterbase sheet 193 -> 195 rows, none undecided); decision
  `leave empty` (user, entered by Claude). `--from 14` restarted (log logs/harvest/rerun_from14b.log).
- 14:34 `--from 14`: Recovery PASSED (18 min). Step 15 Gear STOPPED: 133 new gear strings (44,453 records). Claude ran
  Gear/gear_review.py (backup scratchpad backup/gear_categories_manual_before_harvest2.xlsx): 1,018 rows, old
  decisions kept, 133 status new with suggestions (90 suggested, 43 none; NOTE: gear_review.py suggests "dive", which is
  not in gear.ipynb's CATEGORIES list -> must become e.g. "by hand" or be added to the list). Biggest: ROV dive 18,832
  (OBIS+GBIF Okeanos), Aurora seafloor images 5,984, Day Grab 3,586, Scuba-diving 2,273, sigsbee trawl 2,035,
  S-teine 140+ (traps?) ~700, DOIs/<no data>. USER decides, clears status, then `--from 15`.
- Gear decided by the user (status cleared; categories valid; 6 new "not a gear" strings, 551 records: <no data>,
  DOIs, ": seismic station", ">100"). Because Recovery empties "not a gear" strings, `--from 14` restarted
  (log logs/harvest/rerun_from14c.log).
- 15:21 `--from 14`: Recovery passed; gear stopped on 1 new string "Underway cruise track measurements" (336, Pan-Atlantic
  EBS GBIF 2534af01: own gear emptied as not a gear, then Recovery filled it from PANGAEA event metadata). User: not a
  gear (entered by Claude; backup backup/gear_categories_manual_before_underway.xlsx). `--from 14` restarted 15:47
  (log logs/harvest/rerun_from14d.log).
- GEBCO (user 2026-12-13): GEBCO_2026 is on CEDA OPeNDAP
  (https://dap.ceda.ac.uk/thredds/dodsC/bodc/gebco/global/gebco_2026/ice_surface_elevation/netcdf/GEBCO_2026.nc; grid
  43200 x 86400 int16; tested with a plain .ascii request: works, < 1 s). USER DECISION: download ONLY THE STUDY AREA
  (lat >= ~49.9, all longitudes, ~1.7 GB) by script instead of the manual global zip + GEBCO_prep tiles. Open: plain
  HTTP vs xarray + netCDF4 in environment.yml (Claude recommends the latter, see chat). Not built yet.
- 15:5x (user: stop the run before GEBCO, build the new GEBCO code; one shared env for a-b-b + a-b-h, keep a-b-b's
  environment.yml, add xarray + netCDF4): run stopped in early Recovery (nothing written; no leftover processes),
  restarted `--from 14 --to 18` (log logs/harvest/rerun_14_18.log). GEBCO/GEBCO_prep.ipynb REWRITTEN (backup scratchpad
  backup/GEBCO_prep_before_opendap.ipynb): OPeNDAP download of GEBCO_2026 49-90 N, all longitudes, band by band ->
  GEBCO/gebco_merged.tif (same file GEBCO.ipynb reads) + gebco_merged.tif.json (release, URL, area, date; skip if same);
  checks grid spacing and 5 cells GeoTIFF vs OPeNDAP. NOT yet tested (xarray/netCDF4 to be installed into the a-b-h env
  after the run). Still to do: environment.yml, README line 53, run_pipeline docstring, runner step?; note: GEBCO.ipynb
  only FILLS gebcoDepth where empty (fillna), so old values in the input would survive a grid change (check).
- GEBCO (user 2026-12-13: "the new gebco step can replace the old; old values should be overwritten"): the download is
  now PART 1 of GEBCO/GEBCO.ipynb (step 19; parameters GEBCO_YEAR 2026, LAT_MIN 49, OUTPUT_PATH, OPENDAP_URL, FORCE;
  GeoTIFF nodata -32768); GEBCO/GEBCO_prep.ipynb DELETED (in git history; copy scratchpad
  backup/GEBCO_prep_opendap_version.ipynb); part 2 OVERWRITES gebcoDepth (was fillna) and prints how many values changed.
  Updated: README input table, run_pipeline.py docstring, Recovery comment (Recovery reads the grid for "1,250"-type
  verbatimDepth; on a fresh clone the grid does not exist yet at step 14 -> those stay undecided: open point).
  Backups in scratchpad backup/ (GEBCO_before_merge.ipynb, README_before_gebco.md, run_pipeline_before_gebco.py,
  recovery_before_gebcoref.ipynb). NOT tested yet (waits for the 14-18 run, then xarray + netCDF4 install).
- ~16:30 (user: "yes" to splitting GEBCO): NEW GEBCO/gebco_download.py (part 1 of GEBCO.ipynb as a script; --year,
  --lat-min, --output, --url, --force; skip when the .json matches), runner step 14 before Recovery (22 steps);
  GEBCO.ipynb = extraction only (stops without grid/.json); workflow.xlsx new column P (GEBCO, gebco_download.py) + row
  26, rows renumbered; README, CLAUDE.md, run_pipeline docstring, Recovery comment updated; xarray + netCDF4 installed
  + environment.yml. Run 14-18 stopped in deduplicate (13 pairs, see START HERE). Backups scratchpad backup/
  (*_before_split*, workflow_before_gebco_split.xlsx, environment_before_gebco.yml).

- ~17:30 DATASET TITLE vs datasetName (user: "yes, implement this"; NOT run for real): OBIS.ipynb mapped the record-level
  datasetName into datasetTitle (253,398 OBIS records in 40 datasets had a sub-collection/project name there), so the
  title dedup paired unrelated datasets (the 13 pairs) and MISSED real copies. Now: OBIS.ipynb + GBIF.ipynb write a new
  column `datasetName` (column_data_types.xlsx, glossary.xlsx); datasetTitle of OBIS/GBIF = the dataset list's title
  (filled in deduplicate cell 3 as for GBIF before). Deduplicate/dedup_fill.py REWRITTEN grouping: candidate pairs =
  two copies sharing the dataset title OR a datasetName; each pair matched (smaller against larger); copies (>= 90 % or
  decided) are joined into groups (union-find); per group the largest (or the curator's keep) is kept and filled.
  Decisions keyed by the two copies only (pair_key(a, b)); a keep (full copy) follows its copy when the group label
  changes; label = dataset title of the group's largest copy. NEW rule (Claude's default, NAME_ONLY_MIN_SHARE 0.05):
  pairs linked ONLY by a datasetName and matching < 5 % are "not a copy" without a decision (253 pairs in this
  harvest, all <= 3.3 %: project names shared by unrelated datasets). A pair inside a group needs no decision; a
  "not a copy" pair inside a group stops the step. copy_pairs_manual.xlsx gets a `linked_by` column.
  Scan of all 454 candidate pairs (scratchpad 670221734528 dsname/pair_shares.csv; ~6.5 min): 32 name-only pairs
  >= 90 % = REAL copies missed so far (e.g. UiB invertebrates OBIS 261ee566 = GBIF ce697b4c 17,901 records; UiT TSZ
  collections OBIS = GBIF; ICES VME; DFO Quebec; HACON; GBIF 8ff2fc9c contains GBIF station datasets 3053-3-24K etc.);
  new title pairs: MAREANO grab CB vs OBIS 83 %, French deep-sea cruises GBIF vs OBIS 0 %. Backups scratchpad
  backup/*_before_dsname*, dedup_fill_before_names.py. Rerun needs step 4/5 (GBIF, OBIS) or later.
  GEBCO test download: ~260 s per degree (CEDA OPeNDAP ~160 kB/s) = ~3 h for 49-90 N.

- ~18:00 user away for a few hours ("can you move on on your own?"). Claude's plan: (1) scratch comparison of the WHOLE
  deduplicate step old vs new (scratchpad 670221734528 dedupcmp/old + new, logs dedupcmp/old.log, new.log; new uses
  SIMULATED decisions for the 10 new pairs: MAREANO grab CB/OBIS + GBIF 3220-4-24K "copy", 8 Scalidophora + French
  deep-sea "not a copy"; scratch only). First test of dedup_fill alone (dsname/test_dedup.log): title stage removes
  1,191,842 records (old title stage ~232k) because it now finds the real OBIS/GBIF copies, e.g. DNV MOD OBIS
  e2c4a839 = GBIF bed78790 795,260 records (100 %), NTNU 90,772, DFO C&A 43,451, MAREANO beamtrawl, UiB, ZIN, ICES VME;
  the old station stage may have removed many of them later: the comparison decides. (2) GEBCO test grid: if its check
  passes, move it into GEBCO/. (3) if nothing doubtful: real run `--from 4` (stops in deduplicate for the user's pair
  decisions). No decisions written into manual files, no commits.

- ~19:00 COMPARISON PASSED (whole deduplicate step, scratch, same input; table dedupcmp/per_dataset_old_vs_new.csv): old
  3,833,800 records left, new 2,914,167 (-919,633). The old method kept BOTH copies of datasets whose OBIS copy carried a
  sub-collection name: DNV Environmental Monitoring database (MOD) OBIS e2c4a839 795,260 = GBIF bed78790 (100 % by
  occurrenceID; kept GBIF copy gets startDayOfYear/endDayOfYear filled in 795,220 records; counts/depths identical in
  both copies, so the drop of count/depth totals = duplicates removed, no values lost), NTNU OBIS a5f015fd 89,831, UiB
  OBIS 261ee566 17,891, UiT TSZG 5,765 (+ smaller TSZ collections), MAREANO grab CB 19,612 (now filled into OBIS
  d556b9d4, which keeps 47,283 instead of 36,851), red king crab, NaGISA, ARMS-MBON, Nansen Legacy meiofauna, GBIF
  "Mapping of vulnerable marine species" station datasets inside GBIF 8ff2fc9c. Every removed copy has a kept copy in
  its group. Old run needed the 3 "Ocean Census Arctic Deep" pairs (empty in the real file) simulated "not a copy".
  Real run `--from 4 --to 13` started (GEBCO step 14 waits for the test grid).

- ~19:30 real run `--from 4 --to 13` PASSED (17:12-17:20; datasetName filled: GBIF 1,288,938, OBIS 1,120,148 records in
  the dated file; OBIS/GBIF datasetTitle empty until Deduplicate, as designed; dataset-year rule unchanged: Falk 1976,
  Hammarvika 2025, Svalbard-Makarov 1991). GEBCO 2026 test download finished (3.1 h, 860 MB). Its check FAILED at
  78.2 N 15.6 E: the point lies exactly on a cell edge (row 2832.0), GeoTIFF and OPeNDAP took neighbouring cells; the
  5x5 blocks are identical (grid correct). FIXED gebco_download.py: check uses cell centres; the .json is written only
  after the check passes (before, a failed check left a .json, so the next run would skip the download) and an old
  .json is deleted before a new download. Recheck PASSED (5 points). Installed: GEBCO/gebco_merged.tif = 2026 (+ .json,
  not gitignored, small); old 2025 grid kept as GEBCO/gebco_merged_2025.tif (3.7 GB, gitignored; delete when not
  needed). Docs: README review table renumbered (Recovery 15 ... LME 19, corrections steps 9 and 16) + dedup row,
  CLAUDE.md, workflow.xlsx T5/B30/G5. Real run `--from 14` started (log logs/harvest/rerun_from14.log).

- ~21:00 user decided the 10 pairs (see START HERE). French deep-sea checked on the user's hint (maps look the same):
  OBIS b0a7add2 positions TRUNCATED to whole degrees (99.4 % of truncated GBIF positions are OBIS positions, rounded
  25 %); same stations/taxa; with truncated positions 77 % of OBIS records match; OBIS has ~250 records of a 2006 cruise
  not in GBIF and depths for all records (GBIF 4 %). SOURCE_ERRORS OG-24 added; suggestion updated; user: copy. Group-pair
  change of dedup_fill.py (see START HERE), scratch test running.

- ~22:00 USER TO BED: "keep going while I sleep; skip the land check now (assume all stations are in the sea), run the
  full process; make sure every dataset in the final datasets file has DOI, license and bibliographicCitation
  (citations to be created for CRITTERBASE and OGSL); land check tomorrow". Plan: lme.ipynb gets an ALLOW_UNREVIEWED
  switch (default False = stops as before), set True only for tonight's run (papermill -p), unique_stations_manual.csv
  untouched; then steps 20-22; then dataset metadata (Final/dataset_metadata.py, Final/datasets_metadata_manual.xlsx).
  USER (later): OBIS datasets must NOT get GBIF-minted DOIs (confirms the 2026-12-11 decision): find another DOI or
  note it; save a list of manual look-ups for tomorrow.
- ~21:50 step 18 Deduplicate PASSED (2,913,014 records after the copy + station taxon-list stages; station stage
  removed 137,790: GBIF 89,346, OBIS 47,109, CB 1,335). Step 19 LME STOPPED: 25,908 positions (26,155 station rows)
  not reviewed for land (new harvest) -> far too many by hand: tomorrow needs a pre-screen (e.g. GEBCO elevation > 0
  / distance to coast) before the user reviews. DONE: lme.ipynb new parameters cell `ALLOW_UNREVIEWED = False`
  (True: unreviewed positions kept = treated as in the water, warning printed, review csv still written); papermill
  error cell removed (backup scratchpad 670221734528 backup/lme_before_allow_unreviewed.ipynb). Run started: lme with
  `-p ALLOW_UNREVIEWED True`, then `run_pipeline.py --from 20` (log logs/harvest/rerun_from19_bypass.log).
  Final/dataset_metadata.py: NEW constructed citation for CRITTERBASE datasets without a DOI citation
  (`critterbase_citation`: PI (n.d.). Title [CRITTERBASE dataset "Name", version V]. Publisher. Dataset.
  https://critterbase.awi.de (exported CB_EXPORT_DATE 2026-02-06). In: Teschke et al. 2022 Sci Data 9, 483, doi
  10.1038/s41597-022-01590-1 (Crossref-checked)); PI left out when the export gives a user name (issue noted).
  CRITTERBASE data licence: NOT FOUND (AccessLevelData only "free"; paper PDF/portal blocked here) -> manual list.
- ~22:05 FULL TEST RUN DONE (land check bypassed): lme 21:37 (removed 8,589 at reviewed land positions + 380
  unmatched; 25,908 unreviewed positions KEPT), GEBCO 20, Geo 21, Final 22 all passed. FINAL (TEST) 2,842,323
  records, 675 datasets (GBIF 2,377,261, OBIS 307,696, CB 155,035, OGSL 2,331), flagged 158,585. Every dataset has a
  bibliographicCitation; DOI empty 127 (OBIS 115, CB 10, GBIF 2; no GBIF DOIs for OBIS, user rule), license empty 16
  (CB 15, OBIS 1). dataset_metadata.py fixes (backup scratchpad 670221734528 backup/dataset_metadata_before_doi_fixes.py):
  trailing ")" stripped from DOIs, CC_BY_4_0 read, Crossref grant DOIs ignored; step 22 rerun (22:04) passed; manual
  file 135 rows. Land pre-screen (Claude, helper only): LME_boundaries_2014/unique_stations_unreviewed_gebco_screen.csv
  (GEBCO >= 0 m 346 positions, >= -5 m 480, >= -20 m 910). ALL MANUAL LOOK-UPS FOR THE USER:
  MANUAL_LOOKUPS_2026-12-14.md (repo root). Next real run after the land review: `--from 19` (ALLOW_UNREVIEWED False).
- 2026-12-14 LAND CHECK DONE (user): user reviewed all 26,155 rows of unique_stations_unreviewed.csv in GIS
  (LME_boundaries_2014/checked_land_manual.xls, ArcGIS export of the GEBCO screen) and marked 46 rows / 43 positions
  remove = x (all GEBCO above sea level; mostly Norwegian museum collections, Jordal, NINA Vanndata, Vannmiljo; 263
  records in the test LME output). Claude appended all 26,155 rows to unique_stations_manual.csv (252,544 -> 278,699
  rows; coordinates taken from the step's csv, marks from the xls after checking both are identical; backup scratchpad
  747312512030 backup/). No unreviewed positions left. Next: real run `--from 19`.
- 2026-12-14 08:19 REAL RUN `--from 19` PASSED (logs/pipeline/2026-12-14_0752): land check removed 8,852 (= 8,589 +
  the 263 at the user's 43 new positions), no unreviewed positions. FINAL 2,842,060 records, 675 datasets (GBIF
  2,376,998, OBIS 307,696, CB 155,035, OGSL 2,331), flagged 158,585. Open: dataset metadata review (MANUAL_LOOKUPS 2);
  user suspects World Ocean Database 2009 (OBIS 80479e14, 41,523 final records) is plankton: Claude's check agrees
  (67 % larval stages, tow intervals 0-65 m, no gear/counts; abstract = WOD09 plankton data); suggested Keep = R or a
  plankton-dataset review file. DECIDED (user, 2026-12-14): WOD 2009 Keep = R in datasets_GBIF_OBIS_manual.xlsx (takes
  effect from the merge: rerun from step 3/4 needed).
- 2026-12-14 PLANKTON REVIEW (user asked): NEW Filters/plankton_review.py -> Filters/plankton_manual.xlsx (81 datasets
  with a plankton sign: larval/pelagic lifeStage >= 5 %, samples (>= 5 m) above half the GEBCO bottom, net gear,
  plankton words, medusa decision remove, taxon filters removed >= 30 %; input Gear/merged_all_gear.parquet). Claude's
  suggestions: remove dataset 1 (WOD 2009, already R), check 26, keep 54. Arctic Ocean Diversity / AOOS / ZMMU: mostly
  preserved benthic specimens, medusae handled by the medusa filter. USER fills decision (remove dataset / remove
  pelagic stages / keep). NOT WIRED into the pipeline yet (no step reads it).
  DECIDED (user 2026-12-14: reviewed, nothing changed): 80 keep, WOD 2009 remove dataset (= Keep R); written into the
  file by Claude on the user's request. No filter step needed. NEXT: real rerun from step 3/4 (WOD 2009 out, metadata rows).
- 2026-12-14 PANABIO (user asked): Final/datasets_metadata_manual.xlsx: Megabenthos CAA Archambault Cusson DOI
  10.1594/PANGAEA.964258 + CC-BY-4.0 + PANGAEA citation, Macrobenthos CAA Archambault Cusson citation (964260; the
  user had entered DOI/license); curatorSource says so. Backup scratchpad 747312512030 backup/. Only these 2 of the 15
  CB review rows are PANABIO datasets. Suggested to the user, not done: PANABIO child DOIs for Carroll (964128),
  Wlodarska-Kowalczuk (964119), Sirenko (b) (964105) instead of 910004, Renaud (964121), Degen (962760).
  DONE (user: yes, 2026-12-14): 5 rows appended to the manual file (DOI, CC-BY-4.0, PANGAEA citation, curatorSource,
  curatorNote naming the replaced DOI); matched by the PANABIO overview table, whose dataset names = CB names. Backup
  scratchpad 747312512030 backup/datasets_metadata_manual_before_panabio5.xlsx. Takes effect at the next step 22 run.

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
5. Run both harvests (GBIF with the user's account; OBIS). May processed files copied to `GBIF/harvest_2026-05/`
   and `OBIS/harvest_2026-05/`. STARTED 2026-12-12 evening (Claude, user's request), both in parallel; logs
   `logs/harvest/gbif_2026-12-12.log`, `logs/harvest/obis_2026-12-12.log` (last line "exit <code>" when done).
   GBIF downloads 0016365-261203113834103 (west, 662,294 records) and 0016366-261203113834103 (east, 2,525,838), both
   RUNNING at GBIF at 19:30 (requested 19:29; not a download limit). OBIS west ~34k records/min (3.84 M), east after it.
   OVERNIGHT PLAN (user OK 2026-12-12, user asleep; Claude works alone, saves progress HERE regularly):
   (a) when both harvests end: read logs + harvest_west/east.txt; set PREVIOUS_FILTERED_RECORDS in GBIFharvest.R to
   the new filtered total; compare with May (GBIF/OBIS harvest_2026-05/: records per phylum/dataset/source, new and
   vanished datasets, gastrotrichs) -> notes here; (b) real run `python run_pipeline.py --from 3`
   (BENTH_MARC_KERNEL=arctic-benthic-hotspots-conda, a-b-h .conda + Scripts on PATH); expected stop at step 12 (new
   AphiaIDs; steps 10/11 write *_new.xlsx); (c) `Rscript Validate_nomenclature/validate_nomenclature.r --refresh`, then
   `Rscript Functional_groups/functional_groups.r --refresh` (~3-5 h), then
   `python Validate_nomenclature/worms_refresh_review.py` -> worms_refresh_review.xlsx. If something fails: stop, write
   what happened here, no fixes that need the user's decision. Progress log:
   - 20:57 GBIF HARVEST DONE (exit 0). west 0016365-261203113834103 DOI 10.15468/dl.kkesqf 662,294 records; east
     0016366-261203113834103 DOI 10.15468/dl.sfad8q 2,525,838 (zips 165 + 843 MB, unzipped ~4.6 GB; downloads took
     ~45 / ~85 min). All DETECTED; check_phylum_keys passed. Filters: 3,188,132 -> 3,049,743 (-138,389, all by the
     coordinate/fossil filters: uncertainty >= 10 km 110,455, FOSSIL_SPECIMEN 14,205, precision >= 0.01 14,147,
     uncertainty 301/3036/999/9999 522; the excluded-taxa net removed 0). merged_GBIF.parquet, datasets_GBIF.parquet
     (988 datasets), metadata parquets written. PREVIOUS_FILTERED_RECORDS set to 3,049,743 in GBIFharvest.R.
     vs May (GBIF/harvest_2026-05/merged_GBIF.parquet, 2,746,900): +302,843. Per phylum all up: Arthropoda +78,631,
     Annelida +58,306, Cnidaria +41,607, Mollusca +38,632, Chordata +37,097, Porifera +27,194, ...; GASTROTRICHA 1,827
     (new phylum). Datasets 922 -> 988: 103 new (86,716 records), 37 vanished (769 records). Largest gains: Vannmiljø
     46293000 +66,211, ZMMU-SC Arctic Seas dbd8a5e8 +29,319, Norwegian Species Observation Service +22,315, NTNU
     FRESHWATER pelagic invertebrates edd9b710 +22,130 (freshwater: check in Datasets review), new ROV Juvika
     23dc2c64 20,378, Ecoscope 0e3d6f05 +13,392, new IMR fish 3f8c5321 12,261, Okeanos EX2304 10,495, CPR +10,102.
     Largest losses small: OpenPSD bed78790 -2,125, ZMMU White Sea -1,024. Table: scratchpad 670221734528
     `harvest_cmp/GBIF_datasets_may_vs_new.csv`.
     FINDINGS (COL XR side effects; data not affected, removed downstream; for the NEXT harvest's exclusion list):
     (1) Chordata 35,799 -> 72,896: COL XR has class Teleostei (33,874 records) and fish orders the Backbone list did
     not have (Scombriformes 18,703: Thunnus, Scomber; Argentiniformes 10,875; Carangiformes, Alepocephaliformes,
     Gobiiformes, Callionymiformes, Trachichthyiformes). Downstream: Filters/taxon_removals_manual.xlsx class
     Teleostei rule removes them. Suggest adding COL XR class Teleostei to the exclusions. (2) "Reptilia" 5,395 =
     DINOSAUR FOSSILS (Hadrosauridae 4,879, Phytosauridae, Ceratopsidae) as PRESERVED_SPECIMEN, not FOSSIL_SPECIMEN:
     UAM Earth Sciences Collection (Arctos) 9a201e2f 5,054, NHMD Vertebrate Paleontology 8e1b54db 285, Paleobiology
     Database 55. In May excluded by the Backbone class keys. Probably no WoRMS AphiaID -> may stop the merge/filters
     step (gbif_missing_aphiaID_manual.xlsx) or need dataset removals (UAM Earth Sciences = palaeontology collection).
     (3) Appendicularia 295 (planktonic; functional groups should remove).
   - 21:14 OBIS HARVEST FAILED (exit 1) after the west download (3,841,912 records, 1 h 45 min; dataset_west.json
     written, nothing else): robis 2.11.3 `unnest_extension()` stops with "Element `level` doesn't exist": its
     clean_extension_table() drops all-NA columns of a record's MoF table and adds back the extension columns but not
     `level`, so any record whose MoF has no level value breaks it (robis bug; reproduced in a small box west of
     Svalbard, echinoderms + gastrotrichs: 9 of 1,526 MoF rows without level). The west records were only in memory.
     FIX in OBIS/OBISharvest.R (backup scratchpad 670221734528 `OBISharvest_before_moffix.R`): new `flatten_mof()`
     (rbindlist of the MoF tables, id + eventID, all columns as text, level integer/NA, same 16 columns as May's
     mof_OBIS.parquet) replaces unnest_extension for west and east; new `download_occurrences()` saves the raw download
     to OBIS/occurrences_<side>_raw.rds at once and reuses it if < 2 days old (deleted at the end of the script);
     library(data.table) loaded before lubridate; .gitignore `OBIS/*_raw.rds`. Test (scratchpad `obis_test/`):
     flatten_mof = robis with the level bug patched, identical content (1,526 rows). NOTE for Recovery: MoF rows with
     level NA exist now; Recovery reads counts/biomass only at level 0, so they are not used (as before, when robis
     would have failed on them anyway).
   - 21:30 OBIS harvest RESTARTED, log `logs/harvest/obis_2026-12-12_run2.log`; expected end ~03:00-04:00.
   - 00:40 (13 Dec) OBIS run 2 got through both downloads (west 3,841,912 at 23:03, east 4,045,735 at 00:36; raw rds
     11.7 + 9.9 GB saved), MoF flattening, filters and merged_OBIS.parquet, then FAILED at the last MoF step: the
     script re-read mof_OBIS.parquet and wrote over it, which Windows refuses while arrow 23 still memory-maps the file
     ("user-mapped section open"). FIX: that step now uses mof_combined / filtered_merged from memory (no re-read).
     Rerun 00:45 reusing the raw rds (no new download), log `logs/harvest/obis_2026-12-12_run3.log`.
   - 00:49 OBIS HARVEST DONE (exit 0, run 3; harvest_date.txt says 2026-12-13 because run 3 ended after midnight; the
     downloads are from 2026-12-12 22:00-00:36). Raw: west 3,841,912, east 4,045,735 records; after the script's
     filters (polygon/fossil/coordinate) 567,598 + 1,292,543; merged_OBIS.parquet 1,700,662 (unique ids, quality
     filters). vs May (OBIS/harvest_2026-05/merged_OBIS.parquet, 1,533,558; NOTE that file was written by OBIS.ipynb
     after the harvest, so small differences are processing): +167,104; all phyla up (Mollusca +57,688, Annelida
     +29,588, Arthropoda +28,064, Bryozoa +14,504, Echinodermata +12,663, Cnidaria +11,383); GASTROTRICHA 102.
     Datasets 305 -> 344: 39 new (166,372 records: NTNU Marine invertebrate collection a5f015fd 91,535, UiB
     Invertebrate collections 261ee566 18,315, iNaturalist marine subset eaea291a 11,926, Okeanos EX2304 76870ffd
     10,495 (also in GBIF), UiT TSZ Crustacea/Gastropoda/Bryozoa collections, IO PAN Arctic Zooplankton, Aurora
     seamount megafauna, Observation.org), none vanished. Table: scratchpad `harvest_cmp/OBIS_datasets_may_vs_new.csv`.
     MoF: mof_OBIS.parquet 1,443,056 rows for 253,603 records. !! The May mof_OBIS.parquet on disk was OVERWRITTEN by
     this harvest (it was not in harvest_2026-05/; the user's local backup has it). Read earlier on 2026-12-12: May
     4,568,251 rows, level 0 2,896,215 / 1 1,052,918 / 2 617,201 / 3 1,917, no NA. New: NA 864,962 / 0 367,525 / 1
     210,426 / 2 117 / 3 26. TO CHECK with the May backup: (a) why MoF rows fell from 4.57 M to 1.44 M; (b) LEVEL NA
     = 19 whole datasets whose MoF now come without `level` (OBIS API; robis 2.11.3 crashed on exactly this): DFO Arctic
     Metabarcoding COI e596c238 334,936 rows and 18S b7ae7a54 281,596, CPR 5c4667b8 162,108, Tara-type eukaryote size
     fractions (cbd631ea, e8f6f42e, f180f1e9), DFO GRDI eDNA Iqaluit (14b4a383, cb46c8fa), Aurora megafauna ec6a83ca,
     Jivaluk meiobenthos feb3d6a4 8,865, Pan-Atlantic EBS macrobenthos 8206e021 7,728, BIOICE Hydrozoa f70b8e4e 2,408,
     ... DECISION NEEDED before Recovery (step 14): Recovery's rule `event_level = level != "0"` with NA -> False
     treats NA-level rows as OCCURRENCE level (counts/biomass used), so event totals in these datasets could be read
     as a taxon's value (the bug fixed on 2026-12-08). Options: NA = event level (safe, loses their counts), NA =
     occurrence where occurrenceID is filled (79 % of NA rows), or per dataset. Not changed.
   - 00:51 PIPELINE STARTED `python run_pipeline.py --from 3` (logs/pipeline/2026-12-13_0051/, console log
     logs/harvest/pipeline_from3_2026-12-13.log). Expected stop at step 12. OBIS/*_raw.rds deleted by the script (21.6 GB freed).
   - 01:11 steps 3-7 passed (datasets 0.1 min, GBIF.ipynb 0.3, OBIS.ipynb 1.0, CB 1.3, OGSL 0.1). STEP 8
     gbif_aphiaid.py FAILED after 16.6 min: WoRMS AphiaRecordsByNames answered HTTP 500 five times for one batch of 50
     names (between names 1,050 and 2,000 of 2,535 new spellings; 8,302 publisher ids, 446 new; 6,836 new names
     parsed). Most likely one name makes the WoRMS server fail. FIX in GBIF/gbif_aphiaid.py (backup scratchpad
     670221734528 `gbif_aphiaid_before_500fix.py`): new worms_name_batch() for AphiaRecordsByNames and
     AphiaRecordsByMatchNames: a batch that still gives 5xx after the retries is asked name by name; a name that fails
     alone counts as no record and is listed in GBIF/gbif_aphiaid_worms_errors.csv. Tested on 6 names (results as
     before). The id and parser caches of the failed run were written (worms_aphiaid_cache +476 lines,
     name_parser_cache +6,836); the name look-ups are redone. 01:20 rerun `--from 8` (logs/pipeline/<new folder>,
     console log logs/harvest/pipeline_from8_2026-12-13.log).
   - 01:17 rerun step 8 FAILED after 4.7 min: TimeoutError on the FIRST WoRMS name batch (5 tries x 120 s). WoRMS
     answers single calls (0.5 s, once 15 s): slow at times, not down. FIX: worms_name_batch() now also treats timeouts
     / connection errors like 5xx (batch -> name by name), 3 tries per batch instead of 5, and STOPS when more than 25
     names fail (MAX_WORMS_FAILED: WoRMS down -> no false misses cached). 01:25 rerun `--from 8`, console log
     logs/harvest/pipeline_from8b_2026-12-13.log.
   - 01:30 PIPELINE STOPPED AT STEP 12 AS EXPECTED (logs/pipeline/2026-12-13_0118/). Step 8 gbif_aphiaid.py passed
     (8 min; no WoRMS failures, no gbif_aphiaid_worms_errors.csv): aphiaID source name 1,737,894, scientificNameID
     1,274,970, none 36,879 (5,346 names); routes differ in 3,813 records (91 combinations,
     GBIF/gbif_aphiaid_conflicts.csv). Step 9 merge_all: 109 names to All_data/gbif_missing_aphiaID.xlsx; 35 names
     (358 records) without aphiaID and without a decision in GBIF/gbif_missing_aphiaID_manual.xlsx; manual file
     replaces the automatic id in 53 records. Step 3 datasets: 142 datasets not in the manual file ->
     Datasets/datasets_new.xlsx (kept for now). Step 10: 1,207 new AphiaIDs -> Validate_nomenclature/
     validated_nomenclature_new.xlsx (review, append). Step 11: 0 new (runs on the manual file: rerun after appending).
     Step 12 filters: 4,456,404 -> 4,440,329 after nomenclature removals; STOP: 358 records without aphiaID, 69,803
     records whose aphiaID has no nomenclature row (Filters/taxa_without_decision.csv).
   - 01:32 WoRMS REFRESH started: validate_nomenclature.r --refresh on All_data/unique_aphiaIDs.csv (log
     logs/harvest/refresh_nomenclature.log).
   - 02:24 nomenclature refresh DONE (exit 0, 52 min): Validate_nomenclature/validated_nomenclature_refresh.csv, 13,877
     ids, all with a WoRMS record, 13,730 accepted ids. Many AphiaRecordsByAphiaIDs batches gave HTTP 500; the script's
     per-id fallback recovered them (WoRMS unstable tonight). 02:26 functional-group refresh started
     (`Rscript Functional_groups/functional_groups.r --refresh`, ~13,730 ids, ~4 h; checkpoint
     Functional_groups/functional_groups_refresh_checkpoint.csv, resumable; log logs/harvest/refresh_fg.log).
   - 02:40 PREVIEW of the nomenclature part (worms_refresh_review.py now also runs without the functional-group file;
     scratchpad 670221734528 `refresh_preview/preview.xlsx`): of 13,877 ids in the data, 1,207 new, 270 existing rows
     CHANGED: valid id 68, order 80, family 36, status 38, valid_name 37, environment flags (isFreshwater 35,
     isTerrestrial 33, isBrackish 26, isExtinct 14, isMarine 4), authority 51. Renames e.g. Thyasira obsoleta ->
     Thyasirella obsoleta, Thyasira succisa -> Odontothyas succisa, Smittina rigida -> Raymondcia rigida, Goniada
     pallida -> G. vorax, Metridium dianthus -> M. senile, Polydora aggregata -> P. limicola, Craniella arb/villosa ->
     Tetilla, Lucinoma borealis -> L. boreale, Buccinum tumidulum now accepted (was B. hydrophanum). !! 36 rows where
     WoRMS now gives NO valid id (nomen dubium / nomen nudum / unaccepted / uncertain without a valid name) but the
     manual file has one (e.g. Turbellaria -> 793, Maxillopoda -> 1066, Gammaridea -> 1135, Zoanthus arcticus ->
     206284): flagged in column `note`; the APPLY step must keep the old valid id there unless the curator decides
     otherwise (taking WoRMS's empty value would drop the records' accepted taxon). Removal rules: 3 "match now" only
     because new taxa came in (Lymnaeidae, Bryocamptus, Stylommatophora: freshwater/terrestrial, removed as intended);
     no rule stops matching. merge_all ids: no issue.
6. Pipeline rerun: expect review stops (new datasets, new AphiaIDs incl. gastrotrichs, the 4 undecided names of the
   manual missing-aphiaID file, gear strings, ...; see "After the harvest").
7. WoRMS refresh during this rerun (user 2026-12-12: yes in principle; timing agreed: AFTER the harvests, on the ids
   of the new data). Plan (Claude): after the harvests run steps 3-9; then, on `All_data/unique_aphiaIDs.csv` (every id
   in the new data, old and new), one pass of WoRMS look-ups -> review files only (manual files unchanged until the user
   decides; curator columns kept): (1) nomenclature (status, valid id/name, classification, environment flags) for all
   ids; (2) functional groups for every resulting accepted id (full refresh, ~3-5 h API); (3) name-based rules in
   `Filters/taxon_removals_manual.xlsx` and the medusa genera checked against the refreshed names; (4) merge_all's
   hard-coded AphiaID removals checked; (5) clear `Filters/specific_epithet_worms_cache.csv` /
   `accepted_taxa_worms_cache.csv`. Ideally as a REFRESH option in validate_nomenclature.r / functional_groups.r so
   later reruns can repeat it. BUILT 2026-12-12 evening (NOT committed, NOT run on the real data): `--refresh` in
   `Validate_nomenclature/validate_nomenclature.r` (all ids of unique_aphiaIDs.csv -> validated_nomenclature_refresh.csv,
   own resumable cache, restarts after 7 days) and `Functional_groups/functional_groups.r` (all accepted ids of that csv
   -> functional_groups_refresh.csv, resumable checkpoint, failed ids retried once; ~1 s per id); NEW
   `Validate_nomenclature/worms_refresh_review.py` -> `Validate_nomenclature/worms_refresh_review.xlsx` (sheets
   nomenclature_changes with `decision`, nomenclature_new_ids, not_in_worms, functional_group_changes with `remove`,
   removal_rules, merge_removal_ids, readme). Manual files untouched; the APPLY step (writing accepted changes into the
   manual files) is not written yet. Test on 14 ids (scratchpad 670221734528 `refresh_test/`): Thyasira obsoleta ->
   Thyasirella obsoleta and Parathyasira equalis -> Rhombaxinus equalis found (new accepted ids listed for functional
   groups); WoRMS now gives Spio and Sige sigeformis adults "benthopelagic" (manual file: benthos); a fake rule
   "Thyasira obsoleta" reported as no longer matching. Item (5) dropped: the two Filters caches are from 2026-12-10/11.
   GEBCO: the GEBCO_2026 grid exists (released April 2026, https://www.gebco.net/news/release-gebco2026-grid); the
   pipeline uses 2025. Switching = manual download of the tiles + GEBCO_prep.ipynb (GEBCO_YEAR) : user decides.
8. Later / open: FUTURE (user 2026-12-13: "remember the suggested addition"): a REVIEW LIST of GBIF records with
   issue COUNTRY_COORDINATE_MISMATCH and a countryCode outside the Arctic/North Atlantic (and not ZZ): script lists
   them with locality/stateProvince/waterBody, Claude's suggestion per row (coordinate error / keep), curator
   `decision`, kept by gbifID across harvests, GBIF/GBIF.ipynb removes decided records and STOPS on undecided ones.
   NOT an automatic rule: of the 168 records now, ~15-20 are true Arctic records with a wrong country only (AS for
   the Commander Islands, JP for Aleutians/Chukchi with ship names as locality, AF Davis Strait, AQ Bering Sea, TC
   Kiska, HR Oljutor Bay, SD Kovda); the flag is GBIF's (can change; OBIS copies have none); errors with an empty
   or Arctic country are not caught. Details SOURCE_ERRORS OG-23. Also: commit (when the user asks); delete the retired `GBIF/gbifID_to_aphiaID.R` + `gbif_aphiaid_cache.csv`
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

## Harvest and trial run of 2026-12-17

- Harvests 00:05-02:59 (GBIF 83 min, OBIS 174 min, at the same time). Compared with 2026-12-12: GBIF +44,431 records (Chordata -31,290: all of
  Teleostei is now left out; Oithonidae +18,661, Paracratis +3,493), OBIS +31,956. No OBIS dataset vanished; the 20 vanished GBIF datasets are nearly
  all fish. OBIS MoF 1,443,056 -> 1,141,903 rows: only e596c238 (DFO Arctic Metabarcoding COI) lost rows (SOURCE_ERRORS OG-35).
- Real run `--from 3`: steps 3-12 done, step 13 stopped (641 AphiaIDs without a nomenclature row, 300 records without an AphiaID).
- Trial on a scratch copy of the repo: the 641 taxa and 689 functional groups appended as WoRMS gives them, the 300 records left out, step 12's 16 rows
  skipped, `ALLOW_UNDECIDED` (gear) and `ALLOW_UNREVIEWED` (land) on. Reached the end: 2,797,282 records (last real run 2,792,551), 658 datasets,
  75 columns, benthmarcID unique. Paracratis 1 -> 3,494, Cyclopinidae names 0 -> 606, Novocrania 0 -> 437, Halacaridae names 0 -> 144,
  Monobrachium 0 -> 92; fish leeches out. Of the 641 taxa only 19 (353 records) pass the taxon filters.
- No undecided copy pairs; station duplicates unchanged (88 stations, 39 dataset pairs, optional).

## Dataset decisions automatic (2026-12-17, user)

- `Keep` in `Datasets/datasets_GBIF_OBIS_manual.xlsx`: F (546) and P (330) -> keep, R (487) and U (6) -> remove; new column `uncertain` = x for the 6
  former U. The F/P distinction is only in git (commit b8ef666). No step used it.
- `Datasets/dataset_decisions.py` (new): step 3 appends new datasets with Keep empty and stops; step 9 reads the manual file directly (before: a copy made
  by step 3) and stops too. `datasets_new.xlsx` is gone. 78 datasets appended, suggestions in `Reason`.
- `run_pipeline.py` shows the message of a step that stops on screen.
- `lme.ipynb`: leftover papermill cell `ALLOW_UNREVIEWED = True` (test of 2026-12-14) removed. Because of it the land check did not stop in the runs of
  2026-12-15; 2 positions were kept unchecked.
- Test on the scratch copy: step 9 with all 78 set to keep = last night's `merged_all.parquet` in every column (4,369,338 records).

## New cases appended automatically everywhere (2026-12-17, user)

- `review_stop.py` (messages, runs the review scripts), `Validate_nomenclature/taxa_decisions.py`, `GBIF/missing_aphia_decisions.py`: new. Gear, Recovery
  (count/density, observedindividualcount, individuals per area), low-resolution, medusa and absences steps add their new rows themselves, then stop.
  Absences decisions moved from the notebook to `Filters/table_datasets_manual.xlsx`. Land positions stay in their own file.
- Nomenclature file: `remove` (x) became `decision` (keep 13,377 / remove 1,048 older rows), plus `decided_by`, `worms_info`, `suggestion`.
- First use: 641 new taxa -> 622 remove and 16 keep by the rules, 3 by the user (Oenopota schantaricum, Anomalisipho virgatus keep; Asellus aquaticus
  aquaticus remove, freshwater). GBIF names: one left for the user, Ceritellopsis parvula removed (extinct). Gear "none specified" = not a gear.
- Bug fixed: `Filters/low_resolution_review.py` read `acceptedScientificName` from the final file (renamed acceptedNameUsage). It and
  `medusa_review.py` now keep the rows of decided datasets that are absent from a harvest.

## Is a new harvest needed? Live counts of 2026-12-27 against the harvest of 2026-12-18

- Own side: the same 28 groups left out, the same study area, the same 10 km precision limit; only the fossil filter is new (it only removes records).
- GBIF, harvest query as a count: 3,233,515 -> 3,244,246 (west 678,621, east 2,565,625); kept datasets 2,694,345 -> 2,702,128. 998 of 1,038 datasets
  unchanged. Largest in kept datasets: Invertebrate collections, UiB +3,624; Monitoring Invertebrate Collection of Russia's Arctic Seas +3,265; Arctic Ocean
  Diversity +558.
- OBIS, before filters: 7,882,392 -> 7,884,505; Invertebrate collections, UiB +3,193; one new dataset (1cb3bf76, North Pacific Haploniscidae and
  Macrostylidae, 11 records); 52076a40 (Mackerel eggs, decided remove) is gone.
- Counts only: corrections inside existing records do not show.
- How: GBIF occurrence search with facet datasetKey = phyla minus groups left out plus exceptions, each with checklistKey; OBIS `/v3/statistics` and `/v3/dataset`.
  Pitfalls: GBIF gave 400 for addresses of about 4,500 characters (worked at 3,650: points along 90 N left out, 4 decimals), at most 1,000 datasets per
  answer (facetOffset), 429 when several requests run at once.
