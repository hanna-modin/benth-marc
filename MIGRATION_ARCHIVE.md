# Shared notes: a-b-b and a-b-h (migration of the clean-up into BENTH-MARC)

Loaded by both `CLAUDE.md` files (`@MIGRATION.md` in a-b-b, `@../arctic-benthic-biodiversity/MIGRATION.md` in a-b-h).
Holds what concerns both repos: the migration plan, the user's decisions, shared conventions and manual files, what
is done, what is next and the pitfalls. Each repo's own `CLAUDE.md` keeps only that repo's environment, pipeline and
methods. Write shared things here, once. Repos: a-b-b = `C:\Users\hamod4691\Code\arctic-benthic-biodiversity`
(builds BENTH-MARC, owns this file), a-b-h = `C:\Users\hamod4691\Code\arctic-benthic-hotspots`. Paths without a
repo name are a-b-b paths. After the v2 release most of this becomes history: shrink it to a summary then.

## Goal and state (started 2026-12-07)

Goal: BENTH-MARC should already carry the cleaning that a-b-h now redoes after the fact. AU and GINR data must NOT
be added to a-b-b. Overview page (workflow of both repos, change list, new order, pitfalls, decisions):
https://claude.ai/artifact/X8sNZH3CGVNxwF4QR9ogP7 (artifact slug f40b68a9-1b54-4f4e-b9de-5223d249c56e).
Work is on branch **`v2`** (named `low-resolution-filter` until 2026-12-10) (commits bf02479 = low-resolution filter, absences, taxon rules;
aa3dda7 = Recovery replaces MoF; don't commit unless asked).

!! SECURITY (found 2026-12-11 night): `GBIF/GBIFharvest.R` had the user's GBIF username, PASSWORD and e-mail in plain
text (Sys.setenv), committed since d2199b7 and pushed to the PUBLIC repo hanna-modin/benth-marc (branches main and v2).
Removed from the current files on both branches (v2: user's commit 69aafbc; main: a2d60b0, pushed 2026-12-11 night,
user's OK; the script reads GBIF_USER/GBIF_PWD/GBIF_EMAIL from the environment, e.g. ~/.Renviron). STILL IN THE GIT
HISTORY. The user CHANGED THE GBIF PASSWORD (confirmed 2026-12-14), so the old one is useless. Removing it from the history needs a history rewrite + force
push (not done; user's decision; changing the password makes the old one useless).

NEW HARVESTS (2026-12-12 evening): everything about the new OBIS/GBIF harvests (Gastrotricha, GBIF occurrenceStatus
DETECTED, legacy Backbone vs COL XR, script changes, how to run, after-harvest checks, taxonomy suggestions) is in
`HARVEST.md`. Keep it there, not here.

NEWEST (2026-12-15): column names (occurrenceID, filledFromDuplicate), verbatimDepth = publisher's text only, ~4,300 records lost by
the hand removals in Final/final.ipynb recovered, duplicate columns + station rules: see HARVEST.md START HERE. Committed
7024ef8, REAL RUN DONE 12:05: final 2,792,867 records, 658 datasets, 71 columns. A NEW RUN `--from 4` is needed for
benthmarcID (c1476d7): see NEXT STEPS at the top of HARVEST.md START HERE.

CURRENT STATE (2026-12-14 ~10:00): real run `--from 19` done (land check reviewed by the user): final 2,842,060 records, 675 datasets. Decided since, NOT run: World Ocean Database 2009 Keep = R (plankton; Filters/plankton_manual.xlsx reviewed), 7 PANABIO DOI rows in Final/datasets_metadata_manual.xlsx. Since then (2026-12-14 midday, NOT run in the pipeline): dataset table rework (Final/dataset_metadata.py; manual file one row per dataset) and GBIF EML metadata fix (NEW GBIF/gbif_dataset_metadata.R): see HARVEST.md START HERE "DATASET TABLE". AFTERNOON 2026-12-14 (user away): dataset table finished, remove column (Vedenin 2015/2022), Darwin Core renames acceptedNameUsage/verbatimIdentification (in Final/final.ipynb only), FULL RERUN `--from 3` ran steps 3-17, STOPPED at 18 (1 copy pair to decide, JC2-2 CB vs GBIF; suggestion copy), then `--from 18` + `--from 22` DONE 19:41: final 2,787,759 records, 653 datasets, 70 columns with eventDate (date day/month columns and dateSource dropped): see HARVEST.md START HERE "AFTERNOON 2026-12-14" + RUN LOG. Read the START HERE section of `HARVEST.md` first; open look-ups in MANUAL_LOOKUPS_2026-12-14.md; the notes below are older.

START HERE (end of 2026-12-12; details in the three notes below: FIXED / BUG / NEW DEDUPLICATION WORKFLOW):
- DONE today, NOT committed, NOT run for real: homonym fix (GBIF/gbifID_to_aphiaID.R + 143 cache rows), OG-20
  longitude correction (4 rows) + record_corrections.py rerun fallback, SOURCE_ERRORS OG-20/21/22. Earlier uncommitted
  files: see the older START HERE (merge_all, Recovery, OGSL, Corrections, filters, unique_stations_manual.csv ...).
- Clone scratch test of the depth/medusa/Beaufort work PASSED; every difference vs baseline explained (simulated medusa
  removals 4,183 + ~300 dedup copy swaps from the depth coverage rule; +26,330 depth flags; 133 S. Beaufort dredge
  records). The clone (scratchpad 850089635808 `clone/`) NOW HOLDS PROTOTYPE DEDUP OUTPUTS for steps 17-21 (its
  deduplicate.ipynb cell 11 replaced; originals in scratchpad 347243366742 `dedup_fill/clone_before/`).
- NEW DEDUP STEP BUILT (user decisions 2026-12-12: (a) 90 % cut-off + review file for pairs below it, (b) DROP all
  donor records as before, (c) topic-based comment carry-over as is). NOT committed: Deduplicate/dedup_fill.py (new),
  Deduplicate/deduplicate.ipynb cell 11 replaced (dataset_deduplication_manual.xlsx no longer read), NEW manual file
  Deduplicate/copy_pairs_manual.xlsx (14 pairs < 90 %, Claude's suggestion per pair: 9 copy, 5 not a copy; decision
  EMPTY -> USER fills; `git add -f`), filledFrom added to column_data_types.xlsx + glossary.xlsx, README review table,
  workflow.xlsx S5, CLAUDE.md. Backups scratchpad 347243366742 `backup/`. Scratch test in the clone: first run stopped
  as designed (14 undecided); then rerun with SIMULATED decisions (= suggestions, clone only) `--from 17`, log
  `dedup_fill/final_run.log` -> compare with `dedup_fill/clone_before/merged_all_final.parquet` (compare_methods.py).
  PASSED (13:24): final 2,738,468 vs 2,738,299 (+169), 670 datasets both; filledFrom 82,255; individualCount +24,302,
  samplingEffort +22,854, meshSize +29,402, startDayOfYear +21,935, depth +5,800, area +972, density +514, gear +993,
  flagged +727. Record changes = copy switches: "most records" replaces the old manual title choices (ZIN GBIF 13,360
  -> OBIS 13,458; Nansen Legacy NW Barents GBIF 2,510 -> CB 2,514 although the USER had chosen GBIF for its per-grab
  positions (positions are not filled: ask the user); ~25 small GBIF -> OBIS switches, "Deep-sea fauna" x13, JAMSTEC
  OBIS -> GBIF, Deep-sea Meiobenthos GBIF -> OBIS); SMF Tunicata +5 (not a copy: both kept); the rest from the station
  taxon-list stage. Script `dedup_fill/why_titles.py`, table `dedup_fill/compare_final_decided.xlsx`.
  KEEP COLUMN ADDED (user 2026-12-12: "add the keep column, also an explanation why that copy is kept"; NOT committed,
  NOT run in the clone): copy_pairs_manual.xlsx NEW sheet `titles` (all 132 multi-copy titles: copies + records,
  kept_by_rule, CURATOR keep (full copy or a sourceDatabase with one copy) + keep_why (required), kept, kept_because =
  "most records (n vs m in copy)" / "tie in records: source order" / "curator's choice: <keep_why>", previous_choice =
  old method's source (information), note); kept_because also in Deduplicate/dedup_fill_log.csv. Seeded on the clone's
  input (scratch script dedup_fill/seed_titles.py): Nansen Legacy NW Barents keep = GBIF d08d1487 (user's earlier
  choice: per-grab positions; then the pair CB->GBIF matches 59 %, still undecided); 30 titles differ from the old
  choice, 29 of them ties (old GBIF by coverage, now OBIS by order; values are filled either way). The file is now
  written only when its content changes; not_current keeps earlier rows. Tests (keeptest/t.py): stops on a bad keep and
  on keep without keep_why; source-only keep works; second write = no change.
  DECISIONS FILLED (user 2026-12-12): all 14 pairs decided: copy 9, not a copy 5 (Collection Tunicata SMF first "copy", changed to
  "not a copy" on the user's request: both copies kept; the others: DFO Quebec 2 OBIS keys, HLY1601 ROV vs
  TRAWL, Kröncke 1994 vs 1998, data_release_001); titles: only the Nansen Legacy keep = GBIF (confirmed). File valid
  (read_decisions passes).
  GIT (end of 2026-12-12): everything committed and pushed on v2: 3a8b546 (user), 5b49b05 (.gitignore `!*_manual.xlsx`:
  every curator file tracked, AU/ stays ignored; copy_pairs_manual.xlsx, medusa_manual.xlsx), 92ca74d (user: keep
  column code + docs), then Claude's commit with workflow.xlsx S5 (keep column) + this note.
  NEXT CHAT: (1) DONE (committed); (2) real run `python run_pipeline.py --from 4` (close xlsx; kernel/PATH as in
  CLAUDE.md; ~2 h); expected stops 10-12 (new AphiaIDs from the homonym fix), 18 (land check: 85.33 N 14.01 W,
  S. Beaufort 75-573); step 17 should pass (Jivaluk pair should now match >= 90 % -> moves to not_current);
  (3) after the run: check the dedup log (kept_because, filledFrom counts), compare the final with the previous real
  final; commit Recovery/cache/critterbase_fields_v2.sha256 + rebuilt cache when the user asks.
- (superseded by the line above) new dedup workflow defaults (Claude explained them; user decided (a)-(c) as above): (a) MIN_MATCH_SHARE 0.5 = same-title pairs below it are "not a copy" (both kept, no fill); test: 123 pairs
  >= 90%, 5 at 50-90%, 9 < 50% (data_release_001, DFO Quebec 2 OBIS keys, Kröncke 1994/1998, HLY1601 ROV vs TRAWL =
  not copies; Jivaluk = real copy that failed only by OG-20, now corrected; SMF Bryozoa/Porifera/Tunicata probably
  copies; IceAGE Cumacea partial); (b) donor records with NO counterpart kept (2,026; Nansen Legacy GBIF 851, MAREANO
  beamtrawl CB 225, CAS 158, Falk 118, Chukchi 89, Chirnov 65), ambiguous leftovers dropped (445); (c) donor flag
  comments carried over only by topic keywords (496 records). FOUND AFTERWARDS (pairs 50-90%: Nansen Legacy CB vs
  GBIF 60%, SMF Cnidaria 83%, SMF Polychaeta 88%, NIWA 89%, Belgian coastal area 80%): the Nansen Legacy copies have
  the SAME 126 events and counts, but CB gives one position per station (15) and GBIF each grab's own position (33,
  0.01-0.3 deg apart), so 847 GBIF records look like "no counterpart" although they are duplicates -> keeping
  no-counterpart records (default b) is risky; match levels need a looser position (e.g. taxon + date + count without
  position, or position within ~0.3 deg) before such records may be kept. CLAUDE'S RECOMMENDATION: one review file (one row per
  pair, decision columns "copy / not a copy" and "keep / drop records without counterpart", Claude's suggestion) for
  (a)+(b), pairs < 90% matched; keep (c). Then build it into Deduplicate/deduplicate.ipynb (replacing the manual title
  choice; filledFrom column -> column_data_types.xlsx, glossary.xlsx), decide what happens to the station taxon-list
  stage, scratch test, real run.
- NEXT real run must start at step 8 (homonym fix) or earlier (`--from 4`, source notebooks changed); expect stops at
  10-12 (new AphiaIDs), 17 (if the new dedup needs decisions), 18 (land check: Jivaluk 85.33 N 14.01 W, S. Beaufort
  75-573).

!! FIXED IN THE REPO 2026-12-12 (user: yes; NOT committed, NOT run): GBIF/gbifID_to_aphiaID.R has the homonym-safe
rule; GBIF/gbif_aphiaid_cache.csv: the 143 wrong rows replaced (retrieved "2026-12-12 (homonym fix)"; the 41 WoRMS
renames NOT changed). Backups scratchpad 347243366742 `backup/`. NEEDS a real run from step 8 (gbifID_to_aphiaID
fills GBIF/gbif_final.parquet from the cache); new AphiaIDs may stop steps 10-12 for review. Also done the same time
(user: yes): OG-20 corrected in Corrections/record_corrections_manual.xlsx (4 rows, step merge, matched by position
85.33/14.009167: decimalLongitudeStart and footprintWKT of OBIS feb3d6a4 + GBIF 23a554c4 -> 14.009167 W);
Corrections/record_corrections.py: rows whose records another row has moved are found by their comment on a rerun
(tested on the clone's merge copy: 507 records, second run 0 changes). The land check (step 18) will list the new
position 85.33 N 14.01 W once (GEBCO 1,079 m, water).
BUG FOUND 2026-12-12 (Claude, while the user was away): WRONG GBIF AphiaIDs
from HOMONYMS. `GBIF/gbifID_to_aphiaID.R` takes the valid_AphiaID of the FIRST record of worrms::wm_records_name(GBIF
canonical name); WoRMS often lists an unaccepted homonym first, so GBIF records get unrelated taxa: Spio -> Delavalia
(copepod), Alcyonium -> Botryllus (ascidian), Glycera -> Ichnopus, Janira -> Galathea, Phyllodoce -> Polyodontes,
Buccinum scalariforme -> Tritia lima, Anonyx nugax -> Anonyx sarsi (1,012 records in the OBIS/GBIF copy pairs alone).
The GBIF keys themselves are right. The wrong entries are in GBIF/gbif_aphiaid_cache.csv (seeded from the June
gbif_final.parquet) and the current code repeats it for new keys. Found via OBIS/GBIF copies of the same occurrence
(2,625 of 162,799 occurrenceID pairs with a different accepted taxon; 37 keys our mapping, the rest GBIF backbone
choices). Check of the whole cache (publisher LSID + GBIF name vs cached AphiaID): 55 keys WRONG (14,279 harvest
records), 30 suspect. Fix prepared in scratch: scratchpad 347243366742 `dedup_fill/gbifID_to_aphiaID_fixed.R`
(fuzzy = FALSE; pick accepted record in GBIF's phylum, then same phylum, then accepted, then first; tested on 14 keys:
all wrong ones fixed, others unchanged); full recheck of every cache key with this rule: `dedup_fill/recheck_cache.py`
-> `cache_recheck.csv`; classified in `cache_changes_classified.csv`: 184 of 12,885 keys change; ERRORS 143 keys /
16,302 harvest records (A homonym in another phylum 63 / 4,749, e.g. Edwardsia -> Sapphirina, Rossia (squid) -> a
diatom genus, Caprella -> Plekocheilus (snail), Owenia -> Teuthowenia (squid); B same phylum, other genus 39 / 5,057,
e.g. Hiatella -> Lyonsia, Prionospio plumosa -> Paraprionospio treadwelli; E misapplied "sensu" record listed first
36 / 6,473, e.g. Anonyx nugax -> A. sarsi, Pista maculata -> P. elongata, Cuspidaria rostrata -> C. microrhina; D 5 /
23 old id not checkable); NOT errors: F 41 keys / 23,362 records where WoRMS renamed the taxon since the June lookup
(Thyasira obsoleta -> Thyasirella obsoleta 10,460, Parathyasira equalis -> Rhombaxinus equalis 9,270): leave these
for a full nomenclature refresh (OBIS records with the same names still carry the old valid ids in
validated_nomenclature_manual.xlsx). Scratch cache with ONLY the 143 error fixes:
`dedup_fill/gbif_aphiaid_cache_homonym_fixed.csv`. To apply (user): replace the function in the repo script,
replace the changed cache rows, rerun from step 8 (gbifID_to_aphiaID) -> new AphiaIDs may need nomenclature /
functional-group review (steps 10-12 stop).

NEW DEDUPLICATION WORKFLOW (user idea, 2026-12-12 late evening; scratch report only, nothing in the pipeline changed):
per datasetTitle with >1 copy (copy = sourceDatabase + datasetKey) keep the copy with the MOST records and FILL its
empty values from the other copies; user decision: a new column `filledFrom` (donor copy + columns filled), not
flagged = True. DOI/citation/license/IDs/taxonomy stay with the kept record. Report script + output: scratchpad
347243366742 `dedup_fill/fill_report.py`, `dedup_fill_report.xlsx` (input: clone deduplicate input, 3,982,198 records).
Matching (version 2 of the report, same evening): occurrenceID (= verbatimID; shared by OBIS/GBIF copies, but 55 OBIS
+ 70 GBIF datasets have none, SOURCE_ERRORS OG-21; catalogNumber is NOT a link), then keys from most to least
specific on the records still unmatched, accepted only where unique in both copies: taxon + year + day + position
0.01 deg + min/max depth + count/density/biomass + lifeStage/sex, then fewer parts, then verbatimScientificName, then
without the day (AMBON 2017 CB dates 1 day earlier at 31 stations, OG-22); last, identical records paired (base-key
groups of equal size whose donor records are identical in every fill column). Matched 227,379 of 231,980 donor
records (occurrenceID 170,961); unmatched 4,601 (no counterpart 4,112, ambiguous 489). Column groups filled as a unit,
only if the filled members agree. Result: 132 titles, 269 copies; 83,141 kept records get values (depth 53,015, mesh
29,430, counts 24,294 mostly Offshore reference stations, days 21,189, area 968, density 552); 742 blocked by
contradictions (BOEM 2008 CB depth ranges). Open: (1) title groups that are NOT copies (9 pairs < 50% matched, e.g.
data_release_001, DFO Quebec 2 OBIS keys, HLY1601 ROV vs TRAWL, Kröncke 1994 vs 1998, SMF collections) -> match-share
threshold or review file; (2) 43 ties (tie-break OBIS); (3) keep donor records without counterpart (Jivaluk = OG-20
longitude sign, Nansen Legacy CB 40%); (4) 1,533 occurrenceID matches with a different acceptedAphiaID (GBIF backbone
route vs OBIS WoRMS; found to be partly OUR homonym bug, see the BUG note above); (5) donor flaggedComment carry-over
must be per topic. Station taxon-list dedup and cross-title copies not covered yet.
PROTOTYPE RUN (2026-12-12, Claude, user away): scratchpad 347243366742 `dedup_fill/dedup_fill.py` (defaults:
MIN_MATCH_SHARE 0.5 = below it the donor is "not a copy" and kept; donor records without counterpart KEPT, ambiguous
leftovers removed; filledFrom "<source> copy <datasetKey>: <columns>"; donor flaggedComment parts carried over only
when their words match the filled group, then flagged) replaced cell 11 of the CLONE's deduplicate.ipynb (original +
the clone's previous final in `dedup_fill/clone_before/`); clone `--from 17` passed (log `dedup_fill/proto_run.log`).
Final vs current method (`dedup_fill/compare_methods.xlsx`): 2,740,780 vs 2,738,299 records (+2,481), 711 vs 670
datasetKeys; filledFrom in 82,244 records; filled in the final: individualCount +25,223, startDayOfYear +24,251,
meshSize +29,651, samplingEffort +22,870, depth +7,800, gear +3,504, area +2,163, density +2,027, biomass +1,159;
flagged +901. Gains in records: kept donor records without counterpart (Jivaluk 1,140 = duplicates of station 41 with
the OG-20 sign error; Nansen Legacy GBIF 851; MAREANO beamtrawl CB 225; CAS 158; SMF collections). Losses: station
taxon-list dedup picks other winners because filled copies have more coverage (Arctic Ocean Diversity -526, ZIN -333:
lost to AOOS / Lomonossov Ridge / Svalbard-Makarov). The CLONE now holds prototype outputs (steps 17-21).

START HERE (2026-12-12 evening; depth columns, medusae, depth errors): the user committed most of it as 6df9b90
("medusa and depth review"). NOT committed: All_data/merge_all.ipynb (S. Beaufort depth factor), Recovery/recovery.ipynb
(PER_HAUL_RECORDS), OGSL/OGSL.ipynb (download fix), Corrections/record_corrections.py (rerun of position corrections) +
record_corrections_manual.xlsx (4 new rows), Filters/filters.ipynb, SOURCE_ERRORS.md (OG-18, OG-19),
LME_boundaries_2014/unique_stations_manual.csv (55 positions appended), CLAUDE.md, MIGRATION.md; `git add -f
Filters/medusa_manual.xlsx` (decided). a-b-h NOT committed: AU_GINR_addition/AU.ipynb, GINR.ipynb, column_data_types.xlsx,
Merge/merge_all.ipynb, Merge/column_data_types.xlsx (depth columns). Backups: scratchpad 988665366324 `backup/`.
- Depth columns (user decision): depthA_m/depthAType/depthB_m/depthBType REPLACED by Darwin Core minimumDepthInMeters,
  maximumDepthInMeters, verbatimDepth in all four source notebooks (GBIF: min/max = depth -/+ depthAccuracy, checked against
  verbatim.txt; CB: min/max of DepthStart/DepthEnd, verbatimDepth "DepthStart X; DepthEnd Y"; OGSL likewise), merge_all,
  Recovery, Deduplicate (coverage = max, else min), Final (stops on min > max or old columns), column_data_types,
  glossary, column_mapping, Corrections (Carey 11940 row split). a-b-h: AU, GINR, Merge converted (v1 input converted too).
- merge_all (new cell before the corrections): `DEPTH_FACTOR_BY_DATASET` x0.1 for ZIN (GBIF 5a0e9dc9, OBIS a145f369;
  SOURCE_ERRORS OG-18) and Southern Beaufort Sea 1971-75 (OBIS ad96e7c9, GBIF f2fefe8b; Wacasey et al. 1977 Fish. Mar. Serv.
  Data Rep. 41 Table 2, every depth = 1/10 of the data; OG-19); `DEPTH_MAX_M` 8109 (Aleutian Trench, user): deeper values
  emptied + flagged; min > max swapped + flagged (OG-17). All user decisions.
- Recovery: MoF depth (MOF_DEPTH) fills only records without depth; verbatimDepth text parsed (units m/ft/fathom; no unit =
  m assumed, flagged; "ca." flagged; "1,250" decided by GEBCO: thousands if <= 1.5 x bottom + 100 m, flagged); unparsed
  texts -> RECOVERY_DIR/verbatim_depth_unparsed.csv (785 word-only, e.g. "surface"). NEW `PER_HAUL_RECORDS` (user
  2026-12-12): the three S. Beaufort 1975 dredge hauls (134 OBIS / 133 GBIF records) are count + g dry weight PER HAUL
  (Wacasey Tables 109-111), not per m2: individualCount, biomassUnit g dw (-> g + dry), areaSampled 803 / 988 m2 (Table 3;
  75-574 aborted, no area). The grab records already had the right areaSampled (samplesize = Table 2).
- Corrections: S. Beaufort stations 75-572/75-573 (7 Aug 1975) have swapped longitudes in OBIS + GBIF (Table 1 + Fig. 1 +
  depths + GEBCO agree): 4 rows (user 2026-12-12), 141 OBIS + 140 GBIF records; record_corrections.py now finds records at
  the new position on a rerun (only those with the correction's comment). Tested on the clone's merge copy: 281 changed,
  rerun 0.
- Medusae (user: "medusa-dominated genera should be removed from plankton-type datasets"): NEW Filters/medusa_review.py +
  review file Filters/medusa_manual.xlsx (65 datasets, 5,238 records; 40 hydromedusa genera whose WoRMS stages are larva/
  polyp, Claude's list, check = x; suggestions: remove 4 (Arctic Ocean Diversity, WOD 2009, AOOS, ZMMU White Sea), keep 24,
  check 37); filters.ipynb last cell removes decided datasets' medusa records and STOPS while a dataset is undecided.
  USER: fill `decision` for all 65 and check the taxa sheet.
- OGSL.ipynb bug (found in the clone test): it downloaded the export only when the folder was missing, but the csv files
  are gitignored, so a fresh clone failed. Now downloads when one of the three csv is missing (tested: identical files).
- SCRATCH TEST (clone, scratchpad 850089635808 `clone/`): baseline = HEAD before this work, run to final, saved in scratchpad
  988665366324 `baseline/`. New code copied in (WITHOUT the 4 longitude rows: merge had already run), medusa decisions
  SIMULATED in the clone (suggestions; check = keep), steps 4-7 run, GBIF aphiaID filled from scratchpad
  `baseline_inputs/gbif_final.parquet` (instead of step 8), then `--from 9` (log scratchpad 988665366324 new_run_9.log):
  steps 9-13 passed (12 with the simulated medusa decisions); step 14 Recovery FAILED in the new MoF depth block (Int64
  series filled with floats: "cannot safely cast non-equivalent float64 to int64"); FIXED (`.astype("float64")` on the
  MoF depth roles, Recovery/recovery.ipynb) and restarted `--from 14` (log new_run_14.log): PASSED to final (2026-12-12
  09:58). RESULT vs baseline: 2,742,476 -> 2,738,299 records (GBIF -3,579, OBIS -598; CB, OGSL unchanged); -4,183 = the
  simulated medusa removals (Arctic Ocean Diversity 3,243, WOD 2009 857, AOOS 45, ZMMU 38); some GBIF<->OBIS copy switches
  in deduplicate (e.g. N. Atlantic POS196 echinoderms GBIF -> OBIS 219: coverage now counts min-only OBIS depths). Depth:
  min > max 0; records with any depth 1,588,341 -> 1,671,408 (verbatimDepth parsing, OBIS min-only); 3,759 swapped +
  flagged (Schulz Bank 3,174, Greenland 2006 555, ...); GBIF depth changed in 136,857 (old = mid-point, now min/max).
  S. Beaufort (OBIS copy kept) depth/GEBCO median 1.06, max 441 m; ZIN (GBIF copy kept) 1.04, max 1,073 m; deepest
  record 7,286 m (Murina hadal). Dredges: individualCount 1,162, areaSampled 803 / 988 m2, biomassUnit g. Value
  differences otherwise only flags (26k: verbatimDepth without unit, swaps). Not yet reviewed record by record: the
  copy switches (comparison script: scratchpad 988665366324 scripts/compare_final.py <old final> <new final>).
- DONE end of 2026-12-12 (user): Filters/medusa_manual.xlsx decided (32 remove; the 33 left empty = keep, written by
  Claude on the user's request); the 55 positions of LME_boundaries_2014/unique_stations_unreviewed.csv checked by the user
  (none on land) and appended to unique_stations_manual.csv with `remove` empty (Claude; backups scratchpad 988665366324
  backup/beaufort/). The next run will list one new position: S. Beaufort 75-573 corrected to 71.37 N 130.40 W (water,
  GEBCO 67 m). ON HOLD (user): Deduplicate/titles_review_2026-12-12.xlsx: the user wants to test a NEW DEDUPLICATION
  WORKFLOW first (next chat); don't transfer title decisions until then. NOTE: the clone test uses Claude's SIMULATED
  medusa decisions (4 remove), not the user's (32 remove): its medusa removals differ from what the real run will do.
- STILL OPEN after that: (1) DONE (medusa decisions); (2) user: commit both repos (`git add -f Filters/medusa_manual.xlsx`);
  (3) real run `--from 4` (source notebooks changed; step 8 ~1 h), after the new deduplication workflow is settled
  (possible stops: 17 titles, 18 land = the one new 75-573 position);
  (4) report OG-18 (ZIN) and OG-19 (S. Beaufort depths, swapped longitudes) to the publishers; (5) optional: review
  verbatim_depth_unparsed.csv; (6) the open items of the earlier START HERE below (land-check rows, titles review file).
- (2026-12-14: review file Filters/plankton_manual.xlsx built, see HARVEST.md; WOD 2009 Keep = R) LATER (user 2026-12-12): look into the PLANKTON-TYPE DATASETS in depth. Found so far: some OBIS/GBIF datasets
  are mainly plankton surveys with benthic taxa (e.g. Arctic Ocean Diversity, World Ocean Database 2009, AOOS, ZMMU White
  Sea), with hydromedusae, siphonophores and pelagic stages; NMNH 821cc27a has "surface" depths (shore collecting, but
  medusae mixed in); the depth > 6,000 m screen hit plankton datasets already removed (Keep R). Questions: which datasets
  are plankton tows (gear, depth = water column, abstract), whether their benthic taxa are real benthos or pelagic
  larvae/medusa stages, and whether to keep the dataset, filter by taxon/stage, or remove it (review file, as for medusae).

PREVIOUS START HERE (2026-12-12 day): user asked to commit/push (done: f79f585, incl. `git add -f`
Final/datasets_metadata_manual.xlsx + suggestions csv; AU file NOT added: AU stays out of a-b-b) and to fix workflow review
items 1-3. DONE (code), scratch test in scratchpad 850089635808 `clone/` (copy of the repo + data inputs):
- Item 1 CB IDs: the 249 hand-added Kröncke rows (ARK-VIII/3 1991, 45 stations) got unique IDs from 9,000,001 up in all six
  sheets of `CB/original.xlsx` + new column `BENTHMARC_note` (user: rows stay in the export, with a comment); CB.ipynb no
  longer fills IDs or writes the export (old cell 3 deleted), it STOPS on empty IDs, duplicate BiotaIDs, IDs missing
  from a parent sheet, or note rows with IDs below 9,000,001. Found: these records were filed under "Benthos ArcOD
  Sirenko (a)" (Project via the copied SubsetID 7827); they now move to "Kröncke (1994)" 99 + "(1998)" 147 records,
  values identical; all other CB records unchanged (SOURCE_ERRORS CB-5). Repair script scratchpad `cbids/repair.py`.
  Also fixed: Recovery's cache `Recovery/cache/critterbase_fields_v2.parquet` was never rebuilt when the export changed
  (now rebuilt when the export's sha256, stored in `critterbase_fields_v2.sha256`, differs).
- Item 2 stops: (a) Deduplicate cell 11 STOPS when a title in >1 source lacks a row for every copy or has no choice,
  or when the preferred source is no longer in the data (would have removed EVERY copy of the title); review file
  `Deduplicate/titles_without_decision.xlsx` (deleted when nothing is open). Now 11 titles (GBIF copies without a row;
  Claude's comparison scratchpad `titles11.csv`: keep OBIS 8, GBIF for Vestbrona + Delaware Mollusks (supersets),
  Nansen Legacy NW Barents CB->GBIF? (49 vs 19 positions)): USER DECIDES. (b) LME land check STOPS on positions not in
  unique_stations_manual.csv (OGSL exempt: `NO_LAND_CHECK_SOURCES`); now 11 positions / 15 rows (13 Shirshov GBIF,
  Vedenin + Carey corrected positions): USER REVIEWS, appends to the manual csv. (c) NEW `dataset_keys.py`
  (`check_dataset_keys`: UUIDs anywhere in UPPER-case settings + CRITTERBASE names in `CB_*` settings must be in
  All_data/merged_all.parquet), called in Recovery (settings cell + NOT_COUNT_VALUES), Date, absences, final (5 removal
  cells); all 77 Recovery keys found.
- Item 3: new cell in All_data/merge_all.ipynb (after the dtype cell, before corrections): empty/whitespace text -> NA in
  every text column, -999/-9999 -> NA in numbers (19 columns; gear 1,381,897, eventID 622,376, individualCount 35,749 ...).
  Checked first: station_definition/absences/Recovery group with dropna=False; no code compares with "" in a way that
  breaks. The -999 code in Deduplicate and Final stays (now no-ops).
- SCRATCH TEST PASSED (clone, steps 6 + 9-21; stops at 17 and 18 worked; decisions simulated in the clone only): final
  2,742,473 records as the real run, same count per source, 679 datasets (+ the two Kröncke datasets: 146 + 98 records
  moved from Sirenko (a) -244), no "" left (real final: gear "" 1,180,480, eventID "" 498,379 ...), counts/density/
  biomass/area/gearCategory/year/flagged identical.
- Later the same day: user decided the 11 titles (filled in the review file; Claude copied them into the manual file,
  sheet all_datasetTitles_summary 578 -> 589 rows; GBIF for Nansen Legacy NW Barents, Delaware Mollusks, Vestbrona; OBIS
  for the other 8; backup scratchpad backup/dataset_deduplication_manual_before_11titles.xlsx). Recovery: "cm^2" added to
  SAMPLE_SIZE_AREA_UNITS (only the GBIF Nansen Legacy copy d08d1487: 107.51 cm2 per core; SOURCE_ERRORS CB-16).
  User asked whether other title choices should change: screen of all 127 multi-source titles ->
  `Deduplicate/titles_review_2026-12-12.xlsx` (24 suggested switches GBIF -> OBIS: same records, OBIS has counts/day/
  area, e.g. Arctic soft-sediment macrobenthos 991, Nematodes central Arctic 494, RBINS x5, 13 "Deep-sea fauna of
  European seas"; 11 trade-offs): USER DECIDES (decision column), Claude transfers. If Offshore reference stations
  switch to OBIS: add the OBIS keys to Recovery DATASET_GEAR. Found: OBIS records with only minimumDepthInMeters have
  depth in depthB_m only; deduplicate's coverage looks at depthA_m (convention question, not changed).
- Depth columns (user asked 2026-12-12; DONE the same evening: replaced by Darwin Core min/max/verbatimDepth, see the newest START HERE): depthA/B mean different things per source.
  OBIS: A = maximumDepthInMeters ("maximum"), B = minimumDepthInMeters ("minimum") (final: both 218,929, only A 12,191,
  only B 10,445, none 32,838; A == B 151,671; A < B 3,759 = max < min, probably swapped in the source: suspected
  source error, SOURCE_ERRORS OG-17). CRITTERBASE: A = DepthStart ("start"), B = DepthEnd ("end") (A only 131,094,
  A+B 42,335, none 5,447). GBIF: A = GBIF's processed `depth` (how GBIF derives it from min/max not checked), no type,
  B never filled (A 1,168,506, none 1,118,357). OGSL: A = the export's single depth, no type (2,331). Suggested: one
  "sample depth" column filled the same way for all sources (e.g. maximum, else start, else single), and/or count
  depthB_m in deduplicate's coverage.
- STILL OPEN / NEXT (in order): (1) user: append the 15 land-check rows (LME_boundaries_2014/unique_stations_unreviewed.csv,
  remove = x on land) to unique_stations_manual.csv; (2) user: fill `decision` in Deduplicate/titles_review_2026-12-12.xlsx,
  Claude transfers to dataset_deduplication_manual.xlsx (openpyxl, backup first, verify with the step's check);
  (3) DONE: all fixes committed and pushed on v2 (user's bd1e058 + Claude's 50a2509, 2026-12-12; review xlsx files are
  gitignored, not needed in git). After the real Recovery run, commit the new Recovery/cache/critterbase_fields_v2.sha256
  with the rebuilt cache (when the user asks). NO real run since 2026-12-11_2138 (all real outputs are from before the fixes);
  (4) real run: BENTH_MARC_KERNEL=arctic-benthic-hotspots-conda, a-b-h .conda (+Scripts) on PATH, close xlsx files,
  `python run_pipeline.py --from 6 --to 6` then `--from 9` (~1 h; step 8 not needed). Scratch copy of the repo for tests:
  scratchpad 850089635808 `clone/` (5 GB; needs GBIF/*_data/verbatim/dwc_measurementorfact.txt copied in, done).
- Real run needed from step 6 (CB) after the user's decisions (titles, land positions): `--from 6 --to 6`, then
  `--from 9` (step 7 OGSL / 8 gbifID_to_aphiaID unchanged). Expect stops at 17 and 18 until decided.

PREVIOUS START HERE (morning 2026-12-12): THE REAL RUN IS DONE. Final/merged_all_final.parquet = 2,742,473 records, 677
datasets, 73 columns (run 2026-12-11_2102 steps 12-21 -> 2,742,374; then `--from 17` 2026-12-11_2138 with the
deduplicate fixes + 8 title choices -> 2,742,473). Sources: GBIF 2,286,863, OBIS 274,403, CRITTERBASE 178,876, OGSL 2,331.
Checks passed: 0 records without acceptedScientificName; year missing 1.86%; flagged 124,623. OGSL: 2,331 box-core
records, all areaSampled 0.125 (flagged as assumed), gearCategory corer, density ind/m2 + count 2,138, biomass wet 2,331.
Dedup fix effect on the final file vs the first run: gearCategory +2,053, density +91, individualCount -1,342 (record
mix of titles; NOT a loss of counts: see -999 below). Land check: 55 unreviewed positions (OGSL 40 = no check, user;
CB 2 = the two corrected positions Vedenin/Carey; GBIF 13 = Shirshov collections, as in the dress rehearsal).
Final/datasets_metadata_manual.xlsx created by the first real run of final cell 48 (111 rows: OBIS 92, CB 15, GBIF 4):
curator review + `git add -f`. MoF/mof.ipynb DELETED (user decision 2026-12-10; in git history).
Corrections found after the first notes below were written: (1) the "+28,868 counts" of the deduplicate test were
mostly -999 placeholders (NOAA Deep-Sea Coral OBIS copy, 35,749 values; Final/final.ipynb empties -999 only at the end):
real counts after dedup old 2,792,490 vs fixed 2,792,477. Deduplicate cells 10 + 14 now also treat -999 as missing
(scratch test: same station choices as the real rerun, so no further rerun needed). Better: empty -999 right after the
merge, so Recovery can fill those counts (review item 3). (2) SOURCE_ERRORS CB-5 is NOT a CRITTERBASE error (see review
item 1). (3) GBIF password in the public repo: see SECURITY above.
NOT COMMITTED (user commits): Deduplicate/deduplicate.ipynb (fixes), notebook outputs of steps 17-21,
Final/dataset_metadata_cache.json, MIGRATION.md, SOURCE_ERRORS.md, MoF/mof.ipynb deletion; Final/datasets_metadata_manual.xlsx
needs `git add -f`. Copy of the first final file (before the dedup fix): scratchpad 850089635808 final_before_dedupfix.parquet.
NEXT: read "Workflow review" and "New OBIS/GBIF harvest" below and decide; then the AFTER THE RUN items (2) OGSL vs CB
Archambault box cores, (4) commit.

Night notes 2026-12-11/12 (Claude worked alone while the user slept):
- Real run 2026-12-11 evening: `--from 4` (logs/pipeline/2026-12-11_1959) stopped at step 12 as planned (29 new AphiaIDs);
  user appended validated_nomenclature_new.xlsx -> `--from 11` (2026-12-11_2048) stopped at 12 (16 accepted ids) -> user
  appended functional_groups_new.xlsx (Halocypridina 150187 remove = x, user: consistent with Halocyprididae; suborder
  also has rare benthic Thaumatocypridoidea) -> `--from 12` (2026-12-11_2102) running steps 12-21 with the OLD
  deduplicate code. USER REQUEST: when it ends, rerun `--from 17` (deduplicate fix + 8 title choices below), then (a)
  review what should still be improved in the workflow, (b) assess how cumbersome a new OBIS/GBIF harvest is now that
  GBIF has changed its taxonomic backbone; write both into the md files (this file; a separate review section).
- Changes made tonight (NOT committed): validate_nomenclature.r and functional_groups.r write the *_new.xlsx with the
  manual file's columns in its order (paste as is; tested); functional_groups.r fills scientificname (valid_name of the
  nomenclature file, else WoRMS wm_id2name; was always empty; tested); functional_groups_manual.xlsx: all 16,609
  scientificname filled (13,317 own row, 6 valid_name, 6 WoRMS API; backup scratchpad 850089635808 backup/);
  validated_nomenclature_manual.xlsx: non-breaking spaces removed from valid_name L5386 Desmacidon, L5815 Leptognathia
  (only 2 cells; data was not affected); SOURCE_ERRORS CB-5 extended (Sirenko (a) ARK-VIII/3: 253 records of 46 stations
  share SubsetID 7827 = one eventID; their BiotaIDs collide with TD1 etc.).
- DEDUPLICATE BUG FIXED (cells 10 + 14 of Deduplicate/deduplicate.ipynb): coverage counted gear '' (1.29 M records) as
  filled, so the station dedup kept GBIF copies with '' gear over OBIS copies with counts. Scratch test (scratchpad
  850089635808 dedup_test/, old code = real step 17 exactly): kept records -22, individualCount +28,868, real gear +749,
  density +91; 62 titles change copy. Deduplicate/dataset_deduplication_manual.xlsx: 8 title choices changed (user,
  2026-12-11, Claude's check of the 18 titles whose June choice differs from the new report): GBIF for Collection
  Bryozoa/Cnidaria/Polychaeta/Porifera/Tunicata SMF and Crustacea ZMK (GBIF copy is a superset: more specimens; June file
  had no GBIF row for them; GBIF rows added) and DFO Central and Arctic Multi-species (same 4,194 events, GBIF +1,312
  records incl. 1,041 Strongylocentrotus absent from the OBIS harvest); OBIS for ZISH (OBIS has counts). The other 10:
  OBIS kept (same records; OBIS has startDayOfYear/counts). Table: scratchpad titles18.csv. Backup:
  backup/dataset_deduplication_manual_before_titles.xlsx. Not changed: conflicting_datasetTitles sheet (not read).

## Workflow review: what should still be improved (Claude, 2026-12-11 night, after the real run; nothing decided)

Ranked by risk to the data. Each item: problem -> suggested fix. Items 1-3 DONE 2026-12-12 (see START HERE).
1. `CB/CB.ipynb` makes wrong IDs and changes its input: `fill_ids` (cell 2) gives rows without IDs the ID of an
   unrelated row with the same local number (249 Kröncke ARK-VIII/3 records: duplicate BiotaIDs, one SubsetID = one
   eventID for 46 stations; SOURCE_ERRORS CB-5, now marked as OUR error) and cells 2-3 write the result back into the
   CRITTERBASE export `CB/original.xlsx`. -> new unique IDs only (above the maximum, one per station/device/sample/
   subsample/subset/biota), never overwrite the export (write a new file), and keep hand-added rows in a separate file
   instead of editing the export (a new CRITTERBASE export would otherwise lose them). Needs a rerun from step 6; the
   249 records get new sourceID/eventID.
2. Silent gaps (should STOP with a review file, like the other steps): (a) Deduplicate: a title in >1 source without a
   row in `dataset_deduplication_manual.xlsx` keeps all copies; the June file had no GBIF row for 7 titles, so those
   choices were made without seeing the GBIF copy -> stop on titles without a decision for every copy, and on a decided
   source that is no longer in the data; (b) land check: new positions only listed; (c) hard-coded datasetKeys in
   Recovery/Date/absences/final settings break silently when a dataset is republished -> one check that every key in
   the settings exists in the input (Recovery does this for its decision files only).
3. Empty text vs missing: 1.29 M records have gear "" (not NA); coverage counted it as filled (deduplicate fixed
   2026-12-11, cells 10 + 14). Other text columns probably have the same (final file: 1,180,480 gear ""). -> turn "" /
   whitespace into NA once, right after the merge (check station_definition.py and a-b-h first: gear is part of a-b-h's
   station key), so the final file has no "". Same for numeric -999 (individualCount, NOAA Deep-Sea Coral OBIS 35,749):
   empty it right after the merge instead of in Final/final.ipynb (to-do 8): Recovery fills only empty values, so it
   cannot fill counts that are -999 now, and every step before final sees -999 as a value.
4. GBIF harvest robustness (see the next section): explicit checklist for the taxonKey predicate, occurrenceStatus
   PRESENT/Detected, AphiaIDs from scientificNameID + WoRMS taxamatch instead of the frozen GBIF backbone.
5. Reruns from the middle are fragile because notebooks overwrite their input or write the same file several times
   (deduplicate cells 2/6 write into Filters/merged_all_no_absences.parquet; LME, GEBCO, Geo, final overwrite
   theirs; MoF/Final cells applied twice if rerun). -> one new output file per step (to-do 8), then any `--from` is safe.
6. Review loop ergonomics: (a) when nothing is new, validate_nomenclature.r/functional_groups.r leave the OLD *_new.xlsx
   on disk (risk of pasting twice) -> delete it when nothing is new; (b) functional groups: `remove` = x on ANY stage row
   removes the whole taxon (filters cell) -> say so in the file's readme, or decide per stage; (c) runner: check for
   Excel lock files (~$*.xlsx) of the manual files before starting, and print which review file to open when a step
   stops (it already names the log).
7. Run-to-run comparison: after final, write a report of records per dataset vs the previous release and flag large
   changes (the v1-vs-v2 table was made by hand; with new harvests this is the main check).
8. Tidy: (`MoF/mof.ipynb` deleted 2026-12-12), `GBIF/gbif_final - Copy (2).parquet`, the old
   OGSL csv once the release is out; README section on GBIF credentials in ~/.Renviron (security note at the top).
9. Still open from before (decisions): flag categories (user: wait); biomass unit conversion (deferred); stable record
   IDs (sourceDatabase + sourceID, v1->v2 lookup); a-b-h reading a-b-b's manual files; areaSampled unit Falk 1976 /
   Megabenthos Greenland; PANGAEA_LICENSE_FROM; curator review of Final/datasets_metadata_manual.xlsx; OGSL vs CB
   Archambault box cores (duplicates?); report OS-1/OS-2 to OGSL; README/glossary/manuscript numbers at release.

## New OBIS/GBIF harvest: how much work, and GBIF's new taxonomic backbone (assessment 2026-12-11 night)

User asked: how cumbersome is a new harvest now that GBIF changed its backbone? Sources: GBIF data blog (J. Waller)
"How to migrate from the legacy GBIF Backbone Taxonomy to Catalogue of Life Extended Release" 2026-06-23
(https://data-blog.gbif.org/post/catalogue-of-life-taxonomic-backbone/) and "Recent breaking changes to SQL downloads
to support the COL XR" 2026-10-14 (https://data-blog.gbif.org/post/sql-downloads-col-xr/); COL news 2026-06-18
(https://www.catalogueoflife.org/2026/06/18/col_taxonomic_reference_gbif). Not confirmed here (test needed): the
current default of rgbif occ_download and which taxonomy the DwC-A occurrence.txt columns use.
- Facts: GBIF.org uses the Catalogue of Life eXtended Release (COL XR, checklistKey 7ddf754f-d193-4cc9-b351-99906754a03b,
  alphanumeric keys, e.g. Q2M4) as its default since June 2026. The legacy GBIF backbone (numeric keys) was last updated
  in 2023 and is frozen. Occurrences are classified against both. As of 2026-06 rgbif/pygbif still default to the
  legacy backbone ("will likely switch ... in the near future"); SQL downloads switched on 2026-10-14 (numeric-key
  queries return 0 records). rgbif name_usage()/name_lookup() serve only the legacy backbone (no checklistKey); COL XR
  names via the rcol package (col_usage). Announced for SQL downloads: occurrenceStatus PRESENT/ABSENT -> Detected/
  NotDetected (unclear whether DwC-A downloads follow).
- What this means for our code:
  1. `GBIF/GBIFharvest.R` selects with `pred_in("taxonKey", taxon_keys)` = 20 LEGACY numeric phylum keys. Works while
     rgbif defaults to the legacy backbone; when the default changes, the predicate may match nothing or other taxa.
     FIX: pass the checklist explicitly (legacy backbone dataset d7dddbf4-2cf0-4f39-9b2a-bb099caae36c, or COL XR keys of
     the 20 phyla + checklistKey 7ddf754f...), and STOP if a download has far fewer records than the previous harvest.
  2. The harvest keeps `occurrenceStatus == "PRESENT"` (2 places): if the value becomes "Detected", EVERY record is
     dropped silently. FIX: compare case-insensitively, accept PRESENT/Detected, stop when the result is empty or an
     unknown status appears. Same for `Filters/absences.ipynb` (reads lower-cased status) and OGSL.ipynb.
  3. `GBIF/gbifID_to_aphiaID.R`: acceptedTaxonKey -> rgbif::name_usage (legacy only) -> canonical name -> WoRMS
     wm_records_name (first hit). With legacy keys it keeps working, but names added to GBIF after 2023 are not in the
     legacy backbone (records fall back to a higher rank or stay without AphiaID); if the download returns COL XR keys
     the script breaks (as.integer() of 'Q2M4' = NA -> no AphiaIDs, 100% of GBIF records) and the cache (numeric keys)
     is useless; a full uncached run = 17,474 keys x ~0.8 s = ~4 h.
     BETTER (suggested): take the AphiaID from the record where the publisher gives it: in the current harvest 43.7% of
     GBIF records have a WoRMS LSID in scientificNameID (7,909 AphiaIDs); match the rest by name (scientificName /
     verbatim) with WoRMS taxamatch in batches (wm_records_taxamatch, 50 names per call), cached by name. This removes the
     GBIF taxonomy from the pipeline (OBIS records already come with WoRMS AphiaIDs). Compare old vs new AphiaIDs on the
     current harvest before switching (expect differences where GBIF's backbone matched a different homonym/rank).
  4. OBIS harvest (robis occurrence() by 19 WoRMS phylum AphiaIDs + MoF) is NOT affected by the GBIF change. It pages
     through the API (millions of records with MoF: hours); OBIS full exports would be faster but lack the polygon
     filter.
- How cumbersome overall: the code changes above are ~half a day (1-2 are small; 3 is the main work + a comparison).
  The curator review loop after a new harvest is the larger part and is already scripted (each stops with a file):
  new datasets (Datasets/datasets_new.xlsx), new AphiaIDs (nomenclature, functional groups), low-resolution datasets,
  new gear strings, count/density candidates, observedindividualcount, individuals-per-area datasets, absences
  TABLE_DATASET_DECISIONS, Recovery orphan decisions, dataset metadata review. GAPS that do NOT stop: new duplicate
  dataset titles in Deduplicate (all copies kept silently: should stop like the others), new stations for the land
  check (listed only), hard-coded datasetKeys (break silently if a dataset is republished under a new key).
  Expect 1-3 days of curator work for a harvest a year newer (mostly new datasets and AphiaIDs), + ~1 h runtime for
  look-ups and the API caches.

Previous START HERE (end of 2026-12-11; next chat = the REAL RUN, started by the user at home): everything is
committed and pushed on `v2` (last commits 0ef1f98 dataset metadata [user], e4f7120 OGSL, 28f56f2 notes, then this
START HERE update); working tree clean. Nothing has been run for real since the 07:12 run of 2026-12-11 (final 2,747,279 with the OLD OGSL trawl data).
HOW TO RUN: close all xlsx files; from the repo root, BENTH_MARC_KERNEL=arctic-benthic-hotspots-conda and the a-b-h
.conda (+ .conda/Scripts) on PATH; `python run_pipeline.py --from 4` (`--list` shows the 21 steps; logs in
logs/pipeline/<date_time>/progress.txt). ~2 h (step 8 gbifID_to_aphiaID.R ~1 h of uncached GBIF look-ups).
EXPECTED STOP at step 12 (Filters/filters.ipynb, taxa_without_decision.csv): ~30 new OGSL AphiaIDs (scientificNameID).
Step 10 will have written Validate_nomenclature/validated_nomenclature_new.xlsx: user reviews (remove/flagged), appends
to validated_nomenclature_manual.xlsx; then `--from 11` (functional_groups.r -> functional_groups_new.xlsx, review,
append to functional_groups_manual.xlsx); then `--from 12`. Other possible stops: a step's own message (new gear
string, count/density candidate, low-resolution dataset...). If a step fails: read its log, fix, rerun with --from
(from step 17 if deduplicate failed, from 18 if LME..final failed: those overwrite their input).
EXPECT: final count LOWER than 2,747,279 (OGSL 7,236 trawl records in the old final -> up to 2,334 box-core records;
user: fewer is OK); also repairs OBIS/merged_OBIS.parquet (Disko Fan counts 3x; see "Done: rerunnable by others").
First real run of final.ipynb cell 48 (dataset metadata): creates Final/datasets_metadata_manual.xlsx (needs `git add
-f`) and Final/datasets_metadata_suggestions.csv.
AFTER THE RUN: (1) check the OGSL records in the final file (count, flags "areaSampled 0.125 m2 ... assumed", density/
biomass, gearCategory corer, AphiaIDs resolved); (2) PLAN item below: OGSL vs CRITTERBASE Archambault Beaufort box
cores (duplicates?); (3) unique_stations_unreviewed.csv: ignore OGSL positions (user: all in the water); (4) commit the
notebook outputs if the user wants; (5) delete MoF/mof.ipynb (user decision 2026-12-10).
STILL OPEN (from the metadata session, not decided): areaSampled without unit for Falk 1976 / Megabenthos Greenland
(unit or empty); PANGAEA_LICENSE_FROM gbif vs datacite (Final/dataset_metadata.py, SOURCE_ERRORS PG-4); the
curator review of Final/datasets_metadata_manual.xlsx after the run (109 rows in the scratch test); report OS-1/OS-2
(SOURCE_ERRORS) to OGSL.

Done: OGSL INPUT REPLACED (2026-12-11 evening, user; committed e4f7120, NOT run for real): input is now the public Darwin Core
export `OGSL/DwC_ulaval_biome_amd_v1/` (doi 10.26071/805a32b6-347b-49e0, CC-BY 4.0), replacing
`Archambault_biodiversity_data_long_2026_03_11_CP.csv` (7,257 trawl records; file still on disk, no longer read).
v1 = 2,334 box-core occurrences at 43 events (2007-2018; the export's trawl events have no species yet). `OGSL/OGSL.ipynb`
REWRITTEN (old version in git; builder script in scratchpad 806277054152 `build_ogsl_nb.py`): downloads the zip when the
folder is missing; aphiaID = scientificNameID (acceptedNameUsageID wrong for 4 species: SOURCE_ERRORS OS-1); measurements
matched on eventID + sequence number where the occurrenceID differs (OS-2); writes density/densityUnit ind/m2,
biomass g/m2 + biomassType wet directly (Recovery's old OGSL rule REMOVED, user 2026-12-11);
ASSUMED + FLAGGED (user 2026-12-11): box cores 0.125 m2 -> areaSampled 0.125 m2 (all 2,334 records), individualCount =
density x 0.125 (2,141; all whole; the lab's CB box cores Beaufort 2009-2011 Archambault are 0.125 m2); setting
SAMPLED_AREA_M2; old csv KEPT on disk (user); taxa inquirenda the export raises to genus (Halitholus yoldiaearcticae 17,
Aricidea nolani 6, Nuculana radiata 1) KEPT AT SPECIES (user 2026-12-11, option A: as for all sources; WoRMS status shows
in taxonomicStatus);
sieveFraction_µm 500; gear boxcore -> gearCategory corer. Scratch test passed (local files and download identical).
final.ipynb abstract + "Limitations" sentence; dataset_info.xlsx citation (user's English one) + published 2026-04-20.
Gear/gear_categories_manual.xlsx: row `boxcore` (corer, infauna) added on the user's request (backup scratchpad
806277054152 `backup/`). The real run will STOP for review at: ~30 new
AphiaIDs (validate_nomenclature.r / functional_groups.r -> *_new.xlsx, filters stops until appended).
PLAN, AFTER THE REAL RUN (user 2026-12-11): check OGSL box cores against CRITTERBASE "Benthos Beaufort Sea 2009/2010/
2011 Archambault" box corers (same lab, 0.125 m2; OGSL has amd2010 31 and amd2011 331 records): same station + date ->
duplicates? deduplicate's title dedup does not see them (different titles); its station taxon-list dedup might. If they
are copies: decide which source to keep. Also the earlier trawl input overlapped CB "Megabenthos Canadian Arctic
Archambault" 2007-2008 and the Beaufort 2009-2011 Agassiz trawls; no longer relevant while OGSL has no trawls.
PLAN, AT RELEASE (user 2026-12-13, reviewer of the data paper): once the database is FINAL, link every source dataset
to the Zenodo record with DataCite relatedIdentifiers relation IsDerivedFrom (DOI, else URL; built from
Final/datasets.xlsx; also the GBIF download DOIs; via the Zenodo API, check its limit on related identifiers first) and
register a GBIF derived dataset (GBIF dataset keys + record counts -> Zenodo DOI). Mention it in the reviewer response.
PLAN, AT RELEASE (user 2026-12-11): update README line 21 ("Data from OGSL were obtained from the laboratory of P.
Archambault (personal communication, 11 March 2026)") and the manuscript (describes the old OGSL trawl data): now the
public Darwin Core export, box cores only, cite Archambault, Grant & Treau De Coeli (2026) doi
10.26071/805a32b6-347b-49e0; mention the assumed 0.125 m2 box-core area. OGSL positions need NO land check (user: all
in the water); ignore them in `LME_boundaries_2014/unique_stations_unreviewed.csv`.

Previous START HERE (2026-12-11 afternoon; metadata work since committed in 0ef1f98): the dataset-metadata work (section "Done: dataset table metadata" below)
is NOT committed: Final/final.ipynb (new cell 48), Final/dataset_metadata.py, Final/dataset_metadata_cache.json,
Final/datasets_metadata_suggestions.csv (gitignored: `git add -f`), glossary.xlsx, SOURCE_ERRORS.md (CB-15, PG-4,
OG-16), MIGRATION.md; a-b-h: environmental_position_checks.ipynb `citation` removed from its column list (not
committed; a-b-h also has an unrelated uncommitted change in Presentation/status_overview_2026-12-10.html, not
Claude's). The user cannot start the real run yet. Suggested to the user BEFORE the run (none decided yet): (1) DONE (OGSL input replaced, see above); (2) unit for areaSampled of Falk
1976 / Megabenthos Greenland (or empty); (3) PANGAEA_LICENSE_FROM gbif vs datacite; (4) offered: copy the scratch
review file (scratchpad 237456955061 `nbtest/Final/datasets_metadata_manual.xlsx`, 109 rows; may be gone: then
rebuild by running cell 48's code on a scratch copy) to `Final/datasets_metadata_manual.xlsx` so the user can fill it
before the run; (5) commit first if the user asks. Run time `--from 4`: ~2 h (step 8 ~1 h of uncached GBIF look-ups,
other steps ~1 h, metadata step a few minutes with the cache). Close all xlsx files before the run.
Previous START HERE (end of 2026-12-11 morning): last commit 38b5ead on `v2` (pushed): all "rerunnable by others" work committed, fresh-clone
test PASSED (see "CLONE TEST PASSED" in "Done: rerunnable by others"). NEXT: (1) real rerun `python run_pipeline.py
--from 4` (BENTH_MARC_KERNEL=arctic-benthic-hotspots-conda, a-b-h .conda on PATH; ~2 h, step 8 ~1 h of GBIF look-ups):
repairs OBIS/merged_OBIS.parquet (Disko Fan counts 3x) and fills the GBIF copy's counts; expect final 2,747,279;
then commit the notebook outputs if the user wants; (2) open: areaSampled without unit for Falk 1976 and Megabenthos
Greenland (both copies); (3) OGSL input replacement (reminder above) before the manuscript; delete MoF/mof.ipynb
after the rerun (user decision).
Older state: (state at the end of 2026-12-10, last commit 28255db on `v2`, pushed; NIGHT WORK below committed as 3458d8d, pushed:
specificEpithet + taxonomy fix, date step, record-level gear fixes, runner draft, full scratch dress rehearsal passed;
read its OPEN QUESTIONS first): Recovery's count/density and
biomass work is done (see the "Done" sections; biomass unit conversion deferred by the user). Record corrections
(positions/depths) are set up in `Corrections/` and applied at the end of the merge step. Nothing has been run for
real since the merge: the full rerun from `All_data/merge_all.ipynb` is still to come. Gear step (item 3d) built
2026-12-10 and FULLY DECIDED the same day, see "Done: gear step" and "Done: gear decisions". Item 2 flag categories waits for the user. Errors found in the source data are listed in
`SOURCE_ERRORS.md` (add every new one there; the user reports them). Latest Recovery scratch output (may be gone):
scratchpad 329098462897 `test/` (Recovery + gear step, 2026-12-10).

## Done: dataset table metadata (session 2026-12-11 afternoon; NOT committed, NOT run for real)

User asked to fill and standardize `Final/datasets.xlsx` (DOI, license, bibliographicCitation above all). User
decisions 2026-12-11: license = SPDX code + new column `licenseURL` (accessRights keeps the source statement);
CRITTERBASE license from the dataset DOI, else the curator fills it; DOIs of papers -> new `relatedPublicationDOI`
+ `relatedPublication` (APA citations; replaces the always-empty `citation`); OBIS datasets: only their own DOI, NOT
the DOI GBIF mints (GBIF datasets do use GBIF's DOI, e.g. Plazi datasets whose `doi` field is the article).
- NEW `Final/dataset_metadata.py` (`complete_datasets`, `write_datasets`, `write_manual`), called by a NEW cell 48 of
  `Final/final.ipynb` (after the dataset removals; must stay the last cell writing datasets.xlsx: it adds sheets
  `sources` + `readme`). Fills only empty values: GBIF dataset/organization API, OBIS API (+ its GBIF registration for
  license/publisher/country), DataCite (license, date, related publications), IPT EML DOIs, DataCite title search
  (identical title >= 40 characters, Dataset/Collection, not GBIF/re3data; Zenodo concept+version -> newest version),
  doi.org APA citations; OBIS datasets without a citation get one constructed from OBIS creators/date/title (14).
  Standardizes DOI (bare, lowercase), dates, ISO countries (ZZ -> empty), HTML/whitespace. Cache
  `Final/dataset_metadata_cache.json` (NEW, 3.3 MB, seeded 2026-12-11, refetch after 365 days).
- NEW manual file `Final/datasets_metadata_manual.xlsx` (curator columns DOI, license, bibliographicCitation, url,
  published, publisher, publishingCountry, relatedPublicationDOI/Publication, curatorSource, curatorNote win; a curator
  DOI is looked up first so its license/citation follow; invalid license code stops the step) and NEW
  `Final/datasets_metadata_suggestions.csv` (Claude's findings, shown in column `suggestion`). Both gitignored types:
  `git add -f`. The manual xlsx does not exist in the repo yet: the first real run of final.ipynb creates it.
- Scratch result (input: current Final/datasets.xlsx, 678 datasets; scratchpad 237456955061 `nbtest/`, `run1/`):
  empty DOI CB 2->10 (article DOIs moved out; 41 of 51 now dataset DOIs, 21 PANABIO PANGAEA exports + Cold seep
  Zenodo found by title), GBIF 0->2, OBIS 121->89; license CB 51->15, OBIS 106->1, OGSL 1->0; citation CB 51->10,
  OBIS 15->0; publisher OBIS 97->5; abstract GBIF 204->107. Licenses: CC-BY-4.0 452, CC0-1.0 135, CC-BY-NC-4.0 72,
  CC-BY-3.0 3, empty 16. Review file: 109 rows (CB 15, GBIF 4, OBIS 90; mostly "no DOI").
- OPEN FOR THE USER: (a) `PANGAEA_LICENSE_FROM` in dataset_metadata.py: 108 old PANGAEA datasets are CC-BY-3.0 in
  PANGAEA's DataCite metadata but CC-BY-4.0 in GBIF (GBIF's 2016 import script; SOURCE_ERRORS PG-4); now "gbif";
  (b) suggestions to accept (Archambault & Cusson DOIs 10.1594/pangaea.964260 / .964258, TUNU CC-BY-4.0); (c) licenses
  not findable here: AMBON 2015/2017 + ANIMIDA III (NCEI: no licence stated), BLE-LTER (EDI blocks bots), 8 CB
  datasets digitized from papers (Chikina, HLY1601 x3, Vedenin 2015/2020/2022, Charrier): ask CRITTERBASE; the
  CRITTERBASE portal (critterbase.awi.de) refused connections from here; (d) license conflicts SOURCE_ERRORS OG-16;
  (e) OBIS publisher from the GBIF registration's publishing organization (else OBIS institutes): OK?
- glossary.xlsx sheet Datasets updated (new rows sourceDatabase, licenseURL, relatedPublication(DOI); accessRights and
  rightsHolder descriptions were SWAPPED, fixed; 'published ' trailing space). Backup scratchpad `backup/`.
- a-b-h consequence: `Environmental_position/environmental_position_checks.ipynb` required a `citation` column in
  `BENTH-MARC/BENTH-MARC_datasets.xlsx`: removed from its column list (user, 2026-12-11; works on v1 and v2; a-b-h
  not committed).

## NIGHT WORK 2026-12-10/11 (Claude alone while the user sleeps; progress log, update after each part)

User's request (2026-12-10 evening): work self-sufficiently through pipeline steps that need no decisions; save
progress here regularly. Rules: scratch copies only (scratchpad
`C:/Users/hamod4691/AppData/Local/Temp/claude/s/329098462897/scratchpad/`), never overwrite pipeline data, never edit
the user's manual xlsx (new review files are fine), no commits; open questions go to a list for the user.
Plan: (1) specificEpithet step (decision 2); (2) port a-b-h `Date/date.ipynb` (to-do 6), compare on scratch;
(3) if time: pipeline runner draft (to-do 8).
Uncommitted before the night: record-level gear fixes + Degen (see "Done: record-level gear fixes").
Progress:
- Degen 2012 PS80/165-9 gear GKG -> Box corer: decision apply (user, before bed); tested in memory (9 records).
- (1) specificEpithet: NEW `Filters/taxonomy.py` (accepted_taxonomy, fill_specific_epithet) + `Filters/filters.ipynb`
  new cells 9-10 after the taxonomy cell. BUG FOUND AND FIXED in filters cell 8: taxonomy was mapped from the FIRST
  row per valid_AphiaID of validated_nomenclature_manual.xlsx, which is a synonym's row for 45 accepted taxa: taxonRank
  wrong in 17,262 records (e.g. Tisbe furcata furcata = Species), taxonomicStatus 20,066 (e.g. 'alternative
  representation', 'superseded combination' on accepted names), genus 1,841 (Conasellus phreaticus had Caecidotea),
  family 81, isMarine 1,135, isBrackish 209, taxonomicIssue 3,524. Now the accepted taxon's own row (13 accepted ids
  have none: first row, listed). Explains a-b-h's hand rank fixes in Subspecies/subspecies.ipynb (136229 etc.).
  Epithet test on Filters/merged_all_filtered.parquet: filled 2,785,513, replaced 12,788 (OBIS whole names
  'Balanus crenatus' -> crenatus, spellings holmi -> holmii, gaimardii -> belcheri), emptied above species 41,126;
  153 infraspecific taxa all with a species parent (39 via WoRMS API, cache `Filters/specific_epithet_worms_cache.csv`,
  new). Old (HEAD) vs new filters notebook, full scratch runs (scratchpad `epithet/`, paths replaced): both pass;
  same records removed (rule logs identical; 4,037,174 after low-res); differences only taxonRank 17,262 (Species ->
  Subspecies 14,487, Subspecies -> Species 1,268, Species -> Genus 1,133 = Leptognathia, Infraorder -> Superfamily 358),
  taxonomicStatus 20,066 (-> accepted / temporary name), genus 1,841, family 81, taxonomicIssue 3,524 (synonym reasons
  gone), isMarine 1,135, isBrackish 209, validAuthority 1,133 (Leptognathia gets Sars, 1882), specificEpithet.
  After: 2,875,331 of 2,875,351 records at species rank or below have an epithet; none above. glossary.xlsx
  specificEpithet description updated (coverage % still v1). FOR THE USER: 19 records (6 accepted AphiaIDs: 206284,
  128497, 131943, 182832, 182904, 101070) whose accepted taxon has no own row in validated_nomenclature_manual.xlsx and
  whose synonym rows have no valid_name: acceptedScientificName empty (Desmacidon excepted), rank = synonym's
  (pre-existing; fix = add the accepted taxa to the nomenclature file / rerun validate_nomenclature.r for them).
  (1) DONE (not committed).
- (2) dates: NEW `Date/date.ipynb` = a-b-h's step with a papermill parameters cell and a-b-b paths (reads
  `Filters/merged_all_lowres.parquet`, writes `Date/merged_all_dated.parquet`); `VERBATIM_DATE_OVERRIDES` emptied (AU
  only); caches seeded from a-b-h `Date/` (obis/gbif). Scratch run on the new filters output: scratchpad `date/`
  passes (first try failed at step 5: OBIS/GBIF datasetTitle empty in a-b-b before deduplicate; now titles from
  Datasets/datasets_GBIF_OBIS.xlsx for the step, restored to empty before saving). Result on 4,037,174 records: year
  missing 3.31% -> 2.30% (40,401 filled: verbatimDate 15,328, OBIS 18,410, GBIF verbatim 5,012, same eventID 11,
  dataset year 1,640), startDayOfYear 24.57% -> 23.44% (45,688), endDayOfYear 26.61% -> 23.45% (127,921), months
  97% known; existing values never changed; 0 conflicts (NMNH one resolved by a-b-h's list). OBIS cache grew (16.7k
  records fetched), copied to `Date/`. WIRED: Recovery DATA_PATH = Date/merged_all_dated.parquet (+ description),
  filters low-res markdown, workflow.xlsx (new column O Date, rows "Fill specificEpithet" and "Fill missing dates",
  steps renumbered), CLAUDE.md pipeline, column_data_types.xlsx (startMonthOfYear, endMonthOfYear Int64, dateSource
  string), glossary.xlsx (3 rows). Backups `*_before_date.xlsx` in scratchpad backup/. (2) DONE (not committed).
  Step 5 note: 1,640 years come from a year in the dataset title (a-b-h rule: all dated records share it) - the user may
  want to review `Date/date_corrections_by_dataset.csv`.
- (4) DRESS REHEARSAL on scratch (scratchpad `chain/`): date output -> Recovery -> gear -> absences -> deduplicate
  -> lme -> GEBCO -> geo -> final (copies of the last five with paths replaced). ALL PASS. Gear -13,178 (4,023,996),
  absences -30,551 (3,993,445), deduplicate title -232,760 + station taxonList -123,617 (3,637,068), LME -369
  unmatched, -10,691 land (3,626,008), final (5 duplicate datasets) -> 2,747,279 records (v1: 2,812,548). New columns
  vs v1: biomassType, density, densityUnit, startMonthOfYear, endMonthOfYear, dateSource. Per-dataset v1 vs v2:
  scratchpad `chain/v1_vs_v2_by_dataset.csv` (11 datasets only in v1, 5 only in v2). Largest changes explained:
  MAREANO Grab CB -24,575 = deduplicate copy choice only (CB + grab_2006-2022 + imr_mareano_grab keep 120,995 in both
  versions; v1 preferred CB because its ReferenceArea was in areaSampled, v2 empties that, so the coverage ranking
  picks grab_2006-2022 more often); BOEM Beaufort Epibenthos OBIS 837dff49 -16,130, POLARSTERN ARK-VIII/2 -4,871,
  Greenland Amphipoda -4,284, Laptev Piepenburg -1,050 = absences (user decisions); World Ocean Database -4,223 and
  Arctic Ocean Diversity -2,721 = mostly low-resolution filter (rejected datasets: 4,186 / 2,092); DFO CBS-MEA 2022
  OBIS -3,391 / 2024 OBIS -1,170 and Sizing ocean giants OBIS -1,729 = same records now kept from the GBIF copy
  (title dedup). NOTE: imr_mareano_grab areaSampled coverage 99.96% (v1) -> 0% (v2): the v1 value was the density's
  reference area (convention: areaSampled = area actually sampled); the real grab area is not filled.
- OPEN QUESTIONS FOR THE USER (night work): (a) 19 records without acceptedScientificName (accepted AphiaIDs 206284,
  128497, 131943, 182832, 182904, 101070): DONE 2026-12-11 (user chose the code fix): `accepted_taxonomy()` in
  `Filters/taxonomy.py` takes accepted taxa WITHOUT an own row from the WoRMS API (cache
  `Filters/accepted_taxa_worms_cache.csv`, list `Filters/accepted_taxa_from_worms.csv`): 11 of 13 (e.g. Zoanthus,
  Echinoderidae, Lobatoradarea longimana, which had genus Oradarea); on the scratch low-res output 26 records change, 18
  without a name now have one (rank Genus/Family, status accepted); no removal rule matches them. STILL OPEN: 2 ids no
  longer accepted in WoRMS (776224 Bonnyannella macchesneyi: quarantined; 1888936 Puncturella malvina: junior
  homonym), first row kept: the nomenclature file is stale there (rerun validate_nomenclature.r for them some time).
  (b) years from dataset titles REVIEWED 2026-12-11: only 4 datasets (Falk 1976 OBIS 1,607 = manual entry; Hammarvika
  2025 31; Svalbard-Makarov 1991 1+1); user: Falk GBIF copy 40ee219d also 1976 (Feder et al. 2005 doi
  10.1007/s00300-004-0683-4: Miller Freeman 5-16 Sep 1976), added to MANUAL_DATASET_YEARS in `Date/date.ipynb` (scratch date2: only change = these 1,582 records get 1976; year missing 2.30% -> 2.27%); (c) land check: `LME_boundaries_2014/unique_stations_manual.csv` may not cover new/changed stations
  (positions corrected, new datasets): in the chain only 9 positions (Shirshov collections) are missing from it
  (scratchpad `chain/stations_not_in_land_manual.csv`), so almost nothing to check; (d) protocol-reference gear strings not marked
  `not a gear` ("Nansen Legacy sampling protocol v10..." 2,266, "Legacy, T. N. (2020)..." 80): DONE 2026-12-11, user marked both
  `not a gear` (SOURCE_ERRORS OG-15; backup scratchpad backup/gear_categories_manual_before_protocols.xlsx); (e)
  areaSampled for MAREANO grab (0.1 m2 van Veen?) now empty: user OK 2026-12-11; (f) commit the night's work? (`git add -f`
  Corrections/record_corrections_manual.xlsx; new: Filters/taxonomy.py, Filters/specific_epithet_worms_cache.csv,
  Date/, run_pipeline.py); (g) then the real rerun from merge_all (run_pipeline.py --from merge_all, first real test
  of the runner). (f) DONE: committed 3458d8d, pushed.
- (3) runner: NEW `run_pipeline.py` (DRAFT, not run): steps 1-11 merge_all -> filters -> date -> Recovery -> gear ->
  absences -> deduplicate -> lme -> GEBCO -> geo -> final, papermill in place, logs in logs/pipeline/ (added to
  .gitignore), --list/--from/--to. Harvest, per-source notebooks and the two R review scripts stay manual. No notebook
  has input() prompts; merge_all, filters, deduplicate, lme, GEBCO, geo, final have no parameters cell.

REAL RERUN started 2026-12-11 (user): `python run_pipeline.py` (steps 1-11, from commit c25490c; logs in
`logs/pipeline/<date_time>/progress.txt`). If it failed: read the step's log, fix, rerun with `--from` (from step 6 if
deduplicate failed, from step 8 if LME..final failed: those steps overwrite their input). First run 06:27-07:11 passed
(final 2,747,279 = trial) BUT used stale Keep values: `Datasets/datasets_GBIF_OBIS.xlsx` (read by the merge) is built
by `Datasets/datasets.ipynb` from the manual file, which had not been rerun after the 2026-12-10 R decisions
(freshwater 536649eb 3,256 + Macrobiotus 7dcacff1 3 records still in). Fix: datasets.ipynb is now runner step 1 (all
steps renumbered +1). Second full run 07:12-08:08 PASSED (logs/pipeline/2026-12-11_0712): merge 4,076,695 (removed datasets gone) ->
filtered 4,046,991 -> lowres 4,035,022 -> gear 4,021,844 -> absences 3,991,293 -> deduplicated 3,634,916 -> FINAL
2,747,279 records, 678 datasets, 73 columns (same final count as run 1: the lake records fell out at the LME step).
Checks: 0 records without acceptedScientificName; protocol gear strings gone; Degen 9 / Schnack 24 corrected;
specificEpithet complete at species rank and below, none above; year missing 1.86%; flagged 122,299. Falk GBIF copy
not in the final (deduplicate keeps the OBIS copy). Not committed (notebook outputs, gbif_missing_aphiaID.xlsx).

## Done: rerunnable by others (session 2026-12-11; user: rerun at intervals with the NEWEST data; not committed yet)

Backups: scratchpad 329098462897 `backup/repro/` (tar of all tracked code before, plus single files).
- No absolute paths: every notebook finds the repo root (folder with run_pipeline.py) and chdirs there (or to its
  subfolder); merge_all inputs relative; R scripts (GBIF/OBIS harvest, validate_nomenclature, functional_groups,
  aphiaid_to_name) find the root the same way; CB LME path with forward slashes; OBISharvest.R read/wrote "OBIS/..."
  inside OBIS/ (fixed); review scripts no longer need a-b-h (optional evidence only).
- GBIFharvest.R: credentials from GBIF_USER/GBIF_PWD/GBIF_EMAIL (stops without), downloads + unzips the DwC-A itself,
  writes GBIF/harvest_east.txt/west.txt (download key, DOI, date); OBISharvest.R writes OBIS/harvest_date.txt.
- validate_nomenclature.r: input All_data/unique_aphiaIDs.csv minus ids already in validated_nomenclature_manual.xlsx
  -> validated_nomenclature_new.xlsx (+ empty remove/flagged/flaggedComment) for review + append (was a hand-made
  update_aphiaID.csv -> validated_nomenclature4.xlsx). functional_groups.r: accepted ids of kept nomenclature rows minus
  functional_groups_manual.xlsx -> functional_groups_new.xlsx (+ remove). Both quit when nothing is new (tested: 0/0).
- Filters: new check cell after acceptedAphiaID: STOPS on records without aphiaID, aphiaIDs without nomenclature row,
  accepted ids without functional-group row (Filters/taxa_without_decision.csv); tested 0 now, stops on a fake id.
- Datasets: lists datasets without a manual row (Datasets/datasets_new.xlsx; kept). LME: lists positions not in
  unique_stations_manual.csv (unique_stations_unreviewed.csv; 11 positions now; kept, no stop).
- GEBCO/GEBCO_prep.ipynb rewritten (rasterio only; GEBCO_YEAR/TILE_DIR/OUTPUT_PATH parameters; bounds from file names,
  exact comparison; download instructions at the top); tested on synthetic tiles (fixes exactly the 2 tiles the old
  version fixed). Geomorphology layers: licence forbids redistribution -> download instructions (bluehabitats.org).
- Recovery review scripts read Date/merged_all_dated.parquet (fallback lowres).
- In git now (.gitignore negations): Recovery/cache/*, Date/*_cache.parquet, LME_2013_polygon_projected.*;
  `git add -f` needed for OGSL/dataset_info.xlsx (read by final; holds the OGSL DOI 10.26071/805a32b6-347b-49e0).
- NEW environment.yml (versions of the env that built v2), install_R_packages.R; runner kernel "benth-marc"
  (BENTH_MARC_KERNEL overrides). environment.yml: test started 2026-12-11 with C:\ProgramData\Anaconda3 conda (user allowed), env in scratchpad `benthenv/` (-p, not in the user's envs).
- run_pipeline.py: 21 steps incl. harvests (1-2, only with --from 1), per-source notebooks, gbifID_to_aphiaID.R and
  the two R look-ups; default from step 3.
- README: new section "Running the pipeline" (setup, inputs not downloaded by a script, run, review-loop table).
  README numbers ("19 scripts", 67 columns, v1 counts) still v1: update at release.
- gbifID_to_aphiaID.R: cache GBIF/gbif_aphiaid_cache.csv (in git; seeded with the 12,868 keys that have an AphiaID in GBIF/gbif_final.parquet); keys without AphiaID (4,606) are not cached and are tried again each run (slow, ~1-2 s each).

- BUG FIXED (found in the clone test): `OBIS/OBIS.ipynb` cell 8 ADDED sampleSizeValue to individualCount where
  sampleSizeUnit = "Number of individuals" and saves into its own input `merged_OBIS.parquet`, so each rerun added it
  again. Only dataset: Disko Fan Conservation Area epibenthic megafauna (OBIS 2b7d7abe, 9,585 records, values 1-37, 74% are 1);
  real merged_OBIS/obis_final held 3x. Now SET (repeatable; repairs the file). Same rule added to `GBIF/GBIF.ipynb`
  cell 3 (the GBIF copy d7688dd5, which deduplicate keeps, had no counts). v2 final so far: no effect on record count,
  Disko Fan counts were empty. Needs a real rerun from step 4.
- environment.yml: the first version (all conda-forge pins) did not solve (rasterio 1.4.4 vs proj). The env that built
  v2 has only Python from conda, everything else from pip: environment.yml now does the same (pip pins).
  Tested 2026-12-11: `conda env create -f environment.yml -p <scratchpad>/benthenv2` works, all imports OK; kernel
  registered inside the env (`python -m ipykernel install --prefix <env> --name benth-marc`), used for the clone run.
- gbifID_to_aphiaID.R cache tested in the clone on a 5-row parquet: 3 keys from the cache, 2 looked up (no AphiaID,
  not cached), cache unchanged. An uncached key takes ~0.8 s: the 4,606 uncached keys = about 1 hour per full run.

CLONE TEST PASSED (2026-12-11 08:20-09:26, scratchpad 329098462897 `clone/`, steps 3-7 then 9-21; step 8 replaced
by filling aphiaID from the cache, same 37,066 empty as the real file; steps 9-21 on the env built from
environment.yml, kernel benth-marc): final 2,747,279 records, 678 datasets, same columns, same count per dataset.
Differences vs the real final, all explained: individualCount 9,558 (Disko Fan GBIF copy d7688dd5, the count fix);
dynamicProperties 2,290,004 (GBIF.ipynb now keeps it; the real gbif_final.parquet dates from June); areaSampled 538
(Megabenthos-Epibenthos Greenland GBIF 47bfdc62: Recovery now reads its samplesize, as for the OBIS copy 17493494).
In Recovery also Falk GBIF 40ee219d (1,582) and S. Beaufort GBIF f2fefe8b (1,990, m2) get the area their OBIS copies
had; neither copy is kept by deduplicate. OPEN (pre-existing, both copies): Falk (0.02-0.8) and Megabenthos Greenland
(142-476) get areaSampled WITHOUT a unit from samplesize; unit to check (km2? m2?) or empty them.
Committed after the check (user: "commit and push when the clone check passes"). Real rerun from step 4 still to do
(repairs merged_OBIS.parquet; ~2 h incl. ~1 h of GBIF AphiaID look-ups).

STATE (2026-12-11 ~08:30, for the next context): [superseded by the paragraph above] all of the "rerunnable by others" work above is done but NOT
committed and the real pipeline has NOT been rerun with it (the real outputs are from the 07:12 run, made before these
code changes; results identical expected). IN PROGRESS: fresh-clone test in scratchpad 329098462897 `clone/` (= exactly
the files git would hold, list in `clone_files.txt`, + harvest outputs, OGSL csv, GEBCO tif, Geo shapefiles copied in;
run with BENTH_MARC_KERNEL=arctic-benthic-hotspots-conda, a-b-h .conda on PATH, from inside `clone/`). Plan: (1)
`run_pipeline.py --from 3 --to 7` (running; log clone/logs/pipeline/2026-12-11_0820); compare clone GBIF/OBIS/CB/OGSL
*_final.parquet with the real ones; (2) step 8 not run in full (4,606 uncached keys = hours): copy the real
GBIF/gbif_final.parquet into the clone, test the R cache on a small parquet only (copy GBIF/gbif_aphiaid_cache.csv into
the clone first); (3) `--from 9` to the end in the clone; final must be 2,747,279 records like the real run; (4) report
to the user, ask to commit (`git add -f OGSL/dataset_info.xlsx`; new: environment.yml, install_R_packages.R,
GBIF/gbif_aphiaid_cache.csv, caches, LME shapefile). OGSL input replacement: reminder at the top of this file.

## Rule: merge, don't swap

The a-b-h steps were written for data a-b-b had already processed, so they lack parts of the a-b-b steps they
"replace". Before an a-b-b step or cell is removed, list everything it does, port what the a-b-h step lacks, and
compare old vs new output on a scratch copy (explain every difference). Known gaps:
- `MoF/mof.ipynb` → `Recovery/recovery.ipynb`: done 2026-12-08 (see "Done: Recovery").
- `Gear/gear.ipynb`: done 2026-12-10 (see "Done: gear step").
- `Filters/filters.ipynb`: done 2026-12-07 (see "Done: taxonomic filter rules").

## Decisions (user, 2026-12-07)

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

## Shared data conventions

- Counts and densities, BENTH-MARC v2 (a-b-b Recovery, 2026-12): `individualCount` = whole animals in the sample only;
  densities in `density` + `densityUnit` (`ind/m2`, `ind/m3`; empty for 2 datasets without a known reference area,
  flagged); `areaSampled` = area actually sampled, never a density's reference. AU (Abundance per sample) and GINR
  (Count, SweptArea) already follow this. Old convention (BENTH-MARC v1, until a-b-h runs on v2): densities stored as
  `individualCount` + the reference area in `areaSampled`/`areaSampledUnit`, per volume with `volumeSampled_m3`.
  No analysis step uses counts as numbers (iNEXT uses records); Recovery and absences are the only users.

## Manual files a-b-b owns and a-b-h reads

- `arctic-benthic-biodiversity/Filters/taxon_removals_manual.xlsx`: since 2026-12-07 OWNED BY a-b-b, which filters
  BENTH-MARC with the same rules. a-b-h step 2 reads it from there (`REMOVALS_PATH` via `BIODIVERSITY_FILTERS`). a-b-h's
  copy was deleted (it is still in a-b-h git history); a-b-h `Filters/taxon_removals_manual_2.xlsx` is an old, unused copy.
  Sheet `remove` = one rule per row (`rank`: acceptedAphiaID/class/order/family/genus/acceptedScientificName, `name`,
  `reason`, `reason_source`, `check`, `note`). Sheet `keep_phyla`. Sheet `not_removed` = rules deleted by decision,
  with why. Reasons come from WoRMS (environment flags, functional group, Pisces) where WoRMS has them; otherwise they
  are Claude's suggestions and say so in `reason_source`. User decision 2026-12-07: fish leeches (Piscicolidae),
  Benthimermithidae + Mermithidae, Pasiphaeidae + Gennadas are not removed. The Pasiphaeidae that WoRMS marks as
  macroplankton stay removed by the functional-group file (user: follow WoRMS). Scratch test of a-b-h step 2: 3,528 removed
  instead of 4,539 (−509 low-resolution, −501 decisions, −1 Paracratis minuta: the rule the user had deleted). Not
  rerun for real yet.
- Low-resolution records (since 2026-12-07): records named only Arthropoda, Mollusca, Annelida, Cnidaria, Chordata,
  Tardigrada (phylum) or Copepoda (class) are kept only from datasets the user accepted in
  `arctic-benthic-biodiversity/Filters/low_resolution_manual.xlsx` (a-b-b owns it; decision per dataset + `exceptions`;
  OGSL records use the final key `AmdBenthos`). Code: `low_resolution_removals()` in a-b-b
  `Filters/low_resolution_review.py`, imported by a-b-h step 2; rerunning that script adds new datasets and keeps
  decisions. a-b-h step 2 stops while a dataset has no decision, and while `taxon_removals_manual.xlsx` still has a rule for one of
  these names (those 7 "identified to phylum only" rules must be deleted there).

## a-b-h aligned with the density convention (2026-12-09)

- a-b-h `Recovery/recovery.ipynb`, switch `QUANTITIES_RECOVERED_UPSTREAM` (set in Load, 2026-12-09): if the input has a `density` column (BENTH-MARC
  v2), the sections "Counts and biomass", "Sampled area" and "Units" are skipped, because a-b-b's Recovery did them by
  its decision files and refilling would undo them (densities back into individualCount, percentages refilled, CB
  matched on BiotaID only). Gear (categories, removals) still runs until the gear step moves to a-b-b. On a v1 input
  everything runs as before. a-b-h `Filters/absences.ipynb` treats `density` = 0 as a zero count when the column exists.

## Consequences for a-b-h

a-b-h's clean-up steps (patches in a-b-h `BENTH-MARC/benth-marc.ipynb`, subspecies, gear categories, taxon
filters, dates, Recovery, absences) are being moved upstream into a-b-b. Consequences for a-b-h (a-b-h paths):
- Step 2 already uses a-b-b's low-resolution filter and, since 2026-12-07, a-b-b's taxon rule file (see Manual
  files); `taxon_removals_manual_2.xlsx` in a-b-h is an old copy that still has the 7 low-resolution rules.
- Subspecies will no longer be lifted in BENTH-MARC: a-b-h should group to species via genus + `specificEpithet`
  once the new BENTH-MARC exists. Bug to fix here: `Subspecies/subspecies.ipynb` overwrites `flaggedComment`
  instead of appending.
- Steps 1–5 stay here for AU/GINR (suggested; not yet decided) and should read a-b-b's manual files.
- `Filters/absences.ipynb` changed 2026-12-07 (user decisions, same rule as a-b-b's step), NOT rerun yet. Biomass 0 is
  no longer an absence, because it is probably below weighing precision (S. Beaufort 1971–75, Chukchi 1986,
  Svalbard–Makarov: not tables). Colonial taxa (`COLONIAL`) with a zero in every record of a dataset are kept (BOEM
  "Bryozoa", one deep-sea sponge). Kept zeros are now flagged (three comments). Fixed: in `table_zeros` a missing value
  (verbatim "+") counted as "not False"; the zero signal is now filled with False first. Scratch test: 25,999
  removed instead of 27,450 (−1,451); flags: 10,137 biomass 0, 869 kept zero counts, 168 colonial. Step 5 and the
  steps after it must be rerun.

## Done: low-resolution filter (2026-12-07)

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

## Done: absences (decision 4, 2026-12-07)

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

## Done: taxonomic filter rules (to-do 2, 2026-12-07)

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

## Done: Recovery replaces MoF (to-do 3, 2026-12-08)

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

## Done: density columns + count/density decisions (2026-12-08; committed 9165f9d, 1a0f4f1)

Convention (user decision 6): `individualCount` = whole animals in the sample only; `density` + `densityUnit`
(`ind/m2`, `ind/m3`, converted) for densities; `areaSampled`/`volumeSampled_m3` = area/volume actually sampled, never
a density's reference. No reference-area column, no verbatimDensity columns (user). Absences: density 0 = zero count.
Deduplicate (coverage) and final (check cells) include `density`; `column_data_types.xlsx` has both columns.

Recovery (`Recovery/recovery.ipynb`) changes, in run order:
- "Densities already in the data": OGSL `density_ind_m2` → density; CRITTERBASE `Abundance` → density per m2 (user:
  CB Abundance is #/m2, checked on Renaud PANGAEA.877932 and Kokorin PANGAEA.967650 / doi 10.1016/j.polar.2025.101211);
  CB ReferenceArea removed from areaSampled and put back only where density × ReferenceArea gives whole animals for
  ≥ 90% of a group's values (≥ 20 values; WHOLE_*). The CB Gear-sheet area is NEVER used (user: a sample can be several
  deployments); only SampledArea. OBIS sampleSizeUnit "1000 m2" reference cleared. CB matched on BiotaID + SubsetID
  (BiotaID not unique; a-b-h Recovery still has this bug).
- Section "Count or density, by decision" (after every fill and the zero fill), in this order:
  1. `SampleSize=%` → individualCount emptied, value kept in flaggedComment ("percentage in the source: X % …"),
     flagged (419 records, PANGAEA SFB313 N. Atlantic 1bcef367 only).
  2. `NOT_COUNT_VALUES` {(datasetKey, eventID prefix or None): comment template}: emptied, value kept in
     flaggedComment, flagged. CAISN OBIS 37406772 + GBIF ac6fd346 "Steensby Inlet" (only decimals 0.00001–9.69,
     possibly wet weight g; not in Goldsmit et al. 2014, doi 10.3391/ai.2014.9.3.08, whose 3 ports have whole counts
     per core: 398 values); Deep-sea Meiobenthos OBIS 58e9b3ef (genera add up to 82–95 per station: percentages, 136).
  3. Candidates → `RECOVERY_DIR/count_density_candidates.csv`: dataset|source pairs whose individualCount has
     decimals, or whose dynamicProperties SampleSize states a density unit ("#/m**2", "ind per …m2"); the latter get
     source label "<source> [SampleSize <unit>]" (own row: a dataset can mix "#" counts and "#/m**2").
  4. Decisions from `Recovery/count_density_manual.xlsx` sheet `datasets`: count / density (+ referenceArea,
     referenceUnit; WITHOUT them = value into density as given, densityUnit empty, always flagged "density without a
     known reference area…") / leave empty. Recovery stops on undecided candidates (unless ALLOW_UNDECIDED).
  5. CB SumWet unit (sheet `critterbase`, all empty = g/m2).
  6. Flags: rows with `note` = `flag` (either sheet) → flagged + flaggedComment naming the doubt, worded "(curator's
     decision, Recovery/count_density_manual.xlsx)" (user wording). Source label "count or density flag (decision)".
- `count_density_manual.xlsx` is FULLY DECIDED by the user (untracked: `git add -f`). critterbase: 147 Abundance groups
  `density` (= per m2; Recovery maps the word), 16 of them `flag`; Count rows `count`, none rows `leave empty` (no
  effect). datasets (15): DFO Quebec trawls `count` (standardized counts; tow already in samplingEffort), LACM
  Echinoderms `count` + flag, CAISN ×2 `count`, Deep-sea Meiobenthos `leave empty`, density with area: PANGAEA N.
  Atlantic 1 m2, Nematodes central Arctic 10 cm2, Kongsfjorden MoF 1 m2, Bergmann PANGAEA.807423/.807446 1 m2, three
  "#/m**2" PANGAEA datasets (64f3e2d5, b922024c, cdcddae2 22 records) 1 m2; density without area: Barents Polarstern
  1991 OBIS ddb391eb (Bluhm 1998 paywalled, unit unconfirmed). Evidence in `reference`; copies before each of Claude's
  edits in the session scratchpad.
- Review scripts (both keep the user's columns): `Recovery/count_density_review.py` (reads the candidates csv; copy it
  from a Recovery run into `Recovery/` first), `Recovery/observedindividualcount_review.py` (multiples evidence).
- Last scratch run (input `Filters/merged_all_filtered.parquet`, real manual files, ALLOW_UNDECIDED only for
  observedindividualcount): passes; 117k+ records flagged by the count/density flags (CB 113,135).

## Done: first part of 2026-12-09 (committed 4104c7c)

- Last scratch Recovery run (2026-12-09, all changes below, ALLOW_UNDECIDED): passes.
- Done 2026-12-09 in `observedindividualcount_manual.xlsx` (14 of 22 rows decided): density 1 m2 with publication:
  Svalbard–Makarov 739c0486/9bfd4499 (Kröncke 1994: medians per 0.02 m2 ×50; 16 return-leg stations not in the
  paper, assumed), IPOE Schnack 771ca2ae (Schnack 1998: 0.0625 m2 box-core subsample ×16; 2 events are 0.0078 m2
  multicorer tubes ×127.3 but labelled "Box core"), S. Beaufort ad96e7c9/f2fefe8b (user's decision; Wacasey et al. 1977
  DFO Data Rep. 41, open access https://waves-vagues.dfo-mpo.gc.ca/library-bibliotheque/14239.pdf), Young Sound
  2f6e3dbd/78fb84f9 (Sejr et al. 2000), Barents GBIF 9af2981b (Bluhm 1998 Table 1: station means per m2, photo
  transects). Density WITHOUT area (new in Recovery, user decision: as given, densityUnit empty, flagged):
  Megabenthos-Epibenthos Greenland 47bfdc62/17493494. Counts (user): Tuktoyaktuk, sipunculans, NMNH.
- `count_density_manual.xlsx`: Barents OBIS ddb391eb now density 1 m2 (Bluhm 1998); the user then removed its `flag`.
- ObservedWeight units in Recovery (all 5 datasets of the harvest; `BIOMASS_UNIT_BY_DATASET`, `BIOMASS_UNIT_UNKNOWN`,
  `BIOMASS_VALUE_DOUBTS`): Kröncke mg/m2 (wet); ArcOD bundle 708b76e0 (repeats Kröncke + Bluhm's S. pallidus) mg/m2,
  its S. pallidus g AFDM/m2; S. Beaufort g dw/m2; Barents g AFDM/m2 (Table 1 values 0.63 and 7.76 contradict the
  text: flagged); Chukchi 1986 unknown → no unit, flagged. Fixed: GBIF copies got this biomass without a unit. The old
  "g" default now applies to no dataset (prints any new one).

## Done: count/biomass decisions completed (session 2026-12-09, second part)

- Git: 4104c7c holds the first part of 2026-12-09; the second and third parts are committed in a-b-b d4b95c5
  (branch v2, then named low-resolution-filter) and a-b-h e9eee3c (branch v2, then named abb-taxon-rules-and-absences); both pushed 2026-12-10 (a-b-b also e2566bf). Backups of every file before
  Claude's edits are in that session's scratchpad (`*_before*`).
- Source PDFs in `Recovery/` (gitignored), added today: s00300-006-0180-z = Feder et al. 2007 (Chukchi 1986);
  s00300-009-0717-z = Sejr et al. 2010 (Greenland 2006). Open access, not stored: Deubel 2000 Ber. Polarforsch. 370
  (epic.awi.de/id/eprint/26550), Piepenburg 1988 Ber. Polarforsch. 52 (epic.awi.de/id/eprint/26229). Earlier:
  BF00238221 = Kröncke 1994; awi_41d6… = Schnack 1998; s003000050310 = Bluhm et al. 1998; FederetalPB2005 = Feder et
  al. 2005 (1976 epibenthos trawls, not the Chukchi 1986 grabs).
- Zero fill moved (user decision): the cell that fills source zeros now runs BEFORE the Units section (own section
  "Zeros found in the sources"), so dataset units, the unknown-unit flag and the ObservedWeight default reach zeros.
  Scratch comparison vs the committed notebook: only effect 1,649 biomass zeros got units (S. Beaufort g dw/m2 1,601,
  Kröncke/ArcOD mg/m2 48); biomass zeros without unit 2,700 → 1,051 (all Chukchi, fixed by the unit below).
- `observedindividualcount_manual.xlsx` FULLY DECIDED (22 rows; reference + evidence in `note`), both copies alike:
  Lomonossov 51078b37/4aeef7f2 density 1 m2 (Deubel 2000 p. 24/27: one 0.25 m2 box core per station ×4);
  Chukchi 1986 3dbbeff2/bffa8458 density 1 m2 (Feder 2007: 5 × 0.1 m2 van Veen per station ×2; station sums match
  appendix Table 5, e.g. KS13 16,804 vs 16,814); W Fram Strait 1d7b68ff/8e6636ad COUNT (raw catch per 3 m Agassiz
  trawl haul: station sums match Piepenburg Table 4.1 "Indiv", not the per-1000 m2 "EFI"; the SampleSize label
  "ind per 1000m2" is wrong); Greenland 2006 34370444/ddf006f2 count (Sejr 2010: 3 pooled 0.1 m2 grabs, 0.3 m2; data
  totals between largest single grab and pooled N; some taxa missing, e.g. Polydora at station 5).
- Recovery: Chukchi ObservedWeight = g wet weight/m2 (Feder Table 5 Bw; KS13 241.0 vs 240.0) → `BIOMASS_UNIT_BY_DATASET`
  "g/m2"; `BIOMASS_UNIT_UNKNOWN` now empty. New `COUNT_VALUE_DOUBTS` (flag, value kept): 2 Fram stations (78.49N
  4.92W 530 m; 78.72N 4.81W 780 m; matched on dataset + lat/lon rounded 0.01) hold only multiples of 10 and match no
  haul. Gear info for to-do 4: Fram = 3 m Agassiz trawl, swept area ~2,500–10,000 m2 per haul.
- NEW section "Checks on the decisions and the result" (after the count/density decisions): (1) STOPS if a decided
  dataset is in the input but its decision (dataset|source label, or observedindividualcount dataset) matches no record;
  decisions for datasets absent from the input are only printed; (2) `copy_pair_quantities.csv`: quantity kinds+units
  per OBIS/GBIF copy, column `differs` (report only); (3) `count_multiples_screen.csv`: dataset|source pairs whose
  whole counts are ≥95% multiples of 2/4/5/10/20/25/50/100 (≥20 values), column `decided` (report only).
- Docs: glossary.xlsx (density, densityUnit added = 69 rows; individualCount, areaSampled(Unit), biomass(Unit),
  flagged(Comment) reworded; coverage % still v1, recompute at rerun), README section "Counts, densities and biomass
  (from version 2, in preparation)" (its "67 columns" and "MoF selection" sentences still describe v1: update at
  release), manuscript: draft text in `Manuscript/draft_counts_density_biomass.md` ([X] = numbers from the rerun; the
  Word files were not touched).
- a-b-h aligned: Recovery switch `QUANTITIES_RECOVERED_UPSTREAM` (input has `density` → count/biomass, area and unit
  sections skipped; gear still runs; v1 input unchanged); absences treats density 0 as a zero count. AU (Abundance per
  sample) and GINR (Count + SweptArea) already follow the convention. Tested on a-b-h's input + empty density column:
  quantities untouched, gear/gearCategory identical to its real run (5 records removed), absences runs.
- Last a-b-b scratch run with ALL of the above and WITHOUT ALLOW_UNDECIDED: the first attempt stopped at the new
  orphan check on the count_density decision for Deep-sea Meiobenthos 58e9b3ef ("leave empty", redundant since
  NOT_COUNT_VALUES empties that dataset first); the check now lists such decisions as "superseded" and goes on
  (user's xlsx unchanged). Up to that point: no undecided rows left, Fram flag 113 records, no ObservedWeight without
  unit. Rerun started 2026-12-09 (~11 min), output in
  `C:/Users/HAMOD4~1/AppData/Local/Temp/claude/s/020186641537/scratchpad/final2/`: check `out.ipynb` for errors
  (papermill stops at the first failing cell), then review `copy_pair_quantities.csv` (differs) and
  `count_multiples_screen.csv` (decided = False) with the user. If the folder is gone, rerun as in "Scratch test"
  below, without ALLOW_UNDECIDED.
- final2 passed (exit 0). Its multiples screen found densities stored as counts; fixed the same day (session
  2026-12-09, third part; committed d4b95c5, backups `*_before_ipa*` in the scratchpad):
  - organismQuantityType 'individuals per area' (GBIF exports of PANGAEA tables, 84 datasets, 5,685 values) is now
    density per m2 (was COUNT, old MoF rule): the PANGAEA parameter unit is #/m**2 for every taxon column of all 84
    (the 3 with a '#' or '#/10 cm**2' column: station totals, not taxa). Evidence file
    `Recovery/individuals_per_area_units.csv` (gitignored: `git add -f`); `INDIVIDUALS_PER_AREA_CHECKED`; Recovery
    STOPS on a dataset with this type that is not in it. The two Bergmann decisions (a786ae17, ba20df08) are now
    "superseded" (orphan check); their `flag` still applies (flag step also matches records whose density came
    directly from the decided source).
  - `CB_COUNT_PER_M2` (new setting, applied in "Densities already in the data"): CRITTERBASE Count that is per m2.
    Macrobenthos Degen 1997 (CB Count = #/m**2 of source PANGAEA.828341 in 102/106; its Area 1.00 is the reference:
    removed, and the later SampledArea fill skips it); Degen 2012 = real counts per 0.25 m2 GKG (x4 = PANGAEA.828342 in
    106/106), BUT its biomass is g per sample, labelled g/m2 by the CB SumWet default: fix in the biomass work.
    Polychaeta ArcOD Beaufort Sea Carey: first read as per m2, then corrected with Bilyard & Carey 1979 (PDF
    `Recovery/BF00395439.pdf`; 5 x 0.1 m2 grabs pooled per station, 22,399 polychaetes at 24 stations): the values
    are 10 x the station count (count / 0.1 m2 instead of / 0.5 m2): values / 10 sum to 27,441 at 29 events, and
    Minuspio cirrifera "> 1,400 m-2" = value / 5 (1,402-2,042). USER DECISION (option A): new setting
    `CB_COUNT_TIMES_10`: individualCount = value / 10 for all years; areaSampled 0.5 m2 for the 23 1971 events matched
    to the paper's Table 1 (event 11957 = station 6, 4 grabs, 0.4 m2; event 11940 = station 15, data depth 3,010 m vs
    355 m in the paper), empty elsewhere (SampledArea fill skips them); 1972, 1976 and 6 other 1971 events (11934,
    11948, 11958, 11959, 11960, 11974) flagged (x10 assumed, area unknown); one value 25 (not / 10) emptied, flagged.
  - `count_density_manual.xlsx` rows added by Claude (density 1 m2, evidence in `why`): IPOE Schnack OBIS copy
    53172248 "(in input)" (495/495 equal to the GBIF copy's density); AOOS ArcOD bundle 708b76e0 "(in input)"
    (repeats Kröncke 1991 173/173, Schnack 476/476, Bluhm S. pallidus without decimals).
  - Kept as counts: Guilini isotope tracer 2821b001 (PANGAEA.772793 '#' per core, x4 probably subsample
    extrapolation); Degen 2012.
  - Scratch final3: passes; 8,371 values count → density (86 datasets, incl. Carey before the correction); screen
    leaves only Degen 2012 and Guilini undecided (both counts). final4 (SampledArea fix): Degen 1997 areaSampled empty
    (−142). final5 (Carey correction) passes: only Carey changed
    (1,525 counts, 1 emptied; area 0.5/0.4 m2 for 895; 632 flagged); the 23 paper stations sum to 21,931 animals
    (paper: 22,399 at 24 stations, the 83 m station is not in the data).
  - State at the end of the session: count/density part DONE. Latest scratch output (reference for the biomass work):
    `C:/Users/HAMOD4~1/AppData/Local/Temp/claude/s/020186641537/scratchpad/final5/` (merged_recovered.parquet,
    recovered_values.parquet, out.ipynb, the check csvs). All committed (a-b-b d4b95c5, a-b-h e9eee3c; not
    pushed). Recovery/BF00395439.pdf = Bilyard & Carey 1979 (gitignored, like the other PDFs).

## Done: areas, reference areas and biomass type (session 2026-12-10; committed dc5a7eb + 38c0ad3, pushed)

All in `Recovery/recovery.ipynb` (settings cell + code), with the evidence and DOI in each setting's comment and a
`RECOVERY_SOURCES` row per new source label. Every decision below is the user's (2026-12-10). Backups of every file
before each edit: scratchpad `C:/Users/hamod4691/AppData/Local/Temp/claude/s/066574659426/scratchpad/` (`*_before_*`).
- NEW column `referenceArea_m2` in `Recovery/count_density_manual.xlsx` sheet `critterbase` (after `decision`; kept by
  `Recovery/count_density_review.py`, CB_KEPT; readme row): the area the values are really given per when the
  CRITTERBASE ReferenceArea (the row key) is wrong. Only with decision `per reference area` (Recovery stops otherwise).
  Used for density and the SumWet unit; records always flagged with "density: CRITTERBASE Abundance read as
  individuals per X m2 as in the source, not per the CRITTERBASE ReferenceArea (Y m2) (curator's decision, ...)".
  - Silberberg 2025 (65): per reference area, 0.001 m2 (source: ind per 10 cm2, Mendeley Data doi
    10.17632/6t5ks9rm4j.1, `Recovery/Meiofaunal densities.xlsx`, `Recovery/silberger.xlsx`; CB RA 0.062832 fits nothing);
    `note` flag removed. CB_SUMWET_PER_SAMPLE "Silberberg 2025": (None, "mg") (mg wet weight per sample).
  - Blanchard beam trawls (82 rows, 1,671 records): per reference area, 1000 (Blanchard & Knowlton 2013, CSESP
    2008-2011 benthic ecology final report, UAF, no DOI, `Recovery/2011_Final_Benthic.pdf`: trawl "on the order of
    1000 m2" p. 88; Table 3-5 trawl densities in ind/m2 match our mean per haul / 1000 in order of magnitude, e.g.
    brittle stars Burger 63.5 vs 86.1; data PANGAEA.964363). SumWet -> g/1000 m2. The `none` row without RA (102
    biomass-only trawl records): sumWetUnit g/1000 m2 + `flag` (assumed).
- NEW setting `CB_SAMPLED_AREA` {dataset: (gear regex|None, m2 | "ReferenceArea" | {eventID: m2, None: default})}:
  areaSampled from the source where CRITTERBASE gives only a reference area (the "ReferenceArea = sampled area" test
  put back 1 m2 on grabs/corers). ANIMIDA III grabs 0.1 m2 (BOEM OCS Study 2017-032 ch. 5, 0.1 m2 van Veen, 3 per
  station; Table 23 station means match at 42/42; data NCEI 0162530 doi 10.7289/v5vq30r3); Silberberg 0.000314 m2
  (2 cm syringe core); Blanchard trawls = ReferenceArea (swept area 117-974 m2); Cold seep macrobenthos 0.5 m2,
  event 24945 (SR 15) 0.4 m2 (Astrom et al. 2019, MEPS 629:19-42, doi 10.3354/meps13101, `Recovery/astrom.pdf`: 5 x
  0.1 m2 grabs, SR 15: 4; density x 0.5 whole in 100%); Vedenin et al 2018 per event = Table 1 station area (doi
  10.1371/journal.pone.0200121, `Recovery/vedenin.pdf`; smallest density x area = 1 animal at 33/37; 22947 = station
  54, 22927 = station 17 by depth/date); HLY1601_macro 0.125 m2 (half of a 0.25 m2 BC-650 box core; method text from
  the user + `Recovery/HLY1601_macrofauna_abund_Hardy.csv`, 398/400 values equal, all multiples of 8; cruise doi
  10.7284/907171). `CB_SAMPLED_AREA_DOUBTS`: Vedenin stations 47 (event 22942) and 64 (22948) flagged (area does not
  fit: 0.56 / 0.80 animals).
- NEW `CB_AREA_UNKNOWN`: Syomin multicorer (437) areaSampled emptied + flagged (CB/PANGAEA.964127 give 1.0 m2; no
  publication: PANABIO overview doi 10.1594/PANGAEA.963640 has no paper; Syomin & Zimina 2020 doi
  10.1134/S0001437020020095 = trawls, wrong paper; Hansen et al. 2020 doi 10.1007/s00300-020-02737-9 = grabs only).
  To do (user): ask Syomin / Dannheim / Piepenburg for the tube area.
- NEW `CB_BIOMASS_FLAGS` (CB) and `BIOMASS_DATASET_FLAGS` (OBIS/GBIF): ANIMIDA III grab biomass flagged (239; same
  value in all 3 grabs of a station, matches Table 23 neither as g/m2 nor per grab); Silberberg "biomass = mg wet weight
  per sample ..."; Iqaluit clams (OBIS 95b55505, GBIF c6808028; 40) "whole weight of one Mya truncata ... not a
  quantitative sample".
- NEW `BIOMASS_ZERO_NOT_WEIGHED` (biomass 0 emptied, with unit): red king crab OBIS fc916b68 (5,375: 0 kg with up
  to 3,146 crabs, also camera records); Vedenin et al 2018 (175: 0 g/m2 at up to 696 ind/m2, values to 0.0001).
  Other datasets with biomass 0 and a count (list: scratchpad `biomass_zero_with_count.csv`) kept as below precision.
- Checked, kept unchanged: Sizing ocean giants (one octopus per record, kg = its weight), DFO Quebec (kg per
  standardized tow, like its counts), ICES VME (kg per haul).
- NEW column `biomassType` (wet / dry / AFDM, empty = not stated): new section "Biomass type" before the checks;
  rules: `BIOMASS_TYPE_BY_DATASET` (Kroncke 1994 doi 10.1007/BF00238221; Feder et al. 2007 doi
  10.1007/s00300-006-0180-z), CRITTERBASE SumWet = wet, OBIS/GBIF copies of CB (CB_BIOMASS_UNIT_FROM_COPY) = wet,
  source label "wet weight" = wet, unit dw/AFDM last; dw/AFDM then removed from biomassUnit. Added to
  `column_data_types.xlsx` (after biomassUnit), `glossary.xlsx` (new row; biomass/biomassUnit reworded: unit without
  area = per sample), README biomass sentence.
- Position errors added to NEXT item 5 (Vedenin 22947, 22927). `Recovery/dev/build_recovery.py` DELETED (user; stale
  since 2026-12-08: running it would have overwritten the notebook); Recovery is now edited directly.
- Scratch runs (input `Filters/merged_all_filtered.parquet`, all pass), each compared with the previous one, every
  difference expected: run_animida (ANIMIDA 1,975), run_silb (Silberberg 65), run_areas (Blanchard, cold seep,
  Vedenin: 4,476), run_final (HLY 400, Syomin 437, Blanchard 102), run_btype2 (12,441 records vs run_final: biomass
  zeros emptied with their unit, king crab 5,375 + Vedenin 175; clams 40 flagged; dw/AFDM taken out of biomassUnit
  in 6,851, e.g. S. Beaufort g dw/m2 → g/m2 + dry, AMBON 2015 mg dw/m3 → mg/m3 + dry). biomassType of the 412k
  records with biomass: wet 357,851, dry 6,829, AFDM 22, empty 54,942 (mostly g/100 m2 37,213, kg 9,035, g/m2
  7,212). run_btype (first try) failed: the new cell's loop variable `value` overwrote the checks cell's `value`
  (renamed `type_value`). Latest output: scratchpad `run_btype2/`. Compare script:
  scratchpad `scripts/compare_runs.py <old parquet> <new parquet>`.
- Biomass unit conversion to a fixed list (g/m2, g/m3, g; per-sample biomass only to g): USER DECISION 2026-12-10:
  keep the source units for now, REVISIT LATER. Would convert 305,215 records in 25 dataset entries (13 datasets):
  g/100 m2 289,308 (MAREANO grab, beamtrawl, RP-sledge), g/1000 m2 13,706 (AMBON 2015/2017/2023/2024, Blanchard
  trawls, Feder, ANIMIDA III, Bluhm & Iken, HLY1601, TUNU), g/0.1 m2 818 (Vedenin 2020), mg/m2 696 (Kroncke 1994 +
  ArcOD bundle), ug/10 cm2 166 (Jivaluk & Vinckx). Also kg 12,757 / mg 2,199 -> g. Place: end of the Units section.
  (AMBON 2015 and the biomass screen: done, see the next section.)
- Untracked files to `git add -f` if wanted: `Recovery/HLY1601_macrofauna_abund_Hardy.csv` (csv is gitignored);
  PDFs stay gitignored.

## Done: AMBON 2015 epifauna and BOEM 2008 biomass (session 2026-12-10, second part; committed caf90c7, pushed)

Both in `Recovery/recovery.ipynb` (settings with evidence, `RECOVERY_SOURCES` rows, description bullets). Backups
before each edit: scratchpad `C:/Users/hamod4691/AppData/Local/Temp/claude/s/531427635312/scratchpad/`
(`recovery_before_ambon.ipynb`, `recovery_before_boem.ipynb`); scripts in its `scripts/`.
- AMBON 2015 benthic epifauna (OBIS ab06f0c6, beam trawls): the MoF uses the AMBON zooplankton template (types
  'Abundance_[#/m3]', 'Biomass_[mg dw/m3]', unit 'Number per m3'); `measurementRemarks` gives the real units: 'count
  per 1000 m2' / 'g wet weight per 1000 m2'. Each taxon x haul is two occurrences (one abundance, one biomass):
  a duplicate issue for deduplicate. GBIF copy a983a1df has no values. New setting `MOF_RULES_BY_REMARKS` (dataset,
  type, remark -> rule; before `MOF_TYPES`, which then skips these types there; stops on an unmatched rule or an
  unnamed remark); `obis_mof`/`gbif_mof` now keep `measurementRemarks` (`remarks_`). Scratch run_ambon vs run_btype2:
  only 2,542 biomass (mg/m3 dry -> g/1000 m2 wet) + 2,284 density (ind/m3 -> ind/m2, /1000) changed.
- Biomass screen (`scripts/weight_screen.py`: weight per animal = biomass / density or count per dataset x class vs
  the class median of all datasets; `weight_screen_btype2.csv`): spread mostly gear (trawls +1.5-2 log, meiofauna
  -3.8); found BOEM 2008 (a trawl at -1.4).
- BOEM Beaufort Sea 2008 (OBIS f9ad999f, GBIF 2b87bd63, CRITTERBASE "BOEM 2008"): biomass was dynamicProperties
  `SubSampleWeightInGrams` as g. Rand & Logerwell 2011 (Polar Biol 34:475-488, doi 10.1007/s00300-010-0900-2,
  `Recovery/The_first_demersal_trawl_survey_of_benthic_fish_an.pdf`, from the user): large catches subsampled,
  invertebrates sub-subsampled, counted and weighed. individualCount = whole haul (individualCount / CalculatedNumbers =
  one factor per haul); the weights are kg: count x AverageWeightInGrams / swept ha over the 12 lined hauls reproduces
  Table 4 kg/ha (snow crab 86.54, Ctenodiscus 34.73, Psolus fabricii 11.97, Neptunea 5.32, Hyas 1.69) and No./ha.
  USER DECISION (option A): new `RACE_HAUL_BIOMASS` (OBIS/GBIF): count x AverageWeightInGrams kg; no count +
  SampledAll=Y -> CalculatedWeightInGrams kg; no count + SampledAll=N (69 per copy, 13 hauls, taxa weighed but not
  counted, mostly colonial) -> CalculatedWeightInGrams x the haul's subsampling factor (median individualCount /
  CalculatedNumbers of the haul's counted taxa with CalculatedNumbers > 5; haul = datasetKey + verbatimDate + start
  position), flagged with RACE_FACTOR_COMMENT (user decision, replaces "no biomass"; reproduces Table 4: Gersemia
  4.66 / 0.04 kg/ha, Halocynthia aurantium 0.56 / 10.68 vs 10.69; CB copies flagged too). SubSampleWeightInGrams no
  longer read for these datasets. New `CB_BIOMASS_FROM_COPY`: CB SumWet (= the copy's
  SubSampleWeight 821 or CalculatedWeight 31) replaced by the copy's biomass + unit, matched on acceptedAphiaID + year +
  startDayOfYear + value (+ count); otherwise emptied. BOEM removed from `CB_BIOMASS_UNIT_FROM_COPY`.
  Scratch run_boem vs run_ambon: only BOEM changed (unit kg); output reproduces Table 4; CB = OBIS in 99.5% of taxon
  x day sums. Final scratch run `run_factor2/` (haul factor, wet, CB match at 4 significant digits because the OBIS and
  GBIF factors differ by up to 0.02%): biomass OBIS 866/867, GBIF 853/854 (1 record has a count but no
  AverageWeightInGrams), CB 843/859; 138 OBIS/GBIF + 60 CB records flagged (haul factor); all with biomass wet. CB 16
  without biomass: 7 no match (Actiniaria, Colus, Neptunea), 8 ambiguous (uncounted taxon, same weight in two hauls of
  one day with different factors; CB positions differ ~0.06 deg from OBIS, so no match on position), 1 copy without
  biomass.
  biomassType: USER DECISION: all three copies wet (OBIS/GBIF keys added to `BIOMASS_TYPE_BY_DATASET`; the paper
  says "weighed" on the ship's scale, not "wet"; CB SumWet = wet mass). Scratch run: `run_boemtype/`.

NEXT, in order:
1. Biomass work: DONE 2026-12-10 (last parts: AMBON 2015, BOEM 2008, see "Done" above; unit conversion deferred by
   the user, revisit later). History of the work below. (Started 2026-12-09, session 4; areas, reference areas and biomassType done 2026-12-10.) DONE: Degen 2012 SumWet = g per 0.25 m2 sample (x4 = PANGAEA.828342
   Biom wm [g/m**2] in 125/125, matched by station + name); new Recovery setting `CB_SUMWET_PER_SAMPLE` sets
   biomassUnit 'g' (user: option A, value kept; stops if it matches no record). Degen 1997 is g/m2 (126/129 equal to
   PANGAEA.828341; the 3 others are duplicate names at one event). Inventory 2026-12-09 (script + csvs in session
   scratchpad 616432040329 `biomass_inv/`; plan: columns biomass + biomassUnit (fixed list g, g/m2, g/m3, converted) +
   biomassType (wet/dry/AFDW/unknown), review file like count_density_manual; not decided yet): 425k records, 84
   dataset|source|unit groups. CB SumWet "g/m2" (CB.ipynb default) is CONTRADICTED by OBIS/GBIF copies with the same
   values: MAREANO grab + beamtrawl (g/100 m2), Nansen Legacy AeN + JC3 (g, per sample), AMBON 2017 (g/1000 m2),
   Jivaluk meiobenthos (ug/10 cm2), BOEM 2008 (g); type is stated only for CB (wet), S. Beaufort (dw), Barents (AFDM),
   AMBON 2015 OBIS (mg dw/m3, MoF unit field says "Number per m3"), a few MoF "wet weight". Not sample biomass:
   Sizing Ocean Giants Mass (kg) and PAHs weight_whole (single individuals?); DFO Quebec kg per tow (effort); unused
   MoF: weight_flesh (PAHs), level-1 totals. USER DECISION 2026-12-09: OBIS/GBIF take priority over CRITTERBASE
   for the biomass unit. Recovery setting `CB_BIOMASS_UNIT_FROM_COPY` (8 CB datasets → their OBIS/GBIF keys; matched
   on acceptedAphiaID + year + value: 45–100%; other CB datasets match ≤1%, by chance) sets the copy's biomassUnit
   for the whole CB dataset; stops if < CB_COPY_MIN_SHARE (0.4) match or the copy has >1 unit.
   CB vs PANGAEA (2026-12-09, scripts in scratchpad 616432040329: cb_vs_pangaea.py): CRITTERBASE's own PANGAEA
   export (e.g. 962760) defines SumWet as "Biomass, wet mass [g]: per taxon in the sample per sampled area". Rule
   seen in all checked cases: SumWet is on the basis of the record's quantity (Count → per sample; Abundance → per
   ReferenceArea; exception Degen 1997 'Area' 1.0 = reference); the mass unit is not always g (Bodur mg, Jivaluk ug).
   Vedenin 2018 = g/m2 wet (PANGAEA.890150, 1,023/1,023 equal). Bodur 2024 = mg per sample (PANGAEA.959134 Wet m
   [mg], 102/173 equal, others layer sums). Sirenko (a) = g/m2 (= OBIS Kröncke mg/m2 / 1000, 88%). No independent
   biomass source on PANGAEA/OBIS/GBIF: Kokorin (967650 abundance only), Sirenko (b) (910004 presence only), Blanchard
   (964363 = CB's own export), AMBON 2015, BLE-LTER, Feder 1976, Archambault 2009-11, Chirikov, ANIMIDA III, Chikina,
   Vedenin 2020, Bluhm & Iken, Syomin, HLY1601 TRAWL, Silberberg, TUNU.
   !! COUNT/DENSITY CONSEQUENCE (needs user decision): CB Abundance is per ReferenceArea in the copies: CB density /
   OBIS-GBIF copy density = 100 (MAREANO Grab 19,848/21,890; Beamtrawl ~100-125), 1000 (AMBON 2017, 2,329/2,329),
   0.001 (Jivaluk, 65/70). The critterbase sheet decided all Abundance 'density' (= per m2), so these densities are
   wrong by 100-1000x. Kokorin (RA 0.1) is per m2 (user-checked), so ReferenceArea must be decided per dataset.
   DONE (user, 2026-12-09): those 4 rows of the critterbase sheet → `per reference area` (evidence in `reference`;
   backup count_density_manual_before_refarea.xlsx in the scratchpad); Bodur → `CB_SUMWET_PER_SAMPLE` (None, "mg")
   (entries are now (year, unit)). Scratch run3 confirmed: MAREANO Grab and AMBON 2017 densities = copy (1.0),
   Beamtrawl/Jivaluk ~1.0-1.25 (different computation, not a unit), Bodur mg (383), 51,333 flags gone.
   PAPER CHECK of the 16 others (2026-12-09; profiles: scratchpad cb_profile.py). Abundance and SumWet share a basis in
   every case. CORRECT as decided (per m2): AMBON 2015 (NCEI 0237934 "gww/m2"; values x2.5), Chikina (paper ind/m2,
   g/m2 wet), Archambault 2009-11 box cores + trawls (Nephin et al. 2014 PLoS ONE: per m2 gives 6,623 ind / 49 trawls
   462,298 vs paper 4,752 / 452,115; paper has no biomass), Kokorin (user), Blanchard grabs + HAPS (2011-14 multiples
   of 10; 2008-10 station sums same level; per 0.1 m2 would be 13,700 ind/m2), ANIMIDA grabs. WRONG (per
   ReferenceArea): Vedenin 2020 seeps RA 0.1 (Vedenin et al. 2020 PeerJ 9018 via Europe PMC: 580-9,880 ind m-2 and
   16.28-405.79 g ww m-2 = 10 x CB per-grab sums 58-988 / 1.63-40.58); TUNU RA 1000 (Zenodo 10716116: ind and g ww per
   1000 m2; values equal 421/421, 18/18); ANIMIDA III trawls RA 1000 (NCEI 0162530: per 1000 m2, g per 1000 m2); Feder
   1976 SumWet = kg/km2 = g/1000 m2 (Feder et al. 2005 Table 3, A55 61 kg km-2 = CB 61.07). LIKELY per 1000 m2
   (plausibility only, papers blocked): Bluhm & Iken (int-res 429; 16,243 g per haul), HLY1601 TRAWL (ScienceDirect
   403). OPEN (all but BLE-LTER checked later the same day, see below): Blanchard beam trawls (1,784; RA = swept area 117-974 m2, station sums up to 512k), Chirikov (whole
   counts min 2 per 0.1 m2 grab, mixed with decimals: raw per grab?), Sirenko (b) RA 0.1/0.2 part (~580), Syomin
   (Count per multicorer, "SampledArea" 1.0), BLE-LTER (EDI 403 for all API calls), Silberberg (Mendeley bot check;
   source: ind per 10 cm2, nematode WW ug). SIDE FINDING: Blanchard 2008-10 repeats identical values for grabs 1-3
   of a station (station means copied: 3x duplicates).
   DONE (user, 2026-12-09): Recovery derives the CB SumWet unit from the group's decision (per reference area →
   g/<RA> m2, per m2 → g/m2, Count → g; CB_COUNT_PER_M2 records g/m2; 'none' records follow the dataset's Abundance
   group with the same RA, else g in Count datasets); sumWetUnit overrides and now accepts any mass[/area] unit.
   critterbase rows: Vedenin 2020, TUNU, ANIMIDA III (RA 1000) → per reference area, flags cleared (source-confirmed);
   HLY1601 → per reference area + flag; Bluhm & Iken sumWetUnit g/1000 m2 + flag (new flag comment "biomass unit
   uncertain" for groups without Count/Abundance); Feder sumWetUnit g/1000 m2. Backup
   count_density_manual_before_papers.xlsx in the scratchpad.
   SILBERBERG 2025 CHECKED (2026-12-09, user downloaded Mendeley 10.17632/6t5ks9rm4j.1 into `Recovery/`:
   `silberger.xlsx` = nematode biomass per measured individual, µg ww + µg dw; `Meiofaunal densities.xlsx`, header
   "densities indicated as ind. 10 cm^-2"). CB Abundance = ind per 10 cm2 (65/65 equal per station/core/layer/taxon;
   CB "Crustacea" = Nauplii; values = animals in the 2 cm syringe (3.14 cm2) x 3.18). CB SumWet = sum of µg ww per core
   layer / 1000 = mg wet weight PER SAMPLE (32/32); SumDry likewise (dry weight). CB ReferenceArea 0.062832 m2 fits
   nothing. Current state is wrong: Abundance decided `density` (per m2, 1000x too low, flagged), SumWet labelled g/m2.
   PROPOSED, AWAITING USER DECISION: (1) new optional column `referenceArea_m2` in the critterbase sheet (replaces CB's
   RA for `per reference area`; referenceArea itself is the row key, so it can't be edited; add it to CB_KEPT in
   `count_density_review.py`); (2) Silberberg row → per reference area, referenceArea_m2 0.001, flag removed, evidence
   in `reference`; (3) `CB_SUMWET_PER_SAMPLE["Silberberg 2025"] = (None, "mg")`; (4) scratch run: only its 65 records
   may change. Alternative to (1): notebook setting `CB_REFERENCE_AREA`. Also open: wet or dry weight for these 32.
   AREASAMPLED = 1 m2 ON GRABS/CORERS (found 2026-12-09 evening, run4; nothing changed yet, needs user decision):
   Recovery's rule "CRITTERBASE ReferenceArea = sampled area (whole animals)" puts CB's ReferenceArea back as
   areaSampled when density x RA is whole in >= 90%: with RA 1.0 that test is empty (any whole density passes). Wrongly
   put back as 1 m2 (5,176 records): ANIMIDA III grabs (1,975; densities all multiples of 10, min 10 = one 0.1 m2
   Van Veen, CB Gear sheet 0.1), HLY1601_macro (400; all multiples of 8 = 0.125 m2, like Archambault 2010/11 box
   cores; CB Gear sheet 0.25), Cold seep marcobenthos (1,212; min 2, steps of 2 and 2.5: pooled grabs, area unknown),
   Vedenin 2018 GKG/MG/OKEAN (1,589; no pattern: station means?). Rule fine for RA < 1 (Renaud 0.1-0.9, Archambault
   0.125, Rijpfjorden 0.1, Vedenin 2022, Blanchard HAPS 0.0145, Cusson 0.25). Suggested fix: skip RA = 1 in the rule
   (areaSampled empty); optionally fill 0.1 / 0.125 where the multiples confirm it (an assumption: flag/log it).
   Syomin (437, multicorer): areaSampled 1.0 comes straight from CB SampledArea (PANGAEA.964127, CB's own export,
   "Area [m**2] actually sampled area" = 1.0); impossible for a multicorer tube. Counts per tube (median 23) and SumWet
   g per tube are right. Tube area not found: Syomin & Zimina 2020 Oceanology doi 10.1134/S0001437020020095
   (paywalled, user may check). Suggest: empty areaSampled for Syomin (or fill from the paper).
   OPEN CB DATASETS CHECKED (2026-12-09 evening, data patterns only, no paper): BLANCHARD BEAM TRAWLS (1,784 records,
   ~80 critterbase rows, one per haul RA): Abundance = ind per 1000 m2 (Abundance x RA / 1000 whole in 88%, e.g. 17,
   1, 2, 12 animals per haul; x RA alone 12%); RA = the haul's swept area (117-974 m2) = real areaSampled. Currently
   decided `density` (per m2) = 1000x TOO HIGH. SumWet then 11-25 g/m2 per haul (plausible): g/1000 m2. Same Alaskan
   per-1000 m2 convention as Feder, ANIMIDA III trawls, TUNU, HLY1601. Fix needs the proposed `referenceArea_m2`
   column (1000 on all ~80 rows; or a dataset-level setting); individualCount = A x RA / 1000 could be filled where
   whole. CHIRIKOV (1,320): per m2 confirmed by pattern: every station's values are whole animals for 3, 4 or 5
   pooled 0.1 m2 grabs (one 15) = station densities, not raw counts per grab; decision `density` stays (areaSampled
   0.3-0.5 m2 could be inferred: assumption). SIRENKO (b): per m2 fits most stations (3 or 5 pooled 0.1 m2 grabs, the
   RA 0.1 part too: 12/21); per-sample sums of the RA 0.1/0.2 part are at the level of the RA 1 part; decision stays.
   Still open: per-sample biomass
   vs per-m2 biomass is the same question as counts vs densities (biomass + biomassUnit; no separate column yet). The
   copy-pair report (`copy_pair_quantities.csv`) and a multiples-style screen for biomass may help.
2. Flag categories (pitfall below): user said WAIT.
3. (b) delete `MoF/mof.ipynb` AFTER the full rerun (user decision 2026-12-10); (d) to-do 4 (gear): BUILT 2026-12-10 (see "Done:
   gear step"; waits for decisions; record-level gear fixes below still open). Original notes: `Recovery/recovered_gear_strings.csv`
   from a Recovery run; a-b-h `Gear_categories/gear_categories_manual.xlsx` covers 188 of 194 recovered strings; port
   `GEAR_SUGGESTIONS`/`gear_flag_comment` and 'remove records' into the gear step after Recovery. Gear fixes there:
   Schnack's 2 multicorer events (IPOE-4220_37-16, IPOE-4233_37-20), Fram Strait = Agassiz trawl. Macrobenthos
   Degen 2012 (CRITTERBASE, ARK-XXVII/2; found 2026-12-09): PANGAEA.828342 gives event PS80/165-9 as box corer
   (BC), the other events as giant box corer (GKG): check the gear CRITTERBASE gives it (values fit 0.25 m2 like
   the rest). CRITTERBASE event PS80/176-8 is PS80/176-10 in PANGAEA.828342 (same station; check eventID /
   PANGAEA event link).
4. Optional: areaSampled for the count datasets decided today (Greenland 0.3 m2 per station; Fram swept area per haul
   from Piepenburg's EF factors) — no mechanism in the decision file yet.
5. ~~Depth and position errors~~: DONE 2026-12-10, see "Done: record corrections" below. Still to do (user): report
   Carey 11940 / 11968 to CRITTERBASE, Vedenin PS27/017 start longitude to PANGAEA / the authors.

- Scratch test: papermill `Recovery/recovery.ipynb <scratch>/out.ipynb -k arctic-benthic-hotspots-conda -p DATA_PATH
  Filters/merged_all_filtered.parquet -p OUTPUT_PATH <scratch>/merged_recovered.parquet -p RECOVERY_DIR <scratch>
  -p CACHE_DIR <scratch>/cache [-p COUNT_DENSITY_MANUAL <copy>] [-p ALLOW_UNDECIDED True]` (~11 min; Bash
  run_in_background, ONE papermill per background command (a shell function in a second `&` job was not found);
  seed cache with a-b-h `Recovery/cache/pangaea_*.csv`; PATH needs the a-b-h .conda and .conda/Scripts). A decision
  file is read when its cell runs, not at start: don't edit it during a comparison run. a-b-h notebooks have no
  parameters cell: test a copy with paths replaced (use forward slashes), incl. absences' 4 `Filters/*_cache.parquet`.
  PDFs: no pdftoppm; `fitz` (PyMuPDF) in the a-b-h env; scanned tables: render the page to PNG and read it
  (`python -I` ignores PYTHONIOENCODING: reconfigure stdout to utf-8). Notebook edits: generate JSON with json.dumps
  (Edit tool refuses .ipynb); check new variable names against other cells.

## Done: record corrections (session 2026-12-10, third part)

- NEW manual file `Corrections/record_corrections_manual.xlsx` (user owns; untracked xlsx: `git add -f`), sheets
  `corrections` (sourceDatabase, datasetKey, eventID, column, old_value, new_value, decision = 'apply', reason, source,
  note) and `readme`. NEW `Corrections/record_corrections.py` (`apply_record_corrections`): matches sourceDatabase +
  datasetKey + eventID; sets the value, flagged = True, appends to flaggedComment "<column> corrected from <old> to
  <new>: <source> (curator's decision, Corrections/record_corrections_manual.xlsx)"; log
  `Corrections/record_corrections_log.csv`; safe to rerun (skips records already corrected); STOPS if a row matches no
  record or a record holds neither old nor new value. Applied in a new last cell of `All_data/merge_all.ipynb` (user
  decision: corrections file + flags; before filters, LME, GEBCO, land check, dedup). `workflow.xlsx` column K updated.
  Nothing downstream overwrites flagged/flaggedComment (checked: only absences touches them, appending).
- Rows (all user-decided 2026-12-10):
  - Carey 11940 depthA_m 3010 -> 355: Bilyard & Carey 1979 (doi 10.1007/BF00395439) Table 1 st. 15 (U.S.C.G. St. 29, not
    20 as written here before; 29 Aug 1971, 71°08.5'N 148°00.0'W, 355 m). 3010 comes from CB/original.xlsx sheet
    Station (PANGAEA.964261 has no depth). Four OBIS/GBIF datasets at the station that day: 324-439 m. 34 records.
  - Carey 11968 decimalLatitudeStart/Stop 70.00 -> 71.0083 (on land, GEBCO +14 m; paper st. 20, U.S.C.G. St. 7,
    21 Aug 1971, 71°00.5'N 145°35.0'W, 463 m vs data 464 m). Found by comparing all 29 CB 1971 stations with Table 1
    (scratchpad 531427635312 `carey_table1_vs_cb.csv`). 33 records (all in v1, on land).
  - Vedenin 22927 (PS27/017) decimalLongitudeStart 31.715 -> 37.74 (paper Table 1, doi 10.1371/journal.pone.0200121):
    PANGAEA.890149 event: start 31.715 E, end 37.758 E 3.5 h later (impossible drift); GEBCO 3,353 m at 31.7 E vs
    2,404 m at 37.74 E, recorded 2,566 m. Typo also in PANGAEA. 6 records.
  - NOT corrected: Vedenin 22947 (PS27/054): data 119.94 E right, paper's 122.907 E wrong (PANGAEA start/end, two
    other datasets, GEBCO 3,008 vs 3,201 m). Other CB-vs-paper depth differences on the slope (e.g. 1,618 vs 1,870 m).
    Carey 1972 event 11939 (71.19 N, 29 m, GEBCO ~1,800 m; no source for 1972; 1 record) and other websec_71 stations
    whose depth is outside 0.5-1.5x the local GEBCO range (14 of 56; positions to 0.01 deg): not checked further.
- Test (scratch copy of `All_data/merged_all.parquet`): 73 records changed in exactly the 4 columns + flags, dtypes
  kept; second run changes nothing. Not run for real (needs the full rerun from the merge).

## Done: gear step (to-do 4 / NEXT 3d, session 2026-12-10, fourth part; committed 460ffd5, pushed)

User decisions 2026-12-10: the gear step runs right AFTER Recovery (Recovery → Gear → absences → deduplicate →
LME); records with an uncertain category are flagged whatever the gear source (not only recovered gear); "Marin
bløtbunnsfauna (Tilbaketrukket)" (263, Vannmiljø, marine soft-bottom fauna) was first kept, then REMOVED (user, later the same day). Source gearCategory:
decided later the same day, see "Done: gear decisions".
- NEW `Gear/gear_categories_manual.xlsx` (a-b-b owns it; untracked xlsx: `git add -f`), sheets `gears` + `readme`. One
  row per gear string, matched case-insensitively after strip; the original `gear` string stays in BENTH-MARC. Columns:
  `status` (new = not yet checked), decision columns `remove records`, `translation`, `gearCategory`, `uncertain`,
  `environmentalPosition` (a-b-h only), `flaggedComment`, `note`; `origin`; Claude's `suggested_*`; information
  `records`, `sourceDatabases`, `datasets`, `source_gearCategory` (rebuilt each run). Seeded from a-b-h's file (795
  rows), the 54 a-b-b removals not in it, and the a-b-h BENTH-MARC patch gear "Miljøgifter i utplasserte blåskjell"
  (deployed mussels, 21; the other 5 patch gears were already a-b-b removals). 884 rows, 58 remove records.
- NEW `Gear/gear_review.py` (keeps the curator's columns; adds strings of the data without a row as status new with a
  suggestion: near-identical row, ICES code meaning (BOT/NCT/SIROV/ROT/JDT/SITC), or `GEAR_SUGGESTIONS` ported from
  a-b-h Recovery and extended). 35 rows are status new and wait for the user, among them: the GBIF Campelen copies
  with doubled quotes (`Modified (21"") Campelen`, 31k; GBIF harvest artifact, OBIS has 21"), ICES codes (10.5k), BOEM
  RACE gear 44 strings + CB "83-112 Eastern otter trawl" (1.7k), AeN box cores (2,510), MUC (1,140), and
  "lowered a 25-cm diameter ... cylinder" (2,168: FRESHWATER datasets "Benthic biodiversity in four pairs of Norwegian
  lakes" / "... Norwegian reservoirs"; suggestion remove; better as dataset removals in
  `Datasets/datasets_GBIF_OBIS_manual.xlsx`, user to decide).
- `Gear/gear.ipynb` REWRITTEN (old version in git): parameters cell (papermill); stops on undecided strings
  (`ALLOW_UNDECIDED` for scratch) and while `SOURCE_CATEGORY` (file / keep) is None; removes `remove records` = x
  (`Gear/gear_removed_records.csv`); gearCategory from the file; `Gear/gear_category_source_differences.csv`
  (CRITTERBASE grab→corer 21,430, trawl→dredge 1,921 / sledge 1,154 / drag 596, video→ROV 212 / image 216; OGSL
  agrees); flags uncertain rows (comment = row's flaggedComment, else generated; appended, not twice);
  `Gear/gear_summary.csv`. Old step's string list (`Gear/gear_types.xlsx`) is replaced by gear_review.py; the old
  `Gear/gear_types_manual.xlsx` is kept (no longer read).
- Wiring: `Filters/absences.ipynb` DATA_PATH = `Gear/merged_all_gear.parquet`; `LME_boundaries_2014/lme.ipynb` reads
  `Deduplicate/merged_all_deduplicated.parquet`; `workflow.xlsx` (Gear column after Recovery, step 20), CLAUDE.md
  pipeline, glossary gearCategory description (coverage still v1). Backups before each edit: scratchpad
  `C:/Users/hamod4691/AppData/Local/Temp/claude/s/568286757190/scratchpad/` (`*_before_*`).
- Scratch test (input run_factor2 Recovery output, ALLOW_UNDECIDED): 4,049,635 → 4,036,802 (12,833 removed; old
  step's exact match would remove 12,807: the 26 more are a-b-h's 3 strings (5) and the mussel patch gear (21));
  10,198 records flagged uncertain; rerun on the output changes nothing. Output: scratchpad `gear_run1/`.
- Still open for gear (not done): record-level gear fixes (DONE later the same day, see "Done: record-level gear
  fixes"; Degen awaits the user); `Deduplicate/deduplicate.ipynb` cell 6 (unknown gear → NA) is now a
  no-op; 1.30 M records have gear "" (empty string, not NA); a-b-h should read this file (not decided).
- DONE by the user (commit 239268b): `dredge/sledge`. The proposal was: merge `sledge` (23 strings,
  11.8k records) and `drag` (6 strings, 633) into `dredge` (156 strings, 73.8k), or name it `dredge/sledge`. Why: the
  split is inconsistent in the file (RP-sledge 37.6k = dredge but "RP-sledge" 5.3k = sledge; Warén, Beyer, Brenke,
  EBS, "Sledge" = dredge, other Warén/epibenthic sledges = sledge); `drag` is mostly the Russian "драга" (= dredge);
  CRITTERBASE calls all three trawl. Counter-argument: epibenthic sledges (fine mesh, hyperbenthos) differ from
  digging dredges; if kept apart, split "epibenthic sledge" vs "dredge" instead. If applied: back up the xlsx, change
  gearCategory and the mixed ones ("trawl; sled" → "trawl; dredge", "dredge; trawl" order), check a-b-h uses of
  `gearCategory`, update the glossary/readme category list.

## Done: gear decisions (session 2026-12-10, fifth part; committed 28255db, pushed)

All user decisions 2026-12-10. Backups before each edit: scratchpad
`C:/Users/hamod4691/AppData/Local/Temp/claude/s/329098462897/scratchpad/backup/`; edit script `scripts/edit_gear_xlsx.py`.
- `Gear/gear_categories_manual.xlsx`: all 35 `status` = new cleared (the user filled their categories); NEW column
  `not a gear` (after `remove records`; readme row; kept by `gear_review.py`): 17 strings the user noted "not a gear"
  (vessel names and collector notes of Royal BC Museum Invertebrates, Nansen Legacy protocol versions, "Hassel et al.
  (2013)", "PAH i biologisk materiale (marint)", a DOI, "Method01", "NT", "Ribbed", a cruise name; 422 records;
  SOURCE_ERRORS.md OG-15). Two Royal BC Museum notes with a gear code ("Note: O.S.U. OTB 420 WEBSEC '71",
  "Net/Gear/Trap: ote;...") are trawl + uncertain instead. "Marin bløtbunnsfauna (Tilbaketrukket)": remove records
  (263). Categories cleaned: `iother` → other, leftover `dredge` → dredge/sledge, `scrape, trawl` → `scrape; trawl`,
  combined values sorted alphabetically with "; " (e.g. `grab; trawl`).
- `Recovery/recovery.ipynb`: new parameter `GEAR_MANUAL`; strings with `not a gear` = x are added to `EMPTY_GEAR`
  (existing values emptied, logged) and `NOT_GEAR` (recovered values not used), so other gear sources can still fill a
  gear (none did in the test). Recovery now reads the gear file.
- `Gear/gear.ipynb`: `SOURCE_CATEGORY = "file"` (user: the file's category first; CRITTERBASE/OGSL only fill where the
  file has none: the "file" rule now falls back to the source category, before it dropped it); `CATEGORIES` list
  (by hand, corer, dredge/sledge, fishing, fouling plate, grab, image, net, other, ROV, scrape, trap, trawl) + check:
  stops on a value outside it or not joined with "; " in alphabetical order; stops on a `not a gear` row that also has
  remove/uncertain/category, and if a `not a gear` string still reaches it (Recovery not rerun). `gear_review.py`
  suggestions use dredge/sledge and `corer; grab`; glossary gearCategory description updated.
- Datasets (`Datasets/datasets_GBIF_OBIS_manual.xlsx`, Keep R = removed in the merge): freshwater "Benthic
  biodiversity in four pairs of Norwegian lakes" (GBIF 536649eb, also titled "... Norwegian reservoirs"; 2,168, was F)
  and the Macrobiotus taxonomy dataset (GBIF 7dcacff1, 3 limno-terrestrial tardigrades, was P): removed (to-do 7).
  PS1241-1 (GBIF 978670de, 11 records, removed by a-b-h's patch) KEPT: 9 of its taxa are in no other dataset (the SFB313
  OBIS/GBIF copies have only its 2 Echinodermata, gear "Box corer/grab" vs "Giant box corer").
- `MoF/mof.ipynb`: delete after the full rerun (user).
- Scratch test (input `Filters/merged_all_filtered.parquet`, scratch copy of the edited gear file): Recovery passes; vs
  run_factor2 only `gear` changed, in 422 records (all → empty). Gear step on it (real gear file, no ALLOW_UNDECIDED)
  passes: 13,256 removed (+423 vs gear_run1 = the user's new removals), 9,879 flagged uncertain, source differences
  26,669 (CRITTERBASE grab→corer 22,570, trawl→dredge/sledge 3,671, video→ROV 212 / image 216). Output: scratchpad
  329098462897 `test/`. Gear strings that look like protocol references but were not marked (e.g. "Nansen Legacy
  sampling protocol v10. 10.3.5 Met..." 2,266, "Legacy, T. N. (2020). Sampling Protocols..." 80) stay as they are.

## Done: record-level gear fixes (session 2026-12-10, sixth part; not committed)

- `Corrections/record_corrections.py` + `record_corrections_manual.xlsx`: new columns `step` (merge = end of
  `All_data/merge_all.ipynb`, as before; gear = start of `Gear/gear.ipynb`, for values Recovery fills) and optional
  `latitude`/`longitude` (match decimalLatitudeStart/LongitudeStart within 0.005 deg; for records without eventID; a row
  needs an eventID or a position). Existing 4 rows: step merge. `merge_all.ipynb` calls step="merge" explicitly;
  `Gear/gear.ipynb` applies step gear right after loading (parameters CORRECTIONS_PATH, CORRECTIONS_LOG). Backups:
  scratchpad 329098462897 `backup/`.
- Schnack (GBIF 771ca2ae, OBIS 53172248): 4 rows, "Box core" -> "Multicorer" at 78.97 N 7.68 W and 80.48 N 5.07 W
  (gear from Recovery, no eventID), decision apply (Claude, user asked for the fixes). Category stays corer.
- Fram Strait: nothing to do (both copies already "Agassiz Trawl platform: Polarstern ARK_3" = trawl).
- Degen 2012 PS80/165-9 (CB event 10507, 9 records): CRITTERBASE says GKG, PANGAEA.828342 says BC; row prepared (step
  merge, GKG -> Box corer), decision apply (user 2026-12-10: follow PANGAEA). Category corer either way.
- Tests: merge corrections on an in-memory copy of `All_data/merged_all.parquet`: same 73 records as before, Degen
  listed as not used; gear step on scratch `test/merged_recovered.parquet`: 48 records changed (gear, flag, comment),
  nothing else; rerun changes nothing.

## Pitfalls in the MoF → Recovery work (review before the real run)

- Real input is `Filters/merged_all_lowres.parquet`; all scratch tests used `merged_all_filtered.parquet`. Rerun the
  review scripts after the real run: candidate pairs can differ, and `Recovery/count_density_candidates.csv` in the
  repo is a scratch copy.
- Decisions are keyed by dataset|source LABEL. Changing a Recovery source label or rule order can orphan a decision
  (happened once: 1bcef367 relabelled by hand). Since 2026-12-09 Recovery STOPS on such orphans (checks section);
  the CRITTERBASE sheet of count_density_manual.xlsx is not covered by that check.
- Whole-number densities without a stated unit are not caught by the candidate rule (only decimals or SampleSize
  units are). Since 2026-12-09 every count source is screened for multiples (`count_multiples_screen.csv`, report
  only). The reverse (a density label on raw counts, W Fram Strait) cannot be detected automatically.
- OBIS and GBIF copies of one dataset can get different treatment (different source labels, one copy without values,
  undecided copy). Deduplicate later keeps one copy by coverage. Since 2026-12-09: `copy_pair_quantities.csv` lists
  copies whose quantity kinds/units differ (report only; review it).
- `densityUnit` can be empty while `density` is filled (2 datasets by decision): documented in glossary and README.
- `flagged` now marks many soft doubts (≈117k CB records "per m2 vs per ReferenceArea", gear assumptions 47k,
  percentages, …). flaggedComment is the only way to tell them apart; consider flag categories before publishing.
- Hard-coded datasetKeys (NOT_COUNT_VALUES, DATASET_GEAR*, SAMPLE_SIZE_REFERENCE) break if a dataset is republished
  under a new key; list both OBIS and GBIF keys.
- API-derived caches (CRITTERBASE fields, PANGAEA) and the source checks (GBIF/OBIS APIs on 2026-12-08) reflect
  today's data, not the 2026-05-05 harvest.
- a-b-h: aligned 2026-12-09 by a switch (skips its quantity sections when the input has `density`). On a v1 input
  its old convention and the CB BiotaID-only matching still apply (not fixed: v1 path is going away).
- Editing notebooks with Python scripts: JSON `\b` became a backspace once (check `chr(8)` after edits), and a
  variable name (`before`) clashed with a later cell. Keep edits small and rerun the whole notebook.
- Many notebooks overwrite their input; Recovery writes a new file (good). Don't run Recovery twice on its own output
  (flags/comments would be appended twice).

## Still to do (ranked; see the page)

1. ~~Zeros/absences~~ (done). 2. ~~Taxonomic filter lists~~ (done). 3. → xlsx rules (keep cells 1–8; reconcile functional groups).
3. ~~Recovery merged with MoF~~ (done; all count/density and observedindividualcount decisions made 2026-12-09). 4. Gear: merged manual file, corrections, categories (decision 1).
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

## Pitfalls to remember

- Moved a-b-h notebooks hard-code `ROOT`/`os.chdir` to a-b-h and a `BIODIVERSITY` path; fix per repo.
- Review each moved notebook for assumptions, e.g. a-b-h `Subspecies/subspecies.ipynb` overwrites flaggedComment
  ("changed taxonomic level") instead of appending with "; " (bug; don't copy it).
- At the Recovery stage a-b-b still has 4.05 M records (2.8 M at the end): consider LME/land removal before the API
  steps. API caches reflect today's OBIS/GBIF, not the 2026-05-05 harvest: name both dates, keep caches.
- Gear is part of the station key; recovered gear changes stations.
- Update `glossary.xlsx`, `column_data_types.xlsx`, `column_mapping.xlsx`, README numbers and the manuscript for new
  columns (gearCategory, dateSource) and the filled specificEpithet. Publish the absence and low-resolution logs.
- All a-b-h results change once it runs on the new BENTH-MARC.

## 2026-12-15: two open deduplication questions checked

- **OGSL box cores vs CRITTERBASE "Benthos Beaufort Sea 2009/2010/2011 Archambault": not duplicates.** 43 OGSL cores (2,331
  records, 80-107 W) are at least 950 km from the Archambault stations (131-137 W). OGSL's event file does list the Beaufort
  2009-2011 stations (67 box cores, 49 trawls), many within 200 m and about a day of CRITTERBASE stations, but without
  occurrences in v1 (43 of 1,134 events have any): they would be duplicates if a later export adds them. Canadian Museum of Nature (GBIF):
  37 records on the same day and within 2 km of an OGSL core, 23 share a taxon with it: possibly specimens from the cores,
  not proven, kept.
- **Equinor cold-water coral surveys (GBIF a494949a, doi 10.15468/xq8pcy): each coral observation published twice** (%
  cover and m2 living coral; SOURCE_ERRORS OG-13). New cells in GBIF/GBIF.ipynb (`PAIRED_MEASUREMENTS`): % record kept,
  both values from verbatim.txt in occurrenceRemarks, m2 record dropped, contradiction at ST15906_006 flagged; stops when the
  dataset is gone or the pairs are incomplete. Scratch test: gbif_final 3,049,679 -> 3,049,340 (-339), no other dataset
  changed; after the absence step 4,250,323 -> 4,250,042 (-281), same locations and taxa. Not run for real.

## 2026-12-15: sieveFraction_µm renamed sieveFraction_um

Renamed in the CB, GBIF, OBIS and OGSL notebooks and `column_data_types.xlsx` (`glossary.xlsx` and `column_mapping.xlsx` already
had _um); `Deduplicate/dedup_fill.py` finds the column by its prefix. Scratch test: ogsl_final and cb_final identical to the
current files apart from the name (2,334 and 110,299 values). GBIF, OBIS and the later steps not tested. Not run for real.

## Record-level datasetID, license, rightsHolder, bibliographicCitation (2026-12-15)

User decisions 2026-12-15: stricter licence where record and dataset differ; inferred rights holders accepted per record
(`rightsHolderBasis` in `Final/datasets.xlsx`); citation always the dataset's; larger CSV files accepted. Built in
`Final/record_rights.py`, called by `Final/final.ipynb` after the dataset table; values joined from the harvest files by sourceID.
Scratch test on the final of 2026-12-15 (2,792,867 records): datasetID a DOI in 2,619,582, a url in 173,285; rightsHolder
empty in 34 (Biodiversitätsdatenbank Salzburg: GBIF creator "n/a", since skipped, the publisher is used); 6 datasets with a licence difference (2,868 records, SOURCE_ERRORS OG-16), only
Rotterdam's records (1,572) change against their own licence to a stricter CC licence than CC-BY; rerun gives the same result.
`license_code()` now reads GBIF's `CC0_1_0`. TUNU 2015 & 2017: CC-BY-SA-4.0 changed to
CC-BY-4.0 by the user 2026-12-15 (as on Zenodo), so no share-alike dataset is left.

## Real run 2026-12-15 17:30 (`--from 4`, logs/pipeline/2026-12-15_1629, 61 min, no stop)

- Final 2,792,551 records (-316: 281 Equinor pairs, 35 GBIF records read twice), 658 datasets, 75 columns, benthmarcID first and unique.
- Four datasets switched from the GBIF to the OBIS copy (about 1,000 records; GBIF-only columns such as acceptedTaxonKey and issue lose
  those values): Distribution of deep-sea sponges in the North Atlantic (941 records per copy), Polychaeta distribution data (166),
  Belgian coastal area (25), Murina (69). Reason: the records read twice made the GBIF copy look larger; now the copies tie
  and the tie order puts OBIS first. The sponge dataset now has its OBIS title ("... - Data from the SponGES project").
- Review files: no decision lost. The Belgian pair now matches >= 90 %, so its decision moved to `not_current`.
- Station stage: 6,803 stations (19,626 records) removed; without year 3,908 stations (11,114 records, was 11,119), 1,862 one
  taxon, 2,826 one phylum, 498 kept (494 weakly supported + 4 contradicting). No removed record is still in the final.
- As before: 2 positions not reviewed for land (kept), 2 JAMSTEC EML pages could not be fetched.

## Git history rewrite (plan 2026-12-16, NOT done; user: last, after the manuscript changes)

- Why: Vedenin et al 2015 and Vedenin et al 2022 (Subset Quantitative Samples) have no licence. Removed by hand 2026-12-16 from
  `CB/original.xlsx` (1,646 Biota rows and all rows only they used; also 29 emails in sheet Person) and from
  `LME_boundaries_2014/unique_stations_manual.csv` (56 rows). The old versions are still in the public history of `main` and `v2`.
- Also (user 2026-12-17): old versions with e-mail addresses of dataset contacts: `OBIS/dataset_east.json`, `OBIS/dataset_west.json`,
  `OBIS/harvest_2026-12-12/dataset_east.json`, `OBIS/harvest_2026-12-12/dataset_west.json`, `Final/dataset_metadata_cache.json`,
  `Datasets/datasets_GBIF_OBIS_manual.xlsx`, `Final/datasets_metadata_manual.xlsx`. Cleaned in the
  working copy 2026-12-17. Remove the old versions, add the clean ones back. Check other paths with `git log --all -S"@"` on json/xlsx.
- Before: everything committed and pushed, including `Recovery/cache/critterbase_fields_v2.parquet` rebuilt by a run from step 16 (Recovery).
- How: fresh separate clone (never the working folder); `git filter-repo` (not installed). Remove from all commits: old versions of
  `CB/original.xlsx` and of the Recovery cache; the Vedenin rows in `LME_boundaries_2014/unique_stations_manual.csv` and
  `unique_stations_filter.csv`; the old GBIF password. Check other old paths too (`git log --all -S`, old xlsx). Add
  the cleaned files back as a new commit, check that nothing is left, user approves, then force-push `main` and `v2`.
- Notes and code too (added 2026-12-16, user agreed): commit 256dbc1 "updated cb data" was pushed to `v2` with `MIGRATION.md`, which
  says the two datasets were removed for lack of a licence and that old versions are in the history. All later commits hold the
  same file (c978e8b, 9340473, ...). Clean this text from all commits; a revert or a new commit is not enough. Found in
  `origin/v2` on 2026-12-16 (search on Vedenin + licence/permission/removed, and "GBIF password"; only .md, code and csv searched):
  - `MIGRATION.md`: the Vedenin lines (256dbc1 and later) and the note on the old GBIF password (69aafbcd2 and later).
  - `MIGRATION_ARCHIVE.md`, `HARVEST_ARCHIVE.md`, and before them `HARVEST.md`: the removal of the two datasets, the password note.
  - `All_data/merge_all.ipynb`: a markdown line naming the two datasets as examples of datasets without a licence.
  - `MANUAL_LOOKUPS_2026-12-14.md`: lists them among datasets to ask about; probably harmless.
  Simplest for the notes: remove all old versions of the four notes files from the history and add the current ones, without this
  text, as a new commit. User decides then about `merge_all.ipynb` and `MANUAL_LOOKUPS`. Repeat the search on all branches first.
- After: new clone on every computer (a push from an old clone brings the data back); ask GitHub support to clear cached
  commits. Commit IDs change; on 2026-12-16 there were no tags, pull requests or forks.
- Zenodo v1: `Zenodo upload/occurrences.parquet` (local copy of the upload) has 1,266 + 349 records of the two datasets. A new
  version does not remove v1; ask Zenodo to restrict or remove the file (user to decide).

## Taxon filter check (2026-12-16)

- New step 12, between functional_groups.r and filters.ipynb; later steps moved up by one (Recovery 16, Deduplicate 19, LME 20, Final 23).
  Older notes and logs use the old numbers. First run 38 min (WoRMS lookups), about 1 min with the cache.
- 531 rules: 377 confirmed by WoRMS, 61 without a WoRMS field, 39 contradicted, 30 not testable at their rank, 12 no information,
  9 names not found, 3 with another reason. "Not found in WoRMS" of 2026-12-07: WoRMS hides extinct names unless extant_only=false.
- Harvest exclusions: OBIS 465 of 471 and GBIF 456 of 463 are also removed by the filter. Not in the filter: Collembola,
  Asellus aquaticus, Paracratis minuta, Protura, Polyarthra, Oligobrachia haakonmosbiensis, Potamidae; 4 OBIS ids have no usable
  WoRMS record (0 records).
- Paracratis minuta was put in `not_removed` because it "matches no record": the harvests exclude it (OBIS 3,530 records,
  GBIF 3,493 north of 62 N; the two overlap).
- Rule class Craniata "vertebrate": in WoRMS the brachiopod class (AphiaID 104019). Removes Novocrania anomala (26 records in the data;
  241 records of the class excluded in OBIS).

## Harvest exclusions linked to the taxon rules (2026-12-16)

- Column `harvest` in `Filters/taxon_removals_manual.xlsx`: x on 20 large groups (class/order/family with >= 10,000 records in the raw OBIS
  download or GBIF north of 62 N; not where a marked higher group covers them; plus Hexapoda). Replaces 471 AphiaIDs in OBISharvest.R and
  463 GBIF keys; the old GBIF rows are in sheet `retired` of `GBIF/gbif_taxon_keys_manual.xlsx`.
- Tested on the raw OBIS files of 2026-12-12: kept 1,859,824 -> 1,896,442, let in 36,618, newly left out 0. GBIF (search API,
  north of 62 N): kept 3,136,673 -> 3,259,596, let in 150,483, newly left out 27,560. No download was made.

## Exceptions to taxon rules (2026-12-16)

- Sheet `exceptions` in `Filters/taxon_removals_manual.xlsx`, 9 rows: Arachnida except Halacaridae; Cyclopoida except Cyclopinidae,
  Smirnovipinidae, Euryteidae, Cyclopettidae, Hemicyclopinidae, Cyclopicinidae, Pterinopsyllidae and the genus Giselina (WoRMS marks the
  family Giselinidae as parasitic). WoRMS functional groups and flags checked 2026-12-16.
- Scratch tests: a-b-b filter +650 records, none lost; raw OBIS files +1,248 records, none lost. a-b-h filter: same rules, see its notebook.
- 276 of the 531 rules are covered by a rule for a higher group (118 by Calanoida); 32 names are no longer accepted in WoRMS.

## Shorter rule list (2026-12-16, user decision)

- 275 rules moved from sheet `remove` to `covered` (255 left). Removed records identical before and after: a-b-b filter (4,307,427 kept),
  a-b-h filter (2,871,424 kept; low-resolution part skipped, 3 datasets undecided), raw OBIS files (6,028,369 removed).
- Rule class Craniata moved to `not_removed` (brachiopods): Novocrania anomala +26 records in a-b-b, +4 in a-b-h. Exception Limnomedusae
  except Monobrachium: +5 and +1.

## Suggestions for the open taxon filter rows (2026-12-16)

- `Filters/taxon_filter_manual.xlsx`: columns suggestion, suggestion_reason, suggestion_source, suggestion_confidence for the 56 OPEN rows
  (53 ok, 1 later, 2 delete rule). `decision` left empty for the user. `taxon_filter_check.py` keeps the columns at reruns (tested on a
  scratch copy: no differences). Literature mostly read as title, abstract or search extract; the source column says which.
- delete rule: Bougainvillia superciliaris and Plotocnide borealis (genera decided per dataset in medusa_manual.xlsx; 0 records now).
- later: Cyprididae (61 of 62 records from marine sampling, probably Cypridinidae). New SOURCE_ERRORS entries OG-32 to OG-34, WO-1 extended.

## Parasites back in the rules (2026-12-16)

- User: parasites are to be removed. Replaces the decision of 2026-12-07 for Piscicolidae, Benthimermithidae and Mermithidae: 3 family rules
  back in `remove`, their 28 genus and species rules in `covered`. Tested: 680 more records removed in a-b-b (464 leeches, 194 + 22 nematodes),
  nothing else. a-b-h reads the same file. Takes effect with a run from step 12.
- Changed the same day: the user keeps Benthimermithidae and Mermithidae (4 rules back in `not_removed`). Only the leeches are removed: 464
  records, 1 family rule in `remove`, 26 in `covered`.
- Rules Bougainvillia superciliaris and Plotocnide borealis moved to `not_removed` (no records now).
- Brackish taxa: the user asked to keep those in the ocean, then cancelled the check. Nothing changed.

## Taxon filter review finished (2026-12-16)

- `Filters/taxon_filter_manual.xlsx` redesigned: `decision` = keep / remove / later (what SHOULD happen), `now` = KEPT / REMOVED, `how_to_change` = which
  list to edit; solved rows in their own sheet; sheet `readme` explains it. Replaces ok / later. Suggestions are written by hand, not by the script.
- User decided all 82 rows; the check passes on a scratch copy (exit 0). Rules Paragotoea bathybia, Rhabdoon reesi and Rhabdoon singulare moved to
  `not_removed` by the user; genera Paragotoea and Rhabdoon added to `Filters/medusa_manual.xlsx`, sheet `taxa` (check = x).
- Committed by the user 2026-12-16; not run for real. Expected from step 12: +681 records kept (exceptions, Craniata), -464 fish leeches.
- Offered, not decided: a command that applies keep / remove to the lists by itself.

## Jellyfish with a benthic polyp (2026-12-17)

- Question of the user: keep or remove jellyfish that have a benthic polyp, consistently. Rule chosen: the record must show an animal on
  the seabed. Taxa recorded mainly as medusae are removed unless the name, gear or source shows the polyp; taxa recorded mainly as polyps stay.
- Why not "any benthic stage = keep": the position and depth of a medusa record say where it drifted, not where its polyps live; WoRMS
  gives the benthic polyp unevenly (often inherited; no medusa stage for many hydrozoan genera). Scyphozoa were removed and Cubozoa kept on the same WoRMS evidence.
- Done: rule class Cubozoa back in sheet `remove` (112 records removed); exception genus Stephanoscyphistoma to rule class Scyphozoa and its
  x deleted in functional_groups_manual.xlsx (AphiaID 888439; 13 CRITTERBASE box corer records kept). Scratch test: only these two taxa changed,
  steps 11-12 checks pass. Pipeline not rerun. OBIS/GBIF records of Stephanoscyphistoma come only with a new harvest (raw OBIS files: 23 rows).
- Source for Stephanoscyphistoma: Jarms 1990 (WoRMS authority), genus for coronate polyps with unknown medusa; paper not read, to check.
- NOT done: removing the 143 trawl records of the medusa genera (user had agreed; stopped because the premise was wrong). Reason to remove:
  an open trawl also catches medusae on its way down and up. Reason to stop: 38 have an original name that looks like a hydroid (Stegopoma plicatile 10, "Modeeria
  plicatile" 28). Stegopoma plicatile is the polyp of Ptychogena crocea (DNA barcoding: Schuchert, Hosia & Leclere 2017, Revue suisse
  de Zoologie 124: 167-182, doi 10.5281/zenodo.322675; search summary read, DOI to check). The other 105 carry medusa names.
- Same problem in datasets decided `remove` in medusa_manual.xlsx: hydroid names there (Stegopoma, Perigonimus, Cuspidella, ...) are removed as medusae.
- If the trawl rule is taken up: it belongs in Gear/gear.ipynb (gear is complete only after Recovery), after a list of hydroid names checked by the user.

### Hydroid names built in (2026-12-17, later the same day; replaces "NOT done" above)

- User decided all 34 names (19 hydroid, 15 both; other names = medusa) and BIOICE Iceland = keep (both copies in medusa_manual.xlsx).
- Why trawl records with a medusa name go: an open trawl also catches medusae on its way down and up, so the record does not show an animal on
  the seabed. Why hydroid names stay: the accepted name is now the medusa's, but the original name shows the polyp.
- Code: Filters/medusa_review.py (clean_name, read_names, add_new_names, medusa_trawl_removals), last cell of filters.ipynb, new cell in gear.ipynb
  (log Gear/medusa_trawl_removed_records.csv), optional occurrenceID key in Corrections/record_corrections.py (2 Gemellaria records -> Eucratea loricata).
- Scratch test against the outputs of 2026-12-17: filter step +197 records (hydroid names +138, BIOICE other names +156, Stephanoscyphistoma +13,
  Gemellaria +2, Cubozoa -112); gear step -34 (Staurophora mertensii 27, Mitrocomella polydiademata 3, Ptychogena lactea 3, Hybocodon 1).
- Known rest: one Ptychogena lactea without gear (GBIF eaf9401e, 1965) is probably a copy of a removed trawl record and stays.
- a-b-h: AU and GINR do not pass these two steps.

## Complete copy of MIGRATION.md before it was shortened (2026-12-17, afternoon)

Outdated where it says "not committed": everything up to ecadf2f was committed and pushed 2026-12-17. Headings are one level lower.

### Shared notes: a-b-b and a-b-h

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

#### Goal

BENTH-MARC v2 (branch `v2`) carries the cleaning that a-b-h did after the fact. AU and GINR data must NOT be added to
a-b-b. Harvests of 2026-12-12 (OBIS, GBIF with COL XR, Gastrotricha added): `HARVEST.md`.

#### Current state (2026-12-15)

- Last real run: `--from 4`, 2026-12-15 17:30: final 2,792,551 records, 658 datasets, 75 columns, `benthmarcID` first and
  unique. Compared with the run of 12:05: every difference explained (archive, "Real run 2026-12-15 17:30").
- New harvests 2026-12-17 (`HARVEST.md`): real run `--from 13` passed steps 13-18, then stopped on the user's request 2026-12-17 10:10 during
  step 19 (deduplicate). The user wants to change some things first (new chat): ask which, then restart from the first step they affect, at the latest 18
  (step 19 had already rewritten the output of 18).
  `Final/` is still the run of 2026-12-15. All datasets, taxa and taxon filter rows are decided. The 62
  land positions are checked by the user (3 on land) and in `unique_stations_manual.csv` since 2026-12-17.
  Jellyfish decided 2026-12-17 (see Decisions): the next run must start at step 6 (`--from 6`: CB.ipynb no longer turns year-only dates into 1 January, 398 HLY1601 records; a name correction at the merge, step 9).
  Also 2026-12-17: `geomorphologicalCategory` is missing instead of empty text outside all categories (step 22); the runner checks the inputs before it starts; README corrected; reports of steps 12, 13 and 18 go to `Filters/logs/` (not in git); step 19 writes six reports fewer.
  This replaces the run `--from 16` below. Code since commit 3640fb7 (stops, `decision` columns, new scripts) is not committed.
- Clean-up 2026-12-17 (afternoon chat), NOT committed: per-LME csv files go to `Final/LME/`; retired GBIF scripts, `MoF/` and `Recovery/dev/` deleted;
  new `LME_boundaries_2014/lme_download.py` (in the runner before steps 6 and 20; tested on scratch, pipeline not run with it) and the LME
  boundary files untracked: commit these two together. Keep the 2013 LME boundaries (the "2026" download is mostly NOAA's LME66 of 2013).
  Offered, not decided: email to PAME (pame@pame.is: permission, citation, which version); deleting old files in `OBIS/` (`filtered_occurrences_*`,
  `mof_OBIS_filtered.parquet`, `measurementType_unique.csv`) and old `logs/` (keep `2026-12-15_1629`, `2026-12-17_*`, the harvest logs of 2026-12-12).
- NOT committed, but run for real: Equinor pairs (SOURCE_ERRORS OG-13), `sieveFraction_um`, record-level `datasetID`, `license`,
  `rightsHolder`, `bibliographicCitation` (`Final/record_rights.py`), and the notebooks and review files of that run.
- All migration steps are built: low-resolution filter, taxon rules, absences, Recovery (replaced MoF), gear, dates,
  specificEpithet, record corrections, deduplication with filling, eventDate, dataset table.

#### Next

1. Commit and push the code and the results of the run of 2026-12-15 17:30 (when the user asks).
   Then run `--from 16` (Recovery; was 15 until the taxon filter check became step 12 on 2026-12-16): Recovery flags Vannmiljø counts of 1 (`COUNT_ONE_DOUBTS`) and MAREANO
   densities of 0.01 (`DENSITY_PLACEHOLDER_DOUBTS`); both tested on scratch 2026-12-16, not run.
   `CB/original.xlsx`: Vedenin 2015 and 2022 removed by hand 2026-12-16 (no licence; not a pipeline step); a new
   CRITTERBASE export would bring them back. Commit the Recovery cache after the run (the one in git still holds them).
   New step 12 `Filters/taxon_filter_check.py` (2026-12-16): all rows decided by the user (check passes on a scratch copy) in `Filters/taxon_filter_manual.xlsx` (since 2026-12-16 `decision` = keep / remove / later, what SHOULD happen; `now` = what happens; `how_to_change` = which list to edit; suggestions with sources included);
   Main cases: rule `class Craniata` = brachiopods, not vertebrates; details: archive,
   "Taxon filter check". Sheet `exceptions` (new): Halacaridae, benthic Cyclopoida and Monobrachium are kept; rule Craniata deleted; +681 records
   after a run from step 12. 275 rules moved to sheet `covered` (a higher rule removes the same). Rules Canuelloida and Misophrioida deleted 2026-12-16 (user). Harvest exclusions = rules with `harvest` = x in `Filters/taxon_removals_manual.xlsx`
   (one list; not committed; takes effect at the next harvest, see `HARVEST.md`).
2. `workflow.xlsx`: see "Workflow description".
3. Manuscript revision (review process): text in `Manuscript/data_paper_manuscript.ipynb`, figures and numbers in
   `Manuscript/manuscript_figures.ipynb` (split 2026-12-16; run it first, it writes `Figures/` and `manuscript_numbers.json`).
   Submitted version = `BENTH-MARC_original_version.docx`: never edit; Word Compare against it for the editor. The user moves the
   edits of `BENTH-MARC_edited.docx` by hand. To do: REMIND the user to tell readers in the usage notes to look at `flaggedComment`; Methods on deduplication describes the old rule; 56,102,941
   downloaded records is the May harvest; submitted gear 89.8 % was wrong (empty text counted); `draft_counts_density_biomass.md`. Change log for the editor: `Manuscript/manuscript_change_log.xlsx`.
4. The other open items below.

#### Workflow description (plan agreed 2026-12-15, NOT started)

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

#### Decisions in force (user)

- Gear: `gearCategory` from `Gear/gear_categories_manual.xlsx`; the source's category only where the file has none;
  uncertain categories flagged. `dredge/sledge` is one category.
- Subspecies keep their identified rank; `specificEpithet` is filled at species rank and below, empty above.
- Absences are removed with a log. Biomass 0 is never an absence (probably below weighing precision). Colonial taxa with a zero
  in every record of a dataset are kept. Kept zeros are flagged.
- Phylum/class-only records (Arthropoda, Mollusca, Annelida, Cnidaria, Chordata, Tardigrada, Copepoda) are kept only from
  accepted datasets. Parasites are removed, since 2026-12-16 also fish leeches (Piscicolidae). Benthimermithidae, Mermithidae, Pasiphaeidae and Gennadas are not removed by rule
  (functional groups still follow WoRMS).
- Jellyfish with a benthic polyp (2026-12-17): taxa recorded mainly as medusae are removed (Scyphozoa, Cubozoa), because the record shows a
  drifting animal, not one on the seabed; names used for the polyp are kept (exception *Stephanoscyphistoma*, 13 box corer records). The
  medusa-dominated hydrozoan genera are decided by ORIGINAL name first (`Filters/hydroid_names_manual.xlsx`): hydroid = kept everywhere,
  medusa = removed from plankton-type datasets and trawls (step 17), both = per dataset. New names are added by step 13, which stops.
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

#### Shared data conventions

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

#### Manual files a-b-b owns and a-b-h reads

- `Filters/taxon_removals_manual.xlsx`: sheets `remove` (one rule per row; column `harvest` is for the a-b-b harvests only), `exceptions` (taxa a rule leaves alone; read by `Filters/taxon_rules.py`, also in a-b-h step 2), `keep_phyla`, `not_removed` (rules deleted
  by decision, with why). a-b-h step 2 reads it (`REMOVALS_PATH` via `BIODIVERSITY_FILTERS`).
- `Filters/low_resolution_manual.xlsx`: decision per dataset + `exceptions`; OGSL key `AmdBenthos`. Function
  `low_resolution_removals()` in `Filters/low_resolution_review.py`, imported by a-b-h step 2. Both repos stop while a dataset
  has no decision, or while the taxon file has a rule for one of these names.

#### a-b-h aligned with the density convention (2026-12-09)

- a-b-h `Recovery/recovery.ipynb`, switch `QUANTITIES_RECOVERED_UPSTREAM`: with a `density` column in the input (v2), the
  count, biomass, sampled area and unit sections are skipped. A v1 input runs as before. a-b-h `Filters/absences.ipynb`
  treats `density` = 0 as a zero count.

#### Consequences for a-b-h

- Moving to v2: column names must be updated (to-do in a-b-h's `CLAUDE.md`); derive startDayOfYear from `eventDate` for
  `station_definition.py`; group to species with genus + `specificEpithet`. All results change.
- Before a-b-h Recovery runs on v2: unpack `occurrence.txt` from the two zips in `GBIF/` into `GBIF/west_data/` and `GBIF/east_data/` (which zip:
  `GBIF/harvest_*.txt`); deleted 2026-12-17 to save 4.2 GB. Keep the zips, and `OBIS/occurrences_*` and `mof_east`/`mof_west`, which it also reads.
- a-b-h `Subspecies/subspecies.ipynb` overwrites `flaggedComment` instead of appending (bug to fix there).
- a-b-h `Filters/absences.ipynb` changed 2026-12-07: step 5 and later must be rerun.
- Suggested, not decided: a-b-h keeps its clean-up steps for AU/GINR and reads a-b-b's manual files (gear too).

#### Open items

User decides:
- `Deduplicate/station_duplicates_manual.xlsx`: 88 stations, 39 dataset pairs (optional; undecided = kept). Then `--from 19`.
- Dataset metadata look-ups (licences, DOIs): `MANUAL_LOOKUPS_2026-12-14.md`, `Final/datasets_metadata_manual.xlsx`. Some CB
  rows have a paper's DOI in `DOI` (Charrier, Chikina, HLY1601 ROV/TRAWL, Vedenin 2020), against the rule above.
- areaSampled without unit: Falk 1976, Megabenthos Greenland. `PANGAEA_LICENSE_FROM` gbif or datacite (SOURCE_ERRORS PG-4).
- Flag categories (user: wait). Biomass unit conversion (postponed).
- OGSL box cores vs CRITTERBASE Archambault Beaufort 2009-2011: checked 2026-12-15, no duplicates in OGSL v1 (archive). A later
  OGSL export may add those stations: check again then (a stop in `OGSL.ipynb` is suggested).
- Syomin multicorer tube area: ask Syomin / Dannheim / Piepenburg.
- Report the entries of `SOURCE_ERRORS.md` to the data holders.

Workflow improvements suggested: one new output file per step; records-per-dataset report against the previous release; runner
checks for open Excel files; R scripts delete an old `*_new.xlsx` when nothing is new.

**Git history rewrite (user decided 2026-12-16): do it LAST, when the manuscript changes and everything else are ready and
committed, before the v2 release. Remind the user then.** Takes Vedenin 2015/2022 (no licence, permission will not be asked),
the Person emails and the old GBIF password (already changed) out of the public history. Steps: archive, "Git history rewrite".
Same time (2026-12-17): `LME_boundaries_2014/LME_2013_*` out of the history too (no license found; a-b-h now tracks only an index file and lock files, its history was not checked), unless PAME gives permission.
Same time: Zenodo v1 file, which also holds the two datasets (user to decide).
Until the rewrite `MIGRATION.md` and `MIGRATION_ARCHIVE.md` stay OUT of all commits (user 2026-12-16; set with `git update-index
--skip-worktree`, so git does not show their changes). After it: `--no-skip-worktree` on both, then commit them.
(Superseded 2026-12-21: the user removed the flags; both files are tracked and committed like the other notes.)
Commit 256dbc1, with `MIGRATION.md` and that text, was already pushed: the rewrite cleans the old versions of the notes too (archive).

At release: README (numbers, OGSL source sentence, harvest DOIs, GEBCO 2026 citation), glossary coverage %, manuscript (OGSL
now the public Darwin Core export, box cores, assumed 0.125 m2, doi 10.26071/805a32b6-347b-49e0; counts/density draft in
`Manuscript/draft_counts_density_biomass.md`); answers of UiT, Bodil Bluhm and Jannik Schnier on license and citation;
DataCite IsDerivedFrom links for all source datasets + GBIF derived dataset; software DOI; new Zenodo version.

#### Pitfalls

- Several notebooks overwrite their input (LME, GEBCO, Geo, final; deduplicate writes into the absences output): don't rerun
  single cells. If deduplicate failed, restart from step 19; if a later step failed, from 20.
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

- 2026-12-17: `Geo/geo_download.py` (new; run before step 22 when layers are missing) downloads the geomorphology layers (Blue Habitats,
  Dropbox zip) and repairs polygon 23441 of `Shelf_Classification` (SOURCE_ERRORS GM-1). The other eight layers are byte-identical to the
  local ones. Tested on a scratch folder: same shelf class at all 185,746 positions. License contradiction: GM-2.

## Clean-up of old files (2026-12-17, evening; NOT committed)

- Deleted (user approved, 5.9 GB): `GEBCO/gebco_merged_2025.tif`, a-b-b's own `.conda/`, `OBIS/filtered_occurrences_*`, 14 `Geo/` layers that
  geo.ipynb joined but did not use for the category, `Gear/gear_types.xlsx`, `Validate_nomenclature/unique_aphiaIDs.csv`,
  `Functional_groups/not_applicable_parasitic.xlsx`, `Manuscript/data_paper_manuscript.ipynb.bak`, the `.qgs~` file, lock files, `__pycache__`.
- `Geo/geo_download.py` also downloads `Abyss` (only for the map in manuscript_figures.ipynb). Tested with a real download on scratch: 9 of 10 layers
  identical to `Geo/`; Shelf_Classification (.shp and .dbf) differs from the hand-repaired copy, not compared in detail.
- VS Code settings point to the a-b-h environment.
- Left for the user: `OBIS/harvest_2026-12-12/occurrences_*` (1.4 GB, this OBIS version may not be downloadable again), LME csv files in
  `Zenodo upload_v1/` (1.5 GB, not compared with Zenodo), `harvest_2026-05/` in GBIF and OBIS (777 MB, check the backup first),
  `CB/original_with_Vedenin.xlsx` (no licence), `Version1/Archambault_*.csv`, `Review_2026-12-17/` (HARVEST.md refers to it).
- `.git` has 1.8 GB of loose objects: `git gc` together with the history rewrite.

## Four accuracy fixes (2026-12-17, evening; NOT committed, no real run yet)

Found in a review of the pipeline; tested with old and new code side by side on scratch copies.
- `All_data/merge_all.ipynb`: the hard-coded list of 432 AphiaIDs (cell "Reapply taxonomic filter") deleted. It removed taxa before any check saw
  them, also taxa in `not_removed` (that is why their notes say "matches no record"). Test: +18,142 records of 122 ids at the merge, nothing else
  changed. Decided by the rules: 17,694 records removed later, 448 kept (Plotocnide borealis 241, Bougainvillia superciliaris 140, Oligobrachia
  haakonmosbiensis 41, Rhabdoon reesi 10 and singulare 1, Paragotoea bathybia 9, Misophrioida 6; the medusa rules of step 13 were not tested).
  To decide: Sinolapotamon patellifer (step 11), 10 rows at step 12 (Tomopteris, Lymnaeidae, Cyclocaris guilelmi, Typhloscolex, ...).
  `Validate_nomenclature/worms_refresh_review.py` no longer has the sheet merge_removal_ids. Steps 13 and later not run.
- `LME_boundaries_2014/lme.ipynb`: land positions compared rounded to 6 decimals in the removal too. Test on the deduplicated file of 2026-12-16:
  1,046 more records removed (97 positions, all at GEBCO >= 0 m), nothing else changed. 107 positions have x rows and empty rows: x wins, as before.
- `GEBCO/GEBCO.ipynb`: longitude 180 gets its depth (31 records, -187 to -4 m); no other value changed.
- `GBIF/GBIFharvest.R`, `OBIS/OBISharvest.R`: `precise_enough()` (10 km = 0.0898 degrees) replaces coordinatePrecision < 0.01. ASSUMPTION
  (Claude): the same distance as the uncertainty limit; the user said only that 0.01 was not intended. Test on the saved downloads: OBIS
  +49,384, none lost, e.g. all 45,124 records of "DFO Newfoundland and Labrador Region Ecosystem Trawl Surveys" (f1a11336, new
  dataset: needs Keep); GBIF +11,553, of which 8,156 Paleobiology Database (Keep = remove). Still dropped in OBIS: 0.16 (775), "200.0" (33).
- User decision: no automatic warning for positions that GEBCO has above sea level.

## Simpler code and checks (2026-12-17, night; committed in 7700b1d, no real run yet)

- User decisions: wait with the harvest; Sinolapotamon patellifer and the 10 taxon filter rows = remove; contradictory land positions = land (138 rows
  without x deleted from `unique_stations_manual.csv`, 107 positions); strip e-mail addresses.
- `Validate_nomenclature/validated_nomenclature_manual.xlsx` (+122 rows), `Functional_groups/functional_groups_manual.xlsx` (+15) and
  `Filters/taxon_filter_manual.xlsx` (10 decisions) were filled by a scratch run of steps 3-12 and copied in; no earlier decision or note lost. The automatic
  row of Cubozoa changed from keep to remove (rule class Cubozoa, user 2026-12-17).
- Simplified: `source_columns.py` (shared columns), GBIF, OBIS, CB, OGSL, merge_all, filters, deduplicate, lme, GEBCO, geo, final (load once, save once);
  harvest filters in `Filters/harvest_exclusions.R`, polygons from the .wkt files. No longer written: cb_long, dataset_copy_links, unique_coordinates and
  gebco_depth files, Geo/all_stations, filtered_occurrences. Geo: category worked out per position, with the points looked up per polygon.
- Proof: old and new code side by side on the full data, steps 3-23 (test values for the open decisions of steps 13 and 20): every output of the
  changed steps identical, final 2,796,034 records. Only difference: deduplicate no longer writes datasetTitle into `Filters/merged_all_no_absences.parquet`.
  Harvest filters on the saved downloads: same records as before (OBIS 1,780,246, GBIF 3,103,545).
- New: `tests/sample_run.py`, `tests/compare_parquet.py`, `Final/dataset_counts.py` + `Final/records_per_dataset_reference.csv` (v1 without the two
  Vedenin datasets that have no licence, because the file is in git; run 2026-12-15).

## Review of Recovery, fossils and PANGAEA depths (2026-12-17, evening; committed in f331189 and ccae654)

- Review of all cells of `Recovery/recovery.ipynb` against the source files. Findings, open decisions and the explained changes per dataset:
  `troubleshoot.md`, "Review of Recovery" and "Next review". New source errors: PG-5 to PG-7, OG-41 to OG-45; OG-4 extended with the GBIF copy.
- Recovery changed: three new density/biomass types (Aurora, ACCES), "Biomass (g/m2)" in dynamicProperties and SampleSize in words
  (`SAMPLE_SIZE_DENSITY`, Frobisher Bay), GBIF key b130cc5e in `BIOMASS_ZERO_NOT_WEIGHED`, unread types compared by type AND unit
  (`Recovery/unread_types.csv`: 568 types, 43 look like a quantity, area or gear).
- Test on a scratch copy, steps 16-19: same 4,302,758 records after Recovery, same columns. Only differences: density +2,992 (29d135e1), +2,992 (ec6a83ca),
  +1,019 (31c8db7d, individualCount emptied), +1,260 (5a88f186), +302 (8f42ddbc); biomass +2,321 (31c8db7d, dry), +1,260 (5a88f186, wet), emptied
  5,382 (b130cc5e). Every value equals the source value. After deduplication the kept ACCES macrofauna copy (8af48266) has 1,257 of them.
- Six PANGAEA datasets set to remove (user): GBIF 56973e1f, 3c7acb16, cf9db3d8 and OBIS cdcddae2, c35394b6, b58d5ca0. 7,600 records at the merge,
  3,757 in the final of 2026-12-15, of which 325 are not from cores.
- PANGAEA depths (user: flag): last cells of `GEBCO/GEBCO.ipynb`, after deduplication, because the water depth is needed. Limits chosen from the data
  (Claude): less than 20 % of GEBCO, GEBCO deeper than 20 m. Test on the step 20 file of 2026-12-17: 3,662 records in the datasets that stay (64f3e2d5
  1,424, 1bcef367 1,144, b922024c 1,073, e830dc46 19, 33402693 2); only `flagged` and `flaggedComment` changed, types the same.
  Not flagged: the Kongsfjorden depths (20-200 m; 30 % of GEBCO or more).
- Second round, same evening (user decisions): Tuktoyaktuk Harbor = density (`observedindividualcount_manual.xlsx`); RSMP, Svalbard and isotope counts flagged
  (`COUNT_DATASET_DOUBTS`); Okeanos EX2304 numbers without a type = counts, flagged (`QUANTITY_WITHOUT_TYPE`); RBINS `sampling_elevation` = depth, flagged
  (`MOF_DEPTH_ASSUMED`); read: DepthShoot (ICES VME), gear of BIOICE Hydrozoa (`GEAR_MOF_TYPES_LAST`, only where samplingProtocol is empty, so that Aurora keeps
  its gear), Pan-Atlantic density and trawl distance. A density of 0 next to a positive count is a rounded value and stays empty.
- MAREANO RP-sledge biomassType: NOT set (user: first ask the publisher). Evidence for wet in SOURCE_ERRORS OG-46.
- Test (scratch, steps 16-19, without the six fossil datasets): 2,802,229 records after deduplication before and after; changed only: density +4,914,
  individualCount +7,361 and 4,580 emptied, depth +803, gear +1,123, trawlingDistance_m +336, flagged +13,061. The first run stopped: `DepthShoot` is all whole
  numbers (Int64) and could not be combined with Float64 depths; fixed with astype("float64").

## Review of gbif_aphiaid.py and the publisher's name (2026-12-20; NOT committed, no real run yet)

- Findings with numbers: `troubleshoot.md`, "Review of gbif_aphiaid.py". New source error OG-60 (two wrong WoRMS ids, White Sea database).
- User: "yes, but don't run the pipeline" (publisher's name before GBIF's name, manual file for unsettled names).
- `GBIF/gbif_aphiaid.py`: route 2 (`clean_publisher_name`, `publisher_records`, `choose_publisher`, `publisher_route`, `apply_decisions`);
  `GBIF/publisher_name_decisions.py` + `publisher_names_manual.xlsx`; cache `GBIF/worms_publisher_name_cache.csv` (failed calls are not cached, empty
  answers are asked again after 30 days); log `GBIF/gbif_aphiaid_publisher_names.csv`.
- First version wrong, kept here as a warning: WoRMS has separate records for misused names ("Melita dentata (Krøyer, 1842) sensu Pearse, 1912");
  "the oldest record" picked those. Now they are skipped unless accepted, the author decides, and the rest goes to the manual file.
- Assumptions: the publisher's name is better evidence than GBIF's match; WoRMS decides synonyms; endings (-i / -ii, gender) do not make another name.
- Tests (scratch, read only on `GBIF/gbif_final.parquet`, 3,103,182 records): first run stops and writes nothing; with decisions filled in (Nucula tenuis
  140584, the rest gbif) 16,625 records change, records of removed datasets and all other columns identical; offline tests of the choice, of
  failed WoRMS calls and of the decisions file passed. `tests/sample_run.py` NOT run (it stops at step 8 until the names are decided).

### Clue columns in `GBIF/publisher_names_manual.xlsx` (2026-12-20)

Added on request: where_records, dataset_titles, where_candidates_live (WoRMS), candidates_in_same_seas and same_name_in_other_sources (OBIS,
CRITTERBASE, OGSL in the final file of 2026-12-18), earlier_decisions, suggestion_taxon, confidence. All 121 names now have a suggestion (73 high,
45 medium, 3 low); `decision` is still empty. Step 8 on scratch with every suggestion as decision: exit 0, all 2,031 records as suggested, 785 of
them differ from the final GBIF file of today. The clues were filled by a one-time script, not by the pipeline. Errors found: CB-20, OG-61, OG-62, WO-2.

Later the same day: all 121 suggestions copied into `decision`; the user looked through the file and changed none. Rule *Cinachyra barbata* (Antarctic
species, OG-62) added to `Filters/taxon_removals_manual.xlsx`, with decision remove in `Filters/taxon_filter_manual.xlsx`, so that step 12 does not stop
on it (tested on scratch: exit 1 without, 0 with the decision). 63 more Antarctic records with a missing minus sign: OG-63, not removed yet.

### Removal of single records (2026-12-20)

User: "yes, but don't run the pipeline". `Corrections/record_removals.py` + `record_removals_manual.xlsx` (84 rows: 67 remove, 17 undecided), called in
`All_data/merge_all.ipynb` after the dataset removals. The 4 OBIS copies of the WoRMS type localities were added to the user's 63 records: they were
removed as duplicates of the GBIF records and would have come back. Test on the source files in memory: 67 records gone, all others identical; also
tested: rerun, new OBIS id, changed position (stops), wrong decision, double row, no reason. A search of all text fields found 12 more (OG-64).
Later the same day: user decision remove for the 17 undecided rows (OG-64), so all 84 rows are remove.

### The remaining findings of the gbif_aphiaid review (2026-12-20)

User: species complexes to genus = yes; *Orchestia chiliensis* (OG-62) remove; *Chlamys islandica* with locality Ross Sea (OG-63) keep and flag;
"fix the known errors". Table with the state of each finding: `troubleshoot.md`, "Review of gbif_aphiaid.py".
- New: `Validate_nomenclature/worms_refresh_apply.py`; match column `verbatimScientificName` in the corrections file; decision `flag` in the removal list;
  names with two taxa go to `publisher_names_manual.xlsx` (8 names, 103 records, decided as suggested: lowest shared group); WoRMS ids read from `taxonID`;
  failed WoRMS calls not cached; `merge_all.ipynb` writes the unique AphiaIDs after the corrections.
- Refresh of 15,244 ids on 2026-12-20: 335 taxa differ, 289 updated in `validated_nomenclature_manual.xlsx` (68 with another accepted taxon), 46 without an
  accepted taxon in WoRMS left. Functional groups were not refreshed. No taxon rule is lost.
- Tests (scratch): step 8: 170 ids change (102 in kept datasets, all two-taxa names; 68 in removed datasets). Step 9 old against new code and manual
  files, same GBIF input: 4,423,310 -> 4,423,337 records (1 removed, 28 no longer lost), 1,071 ids changed, 416 records flagged (414 corrected by name
  + 2), all other columns identical. Second run of the corrections, the removal list and the refresh: no further change.
- Found with the check of all ids: OG-65 and *Musculus* (OG-61), 37 undecided rows in the corrections file.
- `tests/sample_run.py` (now always keeps the records named in `Corrections/`): all steps 3-23 ran, final check without problems. It stopped twice for
  decisions, which were typed in the sample copy only and will come back in the real run: step 11 *Ligia* 146998, *Nymphon nipponense* var. *kamchaticum*
  379208, *Lebbeus vicinus vicinus* 515745, *Dioctophyme renales* 1771826; step 12 *Neptunea denselirata* (WO-3). The full data may give more.
- Assumption: where name and id disagree, the name is right (it is what the publisher typed).

Older list item of `MIGRATION.md`, moved here 2026-12-20:
1. Done 2026-12-18 (in 9be8bff): low-resolution + medusa filters moved from step 13 into the gear step (17), reviews read
   `Gear/gear_review_input.parquet` with this run's gear; scratch test `--from 13`: final file IDENTICAL. Station land files are
   xlsx since 2026-12-18 (`unique_stations_manual.xlsx`, `_unreviewed.xlsx`; user: no automatic reading of the ArcGIS export;
   NOT committed). Dedup reviewed 2026-12-18 (`troubleshoot.md`; days + `kept_because` committed f107561). Then, NOT committed: GBIF
   negated coordinates (step 16, `GBIF/negated_coordinates.py` + `_manual.xlsx`, 7 dataset + 7 record decisions, agreed; OG-52, OG-59),
   Jivaluk densities (OG-55), station stage fills, `LINK_LEVELS`, OGSL title, sheet `unmatched` (finding 6). Real run from step 16 done 2026-12-18 18:48.
   Open: `Geo/geo_download.py --force` (offered). `gbif_aphiaid.py` reviewed 2026-12-20 (`troubleshoot.md`, 11 findings): the publisher's name now goes
   before GBIF's (NOT committed, NOT run). The 121 names in `GBIF/publisher_names_manual.xlsx` are decided (2026-12-20). 84 Antarctic records (OG-63, OG-64; copies included)
   are removed in step 9 by `Corrections/record_removals_manual.xlsx`. All findings
   fixed 2026-12-20 (NOT committed; next: run from step 8; it stops at step 11 for new taxa). Undecided: 37 rows (wrong ids, OG-61, OG-65) in `Corrections/record_corrections_manual.xlsx`.

## Geomorphology layers rebuilt (2026-12-21)

`Geo/geo_download.py --force` run (user): all ten layers downloaded again (zip, 405 MB) and `Shelf_Classification` repaired (polygon 23441).
Checksums: only `Shelf_Classification.shp`/`.dbf` changed. Old vs new: same 46,039 rows, attributes and CRS; 6 polygons differ (426, 20506,
21583, 23441, 25824, 29010) by floating-point noise (symmetric difference <= 1.3e-9 deg2); 245 invalid geometries in both. Step 22 is not
expected to change. Local layers now = the script's output.

## Review of taxon_filter_check.py and dataset_metadata.py (2026-12-21)

Reviewed and fixed the same day (user: all fixes); findings T1-T3, D1-D4 and the tests in `troubleshoot.md`. Main points: 14 rules that could not
match corrected in `Filters/taxon_removals_manual.xlsx` (no data effect), and the check now asks about such rules (problem 6); rows of datasets that
left the data no longer turn all their cells into curator cells (`Final/datasets_metadata_manual.xlsx` repaired: 411 -> 301 curator cells).
Sample run passed, final file identical. Also 2026-12-21: `MIGRATION.md` and `MIGRATION_ARCHIVE.md` tracked in git again (user removed skip-worktree).

## Moved from MIGRATION.md "Next" (2026-12-21, done and committed)

- `GBIF/gbif_aphiaid.py` reviewed and fixed 2026-12-20 (`troubleshoot.md`): the publisher's name goes before GBIF's, names changed by WoRMS are
  updated (`worms_refresh_apply.py`), wrong ids and wrongly placed records are handled by the two files in `Corrections/`. Committed and run
  2026-12-21. The 37 rows with wrong ids (OG-61, OG-65) in `Corrections/record_corrections_manual.xlsx` are decided (2026-12-20): apply, except the
  two "Pectinidae" rows (keep). The work of 2026-12-18 (low-resolution filters in the gear step, deduplication review, GBIF negated coordinates):
  archive and `troubleshoot.md`.
- `GBIF/GBIF.ipynb` reviewed and changed 2026-12-21 (`troubleshoot.md`, "Review of GBIF.ipynb"): publisher's counts/depths where GBIF dropped them,
  depth from negative elevation (not Kongsfjorden, PG-8), Jordal plant records removed (OG-66); SOURCE_ERRORS OG-45 corrected, OG-67. Tested
  (sample run passed). Committed and run 2026-12-21 (42ccfe4). Then ArcOD P/I collections removed at the merge (OG-68; two columns carried to the
  final step); run from step 4 done 19:03.

## Night of 2026-12-21/22 (Claude, user asleep; NOT committed)

Item 5 of "Next" and item 2 (workflow.xlsx), in the order suggested to the user. Details and test results: `troubleshoot.md`, "Stronger check for
multiplied counts".
- `Recovery/recovery.ipynb`: multiples screen with tests b (few ones) and c (one divisor per sample); `count_sample_divisors.csv`. Found: OGSL box
  cores with counts x2 / x4 (SOURCE_ERRORS OS-3), four more W Fram Strait hauls (OG-8).
- `OGSL/OGSL.ipynb`: download checked (Content-Length, zip CRC, files present, extracted via a temporary folder); files compared with `KNOWN_FILES`
  (bytes, MD5, rows of 2026-12-11) on every run, fewer rows stop. Output identical (papermill on scratch paths). OGSL server 503 all night.
- `run_pipeline.py`: `open_workbooks()`, checked before the run and before every step (Windows: open for writing fails; elsewhere Office lock files).
- `validate_nomenclature.r`, `functional_groups.r`: delete the `*_new` files of an earlier run first (taxa_decisions.py appended stale files).
- a-b-h `Subspecies/subspecies.ipynb`: flaggedComment appended, not overwritten, not twice.
- `Manuscript/draft_methods_deduplication.md`: new Methods paragraph with the numbers of the run of 2026-12-21.
- `workflow.xlsx`: Sheet1 updated; new sheets Setup, Steps, Files (89 rows), Assumptions (52 rows); README points to it.

## User decisions 2026-12-21, late evening (built the same night; NOT committed)

- OGSL box cores (SOURCE_ERRORS OS-3): keep counts and densities; the counts of the 16 cores flagged (x2: 11 cores, x4: 5), `COUNT_VALUE_DOUBTS` by eventID.
- W Fram Strait 1985 (OG-8): four more hauls flagged "count extrapolated" (Piepenburg 1988, doi 10.2312/BzP_0052_1988, p. 21 and 24: subsamples
  of 20-50 % or 5-10 % of the catch scaled up to the whole catch).
- CRITTERBASE paper DOIs (Charrier 2023, Chikina 2023, HLY1601 ROV-images and TRAWL, Vedenin 2020): no dataset DOI in PANGAEA or DataCite; DOI cell set
  to `auto` (empty; paper in relatedPublicationDOI and url). Nearest find: DataverseNO 10.18710/ogoawn (Zhulay 2021, trait tables of a later paper).
- 8 two-taxon names in `GBIF/publisher_names_manual.xlsx`: accepted as decided on 2026-12-20.
- Deleted: `Version1/Archambault_biodiversity_data_long_2026_03_11_CP.csv`; `logs/pipeline/` except 2026-12-15_1629, 2026-12-17_*, 2026-12-21_*.
- RSMP depth 0 m (OG-41): open; not surface samples (box cores, infauna; AMM stations 0 m, AMB stations real depths).
- Real run 2026-12-21 23:24 (from step 3, 42 min, no stops; after the user's commit 73897e2): 2,803,149 records, 650 datasets, 75 columns, as at 19:03.
  New flags in the final file: 535 + 259 OGSL (AmdBenthos), 151 W Fram Strait "count extrapolated" (GBIF copy; the OBIS copy is removed as a duplicate).
  The count screen lists 11 pairs, all decided. Manual files rewritten by the run: no decision or note lost; `Final/datasets_metadata_manual.xlsx`
  dropped the row of "Nansen Legacy (AeN) - JC2-2" (CRITTERBASE copy removed by deduplication, no curator values).

## Dataset table review (CRITTERBASE) and real run 2026-12-22 19:34

- Review of the 48 CRITTERBASE rows of `Final/datasets.xlsx` (user request). Two undetected copies, both in `Final/` until now: CB "Nansen
  Legacy (AeN) - JC3" = GBIF 1a8e24f2 (same DOI 10.15468/dq2gus; titles differ by a final "."), CB "Benthos Chukchi Sea ArcOD Feder" = Falk
  1976 GBIF 40ee219d (all 70 stations shared, Feder et al. 2005). Added to sheet `extra_pairs` of `Deduplicate/duplicate_pairs_manual.xlsx`.
  JC3 matched 65 % (GBIF: a position and depth per box core, finer names): user decided duplicate, keep GBIF (sheet `titles`). Falk: 1,386 of
  1,504 matched, GBIF kept by rule (user); the kept copy took verbatimDate (so the station days), areaSampled (swept area 22,100-56,661 m2 per
  tow, CRITTERBASE record values; fits 17 m x about 3.2 km), stop positions and waterBody from the CRITTERBASE copy.
- Citations (`Final/dataset_metadata.py`): PANGAEA DOIs get PANGAEA's own citation (format=citation_text), so the 27 PANABIO rows say
  "In: ... PANABIO ..." (was APA for 18 of them); CB datasets without a dataset DOI cited by their paper get ' Data: CRITTERBASE dataset
  "Name", version V, https://critterbase.awi.de (exported DATE).' (option B; output only, the manual file keeps the curator's text);
  `CB_PERSON_NAMES` (shardy = Hardy, S., Research Workspace "Responsible Parties: Sarah Hardy", looked up by the user) for HLY1601_macro, its
  citation cell set to `auto`. Titles: CB datasetTitle = the DataCite title of the dataset DOI, else the export's title without a final "." or
  "[dataset]" (13 changed, e.g. 1958 -> 1977, Occurence); records take the table's title (`Final/record_rights.py`). Institution names stay as
  the sources write them (user); only Charrier "Fisheris" corrected. Curator cells: Kröncke 1994 relatedPublication (Crossref gives
  "Kr\ufffdncke", PU-3), notes on the two Kröncke rows (one PANGAEA dataset, 963872, holds both), BLE-LTER author "Core Program".
- SOURCE_ERRORS: PG-9 (PANGAEA.964254 "Beaufort Sea" = Chirikov Basin), OG-70 (JC3 title 2023, samples 2022), PU-3, small slips in CB-15.
- Tests: scratch copies of the cache and the manual file, CB rows, two runs each (stable); `tests/sample_run.py` passed steps 3-18 and stopped
  at step 19 on the JC3 pair (as the real run).
- Real run 2026-12-22 (from step 9 at 18:53, stopped at 19 on the JC3 pair; decision written; from step 19 at 19:34, done 19:56; logs
  `logs/pipeline/2026-12-22_1853`, `_1934`): 2,801,374 records, 648 datasets, 75 columns. Steps 9-18 identical in counts to the 23:24 run;
  step 19 removed 1,657 more records as copies (JC3 CB 153, Feder 1,504) and 118 more as station duplicates (the user's decisions in
  `Deduplicate/station_duplicates_manual.xlsx` of 2026-12-22 applied for the first time: 28 of 88 stations still undecided). First run with
  item 4 (RSMP depth 0 m emptied; Falk biomass g/1000 m2, gear, dates). Records' citations and titles equal the dataset table.

## Moved from MIGRATION.md (2026-12-22, evening; all committed by the user in 11c4f3a, b4497dc, 7318dbf, ed2ecc1)

Text as it stood in MIGRATION.md; the "NOT committed" marks were out of date (git status clean at ed2ecc1).

- Current state, before: "Committed up to 5072cbf (user, 2026-12-22: the decisions of 2026-12-21 late and the outputs of the 23:24 run).
  After 5072cbf, NOT committed: RSMP depth 0 m emptied, Falk 1976 biomass/gear/dates (item 4); the user's decisions in
  `Deduplicate/station_duplicates_manual.xlsx` (2026-12-22); one vocabulary for the decision words (item 1); the CRITTERBASE dataset table
  review of 2026-12-22 (two copies found, citations, titles; archive, "Dataset table review (CRITTERBASE)"); the outputs of the 19:34 run."
- `Final/` comparison: against the 23:24 run of 2026-12-21 (2,803,149, 650): only step 19 differs (JC3 CB and Feder copies removed, 1,657;
  118 station duplicates decided by the user). Includes item 4 and the dataset table review. Earlier: 2026-12-18: 2,816,658 and 653;
  `Final/harvest_2026-12-12/` = 2026-12-15.
- Code simplified and tested (7700b1d). Recovery reviewed and fixed, PANGAEA depth flag in `GEBCO/GEBCO.ipynb` (f331189, ccae654):
  `troubleshoot.md`, "Review of Recovery" (the open questions to IMR, BIOICE, ICES, RBINS stay in MIGRATION.md "To do").
- Next 1, decision words (user 2026-12-22; convention in MIGRATION.md): `copy_pairs_manual.xlsx` -> `Deduplicate/duplicate_pairs_manual.xlsx`,
  copy / not a copy -> duplicate / not a duplicate (also `undated_pairs`); low resolution accept / reject -> keep / remove; datasets file
  column `Keep` -> `decision`; GBIF taxon keys drop -> skip; corrections keep -> skip. Old words stop the step with a message. Files
  converted, code, README, CLAUDE.md, `workflow.xlsx`, glossary updated; archives and `troubleshoot.md` keep the old words. Sample run: final
  file identical (`troubleshoot.md`, "Decision words").
- Next 4, RSMP Baseline depth 0 m (OG-41), user 2026-12-22: emptied and flagged at the merge by 32 rows of
  `Corrections/record_corrections_manual.xlsx`; `record_corrections.py` now empties a value when `new_value` is empty. In `Final/` since the
  run of 2026-12-22 (`troubleshoot.md`, "RSMP Baseline depth 0 m").
  Falk 1976 (OG-69), user 2026-12-22: `samplesize` is wet biomass kg/km2 (publisher's occurrenceRemarks, Feder et al. 2005 in
  `Recovery/Evidence/`): biomass g/1000 m2 wet (Recovery `SAMPLE_SIZE_BIOMASS`), gear from the paper (`DATASET_GEAR_CHECKED` +
  `DATASET_GEAR_CHECKED_FLAGGED`, row in the gear file), dates 1976-09-05/16 (Date `MANUAL_DATASET_DATES`), all flagged. Tested on scratch
  copies (Date + Recovery: only the 3,228 Falk records change); in `Final/` since the run of 2026-12-22 (`troubleshoot.md`, "Falk 1976"). The
  kept GBIF copy also took the station days (verbatimDate) and swept areas (areaSampled, 22,100-56,661 m2 per tow) of the CRITTERBASE copy
  (deduplication fill). Open item "areaSampled without unit" for Falk: done.
- Git history rewrite notes: `MIGRATION.md` and `MIGRATION_ARCHIVE.md` are tracked in git like the other notes since 2026-12-21 (user;
  skip-worktree removed, committed in c193fb5 and 8474c10). Old logs deleted 2026-12-21.

### Station duplicates decided (2026-12-22, evening; NOT committed)

- The 28 open stations and 38 open undated pairs of `Deduplicate/station_duplicates_manual.xlsx` checked record by record (occurrenceIDs,
  institution and collection codes, depths, counts): all the same sample by two routes (same museum published twice, aggregator copying a
  museum, WoRMS type locality or paper citing the type material, or one haul split between museums). Suggested "duplicate" with reason and
  confidence in `note` ("Claude suggestion 2026-12-22 (confidence ...)": stations 15 high, 12 medium, 1 low; pairs 26 high, 12 medium);
  written on a scratch copy, user's go-ahead to copy it over the real file. About 137 more records go at the next run from step 19 (48
  station, 89 undated). Split lots: the kept record keeps its own count, the other copy's count is not added.
- Weak kept copies (decision removes only the other): SponGES 386 m vs 316 m (GEBCO 324 m; SOURCE_ERRORS OG-71, to check); NMNH vs NOAA
  *Stylaster* counts x10 apart (20 vs 2, 10 vs 1); NMNH Calcigorgia kept with individualCount 0 (not filled); DFO Quebec vs Canadian
  compilation, Ungava Bay 1949: kept copy 4 m, the IML copy and "FRB ... Calanus Series" 12-13 m.
- Canadian compilation (GBIF eaf9401e): 1,985 of 5,703 records have depth 0-0 m and no verbatimDepth; only 40 of them where GEBCO is deeper
  than 20 m (none deeper than 100 m), the rest at coastal positions: plausible shore collections, not logged as an error.

### Decisions of 2026-12-23 and what was built (NOT committed)

- OG-75 (CAS IZ, eventDate 0196-05-29): general rule in `Final/event_date.py`: a source ISO date with a year outside 1700 to the
  current year (the limits of `Date/date.ipynb`) leaves `eventDate` empty, flagged. Tested on the step-23 input (only the 5 CAS records
  change), then step 23 run for real at 15:26 (`logs/pipeline/2026-12-23_1526`; compare with the earlier final: only those 5 records).
  Comment text later changed to "eventDate left empty: the source's date ... lies outside the years ..." (no "; " inside).
- PANGAEA licence (PG-4): user keeps GBIF's value (`PANGAEA_LICENSE_FROM` = "gbif"). Biomass unit conversion: closed, source units in v2.
- Megabenthos Greenland (OG-69): `areaSampled` without unit kept and flagged; Recovery `AREA_UNIT_UNKNOWN_NOTES` (OBIS 17493494 and GBIF
  copy 47bfdc62) adds "probably m2 of seabed seen per video transect, one value per station"; flag set at the start of the log cell
  (after every rule), label "area without unit flag" in `RECOVERY_SOURCES`. Only this dataset has areaSampled without unit (532 records).
- Datasets without DOI accepted: `Final/dataset_metadata.py` `NOT_AN_ISSUE_WHEN_EMPTY` = {"DOI"}; the manual file's `issue` lists the
  rest (licence conflicts, paper-only DOIs, CRITTERBASE user names) from the next step-23 run.
- UAM dinosaur fossils (9a201e2f): item closed; the dataset decision `remove` applies at every harvest (0 records in the final file).
- Country review (OG-23): `Filters/country_mismatch.py`, called at the end of step 13 after the taxon rules; region set `REGION`;
  one row per gbifID in `Filters/country_mismatch_manual.xlsx`; remove also removes OBIS records with the same occurrenceID within
  0.005 degrees; a decided record whose position changes gets its decision cleared; rows of records no longer in the data stay
  (`inData` = no). Harvest of 2026-12-18: 85 records, 20 datasets, 6 with an OBIS copy; Claude's suggestions 72 remove, 11 keep,
  2 check. Tested on a scratch file: 85 GBIF + 6 OBIS records removed; moved and gone records handled.
- Flag categories: `Final/flag_categories.py` at the end of step 23 (after the eventDate flags); `flagCategories` = position, depth,
  date, gear, taxonomy, abundance, biomass, area (order fixed, joined with "; "). Comments split at "; " outside brackets; 55 patterns
  (decided_by claude) in `Final/flag_categories_manual.xlsx`, 16 of them "same as before" for pieces of comments that contain "; "
  (e.g. "SOURCE_ERRORS OG-..." after "aphiaID corrected"). Final file of 2026-12-23: every flagged record (1,000,605) gets a category;
  abundance 913,035, gear 49,456, depth 37,338, biomass 6,973, date 4,712, area 2,963, position 916, taxonomy 808. New comment texts:
  added as auto rows when the words of `KEYWORDS` point to one category, else the step stops. Glossary, column_data_types,
  column_mapping and README updated. Sample run passed (suggestions as decisions in the sample copy only).
- Flowchart: boxes of steps 12-13 (country review) and 23 (flag categories, review badge) updated, figure redrawn; in the manuscript as
  Figure 2 after "Data filtering" (user: manuscript, not supplement); captions "Figure 6: b)" / "Figure 8: b)" -> 7 / 9; change log
  rows 72 (flagCategories in the usage-note text) and 73 (the figure).
- workflow.xlsx: user wants it reworked, later. Old files: after the v2 release delete the May harvests and `Zenodo upload_v1/`, keep
  the December OBIS harvest until the next harvest.

## Moved from MIGRATION.md (2026-12-23, user: keep it below ~12 KB)

The sections below, word for word as they stood on 2026-12-23 before MIGRATION.md was shortened (current state, next, decisions in
force with their dates and reasons, and the list for the git history rewrite). MIGRATION.md keeps compact versions.

### Current state (2026-12-22)

BENTH-MARC v2 (branch `v2`) carries the cleaning that a-b-h did after the fact; all migration steps are built. AU and GINR
data must NOT be added to a-b-b. Committed up to 038c12f (2026-12-23 09:38: everything up to the runs of 2026-12-22 below, incl. the
Date parser fix and OG-75). NOT committed: the work of 2026-12-23 (OG-75 rule; the decisions of 2026-12-23 below; flowchart in the
manuscript), these notes, SOURCE_ERRORS. New files: `Filters/country_mismatch.py` + `_manual.xlsx`, `Final/flag_categories.py` + `_manual.xlsx`.
Sample run 2026-12-23 (Claude's suggestions as decisions in the sample copy only): passed; differs from the sample of 2026-12-22 22:16 only by
the country removals and the Greenland megabenthos copy kept (OBIS, most records, as in the real final).

- `Final/` = run of 2026-12-22 (from step 9 at 22:22, then from step 14 at 23:07 for a Date parser fix; logs `logs/pipeline/2026-12-22_2222`,
  `_2307`; step 23 again 2026-12-23 15:26 for OG-75, `_1526`: only those 5 records changed) on the harvests of 2026-12-18 (`HARVEST.md`): 2,801,207 records, 645 datasets, 75 columns (19:34 run: 2,801,374, 648;
  -167 = the station duplicates decided on 2026-12-22 and station matches of OBIS/GBIF copies that now share the first year of a range).
  Earlier runs and what changed: archive, end.

### Next

1. User: decide the 85 rows of `Filters/country_mismatch_manual.xlsx` (Claude's view in `suggestion`: 72 remove, 11 keep, 2 check) and
   look over `Final/flag_categories_manual.xlsx` (55 patterns, `decided_by` = claude). Then the real run from step 13 (country review 13,
   area flag 16, flagCategories 23; not run for real yet), then commit.
2. `workflow.xlsx` = the one full description for a new person (sheets Setup, Steps, Files, Assumptions). User 2026-12-23: to be
   reworked, later; add the new stops of steps 13 and 23 then. Edit it cell by cell (no build script).
3. Manuscript revision (review process): text in `Manuscript/data_paper_manuscript.ipynb`; figures and numbers in
   `Manuscript/manuscript_figures.ipynb` (run it first). Change log for the editor: `Manuscript/manuscript_change_log.xlsx`.
   `BENTH-MARC_original_version.docx` = submitted version: never edit. The user moves the edits of `BENTH-MARC_edited.docx` by hand.
   To do: REMIND the user to tell readers in the usage notes to look at `flaggedComment` and `flagCategories` (change log row 72); Methods on deduplication describes the
   old rule (draft of the new paragraph: `Manuscript/draft_methods_deduplication.md`, 2026-12-21; the reviewer reply's numbers changed too);
   56,102,941 downloaded records is the May harvest; submitted gear 89.8 % was wrong (empty text counted);
   `Manuscript/draft_counts_density_biomass.md`. Pipeline flowchart in the manuscript (user 2026-12-23): Figure 2 after "Data filtering"
   (change log row 73; later figures +1): `Manuscript/pipeline_flowchart.py` -> `Figures/pipeline_flowchart.*`; update its boxes when steps change.
4. The open items below.

### Decisions in force (user)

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
- User 2026-12-23: a source date with a year before 1700 or after the current year (limits of step 14) leaves `eventDate` empty,
  flagged (step 23, `Final/event_date.py`; OG-75). GBIF records with COUNTRY_COORDINATE_MISMATCH and a country outside the region:
  curator decides per record (step 13, `Filters/country_mismatch.py`; remove also removes OBIS copies at the same position; OG-23).
  `flagCategories` from `flaggedComment` (step 23, `Final/flag_categories.py`). areaSampled without unit kept and flagged (Recovery,
  Megabenthos Greenland, OG-69). PANGAEA licence: GBIF's value (PG-4). Datasets without a DOI are accepted (no `issue` in the metadata
  file). Biomass: source units also in v2 (closed).

### Git history rewrite (open items, as of 2026-12-23)

**Git history rewrite: LAST, when the manuscript and everything else are ready and committed, before the v2 release. Remind the
user then.** Steps: archive, "Git history rewrite".
- Out of the public history: Vedenin 2015/2022 (permission will not be asked), the Person emails, the old GBIF password (already
  changed), old versions of these notes (pushed in 256dbc1 and later), and `LME_boundaries_2014/LME_2013_*` (no license found)
  unless PAME gives permission; a-b-h's history was not checked for them.
- Also old versions with e-mail addresses (seven json and xlsx files, listed in the archive; cleaned 2026-12-17).
- Same time: the Zenodo v1 file also holds the two datasets (user to decide).

### Release checklist and old files (as of 2026-12-23)

At release: README (numbers, OGSL source sentence, harvest DOIs, GEBCO 2026 citation), glossary coverage %, manuscript (OGSL now
the public Darwin Core export, box cores, assumed 0.125 m2, doi 10.26071/805a32b6-347b-49e0); answers of UiT, Bodil Bluhm and
Jannik Schnier on license and citation; DataCite IsDerivedFrom links for all source datasets + GBIF derived dataset; software
DOI; new Zenodo version.

- Old files (user 2026-12-23): after the v2 release delete `*/harvest_2026-05/` and `Zenodo upload_v1/` (check it against Zenodo v1 first);
  keep `OBIS/harvest_2026-12-12/` until the next harvest (a-b-h Recovery reads it). Not decided: `CB/original_with_Vedenin.xlsx`,
  `Version1/Archambault_*.csv`, `Review_2026-12-17/` (archive, "Clean-up of old files").

- a-b-b's low-resolution file says keep / remove since 2026-12-22 (was accept / reject); a-b-h's code works unchanged, only its texts in
  `Filters/filters.ipynb` ("not accepted") use the old word.

### No "; " inside one flag comment (user 2026-12-23, code committed in a70ef30)

User 2026-12-23: the category "same as before" in `Final/flag_categories_manual.xlsx` was hard to understand. It existed because 16
kinds of comment held a "; " themselves, so the split at "; " cut them in two. User: take the "; " out of the comments and rerun the
whole pipeline. Done:
- Texts changed to ", " / ": " / ", but" (meaning unchanged): OGSL box-core area (step 7); merge depth factor and min = -max depth
  (9); Date Falk 1976 range (14); Recovery: Falk biomass, Fram 1985 extrapolated counts, OGSL box-core doubts, Bilyard & Carey /10,
  Syomin multicorer area, SampleSize %, Soetaert percentages, CAISN Steensby, RACE haul factor, Norwegian offshore grab, PANGAEA
  gear match, verbatimDepth comma by GEBCO (16); GBIF negated coordinates evidence (`GBIF/negated_coordinates.py`, run in 16);
  `Final/event_date.py` reversed interval and next-year end (23).
- Text from manual files or sources: "; " becomes ", " when it goes into a comment: `Corrections/record_corrections.py` (column
  source, e.g. "...; SOURCE_ERRORS OG-60"), `Corrections/record_removals.py` (reason), merge AphiaID file flaggedComment,
  Recovery `observedindividualcount_manual.xlsx` flaggedComment (the user's files are unchanged), Gear `comment_for` (gear strings
  such as 'Tanner-Blish sounding machine; 9 foot Albatross-Blake' and multi-gear categories such as 'other; trawl'). A ";" without
  a space (e.g. 'Collection Method: submersible;Net/Gear/Trap: ...') stays: it cannot split.
- `Final/flag_categories.py`: plain split at "; " (no bracket rule), no "same as before". `Deduplicate/dedup_fill.py`
  `_comment_parts` split at every ";" and joined with "; ": it broke quoted gear strings and could carry half a comment from a
  copy; now splits at "; " like step 23.
- `Final/flag_categories_manual.xlsx`: 19 rows deleted (the 16 "same as before" rows and 3 rows that only matched second halves:
  'the dataset gives no date', 'all densities of the core are whole animals', "trawl of gear '"); 36 rows left. Copy of the old
  file only in the session scratchpad.
- Test on the real final file (comments rewritten as the new code writes them): 862 distinct comments, 550 rewritten; categories
  identical for all; no new pattern rows needed.
- Not changed: "; " in labels, descriptions, prints and between separate comments (e.g. "GBIF changed the sign ...; GBIF's position
  is kept (...)" = two comments); Date's "keep 1927; 1937 ..." is printed only.
- Sample run 2026-12-23 17:58-18:23 (steps 3-23): passed; compared with the previous sample only `flaggedComment` differs (241
  distinct comments, each with fewer "; "), `flagCategories` equal for all 520,224 records, no new pattern rows.

### Full run 2026-12-23 (steps 3-23, logs `logs/pipeline/2026-12-23_1824`, 18:24-19:27, ALL DONE, no stop)

First real run with the country decisions (72 remove, 13 keep), the Greenland areaSampled flag, `flagCategories` and the comments
without "; ". Compared with the final of 2026-12-22/23 (`tests/compare_parquet.py`):
- 2,801,207 -> 2,801,144 records, 75 -> 76 columns (`flagCategories`). 63 records gone, all GBIF records decided remove; none new.
  Step 13 removed 72 GBIF records + 6 OBIS copies; the other 15 had left in later steps in the old run (gear 3, low resolution 2,
  duplicates 6, LME 4: per-step counts of the two runs' logs).
- 645 -> 641 datasets: the decisions removed every record of four small GBIF datasets (RMCA Porifera 8 records, RMCA Bryozoa 4,
  Coleção de Carcinologia do MZUSP 1, CANB AVH 1). Their rows left `Final/datasets_metadata_manual.xlsx` (no curator entries in
  them); curator columns of all other rows unchanged.
- Only `flaggedComment` differs in kept records (44,110 values: comment texts; the 532 Greenland megabenthos records add
  "areaSampled without a unit ..."; they were flagged already, so `flagged` is unchanged). 828 distinct comments; every flagged
  record (1,000,605) has a category, no category without a comment. Records per category: abundance 913,035, gear 49,456, depth
  37,338, biomass 6,973, date 4,712, area 3,495, position 916, taxonomy 808.
- 5 comments still hold a ";" without a space, all inside quoted source gear strings (NOAA ROV collection notes, 'ote;Vessel
  Name: Anna Marie'): intended, they do not split.
- `Final/flag_categories_manual.xlsx`: 36 rows, no new; step 23 wrote the sheets `categories` and `readme` again and stripped the
  trailing space of the patterns 'count ' and 'value in the source: ' (`read_patterns` always stripped them: matching unchanged).
- Manual files rewritten by the steps: decision and note columns unchanged (duplicate pairs: only `copies`, `kept_because`,
  `donor_records`; country file: the 85 decisions as given).

### workflow.xlsx: sheet Overview (2026-12-23, user asked for a clearer Sheet1)

- Sheet1 (folder x sub-step matrix with x marks, 33 old sub-steps) replaced by `Overview`: the 23 runner steps in 8 stages; source
  lanes GBIF / OBIS / CRITTERBASE / OGSL (steps 1-8) joining into one grey bar (9-23); what each step does and removes; records
  after each step and removed by it (formulas on the record column; data bars for 9-23); the file a step stops on (yellow);
  script, data file, minutes; a summary block (5,127,728 records ready for the merge, 2,801,144 final, 2,326,584 removed = 45 %,
  62 % of them by the deduplication; steps 3-23 = 63 min). Numbers: row counts of each step's parquet, run 2026-12-23.
  Built by a script on a scratch copy, formulas checked in Excel (no errors). The old content is in git (a70ef30).
- Steps rows 13 and 23, Files (country_mismatch_manual.xlsx, flag_categories_manual.xlsx, logs) and Assumptions (country
  mismatch, OG-23) brought up to date; nothing else in those sheets changed (checked cell by cell). README names the sheet.
- Same day, user: colours as in the pipeline flowchart (`Manuscript/pipeline_flowchart.py`): the flowchart's 6 phases (Collect
  1-3, Harmonize 4-9, Validate taxa 10-13, Complete and clean records 14-19, Add spatial context 20-22, Publish 23; step 15 stays
  in phase 4 by its order, the flowchart has it in 5) in the phase ramp; steps in a tint of their phase (luminance 0.80, the
  flowchart's tint function); sources as navy-edged tinted boxes, the merged file as one wide box; curator stops light gold with
  a gold stripe (the badge); Script/Data file/Minutes in the reference grey; header rows of all sheets navy 2C3E50 (was 305496).
  Assumptions: OG-75 row added (step 23, Final/event_date.py MIN_YEAR/MAX_YEAR; 5 CAS IZ records in the final file of 2026-12-23).
- Same day, user: no mention of a-b-h or the acronyms in files a reader of the repo sees. workflow.xlsx: Setup row 18 (shared
  env) now "Change the code / A new package"; Files: "a-b-h" removed from five "read by" cells and the GBIF zips note; the row
  for arctic-benthic-hotspots/Datasets/unique_datasets_manual.xlsx deleted. Not changed (user not asked yet): code comments
  naming a-b-h; Filters/low_resolution_review.py writes the a-b-h path into the readme of low_resolution_manual.xlsx.
- Same day, user: the code too. Comments, notebook text and the readme texts the scripts write no longer name a-b-h / a-b-b
  (12 files; Gear/gear.ipynb kernelspec python3 like the others). Behaviour: Filters/low_resolution_review.py no longer reads
  dataset labels from a-b-h (4 columns gone); Gear/gear_review.py lost seed() (first version of the gear file from a-b-h and the
  old a-b-b list; it needed Gear/gear_types_manual.xlsx, which is gone): a missing gear file now stops with "restore it from
  git". Manual files (user asked): 863 cells reworded (gear `origin` 850, 2 gear notes, 2 gear readme lines; taxon_removals
  not_removed 7; observedindividualcount note 1; taxon_filter readme 1), nothing else changed (checked cell by cell, comments
  and styles kept). low_resolution_review.py run once: same 185 datasets, decisions/exceptions/notes and names unchanged;
  gear_from and the four a-b-h columns gone; counts now from the run of 2026-12-23 (low-resolution records 10,302 -> 4,654,
  Arctic Ocean Diversity 3,342 -> 1 after the ArcOD removal).
  Sample run after the code clean-up (manual files of before the rewording; the reworded columns are read by no
  step): passed, 520,224 records, 76 columns, identical to the sample run before.

### Taxon filter: false-inclusion / exclusion rates (reviewer question, 2026-12-23 night; NOT committed)

- Reviewer: "What are the estimated false-inclusion and false-exclusion rates after taxonomic filtering?" Change log row 74;
  draft reply + Technical validation paragraph: `Manuscript/draft_reply_taxon_filter_rates.md`.
- Comparison with WoRMS (from `Filters/logs/taxon_filter_check.xlsx`, run of 2026-12-23): final file 97.34 % of records in
  WoRMS-benthic taxa, 2.65 % (74,310 records, 737 taxa) no habitat information, 63 records (8 taxa) a WoRMS reason to remove
  (kept by curator decision; doubts noted for Planaria, Actinulida, Coloephora levinseni). Merged data: 73,641 records (2,078
  taxa) removed, of which 2,897 (127 taxa, 0.07 % of WoRMS-benthic records) WoRMS-benthic. OBIS harvest: 756,534 records (668
  taxa) left out, 81 (3 taxa) WoRMS-benthic. 138 disagreements, 137 decided singly; the one without a single decision is
  Laminariocolax aecidioides (brown alga, removed by keep_phyla), now in the audit. The `solved` sheet of
  taxon_filter_manual.xlsx shows 44 taxa (problems 3 and 4, no decision remove) that the review moved to kept (37 in the final
  file): used in the draft as "corrected"; inferred from the sheet, user to confirm.
- New `Filters/taxon_filter_audit.py` (not a pipeline step): groups = outcome x WoRMS verdict; disagreements count as reviewed
  (decided singly: review/solved sheets, nomenclature decided_by = curator or curator remove, kept_by_decision; the old keep rows
  of before 2026-12-17 do NOT count). Other groups: random taxa + records drawn with replacement (sizes in GROUPS: 60/60 kept
  benthic, 80/80 kept no info, 40/40 removed agrees, 30/30 removed no info, 30/30 OBIS harvest), seed 20261223. Estimates:
  mixed/unclear = right (lower) / wrong (upper); Jeffreys per group, combined by simulation; false exclusion relative to the
  benthic records at the merge. `Filters/taxon_filter_audit_manual.xlsx` built (397 taxa, random order, hidden sheet `sample`;
  matches `!*_manual.xlsx`, so tracked once added). Tested on scratch copies with simulated verdicts (half done, all done,
  rebuild and redraw keep verdicts, whole-group and unreviewed-disagreement paths).
- `Manuscript/manuscript_figures.ipynb`: 2 cells before the save cell (comparison table, audit progress; numbers
  `taxfilter_*`, and `taxfilter_audit_*` only once the audit is finished). Papermill run with FIG_DIR/NUMBERS_FILE in scratch:
  all 44 cells ran, 58 numbers (32 + 26). The repo's Figures/ and manuscript_numbers.json not rewritten.
- 2026-12-25, user: the 44 corrected taxa confirmed; Foraminifera removed because they are not metazoans, and BENTH-MARC holds
  metazoans only (in Decisions in force; the 36 Foraminifera rows of validated_nomenclature_manual.xlsx have no note column,
  so the reason is not in that file). Audit reason "not an animal" -> "not a metazoan".
- 2026-12-25: draw made extendable: own random stream per group and kind of draw (seed, crc32 of the group name, kind), taxa =
  first n of a fixed permutation, records = first n of a fixed sequence, draws numbered per kind. Tested: raising one size
  keeps all earlier draws and changes no other group. The audit file of 2026-12-23 (no entries) replaced by a new build: 394
  taxa (old file in the session scratchpad). Cost of more draws from "kept, WoRMS benthic" (zero-error 95 % bound): 60 records
  4.1 %, 100 2.5 % (+35 taxa), 150 1.7 % (+77), 200 1.2 % (+115), 300 0.8 % (+189).
- 2026-12-25, user: 150 records from "kept, WoRMS benthic" (GROUPS 60/150). build --redraw kept all 481 earlier draws and the
  394 rows, added 77 taxa; then, with no entries yet, the file was built fresh so all 471 rows are shuffled together (same
  sample: 571 draws; the 77 new taxa spread over rows 1-469). Earlier files in the session scratchpad.
- 2026-12-25, blank taxon names (raised in another chat for row 378 = *Augaptilus polaris* of the file of 2026-12-23): not in the
  audit file of 471 (not drawn), but the cause stays. taxon_filter_check.py takes valid_name (lines 561, 582, 632), and WoRMS gives
  none for 3 taxa of the check tables: 833070 *A. polaris* (nomen nudum; OBIS harvest), 1584794 *Epomidiostomum* (accepted
  without valid_AphiaID, WO-4) and 152258 (deleted; "Euchone chiade", OG-76). 152258 is a real false exclusion: gbif_aphiaid.py
  keeps a publisher id with status deleted (not in LSID_SKIP_STATUS), so the taxon has no phylum and keep_phyla removes its 10
  records. GBIF matches it to *Euchone* (129528, Sabellidae). Also found: OG-77 (T-3 zooplankton, *Calanus hyperboreus* with the id
  of *A. polaris*). Proposed, not decided: name fallback (valid_name, else scientificname, else the name in the data) in the
  check and the audit script; "deleted" in LSID_SKIP_STATUS (rerun from step 8).
- 2026-12-25, user: "make both fixes and test them" (blank names, deleted AphiaIDs), then: Dacrydium correction rows stay apply;
  flag every record whose publisher's WoRMS id step 8 does not use. Done, not committed:
  - `Filters/taxon_filter_check.py`: `taxon_name()` for the name columns only (routing still by valid_name): valid_name, else
    scientificname with its status, else the name in the data with the status. Scratch run (`--report-only`): only the 3 blank
    names differ (152258 "Euchone chiade (deleted, name in the data)", 1584794 Epomidiostomum, 833070 "Augaptilus polaris (nomen
    nudum)"); review/solved sheets identical. `Filters/taxon_filter_audit.py` fills blank names from older logs the same way.
  - `GBIF/gbif_aphiaid.py`: "deleted" in LSID_SKIP_STATUS. Not enough alone: WoRMS's search by name gives 152258 as "unaccepted",
    valid 152258, so the publisher's name route chose it again; `by_id_check()` now drops a pick whose id or valid id WoRMS gives as
    deleted by id (BY_ID_SKIP_STATUS; the whole LSID_SKIP_STATUS was tried first and changed 5 more records whose names lead to an
    unreplaced junior homonym, e.g. Nucula minuta -> no AphiaID: not decided, left out). `fetch_ids()` now halves a batch that
    fails (a real HTTP 500 on 2026-12-25) and leaves failing ids uncached (WORMS_ERRORS); `records_by_id()` saves the cache as it
    goes. First run looks up about 3,800 ids (8 min; cached after). New flag (`flag_unused_ids()`, UNUSED_ID_FLAG "the publisher's
    WoRMS id (scientificNameID or taxonID) is not used for the AphiaID: <id> <reason>"); step 8 writes in place, so its earlier
    comment is replaced. Scratch tests on GBIF/gbif_final.parquet (3,103,182 records): AphiaID differs for 56 records only (46
    Dacrydium vitreum 140450 -> 140449, OG-60; 10 Euchone chiade 152258 -> 129528, OG-76), records without AphiaID unchanged
    (52,053); 2,008 records flagged (965 deleted, 358 no valid id, 290 junior homonym, 231 quarantined, 98 unreplaced junior
    homonym, 35 nomen nudum, 23 misapplication, 6 unavailable name, 2 leading to a nomen nudum); a second run on its own output
    gives an identical file. 965 records have a deleted id, only 56 change: the others' names give the same id (OG-78, OG-79).
  - `Corrections/record_corrections.py`: a record that already holds new_value without the comment no longer stops the merge
    (the docstring said so; the code stopped): left as it is, named in the output. Without this, the two Dacrydium rows would have
    stopped step 9. Unit tests: old, already right, mixed, rerun on its own output, other value (stops).
  - workflow.xlsx Steps and Assumptions, step 8 (Flagged = yes). SOURCE_ERRORS: OG-60 note, OG-76 fixed, new OG-78, OG-79.
  - `python tests/sample_run.py` PASSED (16 min, 520,224 records). Against the previous sample: only flagged (134),
    flaggedComment (392) and flagCategories (346) differ, all from the new flag; the 46 Dacrydium records keep 140449, their
    correction comment replaced by the step-8 one; step 23 added one auto row (taxonomy) to flag_categories_manual.xlsx.
  - Learned: a flag that a correction row wrote disappears when an earlier step starts giving the right value. Nothing warned.
- 2026-12-25, user: warning for disappearing flags. `Final/flag_categories.py` (step 23) keeps every comment with its records in
  `Final/flag_comments_last_run.csv` (next to the manual file it is given; gitignored) and, at the next run, writes the comments
  that records had and have no more to `Final/flag_comments_disappeared.csv` (kept until a run finds new ones) and calls
  `review_stop.warn()`. New in `review_stop.py`: `warn()` (does not stop) writes to the file in BENTH_MARC_WARNINGS, which
  `run_pipeline.py` sets to `logs/pipeline/<run>/warnings.txt` and shows after each step and at the end ("ALL DONE, WITH
  WARNINGS"). Exact comment texts, not patterns: the Dacrydium comment fell under the pattern "aphiaID corrected from" (419
  records). The list was started from the final file of 2026-12-23 (`python Final/flag_categories.py --save-last-run`, 828
  comments), so the rerun from step 8 will warn about the Dacrydium comment (meant). Tests: unit (no list, same list, one gone,
  rerun keeps the list, warnings file), add_flag_categories with a scratch manual file, and the runner in logs/sample_run with the
  sample's comments of before the fix: step 23 showed the warning on screen with exactly that comment (46 records) and went on.
  README (review loop), workflow.xlsx (Steps 23 outputs, Files: 2 rows) updated.

### Moved from MIGRATION.md (2026-12-25)

To keep MIGRATION.md below 12 KB; the text as it stood there:
- Current state: "a70ef30 holds `Manuscript/~WRL0005.tmp` (Word temp file, 10.6 MB; untracked since, `~*` in `.gitignore`): out in
  the history rewrite."
- Next 2: "`workflow.xlsx`: Sheet1 replaced by sheet `Overview` 2026-12-23 (phases and colours of the pipeline flowchart; user looks
  it over); steps 13 and 23 stops in Steps, Files, Assumptions; OG-75 in Assumptions. Records and minutes in Overview are from the
  run of 2026-12-23: update them after a release run (formulas do the rest). Flowchart phases or colours change: change Overview
  too. Edit cell by cell."
- Next 3: "Manuscript revision: text in `Manuscript/data_paper_manuscript.ipynb`, figures and numbers in
  `Manuscript/manuscript_figures.ipynb` (run it first); every change for the editor in `Manuscript/manuscript_change_log.xlsx`.
  `BENTH-MARC_original_version.docx` = submitted version: never edit; the user moves the edits of `BENTH-MARC_edited.docx` by hand.
  To do: REMIND the user of the usage notes on `flaggedComment` + `flagCategories` (row 72); Methods on deduplication still
  describes the old rule (`Manuscript/draft_methods_deduplication.md`; reviewer reply numbers changed too);
  `Manuscript/draft_counts_density_biomass.md`; the rest: change log. Flowchart = Figure 2 (`Manuscript/pipeline_flowchart.py`;
  update its boxes when steps change). Reviewer: false-inclusion/exclusion rates of the taxon filter (row 74): user does the blind
  audit `Filters/taxon_filter_audit_manual.xlsx` (471 taxa), then fills in `Manuscript/draft_reply_taxon_filter_rates.md`."
- Decisions in force, medusae: "Scyphozoa/Cubozoa taxa recorded mainly as medusae removed, polyp names kept
  (*Stephanoscyphistoma*). Medusa-dominated hydrozoan genera by ORIGINAL name (`Filters/hydroid_names_manual.xlsx`): hydroid kept,
  medusa removed from plankton-type datasets and trawls, both = per dataset (step 17, which adds new names and stops)."
- Decisions in force, units: "source biomass units kept (also in v2); ... areaSampled without unit kept, flagged (Megabenthos
  Greenland, OG-69)."
- Decisions in force, dataset table, per record: "`datasetID` = DOI, else url; `license` = the stricter of record and dataset;
  `rightsHolder` = the record's, else the dataset's; `bibliographicCitation` = the dataset's."
- Manual files, `Filters/taxon_removals_manual.xlsx`: "sheets `remove` (one rule per row; `harvest` = x is for the a-b-b harvests
  only), `exceptions` (taxa a rule leaves alone; read by `Filters/taxon_rules.py`), `covered` (a higher rule removes the same),
  `keep_phyla`, `not_removed` (rules deleted by decision, with why)."
- Consequences for a-b-h: "That notebook [a-b-h `Filters/absences.ipynb`] changed 2026-12-07: rerun from step 5." "Fixed 2026-12-21
  (a-b-h, NOT committed): `Subspecies/subspecies.ipynb` now appends to `flaggedComment` (cells for forma and variety)."
  "Low-resolution file: keep / remove since 2026-12-22 (was accept / reject); a-b-h's code works, its texts say 'not accepted'."
- Open items: dataset metadata look-ups "licence conflicts first (9 + TUNU) ... No DOI alone is accepted (user 2026-12-23)" (the
  last sentence is also in Decisions in force); old files: "`OBIS/harvest_2026-12-12/` ... (a-b-h Recovery reads it)"; "A later
  OGSL export may add the box cores of CRITTERBASE Archambault Beaufort 2009-2011: check for duplicates then (none in v1)."
- Git history rewrite, what goes out: "Vedenin 2015/2022, Person emails, old GBIF password, old versions of these notes, the LME
  files unless PAME agrees, old files with e-mail addresses, `Manuscript/~WRL0005.tmp`; the Zenodo v1 question" (the section "Git
  history rewrite (open items, as of 2026-12-23)" above lacks only `Manuscript/~WRL0005.tmp`).
- At release: "the checklist in the archive ('Release checklist and old files'): README, glossary, manuscript, licence answers,
  IsDerivedFrom links, software DOI, new Zenodo version."
- Pitfall, files a user sees: "So the code no longer says that a-b-h imports `Filters/taxon_rules.py` and
  `low_resolution_removals()` and keeps a copy of `station_definition.py` (keep the two identical): change these with a-b-h in mind."

## Run from step 8, 2026-12-25 (logs `logs/pipeline/2026-12-25_1116`)

- 11:16-12:15, no stops. 2,801,154 records (2026-12-23: 2,801,144), 641 datasets. The 10 more = *Euchone chiade* of MOD DNV
  (GBIF bed78790), now *Euchone* 129528, Barents Sea (OG-76).
- 1,240 records in the final file have the new flag "the publisher's WoRMS id ... is not used" (2,008 in step 8, before the later
  filters and deduplication). `Final/flag_categories_manual.xlsx`: new row for it, category taxonomy, decided_by auto.
- One warning, meant: the comment "aphiaID corrected from 140450 to 140449" (46 *Dacrydium vitreum*) is gone; no record has 140450.
- Manual files against git: no decision changed, only record counts and the new flag row. Step 8 took 17.5 min (2.0 on 2026-12-23).

## Parasites and the taxon filter, 2026-12-25

- Blind audit of the taxon filter dropped (user): no ground truth independent of WoRMS. Reviewer reply: agreement with WoRMS, no error rates.
  `Filters/taxon_filter_audit.py` stays: comparison() is used by `Manuscript/manuscript_figures.ipynb`.
- Found: column `parasitic` was filled for 448 taxa only, and step 12 reads empty as not parasitic. Filled from WoRMS (Ecological
  interactions, all 14,825 taxa, REST API 2026-12-25): 1,009 taxa have a value, 561 of them new; existing values unchanged.
- Test of step 12 on scratch copies: 41 taxa to decide (1,160 records at the merge): 28 are suggested remove and 10 keep in
  `Filters/host_associated_taxa_manual.xlsx`; the others are Giselina (existing exception), Argeia atlantica and Asymmetrione clibanarii
  (Bopyridae, not in the final file). Nothing is removed by the column itself.
- `Filters/host_associated_taxa_manual.xlsx` (new, read by no step): 63 rows, suggested remove 522 records; decisions open.
- Rule (user): remove parasites that live permanently in or on their host, and animals on pelagic hosts or floating objects; keep mobile
  bottom-living animals that feed on benthic hosts. Class Pycnogonida added to `not_removed`.
- *Monticellina* of MOD DNV, GBIF and OBIS copy, 357 records each: 479441 -> 884676 (`Corrections/record_corrections_manual.xlsx`, OG-80).

## Parasites: option 3, 2026-12-27

- User chose between five definitions (records removed from the final file of 2026-12-25): 1 habitat only, host not benthic (at least 120);
  2 WoRMS's flag (9,642, mostly sea spiders); 3 adults permanently on a host AND called parasitic by a published source (522, 85 taxa);
  4 all permanent associates, harmful or not (1,226); 5 any feeding on a living host without killing it (up to 18,068). Chosen: 3, and
  the fish leeches come back (replaces 2026-12-16).
- Precedent read: Buzhinskaja (ed.) 2010, Illustrated Keys to Free-Living Invertebrates of Eurasian Arctic Seas, vol. 2 (Alaska Sea Grant,
  https://repository.library.noaa.gov/view/noaa/45707): p. 1 leeches included because "also found unattached"; the commensal nemertean
  *Malacobdella grossa* is in the key too. Sirenko 2001 (the species list) and Piepenburg et al. 2011: no definition or parasite rule found.
- `Filters/taxon_removals_manual.xlsx`: 24 new rules; Piscicolidae (1 rule, 26 covered) and Myzostomatidae (1 rule, 1 covered) moved to
  `not_removed`; 10 taxa kept although WoRMS marks them parasitic added there; reason of Glossiphoniidae now "not marine (freshwater
  leeches)". Myzostomatidae follows from the definition (sources disagree; Asteriomyzostomidae and Myzostomida were kept already).
- `Filters/host_associated_taxa_manual.xlsx`: 62 decisions = the suggestions. `Filters/taxon_filter_manual.xlsx`: 28 leech decisions to
  keep, 57 new rows remove, Giselina keep (its exception of 2026-12-16).
- Tested on scratch copies, not run: step 12 passes; `taxa_decisions.py` nothing undecided; rule cell of step 13 on the merge: 762 records
  (87 taxa) more removed, 489 come back (463 Piscicolidae, 26 Myzostomatidae). The sibling repo reads the same rule file.
- Open (corrected the same day; first noted as 22 records removed by the rule order Siphonostomatoida): the parasites that WoRMS marks are
  mostly removed by `remove` = x in `Functional_groups/functional_groups_manual.xlsx`, before the rules, and that list was not looked at when the
  five definitions were counted. By option 3 (temporary feeders and doubtful cases stay) these x are in question, records at the merge:
  Eulimidae 4,144 (48 taxa), Pyramidellidae 3,050 (71 taxa), Artotrogidae 34, Asterocheridae 13. To bring them back: clear the x, and for
  the copepods also an exception to the order rule.
- The six families of Siphonostomatoida (67 records at the merge, OBIS and GBIF copies counted twice). WoRMS marks all as parasitic, citing Boxshall
  & Halsey 2004 (not read). Artotrogidae: "may feed intermittently and ... spend part of their lives away from their hosts" (Zoological
  Studies, Research Highlights 15, read). Asterocheridae: also "collected as free-living" (Ivanenko & Ferrari 2003, Proc. Biol. Soc. Wash. 116(3): 661,
  read). Stay removed: Cancerillidae 12 (parasites of brittle stars; Carton 1968, title), Scottomyzontidae 4 (females in gall-like tissue
  of starfish; Ivanenko et al. 2001, read), Megapontiidae 2 (deep-sea plankton, hosts unknown; Razouls et al., copepodes.obs-banyuls.fr, read),
  Dirivultidae 2 (free-living, but the record is doubtful: OG-81, WO-8).
- Snails (corrected the same day): Eulimidae are exclusive parasites of echinoderms, some temporary, some permanent. Pyramidellidae are mostly temporary
  parasites of annelids and molluscs, "very often collected as free-living"; permanent ectoparasites are the exception. Both: Takano 2016, dissertation,
  University of Tokyo, https://repository.dl.itc.u-tokyo.ac.jp/record/48347 (abstract and passages read). Commit 797aaee named a wrong author
  ("Matsuda et al.") for it in the two workbooks and called the Pyramidellidae unsettled. Fretter & Graham 1949 could not be downloaded.
- Decided the same day (user): all four families come back. 140 x deleted in `functional_groups_manual.xlsx` (Eulimidae 49, Pyramidellidae 73,
  Artotrogidae 12, Asterocheridae 6 taxa), two exceptions to the rule order Siphonostomatoida, four rows in `not_removed` and in
  `Filters/host_associated_taxa_manual.xlsx`. Scratch test: 7,241 records come back at the merge (4,144 + 3,050 + 34 + 13), none lost; steps 11-12 pass.
- Eulimidae include two taxa that WoRMS marks endoparasitic: *Enteroxenos oestergreni* (41 records at the merge) and *Entocolax* (3). They came back
  with the family. Decided the same day (user): removed by two genus rules, *Enteroxenos* (Lützen 1979, doi 10.1080/00785326.1979.10425488, title and
  search summary) and *Entocolax* (WoRMS only, no publication read). Scratch test: 44 records more removed at the merge, nothing else changes; steps 11-12 pass.

## Run of 2026-12-27 (step 9 to 23): parasites by option 3

- 2,801,154 -> 2,806,662 records (+5,508), 641 -> 642 datasets (datasetKey; 3 new, 2 gone), 11,690 -> 11,768 accepted names. Logs
  `logs/pipeline/2026-12-27_1303`, `_1324`, `_1343`, `_1419` (four parts, because of the stops below).
- Back, 6,046 records: Eulimidae 3,390, Pyramidellidae 2,339, Piscicolidae 261, Artotrogidae 31, Myzostomatidae 14, Asterocheridae 11. Gone by
  the new rules: 85 taxa, 522 records (as counted before). *Monticellina* 357 records -> *Kirkegaardia* (OG-80). The rest: small changes at
  the deduplication and the land check.
- Stops and decisions (user): step 13, leech from the Bering Sea with country Antarctica: keep (OG-82); step 17, gear "Waren slede med
  kjetting fremst i hanefoten": dredge/sledge, epibenthic; step 20, 99 new positions: 3 on land (Disko Island, Eidskjosen, Faroe Islands
  62.071667 N 6.707667 W), and the older Swedish Museum position 35 m from the last one also set to land (23 records). Step 19: nothing.
- Land check, help: `Review_2026-12-27/land_check_help.xlsx`. GEBCO as a pre-screen, tested on the 216,479 decided positions: below sea level 23 of
  202,336 are marked land, at or above it 2,338 of 14,129. GADM (GBIF's geocoder), 80 positions in Norway: outside its land = never marked land.
- Found on the way: White Sea records off East Greenland (OG-83: 25 removals and 3 correction rows added for the next run; test on the three
  datasets: 25 removed, 8 corrected, second run no change), 18 more OBIS records of NMNH with another sign than GBIF (OG-84: 15 removal
  rows added, 2 without decision; user the same day: remove both).
- Downloaded records (user asked): GBIF 3,233,515, OBIS 7,882,392 (897 on the 0 degree meridian came twice), CRITTERBASE 247,145 (export with the
  Vedenin datasets), OGSL 2,334 = 11,365,386. Without the filters in the GBIF request (absences, excluded taxa) GBIF has 49,189,182 (API count of
  2026-12-27, same predicate; the request as harvested gives 0.3 % more than on 12-18), together 57,321,053. The manuscript still has the
  56,102,941 of May (how it was counted is not noted).
- NMNH counted twice (open): "National Museum of Natural History Invertebrate Zoology Collections" (OBIS, 7,768 records in the final file) and "NMNH Extant Specimen
  Records (USNM, US)" (GBIF, 23,030). OBIS catalogNumber "62454.567702" = GBIF "USNM 62454". 6,527 numbers are in both, 6,409 with the same phylum; of these 5,728 have
  the same name, position (0.01 degrees latitude, 0.02 longitude) and year, 288 another name only, 180 another position. Neither dataset is in any sheet of
  `Deduplicate/duplicate_pairs_manual.xlsx`. To check first: the 1,198 other OBIS numbers (missing in GBIF, or removed there), and which copy to keep.

## Search for undetected duplicate datasets (2026-12-27)

- Question (user): NMNH twice in the final file; are there more such pairs? Read-only search, nothing changed. Review file for the user's decisions:
  `Review_2026-12-27/undetected_duplicate_datasets.xlsx` (not in git; sheets readme, summary, pairs (183), small_pairs (163), examples, nmnh).
- Method: `Deduplicate/merged_all_deduplicated.parquet`, two datasets with the same accepted AphiaID, position and date (3 decimals + day, then 2 decimals +
  year), at least 10 shared records (or 5 = 20 % of the smaller one): 354 pairs. Then `match_copies` of `Deduplicate/dedup_fill.py` per pair, and
  evidence from catalogue numbers, counts above 1, densities, biomass (mg and g compared), depth, day, gear, count against density.
- Result, different records of the smaller dataset in the final file: suggested duplicate, high confidence 33,658 (92 pairs), medium 34,407 more (62 pairs),
  together 68,065 = 2.4 % of 2,806,662; to check 5,129 (156); not a duplicate 3,523 (36: MAREANO gears, replicate cores of Haakon Mosby).
  The numbers are too low where stations have replicates (not matched).
- Largest: ZIN invertebrates (OBIS) / CRITTERBASE trawl compilation 6,973; MOD (DNV) / Offshore reference stations Finnmark 7,308 and Norwegian-Barents
  4,788 (all compared counts equal); Beaufort benthos OBIS / CRITTERBASE 6,871; NMNH 6,092; NOAA corals / Okeanos EX2304 4,140; Arctic Ocean Diversity / AOOS 3,547.
- Why steps missed them: dataset stage = other titles and datasetNames; station stage = needs position to 4 decimals, the same day and the same complete
  taxon list (MOD has no day; positions are rounded differently).
- NMNH: 7,368 of 7,768 OBIS records have a GBIF record with the same number, phylum and position (95 %); `match_copies` finds 77 % (names and rounding
  differ). 209 have no sure partner: 95 are in the GBIF download and were removed later there (about 50 in step 19 as copies of other datasets), 114 not. The
  1,198 "without a match" noted above came from numbers read without the letter E (echinoderms).
- How to carry out: whole dataset = `extra_pairs` (possible now). Matched records only = needs a new part of step 19: it compares a copy only with the largest
  copy of its group, and `unmatched` = keep would leave replicates and renamed records.
- Found on the way: OG-85 (dates of the PANGAEA bundles in OBIS).

## Record stage of step 19 (2026-12-27): built and tested on scratch copies, not run on the real data yet

- User: "yes, write the addition and test it on a scratch copy". New `Deduplicate/dedup_records.py` (rules in its docstring), called in
  `Deduplicate/deduplicate.ipynb` after the station stage; `Final/duplicates.py` writes "(same records: n records)" in `duplicateDatasets`; README row,
  `CLAUDE.md`. Manual file `Deduplicate/shared_records_manual.xlsx`, sheet `pairs` (copy_a, title_a, copy_b, title_b, decision, keep, keep_why, note): the 92
  high-confidence pairs entered the same day (user: "yes, enter the 92 pairs"), 8 with `keep` = the GBIF table (OG-85). The stage does not look for new pairs; the search of 2026-12-27 was done with scratch scripts.
- Matching: occurrenceID or catalogue number (read from the harvest files), else taxon or original name + year + position (4 decimals, or 0.01 degrees when rounding,
  depth within 1 m or an equal value explains it) + day, without contradicting depth, count, density, biomass. One to one, replicates included.
- Test with the 92 high-confidence pairs: 42,829 records removed (22,701 equal values, 15,466 catalogue number, 3,764 no value to compare, 898 occurrenceID),
  2,816,859 -> 2,774,030 after step 19; 42,695 of them are in the final file. Filled: gear 24,468, areaSampled 15,745, depth 4,352, biomass 3,117, density
  2,963, day 1,685. Per pair and examples: `Review_2026-12-27/shared_records_test.xlsx`. With the 62 medium pairs too: 82,515 records.
- Checks: without the manual file the full step gives the identical parquet and duplicates table; with it the full step gives the same records as the quick test; 37 made-up
  cases pass; no own value of a kept record changes; a second pass removes 4 more. False matches: smaller dataset moved 0.03 degrees: 8 matches of 43,651; one year:
  543 (233 of them in pairs without years). Matched without catalogue numbers, compared afterwards: 38 of 14,613 (0.3 %) have no specimen of their own in the larger dataset.
- Found by the checks and fixed: Astacilla granulata USNM 86509 / 86511 (two specimens, two days apart) were matched on content: different catalogue numbers now
  keep records apart where the numbers of the pair are used.
- Other days are accepted only with an equal density, biomass or count above 1 (needed for the PANGAEA bundles, OG-85); for the bundles of OG-85 the test
  keeps the GBIF table (`keep`).
- NMNH: 427 OBIS records stay; 260 of them have the same number and phylum in GBIF but a position more than 0.02 degrees away (not looked at one by one).
- Step 19 takes 13 minutes; the new stage about 20 seconds of it. Most of the time is `dedup_fill.fill_values` writing single comments into the whole table (9 ms each);
  filling a small table and writing it back once, as the new stage does, would save most of it. Not changed.
- When the stage is used: glossary (duplicateRecords, filledFromDuplicate, duplicateDatasets, Duplicates: stage, confidence), Methods on deduplication,
  `tests/sample_run.py` (whole datasets of the pairs in the sample).

## Open pairs kept for later (2026-12-27)

- User decision 2026-12-27: for now only the 92 pairs with confidence high are duplicates; the medium pairs wait, but it must be possible to
  come back to them and change decisions.
- `Deduplicate/shared_records_manual.xlsx` now lists all 346 pairs of the search: 92 `duplicate`, 254 without a decision (62 medium, 156 to check,
  36 suggested not a duplicate). New columns after `note` (review_pair, suggestion, confidence, matched records, distances, equal values, remark),
  read by no code; new sheet `examples` (1,490 rows) for the open pairs; readme rows on how to change a decision. So the review folder
  (gitignored) is no longer needed for the decisions.
- Test on the saved state of step 19: result with the new file IDENTICAL to that with the committed file (42,829 records removed); one medium pair
  decided duplicate: 50,212 removed; the decision of one high pair taken away: 8,616 records come back, none lost.
- Distances between matched positions: cut-off 0.01 degrees (0.02 for equal catalogue numbers). High pairs: 82 % within 200 m; medium: 53 %, and 84 % of
  the matches farther apart are explained by rounding. Largest unexplained distances: review pairs 48, 30, 120, 185: look at these one by one.
- MOD against the reference stations: OG-86 (map datum).

## Run of 2026-12-27, afternoon (step 9 to 23): record stage in the real data

- 2,806,662 -> 2,763,927 records (-42,735), 642 -> 636 datasets, 11,768 -> 11,759 accepted names. Logs `logs/pipeline/2026-12-27_1602` (9-20) and
  `_1644` (20-23). About 41 minutes of computing (step 16: 15.0, step 19: 13.3).
- Every missing record explained: 42,693 removed by the record stage, 42 listed in `Corrections/record_removals_manual.xlsx` (OG-83, OG-84); none added.
  Step 19 itself: 1,497,207 removed (copies of datasets 1,434,491; 7,418 stations with 19,889 records; record stage 42,827, scratch test 42,829).
- Values: 33,592 kept records filled by the record stage, only empty values (gear 24,468, areaSampled 15,745, waterBody 14,733, depth 4,352, biomass 3,117,
  density 2,963, year 114). No own value changed except the position of the 7 White Sea records of OG-83 (with LME, gebcoDepth, geomorphology).
- Datasets gone: IPOE_Benthos_Steffens (383 records), (Table 2c) Percentages of energy flow ... AMK54 (154), meiofauna of four cores of the Haakon Mosby
  Mud Volcano (56): all their records are duplicates. Warning on 52 flag comments: their 75 records are all among the removed duplicates.
- Stop: step 20, two new positions (White Sea, 66.52 N 33.12 E and 66.5167 N 33.1167 E, from the corrections of OG-83): in the water (user).
- User the same day: two fossils (OG-87) removed from the next run of step 9; `is_fossil()` in `Filters/harvest_exclusions.R` (both spellings of the
  basisOfRecord term, the word fossil anywhere in preparations). Tested on all downloads: 14,478 old hits all found, 58 (GBIF) + 4 (OBIS) more, nothing else changes.
- Documents: `glossary.xlsx` (record stage; coverage from `Final/column_coverage.csv`, before from v1; aphiaID, validAuthority), `column_mapping.xlsx` (6 + 8 missing columns
  added, 3 names corrected, OGSL from the Darwin Core export), `workflow.xlsx` (step 19, 3 files, parasite rule of 2026-12-27, records and minutes), flowchart (box
  19), readme text in `Final/dataset_metadata.py`, the three drafts in `Manuscript/`.
- Uncertainty filter (user's question): applied in the harvest scripts after the download, not in the request; removed 110,689 (GBIF) and 110,282 (OBIS)
  records, coordinatePrecision 4,781 and 959.
- `tests/sample_run.py`: the sample now has whole datasets of the pairs decided duplicate in `shared_records_manual.xlsx`, the OBIS harvest files (catalogue numbers for
  the record stage, one record per other taxon for step 12) and up to 3 records of every taxon decided in the taxon filter review (without one, step 12 asked again about
  Calamyzas). PASSED, steps 3-23 in 15 min, 680,296 records; the record stage removed 19,964. Against the sample of 2026-12-25 (another selection: 501,452 records in both),
  own values changed only in the 3 White Sea records of OG-83 (apart from flags, comments and the duplicate columns); the rest are empty values filled.
- Biomass zeros (user's question "are we certain?"): `BIOMASS_ZERO_NOT_WEIGHED` is now `BIOMASS_ZERO_MISSING`, with `BIOMASS_ZERO_KEPT` (20 records of Vedenin et al
  2018 that are 0 in the authors' table PANGAEA.890150 too; 158 have no value there, 2 have a weight). Added to the manual files: 2 Vedenin weights (step merge), 5,076 ->
  5.076 kg for 2 king crabs (step gear, both copies), 7 king crab records with 0 crabs removed. Tested in memory on the data of the last run, and steps 16-18 in
  `logs/sample_run`. PITFALL: Recovery run by papermill on scratch paths still writes `GBIF/negated_coordinates_manual.xlsx` and `GBIF/logs/negated_coordinates.csv`
  (no parameter): test it in `logs/sample_run` only. It happened on 2026-12-27; both files were restored.
- One depth for Schulz Bank, Greenland macrobenthos 2006 and Young Sound 1996 (user 2026-12-27; `ONE_DEPTH_BY_DATASET` in `All_data/merge_all.ipynb`, before the swap;
  SOURCE_ERRORS OG-88, OG-89, OG-17). Tested: step 9 with old and new code on all data (scratch): 9,902 records in the five copies changed, nothing else; swapped depths 4,684 ->
  742. Sample runs of steps 3-23 with old and new code on the same sample: both PASSED, 689,230 records each, the same records; changed only depths, flags and flagCategories of the
  three datasets that stay after the deduplication (8,386, 555 and 214 records). Number of errors for the manuscript: `Manuscript/source_errors.py` (reads SOURCE_ERRORS.md).

## Step 6 writes the CRITTERBASE quantities; new step 19 "Check positions" (2026-12-27, evening)

Step 6 (user: "build it this way and test it"):
- `CB/critterbase_quantities.py`, called in `CB/CB.ipynb`: Count -> individualCount, Abundance -> density (per m2 in 106,806 records of 20 datasets, per
  ReferenceArea in 58,593 of 10), SampledArea -> areaSampled, SumWet -> biomass with unit and type (169,284 records). Decisions: sheet `critterbase` of
  `Recovery/count_density_manual.xlsx`, undecided groups stop step 6. Rules, sources and records: `CB/cb_quantity_sources.xlsx`.
- Step 16 only compares (stops with "run --from 6" when a decision changed after step 6; values corrected at the merge are left out) and keeps what needs other
  sources: units and biomass from the OBIS/GBIF copies, Carey, Degen, Syomin, area check, biomass zeros, flags.
- Tested: Recovery with old and new code on all 4,319,536 records: IDENTICAL (81 columns). Densities already written as numbers are not converted through text
  any more (that changed the 14th digit of 16,736 values). Old bug fixed on the way: two backspace characters in `count_density_review.py` (suggestions only).

Step 19 (user: check positions on land and country together, own step and folder, before the deduplication):
- `Spatial_checks/`: `spatial_checks.ipynb`, `country_mismatch.py` (from `Filters/`, step 13), `land_positions.py` (from `lme.ipynb`), both manual files moved unchanged.
  Old steps 19-23 are now 20-24. Both lists are filled in one run, then one stop. Only positions inside the LMEs are asked for. New positions get a `suggestion` from
  the nearest checked position within 100 m. `lme.ipynb` only assigns LMEs and does not stop any more.
- Country check in the new place: 72 records removed (66 GBIF, 6 OBIS copies) instead of 77 in step 13; the other 5 leave in the gear step. All 86 decisions kept.
- Land check: 12,118 records before the deduplication (before: 9,657 after it). 193 new positions (194 rows), because copies are now seen before one of them is removed:
  189 are less than 1 m from a checked position (OBIS and GBIF round differently), 1 has no neighbour (NTNU, 62.5233 N 5.7 W).
- Steps 13-24 on all data (scratch; the 193 positions kept as in the water) against the run of 2026-12-27: 2,763,934 instead of 2,763,927 records, none lost, 7 back
  (ZINRAS_Arctic_Benthos, GBIF): they were removed as duplicates of records on land, which then left too. 15 records have other `duplicateRecords`. Biomass and flags of
  21 records: decisions made after that run (Vedenin zeros, king crab). Deduplication: 1,494,739 removed (before 1,497,207). One decided station pair (Luomus / USNM, 69.95 N
  28.02 E, on land) goes to sheet `not_current`.
- Sample run (steps 3-24, 108 positions pasted in the scratch copy): the same 689,230 records, no problems.
- FOUND: 7 positions with 52 records in the final file are marked as in the water, but lie less than 1 m from a position marked as land: 69.033333 N 169.083328 E, 74.066666 N
  55.066666 E (ZINRAS, the 7 records), 77.3667 N 71.9167 W (USNM), 69.4 N 33.05 E, 69.4 N 32.95 E, 69.375 N 32.892 E, 79.583336 N 11.283334 E. User decides.
- `workflow.xlsx`: row of step 19 without records and minutes until the next real run.
- 1 m rule (user the same evening: "yes, build the 1 m rule and test it"): `settle()` in `land_positions.py`, `SAME_KM`. A new position less than 1 m from checked
  positions that agree takes their result; worked out again in every run, listed in `Spatial_checks/logs/positions_settled.csv`, nothing written to the curator's file.
  189 of the 193 new positions are settled (all in the water, at most 0.4 m away); 4 are left for the curator, all NTNU (65.3002 N 13.7378 W, 62.5233 N 5.7 W, 62.9944 N
  6.7861 E, 63.8667 N 11.0556 E). Output of step 19 with these 4 as in the water: identical to the output tested above on all data. Test with 23,644 checked positions
  hidden: 7,772 settled, 7,770 as the curator decided; the other 2 are among the 7 contradicting positions above.
- Sample run with the rule (steps 3-24): PASSED without a stop (108 positions settled), final file identical to the one before.
- Flowchart (user the same evening): records left after a step in the lower right corner of the boxes that change the number, read from the parquet headers
  (`RECORDS_AFTER`, `SHOW_RECORDS` in `Manuscript/pipeline_flowchart.py`); warns when a file is missing or the files are not from one run.
  Source boxes: records downloaded or exported, before any filter (GBIF 3,233,515, OBIS 7,882,392, CRITTERBASE 245,499 without the Vedenin datasets, OGSL 2,334 =
  11,363,740). Of the 6,232,091 GBIF and OBIS records that the first box takes out, 5,990,902 are OBIS taxa left out at the harvest (birds, fish ...).

## Run of 2026-12-28 (step 6 to 24): positions checked in step 19, CRITTERBASE quantities from step 6

- 2,763,927 -> 2,763,873 records (-54), 636 datasets, 11,759 accepted names, 76 columns; no warnings. Logs `logs/pipeline/2026-12-28_2032` (6-19) and `_2137` (19-24).
  About 47 minutes of computing (step 16: 15.8, step 20: 14.4, step 19: 0.8).
- The 54: 45 records at the contradicting positions below, 2 fossils (OG-87), 7 king crab absences (OG-4).
- Compared record by record with the final file of 2026-12-27 midday (2,806,662 records, before the record stage; the afternoon's file was overwritten without a copy): 49,320 gone,
  of these 49,276 listed in `Final/duplicates.parquet`, 35 at the contradicting positions, 9 fossils and king crab absences; 6,531 new, all king crab (next point).
  2,757,342 in both: no count, density, biomass, area, gear or year changed or emptied, only empty ones filled; depths changed in Schulz Bank, Greenland macrobenthos 2006 and
  Young Sound 1996 only (OG-88, OG-89, OG-17); 7 longitudes (White Sea, OG-83).
- Red king crab (Finnmark): the OBIS copy (fc916b68) is kept now, before the GBIF copy (b130cc5e). Without the absences both have 6,531 records, and OBIS wins a tie. Same counts,
  same number of biomasses and depths; the records have other benthmarcIDs and no GBIF columns (issue, acceptedTaxonKey). A `keep` in sheet `titles` would bring the GBIF copy back.
- Contradicting positions: 8 pairs in the whole of `unique_stations_manual.xlsx` (216,580 positions) less than 1 m apart, one version on land, the other in the water: the 7 known ones and
  63.1017 N 8.572 E (no records in the final file). User 2026-12-28: all on land (x in 15 more rows; 2,366 -> 2,374 positions on land). GEBCO 2026: land at all 8 (9 to 481 m).
  Evidence per pair: `Spatial_checks/land_water_pairs_to_check.xlsx` (gitignored, read by no code).
- The 4 new NTNU positions (5 rows): in the water (user; GEBCO -36 to -200 m).

## Readiness check of the run of 2026-12-28

Flowchart, figures, `workflow.xlsx` and the three drafts updated to this run first (not committed). Then the final file was checked; nothing in the data or in a manual file was changed.

- Passed: benthmarcID unique; dataset table and records fit (636, sums equal); 18 LME csv files with 76 columns, sum 2,763,873; every record has licence, citation, position, LME and
  taxon; min <= max depth; no future dates; glossary = columns. 200 random records against the live APIs (140 GBIF, 60 OBIS): positions, years, counts and depths equal, or changed
  by a flagged correction.
- Copies INSIDE a dataset (the deduplication does not look for them): MOD (DNV) 1,618 events, 66,747 records (OG-90); Blanchard Chukchi grabs 2008-2010, 22,518 records (CB-8). Together 3.2 % of the
  file. Method: events with >= 5 taxa, same position and date, identical taxon + value lists. No other dataset had such events; with >= 10 taxa and values ignored: Norwegian Sea fjords
  ada76241 24 sets (values differ), Vannmiljø 1.
- Densities "uncertain" (58,059): individuals per m2. Blanchard: see CB-8. Archambault Cusson (1,051): every value is a multiple of the rounded 1 / area (14, 11, 4, 3, 3).
- Positions kept although GEBCO 2026 and GSHHG 2.3.7 (full resolution) both have them > 2 km inland: 632, 4,918 records; > 5 km 203 / 1,323; > 10 km 50 / 233. All are in
  `unique_stations_manual.xlsx` without x. Share marked x by distance to the sea in GEBCO: 2-5 km 35 %, 5-10 km 67 %, > 10 km 95 %. List: `Spatial_checks/inland_positions_to_check.xlsx` (gitignored,
  read by no code).
- ARMS-MBON 18S (912) and COI (438) are metabarcoding, decision keep; the DFO, Tara and GRDI ones were removed. None of the 1,350 has a flag that says so.
- Fossils: lifeStage "Fossil" 29 (Cold water corals), eventRemarks "subfossil" 22 (Molltax 21, Luomus 1); 86 more have lifeStage "Dead". `is_fossil()` does not read these columns.
- Mesh sizes x 100: CB-21. Suspected positions: OG-91, OG-92.
- Text: README is still version 1 (2,812,548 records, 684 datasets, harvest of May 2026); licence CC BY-NC 4.0 in README and "Data records", CC BY 4.0 in "Data availability" (103,070 records are
  NC); the manuscript says molecular data and fossils were removed, still has the old deduplication text, 67 columns and GEBCO 2025.

## Land rule and lakes (2026-12-29)

- Rule in step 19 instead of a hand check: more than 2 km inland in both GEBCO 2026 and GSHHG 2.3.7 = on land; exceptions in `Spatial_checks/inland_positions_manual.xlsx`. Tested on scratch copies: 5,375
  records removed by the rule at step 19, all other records unchanged in all 81 columns; 4,513 records of the final file of 2026-12-28 (with the first suggestions for the 30 positions).
  `tests/sample_run.py` passed (686,952 records). Side effect: 5 OBIS copies stay because their coordinates are rounded slightly differently from the removed GBIF copies.
- User 2026-12-29: only marine records are ok, lakes are not. All 30 positions decided the same day: 24 remove (202 records of the final file), 6 keep (260): Indre Visten and Indre Visten Sandan
  (marine species), Vannmiljø 63.0387 N, 64.5833 N 173.2167 W, 72.6333 N 78.0 W, off Cape Raper. Expected effect of the rule with these decisions: 4,658 records of the final file. Suggestions corrected with the height service of Kartverket: Indre Visten = lake at 1 m
  (all species marine), Leka = land at 166 m, Vannmiljø 63.0387 N = sea. Krusenstern Lagoon: low salinity all year, outlet 14 km away (monitoring reports of the Wildlife Conservation Society, read
  only as a search summary).
- The rule does not find lakes less than 2 km from the sea. Final file, 1,815 Norwegian positions on GEBCO land asked: 98 in lakes or rivers (496 records, 443 left after the rule), most of them marine species with a
  rough position. Outside Norway: 63 positions in GSHHG lakes (447 records, 364 left), most of them in Lac Tasiujaq (Richmond Gulf), marine species.
- No automatic lake check: names and polygons of "lakes" are often salt water (Lake Melville, Husky / Eskimo Lakes, Lac Tasiujaq; Nuwuk Pond: Mohr, Reish & Barnard 1961, Arctic 14(4): 210-223, "The marine
  nature of Nuwuk Lake").
- Real freshwater samples, removed by decision of the user (2026-12-29; `Datasets/datasets_GBIF_OBIS_manual.xlsx` keep -> remove, `Filters/taxon_removals_manual.xlsx` new rule, confirmed in `Filters/taxon_filter_manual.xlsx` because WoRMS calls the species benthic and brackish; not yet in the data): datasets NINA Vanndata øvrige arter (120; 10.15468/s6zhid) and Data on the distribution of an opossum shrimp Mysis relicta in Russia (12;
  10.15468/z6jbu9; two of its samples are from a river mouth / estuary), taxon Gammarus lacustris (142, 60 of them outside the two datasets); together 192, 136 left after the rule. Mysis relicta itself stays: also
  recorded in the sea and in Nuwuk Pond. Left to look at one by one: Canning River (11), Selawik Lake (34), Lón spring Iceland (2), Char Lake (1).
- Found on the way: 107 records whose place text says metres above sea level ("m.o.h.", 70) or fossil / subfossil (39): NTNU University Museum 93, Swedish Museum of Natural History 14. They add to the 51 of
  the readiness check; `is_fossil()` does not read locality or habitat.
- Test of the freshwater removals: sample run of steps 3-24, 686,952 -> 686,933 records, exactly the 19 expected ones gone (Mysis relicta dataset 9, Gammarus lacustris 10), all other records identical in
  all columns. The sample had no final records of NINA Vanndata. Step 12 also passed on the full data (scratch folder).

## Repeated events inside a dataset (2026-12-29)

Points a) and b) of the readiness check. New last stage of step 20: `Deduplicate/dedup_events.py`, decisions in `Deduplicate/repeated_events_manual.xlsx` (user 2026-12-29: duplicate for all three
datasets), log `Deduplicate/repeated_events_log.csv`. Not yet in `Final/`.

- Found: MOD (DNV) 1,626 events, 67,106 records; Chukchi grabs (Blanchard) 397, 22,548; Vannmiljø 2, 205. Evidence: SOURCE_ERRORS OG-90, CB-8, OG-94. No other dataset fits the rule.
- MOD 2021: field, station and grab number (GBIF `locality`, `locationRemarks`, `eventRemarks`) are the same in both events of all 1,607 pairs. 2000 and 2006: stations HEI-27A = REG6-10-00 and
  NOSW-RefA = REG6-01-00; "Offshore reference stations, Norwegian/Barents Sea" (GBIF b92ae968) has REG6-01-00 twice too (149 of 149 records are in its other station at 66.0 N 8.25 E).
- Chukchi: Blanchard et al. 2013 (`Recovery/Evidence/blanchard.pdf`): three 0.1 m2 grabs per station; its Table 3 confirms ind/m2 and g/m2 (our densities 71-87 %, biomass 87-113 %) and has fewer taxa per
  sample than our grabs. That the values are station means is concluded from the data.
- Events with only counts of 1 need 20 taxa: without values, identical lists of real samples go up to 15 taxa, and two Vannmiljø shore observations with the same four species would have been
  joined. Price: two repeated events of MOD 2021 (4 and 7 taxa, 11 records) stay.
- Order: first built right after the dataset stage; then 164 records of other datasets, matched one to one with the second MOD copy until now, had no counterpart and stayed. So it is the last stage.
- Test on the full data (scratch folder, input of the run of 2026-12-28): 2,764,279 -> 2,674,420 records, exactly the 89,859 of the removed events gone, none new; other changes: 11,099 Chukchi records
  with the flag "station mean", 22 MOD records with gear and area filled from their repeated event, `duplicateRecords`. All links lead to records that are there.
- Also changed: `dedup_fill.follow_removed` (one function instead of the same code in two stages), the check for two duplicates from one dataset leaves repeated events out, `Final/duplicates.py`
  ("repeated events of this dataset"), `Final/flag_categories_manual.xlsx` (row "station mean"), `tests/sample_run.py`, README, glossary, `workflow.xlsx`, draft of the Methods.
- Sample run of steps 3-24: passed twice, with the event stage early and last; both final files are identical (661,989 records), so the sample does not contain the 164 records that the order
  matters for: only the test on the full data shows them.

## Density flags and open decisions (2026-12-29, night)

Points c) to h) of the readiness check. User 2026-12-29: take the flag off, enter `duplicate` for pair 37, list the values per sample. Everything else below is a suggestion.

- c) Archambault Cusson, flagged areas 0.07, 0.09, 0.26, 0.32, 0.33 m2 (1,056 in the export, 1,051 in `Final/`): individuals per m2. Every value is a multiple of 14, 11, 4, 3, 3 = one animal in the sample; the source reports
  say "Data are presented on a m2 basis", factor rounded to 0.5: Wacasey et al. 1977 (Data Rep. 41, 422 records; densities of stations C, D, E, G identical to its Table 5, the others lower because CRITTERBASE has no groups
  above genus) and 1979 (Data Rep. 164, 76 records). 475 (Frobisher Bay inshore, Data Rep. 205) and 78 (James Bay, Tech. Rep. 661) only by the values: 205 was not downloadable (the link gives a web page), 661 not found.
  244 are also in OBIS ad96e7c9, all equal. Still flagged in the sheet: HLY1601 TRAWL, Megabenthos Bluhm and Iken, Blanchard beam trawls.
- Values per sample or X (present): CB-22; 29 rows with the OBIS and GBIF copies. `Corrections/record_corrections.py` cannot fill an EMPTY individualCount yet (old_value must hold something): small extension needed. OBIS / GBIF
  rows need step `gear` (their density comes from Recovery), CRITTERBASE rows step `merge`. Correct ALL copies, else the deduplication fills the emptied density from a copy.
- Pair 37, tested with step 20 on the five datasets concerned: 6,874 of 7,115 CRITTERBASE records joined, 11,616 records and 9,426 densities left whichever copy stays. Empty `keep` = OBIS 8dbd0669 stays (more records), which has no DOI
  and no density of its own; suggested keep = CRITTERBASE.
- Pair 190 (8dbd0669 x ad96e7c9) on top: 167 fewer. GBIF 31c8db7d (DFO, Frobisher Bay, report 164) x Archambault Cusson, not in the list of pairs because all GBIF longitudes are 0.04 degrees off (OG-45): with the correction 1,864 of
  2,333 grab records joined, 140 contradict, 1,856 CRITTERBASE records get a biomass. Needs a longitude correction in `Corrections/record_corrections_manual.xlsx` and a new row in `shared_records_manual.xlsx`.
- d) Mesh: CB-21, evidence complete. 852 records in two datasets, filled from the CRITTERBASE copy.
- e) ARMS-MBON: the only DNA datasets left (1,350 records, basisOfRecord MaterialSample); about 25 others are `remove`, and the manuscript says molecular datasets were removed. Suggested: remove.
- f) Fossils: 155 records found by lifeStage, habitat, eventRemarks and occurrenceRemarks (138 remove, 14 flag, 3 keep suggested). "m.o.h." at NTNU = dry shells from raised seabed 2 to 80 m above the sea. "skalgrus" / "skjellbanke" = shell
  gravel, a sediment: no fossils. `is_fossil()` (Filters/harvest_exclusions.R) reads only basisOfRecord and preparations. 86 corals with lifeStage Dead: flag suggested; dead animals of other datasets (e.g. "død" in Molltax) are
  in the data without a flag.
- g) Freshwater: Canning River 11, Lón spring 2 ("Limnocrene spring"), Char Lake 1 ("freshwater"), Selawik Lake 34. Suggested: remove; uncertain for
  Selawik Lake: open to Kotzebue Sound, 0 to 31 psu in the inlet and lake together (thesis N. J. Smith, https://scholarworks.alaska.edu/uaf_grad_fisheries/13/, search result only), 27 of its records are Neomysis awatschensis (marine and brackish). The ten records "1 mi NE of
  outlet of Char Lake, Richmond Gulf" are marine: stay.
- h) Licence: 103,070 records (3.7 %) of 71 datasets are CC BY-NC, five datasets have 77 % of them; no share-alike. The manuscript has the format of Scientific Data; its repository guidance (https://www.nature.com/sdata/policies/repositories,
  known from a search result only, the page could not be opened) does not allow -NC, except for data derived from others' datasets whose terms must be kept. So CC BY-NC for the whole file seems possible, CC BY only without those
  records. "Data records" says CC BY-NC 4.0, "Data availability" CC BY 4.0: make them equal after the decision.
- Sample run of 2026-12-29 (steps 3-24, 15 min) with the flags off and pair 37 = duplicate: PASSED, 662,828 records (sample before: 661,989). NOT comparable by the total: the sample takes the datasets of all pairs decided
  duplicate, so OBIS 8dbd0669 is new in it (+7,702) and 6,863 Archambault Cusson records are joined to it (-6,863), all listed in `duplicates.parquet`; all 6,597 densities of the dataset kept. 34,459 Chukchi, 37 Archambault and one
  ophiuroid record (filled from Archambault) lost "density uncertain", no record got a new comment. "density uncertain" left for CRITTERBASE: HLY1601 TRAWL (129). Megabenthos Bluhm and Iken (595) and 102 Blanchard beam trawl records have no density: their flag is
  "biomass unit uncertain".
- 2026-12-30: Data Rep. 205 read (https://publications.gc.ca/collections/collection_2013/mpo-dfo/Fs97-13-205-eng.pdf; the first page is only a notice, "Continue to publication" gives the PDF). "Data are presented on a m2 basis" (p. 3), so the 475 Frobisher Bay
  records of 1973 and 1976 are confirmed by the report, no longer only by their values: 911 of 915 CRITTERBASE values of stations 5b and 25-28 are the printed ones; the four others are typing errors (CB-22). Saduria 70-5b2 and
  Buccinum 73-5b2 are printed with *, Eteone barbata 69-5b2 is a wrong value. Only Tech. Rep. 661 (James Bay: 9 rows, and the 78 records of 0.09 m2) is still not read: not at publications.gc.ca (2011-2017) or in searches.
- 2026-12-30: Tech. Rep. 661 (James Bay; the user found it, `Recovery/Evidence/wacasey.pdf`) read: 1974 values "expressed as density and biomass on a m2 basis" (p. 3), so the 78 records of 0.09 m2 are confirmed; 241 of 243 equal
  (Halichondria X, Aricidea typing error). All 1,051 records whose flag was taken off now rest on a report. All nine open rows certain: two sea urchins 1*, sponge X, station 59-8 = numbers of specimens, no area given; Mytilus there = shells only.

## Decisions entered (2026-12-30)

User 2026-12-30: "go ahead with all your suggestions". All decisions of `Corrections/open_decisions_2026-12-29.xlsx` are now in the files that the steps read:

- `Corrections/record_removals_manual.xlsx`, 494 rows (each record AND every copy of it in OBIS and GBIF, found through `Final/duplicates.parquet`): 294 remove (fossils 141 + 94 copies, freshwater 48 + 11), 199 flag (dead corals 86 + 95,
  fossils 13 + 2, shells of Mytilus at 59-8 with two copies), 1 keep. The user changed five suggestions: three fossil rows remove instead of flag, two "Live+Fossil" corals flag instead of keep.
- `Corrections/record_corrections_manual.xlsx`, 42 rows: 23 densities -> individualCount, 9 biomassUnit g/m2 -> g, 5 densities emptied (step gear), 5 longitudes of GBIF 31c8db7d (step merge).
- `Corrections/record_corrections.py`: new_value = `individualCount` for column density (moves the value, empties densityUnit); emptying a density empties densityUnit; a row that corrects a position takes only records with exactly its
  old value (stations 5, 5d and 5e are closer than the tolerance); optional key `sourceID` (Urasterias at 75-572 has a grab and a dredge record: without the key the dredge's biomass unit would have changed too).
- New flag category `dead` (`Final/flag_categories.py`, README, glossary): no other category fits "no living animal".
- Mesh sizes: `CB/CB.ipynb`, cell 19 (`MESH_SIZES_CORRECTED`), only while CRITTERBASE still gives 3800 and 8890. The dates agree with the paper: 3800 on 6-13 August 2008 (trawls 1-13, lined), 8890 on 14-21 August.
- ARMS-MBON: four keys remove in `Datasets/datasets_GBIF_OBIS_manual.xlsx`.
- `Deduplicate/shared_records_manual.xlsx`: pair 37 keep CRITTERBASE, pair 190 duplicate (keep ad96e7c9), new pair 354 CRITTERBASE Archambault Cusson x GBIF 31c8db7d (keep CRITTERBASE): 95 duplicate, 252 open.

- Sample run of 2026-12-30 with all of this: PASSED, 662,828 -> 660,872 records. 18 removed by decision (the sample has only part of them), 8,897 now duplicates (OBIS 8dbd0669 7,026, GBIF 31c8db7d 1,864, 7 others), 6,863 CRITTERBASE records back as
  the kept copy. 99 records flagged `dead`; mesh sizes 38 (480) and 88.9 (372); CB-22 values right in all kept copies; no density unit without a density. Of 86 dead corals one goes in step 19 (land rule).
- Found in this check: OG-95, decimal minutes read as seconds. With stations 5c and 5f at the report's positions CRITTERBASE x GBIF 31c8db7d matches 2,129 instead of 1,864 (contradicting 24 instead of 140), CRITTERBASE x OBIS 8dbd0669 6,912 as before.
  Entered the same day (user): nine rows, step merge. Test on all merged records in memory: 883 records change (CRITTERBASE 282, OBIS 301, GBIF c6ba3acf 300), a second run changes nothing; the other pairs of these datasets match as before.
  The latitude row of 5f comes before its longitude row, which is keyed at the new latitude: keep this order.
  Three more rows for the stop positions of the CRITTERBASE copy (stored equal to the start; user the same day): tested, start and stop agree again.
- Whole dataset by rule (OG-95, user 2026-12-30), built: sheet `position_rules` (three rows), `apply_position_rules()`, called after the single rows in the last cell of `All_data/merge_all.ipynb`. OBIS and GBIF by the formula (5,066 and 5,011 records besides
  5c and 5f); CRITTERBASE is rounded (2 decimals, whole metres), each event takes the position of the OBIS station with the same date, depth (0.5 m) and place: all 235 events have exactly one, 4,604 records of 119 events change, start and stop.
  It stops when a position has other than 0 to 9 seconds (publisher has changed them) and warns about events without exactly one station. 44 of 44 printed positions right; a second run changes nothing.
  Matches (contradicting) before -> after: 8dbd0669 x ad96e7c9 1,392 (0) -> 1,718 (119); CRITTERBASE x ad96e7c9 1,527 (97) -> 1,544 (128); CRITTERBASE x 8dbd0669 6,912 as before.
- The contradictions are depths: OG-19 (c), depths of 74-548 to 74-552 shifted by one row in ad96e7c9 / f2fefe8b, and (d) 74-550 3 degrees too far west (Data Rep. 41, Tables 1 and 2). With seventeen rows (entered, user 2026-12-30; the GBIF copy has minimum and maximum depth):
  8dbd0669 x ad96e7c9 1,874 (5), CRITTERBASE x ad96e7c9 1,686 (24).
- Sample run of 2026-12-30 18:15 with all of it: PASSED, 660,872 -> 660,387 records. 490 are now duplicates (GBIF 31c8db7d 265, OBIS ad96e7c9 165, OBIS 8dbd0669 60), 5 CRITTERBASE records are now the kept copy; positions change only in these datasets.
  (The run before stopped in step 24: only the maximum depth of f2fefe8b had been corrected. Correct both depth columns; OBIS ad96e7c9 has the maximum only.) GEBCO does not prove or disprove the rule: median difference to the depth 4 m
  before and after, 47 stations closer, 40 further; records with GEBCO on land 880 -> 772.
- Found in this check: three records of OBIS c80e637a have taken over the errors of OG-19 (c) and (d); since their source is corrected they no longer match it and stay as records of their own. Corrected with seven rows (user 2026-12-30), tested in memory: c80e637a x ad96e7c9 13 (0) instead of 10 (2).

## Two licence versions (user 2026-12-30)

User: one version licensed CC BY-NC with all datasets, one licensed CC BY with only the datasets that have a freer licence; both go to Zenodo. Numbers of `Final/` (run of 2026-12-28):

- Per record: CC-BY-4.0 2,502,221; CC0 130,073; CC-BY-NC 103,070 (71 datasets); OGL-Canada-2.0 23,654; CC-BY-3.0 4,855; none without a licence, none share-alike. OGL-Canada asks only for attribution, so it can stay in the CC BY version.
- Leaving out the records with an NC `license` at the end is not enough: 14,542 records with a freer licence hold values filled from an NC dataset (`filledFromDuplicate`; 14,012 of them in GBIF bed78790), and 14,087 NC records have a removed copy
  in another source or dataset, at least 1,740 of these CC BY or CC0 (1,598 CRITTERBASE, Kokorin et al. 2024), which would be lost; for 12,195 copies the licence is not in `Final/datasets.xlsx` (their datasets have no record left).
- Suggested: records with an NC licence out before the deduplication, then steps 20-24 again into another folder. Open: the licence is worked out in step 24 only (`Final/record_rights.py`: stricter of record and dataset), so it is needed earlier, also
  for the datasets that the deduplication removes; Recovery (step 16) copies values between copies too (`CB_BIOMASS_FROM_COPY`): check their licences. One licence per Zenodo record: two records that link to each other.

## Licences in the deduplication, DNV grabs (2026-12-30)

User: "prefer the freer copy only over nc, choose the cc0 obis copy for the shell collection"; "also stop filling freer records with values from nc datasets"; "try to recover the DNV information".

- Built: `Deduplicate/dataset_licenses.py` (NC yes / no / not known per dataset; source order: curator's licence, harvest metadata, manual sheet of the last run, DataCite cache for CRITTERBASE; also NC when more than half of a dataset's own
  records say so). Copy, station and record stage keep the largest copy that is not NC; not known never replaces another; a curator's `keep` wins. `fill_values()` leaves out NC donors for freer records. The lookup agrees with the
  licences of all 636 datasets in `Final/`. Not known: CRITTERBASE BOEM 2008, Brix et al 2019 Isopoda, Jivaluk & Vinckx 2016.
- Three full runs of step 20 on scratch copies, input of 2026-12-28: old rule 2,667,382 records (NC 103,173, freer 2,564,209); freer copy preferred 2,667,290 (NC 100,663, freer 2,566,627). 2,510 NC records out, 2,418 freer in (Kokorin et al.
  2024 1,590, OBIS 8ea620e9 713); NC records kept although a freer duplicate was removed 2,566 -> 0. 98 records lost, all of GBIF 86b50d88 (78 have a kept record nearby). All decisions in the manual files kept.
- Cost of not filling from NC (same 2,667,290 records): 16,102 records lose 73,379 values. DNV 13,870 (gear, area, samplingEffort "0.1 m2"); Kokorin 1,590 (individualCount, coordinateUncertaintyInMeters 100; density stays); ACCES 8af48266 165
  (individualCount; density and biomass stay in 159, 6 have no quantity left); 19 others 477 (414 only footprintWKT; 43 lose their depth).
- DNV (GBIF bed78790, OBIS e2c4a839), step 16: `DATASET_GEAR` = van Veen grab, `DATASET_GRAB_AREA` = 0.1 m2 at stations (year + position) with two or more grab numbers. Source: the dataset's own description (doi 10.15468/q8qykg, CC BY): van Veen
  grab, 0.5 m2 per station, approximately five grabs. 0.1 m2 is derived (3,293 of 3,551 stations have five numbers). Input of step 16: 791,040 of 799,612 GBIF records get the area; the other 8,572 are all "grab 1" of stations with one number,
  probably pooled samples (OG-96). After the deduplication 723,925 of 732,497; of the 13,870 above 12,624 get it back.
- Sample run 20:33: PASSED, 660,387 -> 660,384 records; 1,755 out (all NC), 1,752 in (none NC); no freer record filled from NC among 103,504 fills; new comments sorted into `gear; area` automatically. In the sample some DNV grabs 2-5 have
  no area: the sample holds only part of their station.

## Counts from densities, Renaud duplicates (2026-12-30)

User: "couldn't we fill in the missing information from the critterbase copy? i prefer count + area over density"; "yes, build it and then check the other seven".

- Renaud (CRITTERBASE, 10,786 records, 137 events) against its source table (Andrade et al. 2017, doi 10.1594/PANGAEA.877932; report https://epic.awi.de/id/eprint/45284/), sample by sample: 136 events linked, density x area whole in all and
  equal to the source count in 10,714 of 10,715; area = grabs x 0.1 m2 except event 7544 (CB-23).
- The three duplicates, station x taxon pairs in both / equal / only CRITTERBASE: Barents Sea (10 stations) 646 / 519 / 190; Pechora Sea (15) 1,026 / 937 / 74; Franz Josef Land (9) 742 / 738 / 189. Only in the OBIS/GBIF copies: 246 pairs, 1,878 animals: 212
  in the source table but not in CRITTERBASE (mostly "indeterminata"), 20 another name for the same taxon, 14 not in the source table. An earlier count (1,128 pairs only in CRITTERBASE, 10,260 of 10,541 counts) merged two samples and is wrong.
- Matching "station totals" (`match_station_totals()` in `Deduplicate/dedup_fill.py`): 8,280 of 8,771 donor records linked to the same taxon at the right event, all 34 stations to one event each; 491 without a counterpart. Pechora 82 %: decided `duplicate`.
- The seven others (their sources publish densities only, so counts cannot be compared; the area is documented and every product is whole): Aurora 2,992 of 2,992 with a different area per image (from the publisher's own records); Rijpfjorden one 0.1 m2 grab per
  sample, all 2,345 densities of the source table multiples of 10 (doi 10.5281/zenodo.13940409); HLY1601 all 400 values multiples of 8 (half of a 0.25 m2 box core); Beaufort 2010 / 2011 "The surface area sampled was 0.125 m2" (Nephin et al. 2014,
  doi 10.1371/journal.pone.0101556); ANIMIDA III and Cold seep: `CB_SAMPLED_AREA`. Trawl records of ANIMIDA and Beaufort have no area and get no count.

## Column filledFromDocumentation (2026-12-30)

User: "would it not be better to add a column that would work for other filled columns too"; "yes, build filledFromDocumentation, start with the list"; "leave them out, then build filledFromDocumentation with your suggestions".
"Leave them out" = the 246 station x taxon pairs that exist only in the removed Renaud copies are not added.

- Content: "<document>: <columns>", several entries separated by " | ". Documents: `dataset description`, `publication (<authors year>, doi ...)`, `monitoring guideline (TA-2849, 2011)`, `PANGAEA event list (doi ...)`. For a value, or its unit, that comes from
  a document and not from the record. `flagged` / `flaggedComment` keep only doubts, assumptions and corrections; a record can have both.
- Code: `documentation_entries.py` (one place for reading, writing and joining entries); step 14 (`MANUAL_DATASET_DATES`, 4th item = document: Falk 1976 dates, still flagged), step 16 (settings cell `DOCUMENTED_FILLS`, cell "Values from dataset
  descriptions and publications": built from the log of changes, stops when a dataset has no document), step 20 (entries are carried along when a value is filled from a copy; never from an NC dataset into a freer record).
- `Recovery/observedindividualcount_manual.xlsx`: new column `document`; `flaggedComment` emptied for 11 datasets with a publication. Kröncke 739c0486 / 9bfd4499 have a document and keep their comment.
- One suggestion of the review file was wrong: the comment "entries in observedindividualcount are classified as densities for this dataset ..." (1,020 records) was suggested as "move", but 532 of them are Megabenthos-Epibenthos Greenland (OBIS 47bfdc62,
  17493494), for which there is no publication: they stay flagged. The others (Wacasey et al. 1977) moved.
- Test, two sample runs on the same input (22:12 without, 22:30 with the column; both PASSED, 659,009 records): same records; only `flagged`, `flaggedComment`, `flagCategories` and the new column differ; 61,849 records lose their flag, none gets
  one, no comment disappears without an entry; 111,430 entries, 25,870 of them also flagged for another reason. No named column is empty except one record (Wacasey, density moved to the count by a correction, CB-22).

## Run from step 6, 2026-12-30 (22:48-23:43, logs `logs/pipeline/2026-12-30_2248`)

User: "if the trial run works out, can you do a new real run from an appropriate step ... only proceed with the real run if you think it makes sense"; "also think critically about whether you think the database is ready to be published".

- No stop for a decision. Step 24 stopped at `Final/column_coverage.csv` ("Permission denied": open in Excel) after `merged_all_final.parquet` and `datasets.xlsx` were written. The whole step was then run from a scratch copy whose only change
  is the path of that table: `merged_all_final.parquet` identical to the first (sha256), per-LME csv, `all_stations.parquet` and `records_per_dataset.xlsx` new. `Final/column_coverage.csv` stays that of 2026-12-28 until `--from 24` is run again.
- Records: merge 4,380,052; taxa 4,315,770; gear 4,298,265; absences 4,267,554; positions 4,250,212; duplicates 2,654,251; LMEs and final 2,653,859 (2026-12-28: 2,763,873). 626 datasets (636), 77 columns (76).
- Main differences by dataset: DNV -67,106 and Blanchard -22,548 (repeated events), OBIS 8dbd0669 -7,094 (pair 37), GBIF 31c8db7d -2,129 (pair 354), Swedish Museum -1,775 (inland rule: 1,719), Renaud copies -4,367, ARMS-MBON -1,350, ZMMU-SC Arctic Seas
  (GBIF dbd8a5e8) -1,619 and Kokorin +1,590 (licence rule), Philadelphia shells GBIF 711 -> OBIS 599 (licence rule), NINA Vanndata -120 (freshwater).
- Checked, all as decided: no record of a `remove` row left (470 rows); 99 records flagged `dead`; mesh sizes 38 (480) and 88.9 (372); ARMS-MBON gone; pairs 37, 190, 354 joined; no freer record filled from an NC dataset (105,525 fills, 56 donors); the three
  corrected Ophiocten sericeum of OBIS c80e637a joined to CRITTERBASE Archambault Cusson; DNV: gear in all 732,497, area in 723,925, none flagged for it; counts from densities equal density x area in all.
- 35 flag comments disappeared (93,776 records), all meant: moved to `filledFromDocumentation`, "density uncertain" settled on 2026-12-29/30, ARMS-MBON date ranges, removed records. The list of the run: `warnings.txt` of the log folder.
- Records that can be standardized per area: 303,347 (11.0 %) -> 983,861 (37.1 %). Flagged: 36.3 % -> 34.4 %. `filledFromDocumentation`: 801,407 records (30.2 %).
- Side effect of the licence rule, found after the run: the pair Kokorin et al. 2024 / GBIF dbd8a5e8 has one row per station against rows per grab: 1,590 rows of the Russian collection (with a count) removed, 1,181 others of the same 719 station x taxon
  combinations stay (`RELEASE.md`, question 7).
- Readiness check, new findings: OG-99 (kelp as *Thala*), OG-100 (snailfish as *Caprella*), OG-101, OG-102 (ICES dates). Years: 30,722 harvested GBIF records have RECORDED_DATE_INVALID and no year; the publisher's text (`verbatim.txt`) has a year for 10,759 of those
  that are in the final file without one (10,611 of GBIF dbd8a5e8, "08-07-2020", day first: GBIF read the others of the dataset that way, 98 % with a day above 12). GBIF interprets them since 2026-12-21.
- Live check: 301 random records of this file and 250 of the last one against the GBIF and OBIS APIs (position within 0.01 / 0.02 degrees, year, depth within 5 %, count, taxon): no undocumented difference except the years above.

## Answers of 2026-12-31 (questions 1-7 of `RELEASE.md`)

User: "1. yes. 2. why? 3. investigate. 4. yes. 5. why? 6. how many records? 7. yes".

- 1: `decision` = remove for OBIS 9656db40 in `Datasets/datasets_GBIF_OBIS_manual.xlsx` (no GBIF copy in the list; the only dataset with *Thala*). 7: `keep` + `keep_why` typed in sheet `pairs` of `Deduplicate/shared_records_manual.xlsx`. Both files: only these cells changed.
- 4: `Date/date.ipynb` step 3 reads `GBIF/west_data` and `east_data/verbatim.txt` (5 seconds) instead of asking the GBIF API record by record after a probe of 8 records per dataset, which had missed two datasets. New date forms: 08-07-2020, 07.2016,
  8/2017, VIII 1892, Mai 1995, (1932), 6.-13.V.1953, 23.11.-22.12.1978, 11.Aug[ust] [18]98. Order of day and month per dataset from all its records in the data. Test on the whole data (4,315,770 records): year filled in 10,817, day in 13,423 (dbd8a5e8 10,632;
  Santa Barbara Museum a004778c 1,636 days; vulnerable species Norway 328eee7e 1,098 days), nothing emptied, no year or start day changed; 30 end days corrected ("06.07.2008 - 10.08.2008" had been read as its first day only).
- 7, tested with step 20 on the whole data without the kelp and with the new dates: 2,637,331 records (2,654,251 before): kelp -16,422, Kokorin -2,088, dbd8a5e8 +1,590 (all its counts back); records without a year after step 20: 60,428 -> 49,649.
  Side effect: density and biomass (1,895 records) filled from Kokorin are station values. 1,143 of the 2,088 records are the only row of their station x taxon, 945 are one of 2 to 7 grab rows (`RELEASE.md`, question 7).
- 3, the 60 pairs matched again on the data of 2026-12-30: 44,692 matches; with the smaller dataset moved 0.05 degrees north 22, 0.2 degrees east 3, one year later 43. Gear agrees where both give it (MAREANO against COMARGIS 497 of 498), except CRITTERBASE Sirenko (c)
  (CB-24). NOAA's coral database names NMNH or CAS as its source in most matched records. With 53 pairs as `duplicate` the record stage leaves 2,695,284 instead of 2,727,190 records (31,912 out, 6 others stay): Sirenko (c) 8,069, OBIS a145f369 4,976, brittle stars
  c80e637a 4,760, Chirikov Basin 3,209, AOOS 3,162. Counts filled in 1,831 kept records (889 without). Lost: 88 counts (c80e637a is non-commercial). Not worth a decision: pairs 43, 61, 286 (a dataset is gone), 34, 75, 183, 189 (0 to 25 matches).
- 2: earlier statement wrong. The area of the DFO Quebec records is not the area swept but that of the standard tow (`sampleSizeValue` "Distance 1389.0 x width of the trawl opening 16.94", `samplingEffort` "standardized tow (15 min)"), so count / area is a density.
  Tow times calculated back: none of the 79 tows of ce3c5c7d, 35 of 43 of 57f47b43 (53 counts).
- 6: OBIS c80e637a has 8,702 records; 9,336 of the 9,344 harvested ones are in the author's CC BY table on Zenodo (its longitudes run from 0 to 360).
- Sample run of 2026-12-31 (08:55, 16 min): PASSED, 658,511 records (659,009 before): Kokorin -2,088, dbd8a5e8 +1,590; 10,781 dates filled, no other differences than the values filled from Kokorin. The kelp dataset is not in the sample.

## Run from step 3, 2026-12-31 (10:15-11:11, logs `logs/pipeline/2026-12-31_1015`)

User: "yes to all, then do the real run from step 3" (questions 2, 3, 5, 6 of `RELEASE.md` and the side effect of 7).

Built before the run (sample run of 09:58, 17 min: PASSED, 673,057 records; larger than before because the datasets of the 53 new pairs are now in the sample whole):

- 2: `STANDARD_TOW` in step 16 (new section "Catches per standard tow"); decision `density` with referenceArea 23,529.66 and 29,802.384 m2 in `Recovery/count_density_manual.xlsx`. Stops when a record has another area. `trawlingDistance_m` is emptied too: it is the
  standard distance, the same in every record. 1,914 densities, 2,267 biomass values (g/m2), all equal to the source value / area. The GBIF copies (199958ab, f0ecbdff) have no quantities.
- 3: 53 pairs `duplicate` (148 of 347), `keep` = GBIF 98333cb6 in pairs 4, 7, 51, 81 and CRITTERBASE Sirenko (a) in 72 and 13. `UNCERTAIN_GEAR_BY_DATASET` in step 17: 2,970 records of Sirenko (c) in the final file flagged, and 4,699 records of other datasets that took their
  gear "trawl" from it (OBIS a145f369 4,156, GBIF 98333cb6 525). For 9 of these another removed copy has another gear, mostly another trawl: left.
- 5: 72 `remove` rows (36 OBIS ce1d93f3, 36 GBIF 83a517aa). 6: `license` = CC-BY-4.0 for c80e637a; its records state no licence, so nothing else was needed.
- 7: `STATION_QUANTITIES` in `Deduplicate/dedup_records.py`: density and biomass of CRITTERBASE Kokorin not copied to the 945 of 2,088 kept records whose taxon has several rows at that place and day; depth, gear and water body are.

Results: no stop for a decision; two warnings (the pair c80e637a / f7328e9a, one of the two gone; one flag comment disappeared: a USNM record with the range 2002-2008 removed as a duplicate).

- Records: merge 4,363,558; taxa 4,299,276; gear 4,281,771; absences 4,251,060; positions 4,233,718; duplicates 2,605,389; LMEs and final 2,604,997 (2,653,859 on 2026-12-30). 625 datasets, 77 columns.
- Against 2026-12-30: gone 50,542 = same record 34,081, same station 3, kelp 16,422, snailfish 36; back 1,680 (GBIF dbd8a5e8 1,590, c80e637a 84, USNM 6). In the 2,603,317 records of both: year filled in 10,779, gear in 6,695, density in 2,819 (1,914 of them the standard tows),
  counts in 999, areaSampled in 902; count emptied in 1,918 (1,914 standard tows). Lost with removed duplicates: area and gear of 21 records of c80e637a (their source, c7796179 or e456656a, is non-commercial, c80e637a no longer is), 16 minimum depths.
- Deduplication: 1,628,329 records removed (dataset 1,435,126, station 19,190, record 84,154, event 89,859). c80e637a 4,503 (8,702). Non-commercial 73,091 records in 65 datasets (97,176 in 67).
- Standardizable per area 983,453 (37.8 %); flagged 912,816 (35.0 %); `filledFromDocumentation` 801,205 (30.8 %); without a year 44,971 (60,255 before).
- New finding: OG-104, densities as counts in c80e637a (104 records; question 13). It shows now because the matched records bring their density and area along: count / area differs from the density in 18 records, 14 of them there (4 on 2026-12-30).
- Not repeated: the live check against the GBIF and OBIS APIs (the values of single records did not change except as listed).
- Cut from `MIGRATION.md` to keep it short (still in force):
  - OBIS 877a23ca, f7328e9a, b99832a1 and GBIF 0c245bb7, adb5e2ad, 92ad30f5 are duplicates of CRITTERBASE Renaud (kept): sheet `extra_pairs`, `match` = "station totals"; the 246 station x taxon pairs found only in them stay out.
  - It runs LAST: OBIS and GBIF copies repeat the same events, and other datasets need both for their one-to-one match.
  - ; stations with a single grab number get no area (OG-96)
  - ; no automatic lake check (many "lakes" are salt water)

## Answers to questions 6, 8, 9, 13-16, built and tested 2026-12-31 (afternoon; not in the final file yet)

- 6: `Final/cc_by_version.py` (new). Test on the file of 2026-12-31 (16:53-17:19, 27 min): 119,032 non-commercial records of 97 datasets out after step 19, 4,114,686 into step 20, 2,533,994 records in 560 datasets at the end = 2,531,906 freer records of the whole version + 2,088 of
  CRITTERBASE Kokorin et al. 2024 (the whole version keeps the NC copy GBIF dbd8a5e8). None missing; 2,878 comments differ, all by the new depth flag. Pairs with a dataset that is not there are taken out of the folder's copies of the manual files (4 of 11 extra_pairs, 28 of 347 pairs).
  The folder is made in a process of its own: the script held 9 GB while the pipeline ran.
- 8: `GEBCO_MISFIT_M` = 1000 in step 22: 3,234 records flagged in the file of 2026-12-31, 2,646 not flagged before, 2,817 recorded too shallow. Depths flagged for PANGAEA (PG-5) left out.
- 9: `basisOfRecord` of CRITTERBASE stays empty. Of 13,744 CRITTERBASE records with a GBIF or OBIS duplicate 11,124 say HumanObservation, 2,450 Occurrence, 159 PreservedSpecimen.
- 13 (OG-104): `SURVEY_DENSITIES`, step 16: 102 numbers of OBIS c80e637a emptied (Chukchi 43, Beaufort 13, ROV 45, PS19 box core 1). The first plan was to move the grab values to `density`. Tested with `match_pair`: moved, 99 of 101 find the survey's own record (8 against 7.5, and 8 = 6 + 2, contradict);
  emptied, all 101 do. The PS19 count (250) had been copied into GBIF 84b72ee4 (record 217100368). OG-106 was the same error as OG-19 (stations 75-572 and 75-573): merged, 3 records corrected.
- 14 (CB-25): position rule "minutes read as decimals" (`Corrections/record_corrections.py`): 3,240 records of Sirenko (b) before the filters, 3,134 corrected by the rule, 41 by rows of their own (event 7702), 65 at whole degrees. 182 records come back that the land rule had removed.
- 15 (OG-105): `NOT_A_DEPTH_BY_DATASET`, step 9: 2,269 (OBIS 3dbbeff2) and 2,262 (GBIF bffa8458) depths of 1 m emptied and flagged.
- 16: search for records shared with Sirenko (b) at the corrected positions (`match_pair`, input of step 20): seven pairs, all decided "not a duplicate" (355-361 in `Deduplicate/shared_records_manual.xlsx`, evidence there). GBIF 97169dfa has one match: not listed.
- Sample run (17:14-17:31, 17 min): PASSED, 673,196 records (673,057 before). Gone 46: 43 Chukchi brittle-star records (now duplicates of OBIS 3dbbeff2) and 3 records of the Beaufort stations 75-572/573 (now duplicates of c80e637a). Back 185: 182 Sirenko (b), 3 of 3dbbeff2.
  Nothing else changed than Sirenko (b), 3dbbeff2, c80e637a and the depth flag (2,257 records). Sirenko (b): 3,230 records, difference between recorded depth and GEBCO 8 -> 4 m (median). 40 depths of 3dbbeff2 filled from c80e637a (5-51 m).
  Expected in the whole file: about 2,605,136 records.

## Questions 1, 10, 11 and 12 looked into, 2026-12-31 (evening; nothing changed in code, manual files or data)

- 1: version 1 (local copy; all file sizes and the md5 of the small files equal those on Zenodo; `map_stations.png` is not in the local folder): 16,422 records of OBIS 9656db40, none flagged: Aleutian Islands 14,042 (15.3 % of its records, 86.8 % of its molluscs), East Bering Sea 1,880, West Bering Sea 500.
  Text for the Zenodo page:
  "Known errors in version 1 (note added [date]). (1) The 16,422 records of the dataset 'Global Kelp Timeseries from NCEAS/KEEN Working Group' (datasetKey 9656db40-e4f9-4d8f-9023-38c7782efd9c) are listed as the snail genus Thala. The dataset is about kelp, and the name was matched wrongly in the source.
  Please remove all records with this datasetKey before using the data; they lie in the Aleutian Islands (14,042), East Bering Sea (1,880) and West Bering Sea (500) LMEs. They will not be in version 2. (2) The file README.txt states the licence CC BY 4.0. This is out of date: the licence is CC BY-NC 4.0, as given on this page."
- 10: `match_copies` on the input of step 20: 680 OBIS and 769 GBIF records, 675 pairs, all by occurrenceID; 94 GBIF records without a pair, 79 of them without a record of the same genus within about 7 km in the same year. "Kept nearby" (75) therefore means the same place, not the same sample.
  In the Arctic LMEs (`LME_2013_polygon_projected.shp`, as in step 21): 80 of the 94, 675 of 769, 600 of 680. One other record has values from the OBIS copy (CAS, GBIF:6326336353, CC0: individualCount, waterBody): with the right licence that is not allowed, step 20 settles it.
  Of the 60 removed copies in sheet `unmatched` this is the only one chosen by the licence rule. The second dataset with the cut-off sentence, Delaware (OBIS 0c7b3f51), really is CC0, and its GBIF copy is kept.
- 11: every comment of the 912,816 flagged records matched against the patterns again: none without a category. Phase names: only 3 and 4 differ between `Overview` and `PHASES` in `Manuscript/pipeline_flowchart.py`.
- 12: licences read on 2026-12-31 in the OBIS and GBIF APIs, the EML files of the IPTs and DataCite. Not reached: the IPT page of the Concepción chitons (404; the OBIS API says CC BY 4.0, the harvested records CC BY-NC) and DataCite for the BAS DOI.

## Night of 2026-12-31: run from step 9, source check of the parasite rules, checks before the release

- Run 21:22-22:18 (`logs/pipeline/2026-12-31_2122`), steps 9-24, no stop, one warning (pair c80e637a / f7328e9a, its row is deleted now). 2,604,997 -> 2,605,211 records; expected 2,605,136 + 75 for Philadelphia. Questions 6, 8, 10-16 are in it.
- Compared with the morning's file record by record (`cmp.py`). Gone 645, all in `Final/duplicates.parquet`: Philadelphia OBIS 599, c80e637a 43, CRITTERBASE Archambault Cusson 2, OBIS ad96e7c9 1. New 859: Philadelphia GBIF 674, Sirenko (b) 182, OBIS 3dbbeff2 3.
  Changed: positions of Sirenko (b) (longitude 2,807, latitude 2,676 records, with gebcoDepth, 86 LMEs, 673 geomorphology); depths of 3dbbeff2 2,266 (40 replaced, the rest emptied); 60 counts emptied; 7,276 records newly flagged; licence 778 (SponGES 749, DMNS 29); datasetID 1,829; three c80e637a records filled.
- Metadata (question 12), 34 cells in 12 OBIS rows of `Final/datasets_metadata_manual.xlsx`: licences 8ea620e9, 4a606f86, 8e8fa6e1; publishers f3748c6c, 270f3e70, 750650f1, 6e5e5df0, 6963aa86, 7f50634c; DOIs emptied f3d7798e, 71748d53, 6e5e5df0, 1cf6168c. The run kept them. `license_code()`: "waived all rights" alone is no longer CC0.
- 31 brittle-star records of c80e637a (user 2026-12-31): at 14 stations that CRITTERBASE Renaud has too, 1-6 km away, the next one 15 km or more; same species each time, same count in 26. Entered as `remove` in `Corrections/record_removals_manual.xlsx`; all 31 are found at the merge, no removed copy of them comes back.
- Citations, access date 2026-12-18: df8e3fb8 (also "[indicate subset used]" = Arctic Large Marine Ecosystems, instructions in brackets and repeated dates taken out), 2f7c33b3, 62b1e8fb, 6963aa86, 10fe54bb. Entered after the run.
- Parasites: the 26 rules on general knowledge and *Entocolax* checked, `Filters/parasite_sources_review.xlsx`. 20 of the 26 fit the definition and have a source now. WoRMS marks counted as a published source. The marks of 191 taxa are inherited: 62 records of free-living nematodes, 6 Erebonasteridae and 1 *Iselica* are doubtful.
  Dirivultidae are free-living (WO-8), but their only specimen is doubtful itself (OG-81). Not read: Anderson 2000, Boxshall & Halsey 2004, Brusca et al. 2016.
- Undecided pairs: `undecided_pairs.py` (taxon, day, position rounded to 0.01 degrees): 141 of 199 have matches in the final file, 7,114 records with the same or an unknown gear on the smaller side.
- Scripts and the raw results: `logs/scripts_2026-12-31/` (not in git).

## Questions 17-20 and the run of 22:56 (2026-12-31)

- User: "yes to all, then do the run from step 9". Entered with `logs/scripts_2026-12-31/answers_17_20.py` (manual files; tested on copies first), step 0c in `Date/date.ipynb` (1 January).
- 17 (parasites): kept *Rhabditis*, Rhabditidae, *Buetschlinema nidrosiensis*, *Panagrolaimus*, *Aphelenchoides*, *Centobnaster severnicus*, *Nansennaster innupta*, *Iselica fenestrata* (69 records at the merge, 50 in the final file): `remove` emptied in the functional-groups file, 8 rows in
  sheet `not_removed`, exception Cyclopoida / Erebonasteridae. Tantulocarida and *Argulus* stay removed (feed only as parasites); Facetotecta, Hansenocarididae (planktonic larvae), *Acanthobdella*, Gordioida (freshwater) stay removed for that reason. Sources written into `reason_source` (26 rules).
- 18 (pairs): eight rows `duplicate`; row 264 `keep` = GBIF 97c9d45a, because the bundle has one date for many stations (OG-85). 72 records removed, four back: net 68 (65 estimated before from equal values). Kept instead: OBIS b922024c (HERMES bundle) 46, IPOE_Schnack_Polychaeta 53172248 21, GBIF 97c9d45a 5. The four that are back are of 53172248: they stay now and their copies in the bundle 1bcef367 go. Same taxon and fitting values in all 72, same day in 68.
- 19 (citations): access date 2026-12-18 in f7d8aa43, 71748d53, c998748f, 96180cd0. 20 (1 January): 802 records flagged at step 14, 642 in the final file (23 datasets), none in Vannmiljø.
- Sample run 22:38-22:56: passed. Real run 22:56-23:50 (`logs/pipeline/2026-12-31_2256`), steps 9-24, no stop, no warning. 2,605,211 -> 2,605,162 records, 625 -> 622 datasets (three PANGAEA meiofauna cores of the Haakon Mosby Mud Volcano are now wholly in OBIS b922024c).
- Compared record by record: 103 gone (31 brittle stars of c80e637a by hand; 72 duplicates: 63 GBIF PANGAEA records, 9 OBIS 1bcef367), 54 new. Changed: citation 70,037 (nine datasets, 66,047 of them NOAA corals), 1 January flag 642 (634 not flagged before), `duplicateRecords` 64, gear and samplingEffort filled in 5. Nothing else.
- Agreement with WoRMS recounted for the reviewer reply: 96.8 % / 2.6 % (68,903; 718 taxa) / 0.6 % (14,739; 325 taxa); 461 disagreements. Undecided pairs: 191, with matches 130, at most 7,046 records.

## Pairs of shared_records_manual.xlsx gone through with the user, 2027-01-01 (in the data since the run of 2027-01-01, 22:02: next section)

State 2027-01-01, 21:25, before the run. Everything below is approved by the user, tested, and applied to the repository (code, manual files, texts) with `logs/scripts_2027-01-01/apply_all.sh` (23 scripts). `Final/` is still the run of 2026-12-31: 2,605,162 records.

### Results of the tests

- Full data, steps 9-15 (run of 18:34), 16-19 and 20-24 (done 21:15): 2,605,162 -> 2,593,714 records, 622 -> 635 datasets. 13,871 gone: 9,049 listed as duplicates, 4,822 chosen removals (4,783 ArcOD 2006B1, 23 IceAGE Haploniscidae, 16 of GBIF 2397e566). 2,423 new or back (478 of PANGAEA.734952 instead of Arctic Ocean
  Diversity, 330 ZMH Crustacea and 200 OBIS 88bb5351 instead of 2006B1, 176 of PANGAEA.803129, the single PANGAEA tables instead of the compilations).
- Densities changed only in the PANGAEA tables: 163 divided by 10, 273 filled (266 of them from counts). `eventDate` changed in 293 records, all PANGAEA (10 emptied). `samplingEffort` emptied in 696 (units of the compilations). 5,609 records newly flagged, mostly counts of museum lots.
- No merged records with contradicting densities, no depth or samplingEffort from a compilation, no survey record lost to a jar where the survey was chosen, ids unique, every record with a licence, every flag with comment and category, no date after the harvest. Three PANGAEA compilation records stay double.
- Sample runs of the whole pipeline: passed three times (20:20, 20:56, 21:16).
- WARNING of step 24 is expected: about 82 flag comments of 129 records disappear (records of the compilations that are removed).

### What was decided

- Pairs: 354 (one new), before 191 open; now 24 open on purpose (43, 61, 65, 86, 91, 133, 157, 161, 176, 183, 184, 186, 189, 232, 244, 264, 286, 287, 311, 315, 321, 335, 341, 352: no matching records left, a decision changes nothing). Reason per pair in column `note`.
- Surveys are kept before museum jars (pairs 56, 64, 70, 74, 105, 109, 170, 181, 195, 198, 203, 221), and a kept survey record takes in the jars of several museums. CAISN core samples only match with the same station code (`STATION_CODES`). Vannmiljo's count of 1 is not compared or copied (`PRESENCE_COUNTS`).
- NHMO Invertebrate collection: one record per specimen, animal before tissue before DNA (`SPECIMEN_PARTS`, OG-111). Counts of museum lots: `specimen_counts.py` (already in the repository, commit 270aabf).
- ArcOD 2006B1 removed in the bundles too (`TABLE_COLLECTIONS`, step 9, OG-109). 19 + 4 IceAGE Haploniscidae removed in all copies (OG-110).
- CRITTERBASE trawl surveys Svalbard 1991 and W Fram Strait 1985: swept area per haul from the papers (`CB_AREA_PER_HAUL`, step 16, CB-26, CB-27), species names corrected (21 and 16). GBIF 2397e566 is a copy of the 1991 survey (pair 55).
- No date after the harvest (`harvest_date.py`, steps 14 and 24, OG-108).
- PANGAEA compilations "PANGAEA - Data from ..." (`Datasets/pangaea_tables.py`, PG-11): dates from the tables' own datasets (step 14), same table and record number = same record (step 20), depth and samplingEffort never copied from them.
- PANGAEA.777191-777196 are densities per 10 cm2 (six rows in `Recovery/count_density_manual.xlsx`); PANGAEA.803129 is 10 times too high (`DENSITY_TOO_HIGH`, step 16); rounding between them allowed (`ROUNDED_DENSITIES`, step 20) (PG-12). Nine of its records are under a wrong station: removed (PG-13).
- New pair 362 (user 2027-01-01, `apply_manual12.py`): OBIS 708b76e0 (Alaska Ocean Observing System) and CRITTERBASE "Benthos European Arctic ArcOD Kröncke (1998)" duplicate: seven records, biomass equal in all; tested in memory, not in the full test: in the real run
  seven CRITTERBASE records go and seven OBIS records get area, gear and depth from them.
- Two stations of 1991 in `Deduplicate/station_duplicates_manual.xlsx` (82.0237 N, 86.5932 N; Alaska Ocean Observing System / PANGAEA compilation): duplicate; depth 0 m is the depth in the sediment.
- Checked and left as it is: the single Haakon Mosby core tables are other cores than PANGAEA.777191; three PANGAEA compilation records stay double; 14,507 records of removed copies without a counterpart go by rule (12,983 have a kept record within 5 km in the same year; 1,174 are the French cruise
  copy with truncated positions, OG-24).

### Found on the way

- Third records (found in the comparison of `full12f`): a record WITHOUT a density (Arctic Ocean Diversity 2009B2) matched two records with different densities (Spionidae 48 in GBIF 4aeef7f2, 4 in PANGAEA.734952) and joined them into one; 55 densities were lost like that, all through pair 34, and about ten elsewhere.
  Corrected in `apply_code9.py` (`_contradict` in `Deduplicate/dedup_records.py`): records with contradicting densities or biomasses are not joined through a third one; equal identifiers go before. Check: `S/contra.py <folder> <pickle>`, density must be about 0. Contradicting counts are left (museum jars, equal catalogue numbers).
  Why these 55 densities differ between 4aeef7f2 and PANGAEA.734952: solved the same evening, errors in both versions (next section; PG-14, OG-112).
- `Final/flag_categories.py`, `new_pattern()`: a pattern whose 80th character is a space was saved with a lost backslash, and the NEXT run stopped. Fixed in `apply_code8.py`. 
- Told to the user, waiting for others: answers of Bodil Bluhm, Jannik Schnier (authors of the software, CC BY 4.0 for the decision files, name / affiliation / ORCID, anyone else) and UiT (who owns the code, MIT, the copyright line). Offered: to write both emails; not answered yet.

## Misplaced rows of Deubel 2000, the run of 2027-01-01, 22:02, and the CC BY version

- Found: the table of Deubel 2000 (Tables A-2.1 to A-2.7, doi 10.2312/BzP_0370_2000) is published twice, with different errors. PANGAEA.734952: the numbers of 89 of 284 taxa stand one or more names off in the alphabetical list. ArcOD 2009B2: nine taxa have the values of a
  neighbouring station. 242 values compared with the printed tables: PANGAEA 70 equal, ArcOD 217. SOURCE_ERRORS PG-14, OG-112.
- Rule (user 2027-01-01: "if the test works, apply the fix and rerun from step 9"): `Corrections/misplaced_rows.py`, step 9, removes these rows from every copy (1,815 records in six datasets); the right row of the other version stays; no name or number is changed.
- Test of step 20 on 24,766 records of 50 datasets: no stop, no wrong row left, 605 fewer records, the other 44 datasets identical. Sample run: passed (19 min).
- Real run `logs/pipeline/2027-01-01_2202`, steps 9-24, 22:02-22:56: no stop. 2,593,096 records, 635 datasets, 77 columns. Warnings: 82 flag comments of 129 records gone (expected: compilation records), and three pairs of `shared_records_manual.xlsx` not used (below).
- Against the full test of the day (2,593,714): 795 gone, 177 new, all in the datasets of this table, PANGAEA.803129 (9) and Kröncke 1998 (7); 2,592,919 records in both, values changed in about 80 of them, all in PANGAEA.734952, Kröncke 1998 and Alaska Ocean Observing System.
  Against the file of 2026-12-31 (2,605,162): 14,662 gone (8,756 listed as duplicates), 2,596 new.
- Checked: ids unique; position, taxon, phylum, licence, citation, LME in every record; every flag with comment and category; no date after the harvest; no contradicting densities joined; no depth or samplingEffort from a compilation; no free record filled from a non-commercial dataset; dataset table, records and
  LME csv files agree; every decision in the manual files still there. Three counts with decimals (LACM Echinoderms) are kept and flagged by decision.
- Side effect, corrected in the run of 2027-01-02 (next section; question 21 in `RELEASE.md`): the bundle "PANGAEA - Data from marine animal ecology @ AWI" has an OBIS copy (64f3e2d5) and a GBIF copy (7afab8e4). Without the wrong rows the GBIF copy is the larger one and is kept, and the three pairs decided for the OBIS copy
  (with PANGAEA.734774, PANGAEA.734952, Kröncke 1998) do not apply: 5 records stay double and 5 densities of Kröncke 1998 are not filled. Together with 97 records next to ArcOD 2009B2 (38) and Arctic Ocean Diversity (59), a pair nobody had decided, 102 of its 127 records are double.
  Test on 25,830 records (two scratch copies of step 20, without and with seven more rows in the pairs file): exactly these 102 go: 97 next to a record with the same taxon and an equal density, 5 next to a record of Kröncke 1998 with the same taxon and no density, which is then filled; nothing else changes. Ready to apply: `logs/scripts_2027-01-01/add_bundle_pairs.py`, then steps 20-24 and the CC BY version again.
- CC BY version from this run: `python Final/cc_by_version.py --save`, 22:57-23:22 (25 min): 2,521,479 records, 569 datasets, in `Final/CC_BY/`. 2,593,096 records minus 73,706 non-commercial ones = 2,519,390 in both versions; 2,089 more only in the CC BY version: 2,088 of CRITTERBASE Kokorin et al. 2024 (the whole version keeps the NC copy GBIF dbd8a5e8 by decision) and 1 of the brittle-star collection GBIF 98333cb6. No free record missing, no NC licence; the same checks as for the whole version passed. Only one record differs in gear (filled from another duplicate); `duplicateRecords` differs in 16,766.
- Files brought up to date: `workflow.xlsx` (numbers, land rule of step 19, order of the deduplication stages, new files), `README.md`, `glossary.xlsx`, flowchart, figures and `manuscript_numbers.json`, `RELEASE.md`, `MIGRATION.md`, `CLAUDE.md`, `SOURCE_ERRORS.md` (statuses), the older drafts. New: `Manuscript/draft_methods_full.md`.
  Found on the way: WoRMS has Sipuncula as an order of Annelida, so the data has 20 phyla, not 21; step 20's table of duplicates has a stage "same specimen" that the glossary did not explain.

## Question 21 and the run of 2027-01-02, 07:38

- User 2027-01-02: "yes, add the seven rows and rerun from step 20". `logs/scripts_2027-01-01/add_bundle_pairs.py` added seven pairs to `Deduplicate/shared_records_manual.xlsx` (361 pairs: 262 duplicate, 75 not a duplicate, 24 without matching records left): three decisions of the OBIS copy of the bundle
  "PANGAEA - Data from marine animal ecology @ AWI" (64f3e2d5) repeated for its GBIF copy (7afab8e4), and both copies next to ArcOD 2009B2 (4aeef7f2) and Arctic Ocean Diversity (84b72ee4). The old rows are unchanged.
- Run `logs/pipeline/2027-01-02_0738`, steps 20-24, 07:38-08:08, no stop: 2,592,994 records, 635 datasets, 77 columns. Against the run of 22:02, value by value: exactly the 102 double records gone (the bundle keeps 25 of 127), none new, 5 densities of Kröncke 1998 filled, `duplicateRecords` longer in the 102 kept records, nothing else.
  Warning, expected: the five pairs with the OBIS copy are not used, because the GBIF copy is the kept one. They stay in the file for the case that it changes again.
- Left on purpose: one record of the bundle (Nephtyidae, 8 per m2, 81.19 N 150.32 E, 1995-08-26) lies where Arctic Ocean Diversity has two records of 4 per m2 on the next day: probably their sum, but the values differ, so the rule keeps all three.
- CC BY version at the same time (its folder first, `python Final/cc_by_version.py --make-folder`, the runner from step 20 in `logs/cc_by_run/`, and `--check --save` when both runs were done): 2,521,377 records, 569 datasets; the same 102 gone and 5 filled. 2,519,288 records in both versions, 2,089 only in the CC BY one. Both runs together took 30 minutes instead of about 50.
- All checks of the evening before repeated on both versions and passed. Numbers renewed in README, `workflow.xlsx`, figures, flowchart (the coverage in the glossary stays the same), `RELEASE.md`, `MIGRATION.md`, `CLAUDE.md` and the drafts.

## Code licence: GPL v3 or later instead of MIT (2027-01-02)

- UiT asked for GPL v3 or AGPL v3 instead of MIT; the user chose GPL v3. `LICENSE` = the official text, unchanged; `NOTICE` (new) = the copyright line agreed with UiT, "Copyright (c) 2027 Hanna Modin and UiT The Arctic University of Norway",
  and an additional term under section 7(b): the attribution to Hanna Modin, Jannik Schnier and Bodil Bluhm must be preserved. README and `CITATION.cff` changed too. The term still needs UiT's OK; open steps in `RELEASE.md`.
- Bodil Bluhm and Jannik Schnier agreed to be authors of the software citation and to CC BY 4.0 for the tables. Copies taken from branch `v2` before this change stay under MIT.

## Taxa counted by acceptedAphiaID (2027-01-02)

- User 2027-01-02: all taxa are counted by `acceptedAphiaID`. `Manuscript/manuscript_figures.ipynb`: the total, Arthropoda and Figure 3 (`toptenphyla.png`) used `aphiaID` (synonyms counted as extra taxa), the geomorphology table and ratios used the accepted name (five names have two AphiaIDs).
  Total 11,637 -> 11,582 taxa; species 8,291 as before; taxa-to-records ratios the same to the first decimal. Taxa per station (`Final/all_stations.parquet`), the LME figure and the geomorphology figure used `acceptedAphiaID` already. No data changed.
- `Manuscript/manuscript_change_log.xlsx` goes into git (user 2027-01-02; `*.xlsx` is ignored, so it was added with `git add -f`).

## Taxonomic filter: inherited groups, sources; country check for OBIS; the run of 2027-01-02, 14:41

- Question 24 of `RELEASE.md` (a new review of the taxon filter). User 2027-01-02: "make the changes and test on scratch copies. find sources for the taxa that only name you as a source", "if the tests pass, apply the changes and rerun from step 4", "remove the five groups and keep the mites".
- Inherited groups (WO-9): `remove` = x deleted for 37 taxa (19 Pandalidae, 15 bobtail squids, Octopoda, Incirrata, *Sarsinebalia typhlops*) in `Functional_groups/functional_groups_manual.xlsx`, with why in `not_removed`. New problem 7 of step 12 (`doubtful_inheritance`): taxa removed only by a group inherited from a class or higher
  taxon or from an unaccepted name. Decided remove: Decapodiformes, Octopodiformes (84 of 88 records from a pelagic trawl), Teuthida, Coleoidea, Appendicularia.
- "Pandalus" of DFO Newfoundland (OG-113): `Corrections/published_names.py`, step 9: 12,100 *Pandalus borealis*, 3,537 *P. montagui*, flagged.
- Zooplankton samples of Vannmiljø: `PLANKTON_SAMPLES` in `GBIF/GBIF.ipynb`, step 4: 6,139 harvest records, 1,114 of them in the final file before.
- Rules: new for Gnathostomata, *Japetella*, *Gigantocypris*, *Scyllaea pelagica*, *Planes minutus*; Leptocardii deleted (lancelets come with the next harvest). 270 rules, each with a source (what was read in brackets; most papers as abstract only). Not confirmed for the whole group: Mononchidae, Milnesiidae, Macrobiotidae, Flosculariaceae.
- Mites: 19 records named only "Acari" at the merge, 15 in the final file, kept by a 15th exception. No key at GBIF: `skip` in `GBIF/gbif_taxon_keys_manual.xlsx`, because a key for Acari would download all land mites.
- Country check (user 2027-01-02: "extend the check to OBIS and remove the ten", OG-114): `Spatial_checks/country_mismatch.py` lists OBIS records with a country outside the region too (free text: `REGION_NAMES`, `NO_COUNTRY`, `ELSEWHERE`); column `obisID`; a decision goes along when OBIS gives the record a new id (6 % between two harvests).
  OBIS copies of listed GBIF records are not listed. 11 rows: ten removed, *Poliometra prolixa* kept. CRITTERBASE gives no country, OGSL only Canada.
- Tests: steps 12-13 and 19 at full size on a scratch copy, value by value; sample runs of steps 3-24 with the old and the new files (711,682 and 714,537 records), every difference explained.
- Real run: steps 4-19 from 13:55 (`logs/pipeline/2027-01-02_1355`; stopped in step 20, because the decisions on the five groups and the mites came after step 12), steps 12-24 from 14:41 to 15:32 (`logs/pipeline/2027-01-02_1441`), no stop. 2,610,873 records, 635 datasets, 77 columns. The one warning is the known one (five pairs with the OBIS copy of the AWI bundle).
- Against the run of 07:38 (2,592,994), value by value: 19,454 new, 1,575 gone. New: 19,010 of the groups kept now (Pandalidae 17,427, among them 12,100 and 3,537 of DFO Newfoundland; bobtail squids 1,082; Octopoda and Incirrata 260; *Sarsinebalia* 226; Acari 15, of which 4 in the next dataset), 444 by another choice of copy.
  Gone: 1,114 Vannmiljø zooplankton, 7 by the new rules, 10 by the country check, 444 by another choice of copy. Of these 444, 440 are "Meiofauna from Kongsfjord": the GBIF copy has the four mites, so it is the larger one (444 against 440) and is kept; counts, positions and dates are the same, 80 records carry a flag on the publisher's WoRMS id.
  Changed in the records of both: 24 biomass values of BOEM 2008 (at most 0.02 %, the haul factor uses the counted shrimps) and one gear of the NTNU museum filled from another copy.
- Checks as in `RELEASE.md`, all passed; decisions in the 30 manual files unchanged. Only new pairs with different densities: 99 shrimps and squids between the copies of MAREANO (18,049 such pairs there and elsewhere before).
- CC BY version of this run (16:16 to 16:41, `logs/cc_by_run/`): 2,539,243 records, 569 datasets; 73,719 non-commercial records of the whole version are not in it. 2,537,154 records in both versions, 2,089 only in the CC BY version (2,088 of Kokorin et al. 2024, CRITTERBASE, in place of the museum's records; 1 Ophiuroidea
  collection), no free record missing, no NC licence; the general checks passed. Same warning about the AWI bundle. Between the two versions only `duplicateRecords` (16,767 records) and, in one record each, `filledFromDuplicate`, `gear` and `gearCategory` differ.
- Figures, `manuscript_numbers.json`, flowchart and the four drafts in `Manuscript/` renewed for this run. Medusae in the Methods: 590 = 556 in plankton-type datasets + 53 in trawls - 19 on both lists (598 = 564 + 53 - 19 before). Reply on the taxon filter: the records kept against WoRMS are no longer nearly all parasitic (14,511 of 18,001).
- Lancelets: left out at GBIF by the download request and at OBIS by the harvest script, already in the first version of the code (`GBIF/usageKeys.R`, 2026-01-06); no reason was written down then. GBIF north of 62 N: 53 records, about 47 benthic (44 Vannmiljø). OBIS: 33 from plankton recorders and two doubtful *Branchiostoma bermudae* (OG-115).

## Counts of Vannmiljø emptied (2027-01-02, after the run of 14:41)

- User 2027-01-02: "empty the count for all Vannmiljø records after the deduplication, drop its flag, and explain this in the glossary, the methods draft, the manuscript notebook and SOURCE_ERRORS.md" (OG-30; replaces the decision of 2026-12-16 to keep and flag them).
- `empty_presence_counts()` in `Deduplicate/dedup_records.py`, called after the last stage of step 20 for the copies in `PRESENCE_COUNTS`; it stops when such a copy has a count other than 1. `COUNT_ONE_DOUBTS` deleted from Recovery.
- Why after the deduplication: the event stage compares these counts (205 repeated Vannmiljø records).
- Test of step 20 in a separate folder, on the input of the run of 14:41 without the flag, against that run's result: the same 2,611,278 records in the same order and the same 1,634,103 removed ones; 822,554 counts emptied; flagged 935,437 -> 112,951; no other dataset and no other column differs.
  Step 16 is not tested yet: it needs the second measurement table of the new harvest.
- Numbers of flags by kind (corrected, open issue, assumption): `Manuscript/flag_kinds.py`; they go into the Flags paragraph after the next run (`RELEASE.md`, Manuscript).
