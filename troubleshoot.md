# Troubleshooting: pipeline review of 2026-12-17

Findings of a review of all 23 steps: what was wrong, how it was found, what is fixed and what is open. Numbers are from the
harvest of 2026-12-17 and the final file of 2026-12-15 (2,792,551 records).

Recovery was reviewed on 2026-12-17 (section "Review of Recovery"), the deduplication on 2026-12-18 (section "Review of the
deduplication"), `GBIF/gbif_aphiaid.py` on 2026-12-20 (section "Review of gbif_aphiaid.py"), `GBIF/GBIF.ipynb`, `Filters/taxon_filter_check.py`
and `Final/dataset_metadata.py` on 2026-12-21 (sections "Review of GBIF.ipynb", "Review of taxon_filter_check.py and dataset_metadata.py").

## Fixed (tested on scratch copies; no real run yet)

| # | Step | Problem | Fix | Test result |
|---|---|---|---|---|
| 1 | 9, `All_data/merge_all.ipynb` | A hard-coded list removed 432 AphiaIDs before any check saw them. It also removed taxa that were decided `not_removed`. | List deleted. `Filters/taxon_removals_manual.xlsx` is now the only list of rules. | 18,142 more records after the merge; the rules remove 17,694 of them later and keep 448. |
| 2 | 20, `LME_boundaries_2014/lme.ipynb` | Land positions were removed only when the numbers were exactly equal, but counted as reviewed after rounding to 6 decimals. Some stayed in the data. | Both comparisons round to 6 decimals. | 1,046 more records removed (97 positions, all at or above sea level in GEBCO). |
| 3 | 21, `GEBCO/GEBCO.ipynb` | Longitude 180 was changed to -180 and then did not match when the depths were joined back. | Only the longitude used for reading the grid is changed. | 31 missing depths filled (-187 to -4 m). |
| 4 | 1 and 2, harvests | `coordinatePrecision < 0.01` was not intended, and OBIS compared it as text: `"1e-06" < "0.01"` is false, so the most precise positions were dropped. | `precise_enough()` in `Filters/harvest_exclusions.R`: compared as numbers, limit 10 km. | OBIS +49,384, GBIF +11,553 records before the later filters; none lost. Needs a new harvest. |

The fixes were run through all steps from 3 to 23 on scratch copies (2026-12-17, with test values for the open decisions below): 2,796,034
records in the end, against 2,792,551 in the run of 2026-12-15. The harvests were not run; their filters were tested on the saved downloads.

### What to expect in the next run

Steps 11 and 12 no longer stop: *Sinolapotamon patellifer* and the 10 taxon filter rows are decided (remove, user 2026-12-17).

- **Step 13 stops for 7 hydrozoan names** in `Filters/hydroid_names_manual.xlsx` (hydroid / medusa / both) and for one dataset in
  `Filters/medusa_manual.xlsx`. All come back because of fix 1. Suggestions of Claude, from memory, not checked in the literature:

  | Name | Records | Suggestion |
  |---|---|---|
  | *Plotocnide borealis* | 227 | both (the polyp was described as *Boreohydra simplex*) |
  | *Bougainvillia superciliaris* | 140 | both |
  | *Rhabdoon reesi* | 10 | medusa |
  | *Paragotoea bathybia* | 9 | medusa |
  | *Boreohydra simplex* | 8 | hydroid |
  | *Eucodonium arctica* | 6 | medusa |
  | *Rhabdoon singulare* | 1 | medusa |
  | dataset "Vedenin et al 2020 Methane Seeps" | 831 | keep (only grab samples) |

- **Step 20 stops for about 7 new positions** (hydroids from BIOICE off Iceland, two museum records). GEBCO has all of them under water
  (20 to 781 m), so they can probably go into `unique_stations_manual.csv` with an empty `remove`. How many there are depends on step 13.
- After a new harvest: "DFO Newfoundland and Labrador Region Ecosystem Trawl Surveys" (OBIS f1a11336-64b8-46f4-ba10-5095d150039f,
  45,124 records) is new and needs a `Keep` decision in step 3.

## Review of Recovery (2026-12-17)

All cells of `Recovery/recovery.ipynb` were read and the rules checked against the source files. No errors were found in number formats, decimal commas,
depth units or records with several values.

**Fixed.** Tested on a scratch copy, steps 16 to 19: only the values below changed. Records = in the Recovery output, before deduplication.

| Dataset | Problem | Now |
|---|---|---|
| Red king crab survey (GBIF b130cc5e) | 5,382 biomasses of 0 kg that mean "not weighed"; only the OBIS key was in the code | emptied, as in the OBIS copy |
| DFO Frobisher Bay (GBIF 31c8db7d) | 1,019 densities stored as counts; 2,321 biomasses not read | density; biomass in g/m2, dry |
| Aurora seamount (OBIS ec6a83ca, GBIF 29d135e1) | 2,992 densities in each copy not read | density |
| ACCES macrofauna (OBIS 5a88f186) | 1,260 densities and 1,260 biomasses not read | density; biomass in g/m2, wet |
| ACCES meiofauna (OBIS 8f42ddbc) | 302 densities not read | density |
| List of unread types | a type read for one unit was hidden for all other units | type and unit are compared; list in `Recovery/unread_types.csv` |

**Changed on the user's decision:**
- Six PANGAEA datasets with fossil ostracods removed in the dataset list (SOURCE_ERRORS PG-6).
- PANGAEA depths that are far too shallow are flagged in step 21: 3,662 records (PG-5).
- Tuktoyaktuk Harbor (OBIS acb3f792): 4,580 counts are densities (ind/m2); the description of the data report says so (OG-42).
- Counts kept and flagged as doubtful: RSMP Baseline 684 (OG-41), Svalbard Tidal Zone 160 (OG-44), two isotope experiments 95 and 63 (PG-7).
- Okeanos Explorer EX2304 (OBIS 76870ffd, GBIF 9c3dc69b): 7,361 exact numbers without a type read as counts, flagged; 2,055 classes ("21-50") not used (OG-47).
- RBINS collections: 122 depths read from `sampling_elevation`, flagged (OG-48).

**Read since the check of the unread types** (tested with the changes above on a scratch copy, steps 16 to 19: every new value equals the source, no record
lost, nothing else changed):

| Dataset | Now read | Records |
|---|---|---|
| ICES Vulnerable Marine Ecosystems (OBIS e5389590) | depth from `DepthShoot`, only where there was no depth (median 1.00 x GEBCO) | 681 |
| BIOICE Hydrozoa (OBIS f70b8e4e) | gear from "Name of sampling instrument" | 1,123 |
| Pan-Atlantic macrobenthos (OBIS 8206e021, GBIF 2534af01) | density; trawl distance (OBIS) | 334 each; 336 |

Checked, no change needed: the image area of Aurora seamount, "individuals per sample" (ACCES 6c908feb) and "specimen" (AMNH 87dbda50) are already filled from
another field; the zeros of Equinor (a494949a) and of the Polarstern trawl table (2397e566) are absences and step 18 removes them; the volumes of BIOICE
Isopoda seem to be sieved sediment, not the sampled volume.

**Open:**

| Dataset | Question | Records | How sure |
|---|---|---|---|
| MAREANO RP-sledge (OBIS 152259dc, GBIF e7f1c38e) | `biomassType` stays empty until the publisher (IMR) confirms wet weight (user 2026-12-17). The values fit wet, the code in OBIS says dry (OG-46). | 37,348 | fairly |
| BIOICE Hydrozoa (OBIS f70b8e4e) | counts not read: animals or colonies? 1,100 of 1,123 are 1, so they may only mean "present". Ask the data holder. | 1,123 | medium |
| ICES Vulnerable Marine Ecosystems (OBIS e5389590) | counts and weights not read; weight unit not stated (OG-43). Ask the data holder. | 1,107 and 1,236 | high |
| RBINS, GBIF copies | "specimensincontainer" not read as a count; ask RBINS what it means | 1,660 | medium |
| RSMP Baseline | depth 0 m where GEBCO has a median of 917 m (OG-41): not flagged | 490 | high |

**Weak point that remains:** the check for multiplied counts tests only multiples of 2, 4, 5, 10, 20, 25, 50 and 100 and needs 95 %, so it misses cases like
Tuktoyaktuk and RSMP.

## Coordinate limits: recommendation

**Keep 10 km for both** `coordinateUncertaintyInMeters` and `coordinatePrecision` (10 km = 0.0898 degrees). Both describe how far the
true position can be from the given one, so they should have the same limit. The code does this now.

Difference between the recorded depth and GEBCO, and share of positions on land in GEBCO (final file of 2026-12-15, one row per
dataset, position and depth):

| Uncertainty | Records | Share of records | Positions | Median depth difference | On land |
|---|---|---|---|---|---|
| missing | 1,636,946 | 58.6 % | 137,610 | 10 m | 6 % |
| 100 m or less | 1,028,227 | 36.8 % | 52,718 | 28 m | 2 % |
| 100 m - 1 km | 118,072 | 4.2 % | 19,356 | 4 m | 2 % |
| 1-2 km | 4,886 | 0.2 % | 1,016 | 16 m | 17 % |
| 2-5 km | 4,176 | 0.1 % | 1,473 | 4 m | 10 % |
| 5-10 km | 244 | 0.01 % | 115 | 26 m | 30 % |

- **Stricter (1 to 5 km) gains little.** 5 km would remove 244 records, 1 km about 9,300 (0.3 %). 59 % of the records state no
  uncertainty, so no limit can test them.
- **Looser (15 km) lets in mainly one dataset:** "NOAA AFSC North Pacific Groundfish Observer" (OBIS
  0b7ba344-5ff5-4a72-8e20-43eb86b097da), about 111,900 invertebrate records, all with 15,000 m.
- **Positions worse than 1 km are more often on land.** For analyses on a fine scale (depth, geomorphology, small grid cells), users should
  filter on `coordinateUncertaintyInMeters` themselves, e.g. 1 km. Suggested for the usage notes.
- Limits of this comparison: the depth difference also depends on slope, wrong depths and GEBCO itself, and the classes above 1 km
  hold few positions.
- The choice of 10 km rests on these data and on what BENTH-MARC already used. No literature was checked for it.

## Done after the review (2026-12-17)

**Same data, checked.** The old and the simplified code were run side by side on the full data, steps 3 to 23: the output of every changed step and
the final file (2,796,034 records, 75 columns) are identical, and so are the dataset tables.

| Topic | What changed |
|---|---|
| Privacy | E-mail addresses removed from the four OBIS `dataset_*.json` files and `Final/dataset_metadata_cache.json`, and from now on when these files are written. The old versions are on the list for the rewrite of the git history. |
| Shared code | The column list and type helpers are in `source_columns.py`. Both harvest scripts read `west.wkt` / `east.wkt`. |
| Saving | Every step reads the file of the step before it and saves its own file once, at the end. No step overwrites its input any more. |
| Speed | Minutes before -> after: Geo 9.5 -> about 1, Final 8.9 -> 4.0, merge 2.5 -> 1.0, OBIS 1.1 -> 0.2. The slowest steps are now Recovery (21) and deduplication (16). |
| Sample run | `python tests/sample_run.py` runs steps 3-23 on 470,000 harvested records plus CRITTERBASE and OGSL, in about 15 minutes. |
| Records per dataset | `Final/records_per_dataset.xlsx`: records after every step, and compared with v1 and the run of 2026-12-15. |
| Harvest filters | `GBIF/` and `OBIS/harvest_filter_counts.csv`: records per dataset before and after each filter. OBIS now also stops when a harvest is much smaller than the last one. |
| Land positions | The 138 rows without `x` at the 107 contradictory positions are deleted: these positions count as land (user). The result does not change, `x` won before too. |

## Review of the deduplication (2026-12-18)

Step 19 of the run of 2026-12-18: 4,278,489 records in, 2,826,803 kept; stage 1 (copies of a dataset) removed 1,431,640, stage 2 (stations)
20,046. Checked against the data, not only the code. Findings, most serious first:

| # | Finding | Records | Status |
|---|---|---|---|
| 1 | Jivaluk & Vinckx 2016 (CRITTERBASE) matches its OBIS/GBIF copy 0 %, decided "copy" in the hope the share would rise after OG-20; it did not. They ARE copies (same cores, layers, sieve fractions; CB density = OBIS count / 28.27 cm2); positions differ by 0.007-0.095 deg. Lost with the CB copy: `sieveFraction_um`, eventRemarks. | 1,140 | user 2026-12-18: stays "copy"; the OBIS densities are cut (OG-55): **emptied** where a count and area exist (222), the other 194 flagged (Recovery, `DENSITY_TRUNCATED`) |
| 2 | Station stage fills nothing: values of removed stations not in the kept records (199 densities, 70 counts, 20 biomasses; 498 min. and 416 max. depths, 64 gears); 58 stations kept with less count/density/biomass coverage. `_contradictions` compares only like with like (count vs count). | 20,046 checked | **fixed 2026-12-18**: the station stage fills by the rules of stage 1 (`dedup_fill.fill_values`) |
| 3 | OBIS invents days for month- or year-only dates (`date_start` = 1st of the month): 821,159 kept records list startDayOfYear/endDayOfYear in `filledFromDuplicate`, 798,564 of them DNV (GBIF bed78790). Final `eventDate` was right (from verbatimDate). | 859,666 OBIS | **fixed 2026-12-18**: `OBIS/OBIS.ipynb` cell 2, `Date/date.ipynb` step 2 |
| 4 | Full ties between stations (same records, same coverage) kept the dataset title that sorts first; undocumented. | 5,397 stations, 14,245 records | **documented 2026-12-18**: `KEEP_ORDER`, `kept_because` (stations.parquet, review file), README |
| 5 | occurrenceID links whose content differs: year 1,486 (OG-51; kept copy right), position 168 (longitude sign, OG-52/53), taxon 19,955 (DNV 16,216: GBIF vs OBIS name). GBIF's "presumed negated" coordinates are wrong for NTNU (72 final records at a wrong position) and moved 16 Antarctic records into the Arctic (OG-52). | see left | **fixed 2026-12-18** for the coordinates: step 4 checks every flagged record (OG-52; below). Taxon differences: review of `gbif_aphiaid.py` |
| 6 | Donor records without a match are removed too: 14,192, of which 1,553 have no kept record within about 5 km in the same year (French fleet 1,158 decided, OG-24; MAREANO CB grab 315, CB-19). "Collection Tunicata SMF" is "not a copy" but its 5 OBIS records are GBIF's specimens with the placeholder date 1970-01-01 (OG-54). | 14,192 | explained below; user decides (proposal: review sheet) |
| 7 | MAREANO CB grab: 9,113 unmatched (replicate grabs round to one depth; NA in the values key); GBIF has the same biomass, only sieve fraction and remarks are not filled. | 9,113 | low priority |
| 8 | Station links: 224 removed records point to a kept record with another density although one with the same density exists (LINK_LEVELS lack density/biomass-only levels). | 224 | **fixed 2026-12-18**: `LINK_LEVELS` + density, biomass |
| 9 | Small: cell 6 (gear placeholders) matches 0 records; whitespace strip changes 859 gear values without a log; OGSL has no title (2,331 records as `<MISSING>`); a curator decision is overridden silently when a pair matches >= 90 %; `Deduplicate/dataset_copy_links.parquet` (2026-12-16) is no longer written or read. | - | **done 2026-12-18** (below) |

Checked, no problem found: inputs (keys unique per copy, no -999, no missing positions or AphiaIDs), content-level links (taxon, position and date
always agree), one-taxon dated stations at <= 1 decimal (all pairs related datasets).

**Test of fixes 3 and 4** (`tests/sample_run.py`, old and new code, 2026-12-18): OBIS step 5,613 days left empty (all month- or year-only dates,
751 of them MAREANO dates without a day, OG-56); Date step: 881 invented January months of year-only dates now empty, 4,666 months now with
`dateSource` "verbatimDate", 751 more OBIS look-ups before the pattern was widened to dates with a time (then 0); deduplication: no day notes in
`filledFromDuplicate` any more (141 before), 39 more duplicates removed (OBIS "Mysida and Lophogastrida ..." and Zariquiey vs their GBIF copies:
same occurrenceIDs, hidden before by OBIS's 1 January); the same kept station for all 7,394 candidates of the full run with `KEEP_ORDER`.
Final file: 474,963 -> 474,924 records, no other column changed (`eventDate` identical). Needs a rerun from step 5.

### Changes after the review (2026-12-18, user decisions; NOT committed)

| Finding | Change | Where |
|---|---|---|
| 5 (OG-52) | GBIF's "presumed negated" coordinates are checked record by record against GEBCO 2026, in Recovery (step 16) after the dataset and taxon filters (first built in step 4; moved the same day, user: the review file listed parasites and terrestrial datasets). Publisher's position = GBIF's with the sign changed back. The record's depth (min./max., else a `verbatimDepth` in metres) fits GEBCO (0.8-1.25 x, or within 20 m) at only one position -> that one; else the publisher's position on land -> GBIF's; else unclear: GBIF's position, or the dataset's decision; a curator's decision for a record (sheet `records`) wins over all. Stops on unclear records whose publisher's latitude is south of 49 N; the review file lists only those datasets (7 rows; was 49 datasets + 784 records); every record goes to `GBIF/logs/negated_coordinates.csv`. Every kept record is flagged. GBIF's position on land is no reason for the publisher's (that half of the land rule was removed after the run of 17:15: most of its 76 records were wrong, OG-59; before, a depth condition had been added after the first run: 45 m *Socarnes vahlii* put at 1,042 m off East Greenland instead of Tromsø). Run of 2026-12-18 (input of Recovery): 564 records; 126 publisher (106 depth, 19 dataset decision, 1 record decision), 438 GBIF (134 depth, 32 land, 6 record decision, 55 dataset decision, 211 unclear). A publisher's position south of the study area needs no removal: the LME step drops such records like every record outside the Arctic LMEs (before its land check). | `GBIF/negated_coordinates.py` (new), `GBIF/negated_coordinates_manual.xlsx` (new; sheets datasets, records, readme), `Recovery/recovery.ipynb` (section "Coordinates GBIF changed", 3 labels in `RECOVERY_SOURCES`), README |
| 5, decisions | Proposed by Claude, agreed by the user 2026-12-18: original (= the record lies outside BENTH-MARC's area) for ANDEEP (12), *Hemijassa* (1), the two sea anemones (2), *Oswaldella* (1), Queensland Museum (2, medium confidence), FBIP Iziko-UCT (1, medium): publisher's position in the Southern Ocean / South Atlantic, Antarctic taxa or titles (first entered as "remove"; same result). GBIF's position: NMNH *Crangon septemspinosa* 1887 (waterBody North Atlantic). The MSB Parasite Collection no longer reaches the check. | `GBIF/negated_coordinates_manual.xlsx`, sheet datasets |
| 1 (OG-55) | Densities of the meiobenthos study 1991 (cut to whole animals per 10 cm2): emptied where a count and `areaSampled` exist (222), the other 194 kept and flagged "density doubtful". All 7 stations have density-only records. | `Recovery/recovery.ipynb`: `DENSITY_TRUNCATED` (cell 8), action at the end of "Count or density, by decision" (after every fill: the area comes from the MoF; placed earlier, it found no area), labels in `RECOVERY_SOURCES` |
| 2 | The station stage fills empty values of the kept record from its removed counterpart, by the rules of stage 1 (per column group, only where the filled values of the group agree; flag comments about a filled group come along). `filledFromDuplicate`: "<source> dataset <key> (same station): <columns>". A density next to a count is a fill (two groups), not a contradiction. Not filled here: `verbatimDepth`, `verbatimDate` (the publisher's own text, not from another dataset). The fill code of stage 1 is now one function for both stages. | `Deduplicate/dedup_fill.py` (`fill_groups`, `fill_values`), `Deduplicate/dedup_stations.py` (`_fill_from_links`), notebook text, README, `glossary.xlsx` |
| 8 | `LINK_LEVELS` + density + depth, biomass + depth, density, biomass. | `Deduplicate/dedup_stations.py` |
| 6 | Sheet `unmatched` in `Deduplicate/copy_pairs_manual.xlsx`: one row per removed copy with records that have no counterpart in the kept copy (`unmatched`; `unmatched_kept_nearby` = of them, with a record of the kept copy within about 5 km in the same year). Empty decision or `remove` = removed as before (no stop); `keep` = these records stay as records of their copy. "Collection Tunicata SMF" changed from "not a copy" to "copy" (user's agreement; note in the file): its 5 OBIS records are removed as unmatched. | `Deduplicate/dedup_fill.py` (`UNMATCHED_*`, `_nearby`, `read_decisions`, `update_manual`), notebook cell "Title duplicates", README |
| 9 | Cells 5-6 (gear placeholders) deleted: Recovery's `NOT_GEAR` already empties 'unknown' / 'Ukjent metode' (5,552 records at the merge, 0 after Recovery). Stage 1 prints how many values per column it cleans (spaces, empty text, -999). A pair matching >= 90 % against a curator's "not a copy" prints a warning and says so in `decision_used` (none now). OGSL records get the OGSL title (from `OGSL/dataset_info.xlsx`) after stage 1, not before: with one title the yearly keys amd2007 ... would be compared as copies. `Deduplicate/dataset_copy_links.parquet` deleted (untracked output of 2026-12-16, read by no code; now `duplicates.parquet`). | `Deduplicate/deduplicate.ipynb`, `Deduplicate/dedup_fill.py` |

**NTNU (user: "Norwegian fjords can be deep"):** the publisher is right, GBIF is wrong. Of 87 flagged records, 84 have a depth within 0.8-1.25 x
GEBCO at the publisher's (western) position, none at GBIF's; correlation of record depth with GEBCO 0.99 vs 0.65. In 60 records the depth is
deeper than the deepest GEBCO cell within 5 km of GBIF's position, so a deep fjord cannot explain it. E.g. 67.05 N 13.42 W: 930 m, GEBCO -946 m
there; at GBIF's 13.42 E -66 m, deepest within 5 km -223 m. 1,530 m vs GEBCO -1,532 m at the publisher's position.

**Finding 6 explained (user 2026-12-18: "yes" to the proposal below, done: sheet `unmatched`).** Stage 1 removes ALL records of a donor copy, also those without a matching record in the kept
copy (14,192). They are not lost without trace: each is listed in `Final/duplicates.parquet` with `confidence` "copy of the dataset, no matching
record". 12,639 of them have a record of the kept copy within about 5 km in the same year, 10,832 of the same taxon: probably the same samples,
unmatched because a value differs (position rounded or shifted, a date without the day, another count, biomass or name), because a key column is
empty, or because replicate grabs share one depth (MAREANO CB grab 9,113). 1,553 have nothing of the kept copy nearby in the same year: French
fleet 1,158 (OBIS b0a7add2 vs GBIF 96309e26, decided "copy", OG-24), MAREANO CB grab 315 (CB-19: stations only in CRITTERBASE), 80 in museum
collections, partly records whose copies GBIF moved by the negated-coordinate change (NTNU OBIS 240 unmatched; finding 5 now puts them back) and
SMF placeholder dates (OG-54). Proposal: a sheet `unmatched` in `Deduplicate/copy_pairs_manual.xlsx`, one row per donor copy with unmatched
records (count, how many have a kept record nearby), decision `remove` (default) or `keep`; `keep` would put the unmatched records back.
"Collection Tunicata SMF" should be "copy" (its 5 OBIS records are GBIF's specimens with the placeholder date 1970-01-01).

**Test of these changes** (`tests/sample_run.py`, then `run_pipeline.py --from 16` and `--from 19` in `logs/sample_run/`; compared with the
sample final of the committed code f107561). Two errors found and fixed on the way: (a) Recovery first emptied 0 densities: the action stood
in the observedindividualcount cell, before the MoF gives these records their area; moved after every fill: 222 emptied, 194 flagged. (b)
the station stage copied `verbatimDepth` "0" from the Alaska Ocean Observing System (OG-57) into 83 records with a depth of 800-1,854 m;
the station stage now fills no verbatim columns (`NOT_FILLED`: `verbatimDepth`, `verbatimDate`; the publisher's own text must not come from
another dataset). Step 20 stopped on 4 new positions (records moved back to the publisher's position: off East Greenland, Chukchi Sea, Bering
Sea); marked as water in the sample copy only. Result: stage 1 identical (fill log row for row, same 244,086 records removed); station stage
the same 2,092 records removed, 242 kept records filled (depth 73, stop position 73, gear 52, waterBody 47, ...; 1 count, 1 density); GBIF step
138 flagged records: 64 to the publisher's position, 20 removed (16 reach the final file: ANDEEP, *Hemijassa*, *Oswaldella*, sea anemones),
26 NMNH records come back (on land at GBIF's position, so the land check had removed them); 2,331 OGSL records with their title; 20
`duplicateRecords` now point to the kept record with the same density. Final file: 474,924 -> 474,934 records; no other column changed. The
sample's final checks pass. (Before the check moved to step 16.) **The real run: from step 16**; step 20 will stop on at most 27 new positions (195 records moved
to 43 positions north of the study area's edge; GEBCO has them all at sea) for the GIS check. New source errors: OG-57 (AOOS verbatimDepth "0"), OG-58 (SCAR Tanaidacea, Antarctic
expedition names on Arctic records).

**Test after moving the check to step 16 and adding sheet `unmatched`** (`tests/sample_run.py` from step 3; the same 4 positions marked as
water in the sample copy; compared with the sample final above): Recovery checked 108 records (138 at step 4: the rest are removed by the
filters), 70 to the publisher's position, 19 of them south of the study area, which the LME step removed with the records outside the LMEs.
Final file: 474,934 -> 474,929 records: only the 5 records of "Collection Tunicata SMF" (now "copy") are gone; 11 `flaggedComment` values have
the same parts in another order (the coordinate flag is now appended after the flags of steps 5-13). Nothing else changed. Sheet `unmatched`:
24 removed copies, 11,810 unmatched records, 11,500 with a kept record within about 5 km in the same year (Tunicata SMF: 0, its year 1970 is the
placeholder). The sample's final checks pass. **The real run: from step 16.**

**Real run, 2026-12-18 (from step 16 at 16:32; step 20 stopped on 28 positions, all water in the user's GIS check; from step 20 at
17:15, logs `logs/pipeline/2026-12-18_1632`, `_1715`):** 2,816,676 -> 2,816,682 records, 658 -> 653 datasets (ANDEEP, *Hemijassa*,
*Oswaldella*, sea anemones: Southern Ocean, removed at the LME step; Tunicata SMF: copy). Compared with the final file of 11:53
(`tests/compare_parquet.py`): 23 records gone, 29 new (NMNH 26, NTNU 2, UiO 1); every other difference is a change above: station fills
(individualCount 69, density 196, biomass 20, depths 491/418, sex 400, waterBody 700, ...), 222 DENSITY_TRUNCATED densities emptied, positions
(longitude 141, then gebcoDepth, LME, geomorphology), flags. The final checks pass.
**Problem found in this run (OG-59):** the land rule ("GBIF's position on land -> the publisher's") was wrong for most of its 76 records:
GBIF's position is the place itself (Reykjavik, Ilulissat, Disko Island, the White Sea Biological Station, Bering and Medny Islands,
Petropavlovsk), on land because museum coordinates are often a town or island centre; GBIF's sign follows the record's own country, and the
waterBody fields agree (NMNH "White Sea", Swedish Museum "North Atlantic Ocean"). The depth rule failed for 6 shallow records (18-90 m) where
GEBCO happened to fit the wrong position. Deep records (NTNU, Swedish Museum 1902, ...) look right. First proposal: the publisher's position
only by depth and only for records of at least 100 m (82 records back to GBIF's position; their GBIF positions are all in the land file
already). Withdrawn after the test below: shallow records are not worse.

**Test of the depth rule (user: is GEBCO good enough for it?), 2026-12-18, read-only** (script in the session scratchpad, not kept): 148,741
stations of the final file with a depth and without the negated flag (one per position, depth and dataset), GEBCO 2026 at the true position
and at the position with the longitude negated (what GBIF's change does).
- GEBCO at the true position fits the record's depth (0.8-1.25 x or within 20 m) for 55 % of stations under 20 m, 72-74 % at 20-100 m, 69 %
  at 100-200 m, 85-91 % below 200 m; median record/GEBCO ratio 1.00 from 20 m down (10-90 %: 0.70-1.49 at 50-100 m, 0.90-1.14 at 200-500 m).
  A miss makes a record "unclear" -> GBIF's position, the default.
- The rule picks the mirrored (wrong) position for 2.3 % of stations and the true one for 71 %; of its decisions 3.2 % are wrong: 4.9 %
  under 20 m, 1.1-1.7 % at 20-100 m, 9.3 % at 100-200 m, 1.0-1.9 % below 200 m. On the 112 "publisher by depth" records about 4-6 wrong
  are expected (from the rates and the 112/134 split); 6 were found. Without the rule about 100 records with a depth would keep GBIF's
  wrong position (NTNU alone 83).
- Stricter variants: ratio only (no 20 m): 3.1 % wrong; "GBIF's position must clearly not fit (land, or GEBCO twice or half the depth)":
  2.0 % wrong, but 10 % fewer decisions, 19 of the 112 records lost (deep NTNU stations, fits within 1 %), and none of the 6 wrong ones fixed.
- The land rule: GEBCO puts 4.6 % of the 234,503 positions the user checked as water on land (1,274 more than 100 m above sea level), and
  museum positions are often a town or island centre. So land is weak evidence against GBIF's position.
Done 2026-12-18 (user: "make the changes"): dropped "publisher by land" (kept "gbif by land", which agrees with the default); the depth rule as it is; a
sheet `records` in `GBIF/negated_coordinates_manual.xlsx` for per-record decisions: gbif for the 6 shallow Swedish Museum records, original
for NMNH *Ophiura sarsii* 2004 (waterBody Chukchi Sea). Then 81 records go back to GBIF's position. Rerun from step 16.
Check on the real Recovery input (scratch copy of the manual file): 81 records change, as computed; the manual file is not rewritten
when nothing changes. **Sample test** (`tests/sample_run.py`, 12 min, PASSED): 108 checked records, publisher's position for 22 (19
south, 2 depth, 1 record decision; before 70); final file 474,929 -> 474,904: the 25 NMNH *Urasterias lincki* are gone (back at GBIF's
position on the White Sea coast, which the land file marks as land, as before the check existed), 6 records back at GBIF's position
(Auburn, White Sea Biological Station; Nemertea, Bering Island), 7 flaggedComment texts changed; nothing else.
**Real run from step 16, 2026-12-18 18:11-18:48** (`logs/pipeline/2026-12-18_1811`; step 20 did not stop): Recovery 564 records, publisher's
position for 126 (106 depth, 19 dataset decision south, 1 record decision). Final file 2,816,682 -> 2,816,658 records, 653 datasets;
compared with the 17:23 file every difference is one of the 81 changed records: 26 gone (25 NMNH *Urasterias lincki*, White Sea coast,
and UiO *Calliopius*, Disko Island centre: both positions marked as land), 2 back (Swedish Museum *Scoletoma* at Reykjavik, *Spio* off
west Iceland), 37 at GBIF's position again (Swedish Museum 30, NMNH 5, Santa Barbara 1, Auburn 1); nothing else changed.

## Review of gbif_aphiaid.py (2026-12-20)

Numbers: final file of 2026-12-18. Fixed = changed in the code and tested on scratch copies; NOT in the data until a run from step 8.
The open findings were fixed later the same day, with 5 decided by the user.

| # | Finding | Records | State |
|---|---|---|---|
| 1 | GBIF matched the publisher's name only to a higher group; as phylum-only records they were removed at step 17 | 2,427 lost | fixed |
| 2 | The same, but kept with a too coarse name (*Pista*, *Eumida*, *Harmothoe*, *Scoloplos*) | 8,071 | fixed |
| 3 | Wrong species: "Thyasira gouldi" -> *T. tokunagai* 1,463; "Nucula tenuis" -> *Pronucula tenuis* 84 | 1,547 | fixed / decision in the manual file |
| 4 | Nine taxa under two accepted ids: the nomenclature file was not refreshed, the step that applies `worms_refresh_review.xlsx` does not exist | 24,706 | fixed: `Validate_nomenclature/worms_refresh_apply.py` (new); refresh of 2026-12-20 applied: 289 taxa updated, 68 with another accepted taxon, 46 without one in WoRMS left as they were. Step 10 prints a note when step 8 got newer names than the file |
| 5 | Species complexes are reduced to the genus | 6,184 | stays so (user decision 2026-12-20) |
| 6 | Rows of `gbif_missing_aphiaID_manual.xlsx` override better ids (*Latrunculia*, *Tetilla villosa*) | 640 | fixed: the two rows corrected; names decided in `publisher_names_manual.xlsx` are no longer overridden or removed (28 records stay) |
| 7 | GBIF matched a similar name of another group (Gammaridea, Lysianassoidea, Terebellida, *Paraonis*) | about 300 | mostly fixed, rest in the manual file |
| 8 | Wrong WoRMS ids of the publisher (SOURCE_ERRORS OG-60) | 151 | fixed: `Corrections/record_corrections_manual.xlsx` can now match on the name; with the homonyms (CB-20, OG-61) 414 records. 37 rows found later (CB-20, OG-61, OG-65): 35 apply, 2 keep (user 2026-12-20) |
| 9 | WoRMS ids in `taxonID` are not read | 1,799, of which 81 would change | fixed, but changes nothing in kept datasets: fix 1 had already settled them (68 records change, all in removed datasets) |
| 10 | Two species in one name | 103 | fixed: they go to `publisher_names_manual.xlsx` with the lowest shared group as suggestion; the 8 names are decided as suggested |
| 11 | Route of GBIF's name: a failed WoRMS call is cached as "no match" for 30 days | none known | fixed: failed calls are not cached, ids unknown to WoRMS are asked again after 30 days |

**The fix:** the publisher's own name is looked up in WoRMS before GBIF's accepted name; only for records without a usable publisher id, in kept
datasets, and only a WoRMS record in the same phylum. Names that WoRMS does not settle: 121 names, 2,031 records, in
`GBIF/publisher_names_manual.xlsx`; step 8 stops until they are decided.

**Expected in the next run from step 8:** about 16,500 GBIF records get another AphiaID, about 12,500 of them in the final file; up to 2,367 records
removed at step 17 may come back (estimate from the rules). Among these look at *Isurus* (shark, 75), Diplostraca (88), *Temora* (15) and
Balanomorpha / Harpacticoida of Arctic Ocean Diversity (651; maybe plankton samples). New taxa will stop step 11.

**Decisions the next run will ask for** (found with the sample run of 2026-12-20; the full data may give more). Claude's suggestions, not decided:
- Step 11, `Validate_nomenclature/validated_nomenclature_manual.xlsx`: *Nymphon nipponense* var. *kamchaticum* (379208) keep, as the other 44 *Nymphon* taxa (the file
  suggests remove, because WoRMS gives all sea spiders as parasitic); *Lebbeus vicinus vicinus* (515745) keep; *Dioctophyme renales* (1771826) remove, a parasite;
  *Ligia* (146998) remove, a shore isopod, none in the final file of 2026-12-18. The file said "parasitic" for *Ligia*, but WoRMS says only "not applicable".
  Fixed 2026-12-21 in `verdict()` of `Filters/taxon_filter_check.py` (used by steps 11 and 12): such taxa now get the reason "only 'not applicable' as
  functional group (often parasites)"; "parasitic" only when WoRMS states it. Decisions unchanged, only the text (suggestion, `problem_text`, `worms_verdict`).
- Decided 2026-12-21 (user): step 11 as suggested in the session (20 taxa: *Ligia*, *Succinea avara*, *Dioctophyme renale*, *Pollia* ("Lagena") remove; the other 16
  keep, also *Nymphon* var. and Sepioloidea). Step 12: *Neptunea denselirata* removed by a rule. Earlier text: remove, or later and ask IMR (revised 2026-12-21: a fossil species in WoRMS/MolluscaBase, described
  from late-glacial deposits; one MAREANO beam-trawl catch of 2013; SOURCE_ERRORS WO-3).
- To check by the user: the 8 names with two taxa at the end of `GBIF/publisher_names_manual.xlsx` (103 records), decided by Claude as the lowest shared group.

## Review of GBIF.ipynb (2026-12-21)

Read: `GBIF/GBIF.ipynb`, `source_columns.py`. Checked on the data: every GBIF `issue` that empties or changes a value BENTH-MARC uses, the publisher's
value in `verbatim.txt` (downloads of 2026-12-18) against GBIF's interpreted one, and what reaches the final file of 2026-12-18. Script:
scratchpad `gbif_issues.py` (not in the repo). The code itself has no errors (paired measurements, depth from depth ± depthAccuracy, meridian copies: 46).

| # | Finding | Final records | Proposal (all four decided by the user and built 2026-12-21, see below) |
|---|---|---|---|
| 1 | GBIF empties `individualCount` when it is not a whole number or written "3.0" (INDIVIDUAL_COUNT_INVALID; OG-67). Lost: Mapping of vulnerable marine species, Norway 1,796 counts; DFO Frobisher Bay 1,314 densities (so OG-45's "missing numbers" were never missing); Nematodes of the central Arctic Ocean (GBIF copy) 494 densities. Offshore reference stations and Franz Josef Land (19,600) are filled from their OBIS copies. | 3,604 | GBIF.ipynb: where GBIF flags INDIVIDUAL_COUNT_INVALID, take the publisher's value from `verbatim.txt` if it is a number ≥ 0 (not -999, not ">2", "colony"). Recovery sorts counts from densities as for every source: Frobisher goes to `density` by `SAMPLE_SIZE_DENSITY`; the Nematodes GBIF copy will stop step 16 for a count/density decision (its OBIS copy has `density`, 10 cm2). |
| 2 | Depth given only as a negative elevation: GBIF puts it in `elevation`, not `depth`, so the records have no depth. Mostly PANGAEA tables (station elevation of the event) and NHMO Invertebrate collection (717). As a check only: the values fit GEBCO (median ratio 1.02). PANGAEA (16 datasets, 2,297): the station's elevation, one value per station; fits GEBCO in 9 datasets, not in AMK54 Novaya Zemlya (313 records, 3 stations, 1.44 times GEBCO) and the Kongsfjorden meiobenthos experiment (114: -99 m, title 20 m; PG-8). NHMO (717, 33 localities): label depth ranges written as negative elevation (min -2, max 0 = 0-2 m); fits GEBCO at 56 %, as usual for museum positions. | 3,014 | min/max depth = minus the publisher's elevation (GBIF `elevation` ± `elevationAccuracy`), flagged "depth from the publisher's negative elevation". Only the publisher's value: depths are never filled from GEBCO (user 2026-12-21). |
| 3 | Minimum depth "0E-10" (zero in scientific notation, CAS): GBIF drops it, the record gets max-max (20-20 m instead of 0-20 m). | 300 | Read the publisher's minimum when it is a number in scientific notation. Small. |
| 4 | Plants matched to animal homonyms by GBIF (OG-66): Jordal, "Metzgeria furcata" (liverwort) as a snail genus, "Phyllodoce caerulea" (heath) as a polychaete genus. The only plant homonyms among the 365 names GBIF raised to a genus of the same name. | 13 | Remove the 13 records in `Corrections/record_removals_manual.xlsx` (Jordal's *Patella* and *Semibalanus* stay). |

**Built 2026-12-21 (user decisions: all four; depth from elevation also for AMK54, not for Kongsfjorden; depths never from GEBCO).** `GBIF/GBIF.ipynb`
(new cells "Values GBIF could not read" with a sources table; one pass over `verbatim.txt`), 40 rows in `Corrections/record_removals_manual.xlsx`.
Full harvest, scratch run: 40,559 counts and 459 depths from the publisher's value, 25,116 depths from a negative elevation (2,900 of them in the old final
file, none of which had a depth), 114 Kongsfjorden records left without depth; compared with the old `gbif_final.parquet` only these columns change.
Found while testing (sample run stopped at step 19, IPOE_Schnack_Polychaeta): a filled `individualCount` stops Recovery from applying the curator's
decision on `observedindividualcount` (it fills only empty counts), so IPOE's densities became counts. Fixed: records with `observedindividualcount`
in `dynamicProperties` are left to Recovery (3,452). Decimal values now reach Recovery for GBIF copies whose OBIS copy is decided, all with the same
values (checked): Nematodes of the central Arctic Ocean (row in `Recovery/count_density_manual.xlsx` as the OBIS copy: density per 10 cm2, flag),
Deep-sea Meiobenthos (GBIF key added to `NOT_COUNT_VALUES` in Recovery: percentages). New, decided by the user: PANGAEA "Global environmental change:
the Northern North Atlantic" (d57e9bb1): `SampleSize=#/m**2` = density per m2 (the `%` values are emptied by Recovery). Sample run (test decisions in the
copy for steps 11, 12) passed steps 3-23.

Checked, nothing to do: PRESUMED_NEGATED_* (Recovery, `negated_coordinates.py`); PRESUMED_SWAPPED_COORDINATE (1 record in the final file; GBIF's position, 68.25 N 39.55 E, is
the right one); RECORDED_DATE_INVALID (Date step reads the verbatim fields); DEPTH_UNLIKELY / DEPTH_NON_NUMERIC other than "0E-10" (all 695 final records have a depth);
INDIVIDUAL_COUNT_CONFLICTS_WITH_OCCURRENCE_STATUS (17 zero counts, flagged "zero count kept"); no GBIF depth above 8,109 m; -999 counts of NOAA (35,748) rightly empty.
Not checked: FOOTPRINT_WKT_INVALID (52,591, footprints are kept as text; read by merge and deduplicate).

**Real run 2026-12-21** (step 4, then 8-23; finished 17:25): 2,818,451 records, 651 datasets (2026-12-18: 2,816,658, 653). Stops, all decided by the user:
step 11 (20 taxa; *Neptunea denselirata* removed by a rule, WO-3), step 16 (three GBIF copies with `SampleSize #/m**2`: density per m2 as their OBIS
copies), step 17 (*Perigonimus yoldia-arctica* = hydroid), step 20 (21 positions = water). The three PANGAEA collections at 0 records (various sources
56973e1f, ArcOD 3c7acb16, ODP cf9db3d8) are the fossil-ostracod decision (Keep = remove, PG-6), not this run's changes.

**Arctic Ocean Diversity: plankton and sea-ice collections (2026-12-21; user decides; SOURCE_ERRORS OG-68).** The Balanomorpha (420) and Harpacticoida of
84b72ee4 come from collections coded P (`collectionCode` 2008P1 etc.); the dataset has B, P and I collections and gives no gear, `samplingProtocol` or
life stage. Content suggests P = plankton, I = sea ice: P holds *Oithona similis*, Calanoida, pelagic ostracods, siphonophores and hydromedusae, and 2008P1
(Bering/Chukchi 1985-1989) mainly decapod families, fish and barnacles, as in a larval survey; I holds ice amphipods and ice meiofauna. In the final file:
B 13,409, P 13,572 (2008P1 9,156), I 535 records. The dataset-level plankton screen kept the dataset on 2026-12-14 because no record has a life stage.
**Decided (user 2026-12-21): remove the P and I collections.** The titles of the 30 P and I collections published on their own confirm the reading
(27 zooplankton or sea-ice fauna, 3 project names; all already Keep = remove). Built: `Datasets/arcod_collections.py`, called in `All_data/merge_all.ipynb`
(step 9, after the dataset removals; user: at the merge). `institutionCode` and `collectionCode` are carried from GBIF and OBIS (`source_columns.py`,
`column_data_types.xlsx`; empty for CRITTERBASE and OGSL) and dropped in `Final/final.ipynb`; the deduplication does not use or fill them. Rule: `institutionCode` ArcOD/ArCOD and
`collectionCode` = year + P or I + number, in every dataset. Removes 34,377 records of Arctic Ocean Diversity and 1,960 of the OBIS bundle Alaska Ocean
Observing System (2007P5, 2008I1; 1,039 of these were in the final file as kept copies of Arctic Ocean Diversity records), the rest are in removed
datasets anyway.

**Run from step 4, 2026-12-21 18:11-19:03 (no stops):** 2,803,149 records, 650 datasets (17:25: 2,818,451, 651). Arctic Ocean Diversity 27,516 -> 13,409,
Alaska Ocean Observing System 9,181 -> 8,097; no P or I record left. About -115 records in eight other datasets come from the OBIS date fix of 2026-12-18
(f107561: no day of year from a month or year only), which reached the data only now (step 5 had last run 2026-12-18 04:04): with the invented days gone,
GBIF copies match their OBIS twins at the station stage, e.g. RBINS DaRWIN -61, Mysida checklist d5e4bb53 -37, Zariquiey 791a7459 -6 (out of the final
file; its OBIS copy 750650f1 stays). `Final/datasets_metadata_manual.xlsx`: rewritten with 665 rows (Zariquiey's row dropped), no curator cell lost.

## Review of taxon_filter_check.py and dataset_metadata.py (2026-12-21)

Read both scripts line by line, with `Filters/filters.ipynb`, `Filters/taxon_rules.py`, `Filters/taxonomy.py`, `Filters/harvest_exclusions.R`.
`taxon_filter_check.py` run with `--report-only --out` on a scratch folder (copies of the caches and the review file): no error, 100 review rows,
all DONE. Data: final file and manual files of the 19:03 run; the history of `Final/datasets_metadata_manual.xlsx` in git. All fixes built
the same day (user), see "Built" below the tables.

**taxon_filter_check.py.** It applies the same four lists in the same order as `filters.ipynb`, on the same accepted taxonomy, with the same
exceptions; the OBIS harvest part matches the same columns as `harvest_exclusions.R`; `acceptedAphiaID` in the data = `valid_AphiaID` of the
nomenclature file for every record.

| # | Finding | Final records | Proposal |
|---|---|---|---|
| T1 | Rules that can never match, shown only in the log sheet `rules` (column `remark`), not in the review file. Wrong rank: family *Sinolapotamon patellifer* (a species), genus Inoceramidae (a family), order Paludicellidae (a family), order Diplura (a class). Misspelt: *Oikopleura vanhoffeni* (WoRMS: *Oikopleura (Vexillaria) vanhoeffeni*, 103417). Renamed in WoRMS: *Conchoecia borealis*, *elegans*, *maxima*, *obtusata*, *Henlea dicksoni*, *Asellus (Asellus) aquaticus*, *Nucula minima* (no WoRMS record). Not in WoRMS, harmless: Ceratitida, Prolecanitida, Agoniatitida (fossil ammonoid orders). Hexapoda is "not found at this rank" in WoRMS (subphylum) but works: OBIS writes it in `class` (706 records left out at the harvest). | 0 (their taxa are removed by other rules or decisions) | Correct the five rows in `Filters/taxon_removals_manual.xlsx`; renamed rules: delete, or move to `covered` where a rule for the new name exists (*Boroecia*, *Discoconchoecia*). The check adds a row "rule cannot match" to the review file (not for harvest rules that still leave records out). |
| T2 | WoRMS answers (`Filters/taxon_filter_worms_*.csv`) never expire; only `--refresh` asks again (`dataset_metadata.py` 365 days, `gbif_aphiaid.py` 30 days). Concerns taxa without a row in `functional_groups_manual.xlsx`: the rules' taxa and the taxa excluded at the OBIS harvest. | none | Ask again after 180 days. |
| T3 | Small: `LARVAL` lacks "nauplius" (1 row in the groups file; the adult stage decides anyway); two rows for one rule in `GBIF/gbif_taxon_keys_manual.xlsx` would crash `harvest_exclusions()` (none now); the problem texts are part of the key, so renaming one orphans the decisions (as with Recovery's labels). | none | Add "nauplius"; leave the rest. |

**dataset_metadata.py.**

| # | Finding | Final records | Proposal |
|---|---|---|---|
| D1 | Rows of datasets that left the data: their automatic values are not written to the hidden sheet `automatic`, so the next run counts every filled cell as the curator's. History: at b8ef666 (2026-12-14) the IO PAN datasets, World Ocean Database 2009, NaGISA etc. had 1 curator cell each (the licence); since 7d41fc2 (when they left the data) 8-12. Now 15 such rows with 142 curator cells: 12 real (licences), 19 of the two Vedenin rows (checked = x, so theirs), about 111 frozen automatic values (url = IPT link or OBIS page, abstract, published, rightsHolder ...). Nansen Legacy JC2-2: 10 frozen, none real. | none now | If such a dataset comes back (other deduplication decision, new harvest), the frozen values would win over the APIs without the "changed since the last run" note. Fix: carry the last automatic values of these rows forward; repair `curator_cells` to the 12 licence cells + the two checked Vedenin rows. |
| D2 | Paper DOIs typed into `DOI` by the curator (5 CRITTERBASE rows: Charrier, Chikina, HLY1601 ROV and TRAWL, Vedenin 2020; open item): the script keeps them, puts the same DOI in `relatedPublicationDOI` and fetches the paper's citation as `bibliographicCitation`. No issue text says so. | none | Issue text "DOI is a publication (Crossref), not a dataset" for curator DOIs; the decision on the rows stays the user's. |
| D3 | `rightsHolderBasis` = "stated in the records" also for a value from `OGSL/dataset_info.xlsx` (1 dataset; CRITTERBASE export values would get it too). | none | "stated by the source". |
| D4 | Cache age 365 days: a rerun within a year reuses the GBIF, OBIS and DataCite answers, so a changed licence or new DOI is missed. | none | 90 days, or ask again for dataset entries older than the harvest. |

**Built 2026-12-21 (user: all fixes).**
- `taxon_filter_check.py`: problem 6 "rule cannot match" (`now` = NO MATCH; keep or remove = change the rule, later = leave it; not for harvest
  rules that still leave OBIS records out, nor for names WoRMS has as unassessed, which keep their own name); WoRMS answers asked again after 180 days;
  "nauplius" larval. Tested against the old rules file: exactly the 14 rules of T1, not Hexapoda or *Nucula minima*.
- `Filters/taxon_removals_manual.xlsx`: rank corrected (*Sinolapotamon patellifer* -> acceptedScientificName, Inoceramidae and Paludicellidae ->
  family, Diplura -> class); name updated (*Obtusoecia obtusata*, *Henlea tolli*, *Asellus (Asellus) aquaticus aquaticus*); moved to `covered`
  (three *Conchoecia*, covered by their new names' rules; *Oikopleura (Vexillaria) vanhoeffeni*, spelling corrected, by order Copelata); the three
  ammonoid orders moved to `not_removed` (why: cannot match). Sheet `remove` 250 -> 243 rules; no other cell changed (checked).
- `dataset_metadata.py`: rows of datasets that left the data keep their last automatic values; issue text for a curator DOI that is not a dataset
  DOI (the 5 CRITTERBASE rows get it); rightsHolderBasis "stated by the source" (CRITTERBASE, OGSL); cache age 90 days.
- `Final/datasets_metadata_manual.xlsx` repaired once (scratchpad script, curator cells from b8ef666): the 13 unchecked rows of datasets no longer in the
  data keep only their real curator cells (12 licences; Nansen Legacy JC2-2 none), curator cells 411 -> 301; the datasets sheet is unchanged.
- Tests: four runs of the step on scratch copies, 20 datasets left out in runs 2-3: curator cells 301 throughout, run 4 = run 1. Old code on the same
  test: 301 -> 447, run 4 differs from run 1. Sample run passed (13 min), final file IDENTICAL to the previous sample run; its metadata file (50
  datasets not in the sample) kept 301 curator cells. The real final data do not change; the next real run rewrites the issue and rightsHolderBasis
  texts of `Final/datasets.xlsx`.

Checked, nothing to do: `duplicateDatasets` is added after this step; licence parsing (CC URLs, texts, CC_BY_4_0, OGL-Canada); DOI normalization;
`auto` in a cell; checked rows; e-mail addresses stripped before caching; key check against the final file in `final.ipynb`.

## Stronger check for multiplied counts (2026-12-21, overnight; NOT committed)

The multiples screen of `Recovery/recovery.ipynb` (checks cell, part 3) missed Tuktoyaktuk (OG-42) and RSMP (OG-41). Two tests added; the old one stays.
Still report only (`Recovery/count_multiples_screen.csv`, new column `tests`; the samples of test c in the new `Recovery/count_sample_divisors.csv`).

| Test | Rule | Why |
|---|---|---|
| a multiples (old) | >= 95 % of >= 20 values are multiples of 2, 4, 5, 10, 20, 25, 50 or 100 | counts from a 1/k m2 sample given per m2 |
| b few ones (new) | < 3 % of >= 20 whole values are 1 | real counts are full of single animals: median share of 1 per dataset 44 % (265 datasets with >= 20 counts) |
| c divisor per sample (new) | in >= 25 % of >= 3 samples with >= 3 different values, all values share a divisor > 1 | the divisor can change between samples (RSMP: 6, 12, 15, 24), which test a cannot see |

Sample = `eventID`, else position + date + depth. Thresholds set on the Recovery output of 19:03 (Tuktoyaktuk's densities tested as if they were counts):
test b fires for exactly the 5 known cases (RSMP, Tuktoyaktuk, Macrobenthos Degen 1997, the two isotope tables; next lowest share of 1 is 4.6 %), test c
for RSMP, Degen, W Fram Strait 1985 and five OGSL years; video transects that repeat one value per position do not fire it (different values only).
`decided` now also counts the doubt and correction settings of the notebook (`COUNT_DATASET_DOUBTS`, `COUNT_VALUE_DOUBTS`, `COUNT_ONE_DOUBTS`,
`CB_COUNT_PER_M2`, `CB_COUNT_TIMES_10`). Tested: part 3 run alone on the Recovery output (scratchpad): 11 pairs, 5 undecided (the OGSL years below).
Sample run: see the end of this section.

**Found by the new test (user decides; data unchanged):**

| Dataset | Finding | Records | How sure |
|---|---|---|---|
| OGSL box cores (amd2011, 2014-2018) | At 16 of the 43 box cores every density is a multiple of 16 (11 cores) or 32 (5 cores): one animal = 16 or 32 per m2, i.e. 0.0625 or 0.03125 m2 sorted, not the 0.125 m2 that `OGSL/OGSL.ipynb` assumes for all cores. Their counts (density x 0.125) are then 2 or 4 times the animals found: no 1 among 25-72 records per core. Mostly the same stations: 314 (x4 in 2011, 2015, 2016), 310, 312 and 305 (x2), QMG1, QMG2, QMG4, QMGM (Queen Maud Gulf; QMG1 x4 in 2017). The other 27 cores have 1 as smallest count. Cores: `Recovery/count_sample_divisors.csv` (amd rows). | 794 of 2,138 | high that the counts are not animals; the true area is unknown (half / quarter of the core sorted, or a smaller corer) |
| W Fram Strait 1985 (OBIS 1d7b68ff, GBIF 8e6636ad) | Besides the two flagged stations (x10), four more hauls have one divisor: 80.00 N 5.78 W 370 m (all multiples of 5, mostly 25-100), 79.34 N 11.00 W, 79.65 N 10.95 W and 79.71 N 13.65 W 160-230 m (all even, 16-17 different values). Probably catches counted in a subsample and multiplied up by the author; OG-8 says the station sums match Piepenburg 1988 Table 4.1, so the paper would have the same numbers. | about 150 per copy | medium |

Options for the OGSL cores: (A) per core, the largest of 0.125 / 0.0625 / 0.03125 m2 at which all densities give whole animals and the smallest is 1 (i.e.
divide the count by 2 or 4, `areaSampled` 0.0625 or 0.03125), flagged as an assumption; (B) keep the density, empty the count of these 16 cores, flagged;
(C) keep as now and only flag them. Recommendation: B until the BIOME laboratory says which area was sorted (A is a guess on a guess; the density is in
the source and stays right either way). SOURCE_ERRORS OS-3. For W Fram Strait: flag the four hauls like the two others, after a look at Piepenburg 1988.

**User decisions 2026-12-21 (late evening), built the same night:**
- OGSL cores: C, keep counts and densities, flag the counts of the 16 cores (two comments, x2 and x4). W Fram Strait: the four hauls flagged too.
  Piepenburg 1988 (doi 10.2312/BzP_0052_1988), p. 21 and 24, confirms the reason: 20-50 % (or 5-10 %) of soft-sediment catches sieved, numbers scaled
  up to the whole catch. Both in `COUNT_VALUE_DOUBTS` (cell 8 of `Recovery/recovery.ipynb`), which now also takes eventIDs; tested on the Recovery
  output: 794 OGSL records (535 x2, 259 x4), 301 Fram Strait records (both copies). Those datasets now count as `decided` in the screen.
- RSMP depth 0 m (OG-41): the user asked whether these could be surface samples. No: box cores, infauna, the three other stations have real depths
  (AMB9801-9803), the eight with 0 are AMM9801-9808 with minimum and maximum 0 and no verbatimDepth. Still to decide (recommendation: empty and flag).
- CRITTERBASE paper DOIs: no dataset DOI found (PANGAEA search, DataCite by title and author, 2026-12-21; nearest: DataverseNO 10.18710/ogoawn,
  Zhulay 2021, CC0, trait and station tables of a later paper on HLY1601, not the same dataset). So A: `auto` in the DOI cell of the five rows of
  `Final/datasets_metadata_manual.xlsx` (the script moves Crossref DOIs to relatedPublicationDOI), curatorNote added. `url` stays the paper's link
  (datasetID needs DOI or url), so the records' datasetID is unchanged.
- 8 two-taxon names in `GBIF/publisher_names_manual.xlsx`: accepted (note "checked by user 2026-12-21: accepted").
- Old files: `Version1/Archambault_*.csv` deleted; `logs/pipeline/` cut to 2026-12-15_1629, 2026-12-17_* and the runs of 2026-12-21 (the logs of the
  current Final). The harvests and `Zenodo upload_v1/` stay until the v2 release.

**Other fixes of the same night (item 5 of MIGRATION.md "Next"; NOT committed):**
- `OGSL/OGSL.ipynb`: the download stops when it is incomplete (Content-Length), not a zip (e.g. an error page) or damaged (CRC), or lacks one of the
  three csv files, and is extracted into a temporary folder first, so nothing half-written is left. On every run the csv files are compared with
  `KNOWN_FILES` (bytes, MD5, rows of 2026-12-11): other files are used with a note, fewer rows stop the step. Tested on scratch folders with the real
  files, a shortened occurrence file, a good zip, a damaged zip and an HTML page (local file:// URLs): all as intended. The notebook run with
  papermill on scratch output paths: `ogsl_final.parquet` IDENTICAL. Not tested against the server: it answered 503 Service Unavailable all night.
- `run_pipeline.py`: `open_workbooks()` lists the pipeline's xlsx files that another program has open (Windows: opening for writing fails, nothing
  is written; elsewhere Office's lock file `~$<name>`). Checked before the run (NOT STARTED) and before every step (STOPPED before N, then
  `--from N`). Not checked: `Manuscript/`, `Version1/`, `Zenodo upload_v1/`, `Review_*`, `logs/` and the root files except `column_data_types.xlsx`.
  Tested: a file held open with Windows' share lock is found, and not after it is closed; 0.5 s for the whole repository.
- `Validate_nomenclature/validate_nomenclature.r`, `Functional_groups/functional_groups.r`: the `*_new.xlsx` (and `_new.csv`) of an earlier run are
  deleted before the look-up. Before, a run with nothing new left the old file, and `taxa_decisions.py` appended it again (harmless, as rows already
  there are skipped, but misleading; the files of 15:03 were still there after the 19:03 run). Tested on a scratch copy: both files deleted, manual
  files unchanged.
- a-b-h `Subspecies/subspecies.ipynb` (cells forma and variety): `flaggedComment` appended with "; ", not overwritten, and not twice when the cell is
  run again. Tested on a small table only (a-b-h's pipeline was not run).
- `Manuscript/draft_methods_deduplication.md`: the Methods paragraph on deduplication rewritten for the current rules, with the numbers of the run of
  2026-12-21.

**Sample run with all these changes (2026-12-21 22:21, 13 min): PASSED, final file IDENTICAL to the previous sample run** (516,876 records, 75
columns). Step 16 printed the new screen (11 pairs, 5 undecided, as in the test on the real Recovery output), step 7 "input files checked", steps
10 and 11 nothing new.

## RSMP Baseline depth 0 m (2026-12-22, user decision; NOT committed)

- User: empty the depth and flag (SOURCE_ERRORS OG-41). `Corrections/record_corrections.py`: an empty `new_value` now empties the value (comment
  "<column> corrected from 0 to empty: SOURCE_ERRORS OG-41 (curator's decision, ...)"; readme sheet updated). 32 rows in
  `Corrections/record_corrections_manual.xlsx` (stations AMM9801-9808 x OBIS/GBIF copy x minimum/maximum depth, step merge).
- Tested in memory on `All_data/merged_all.parquet`: 980 records emptied and flagged (490 per copy), AMB9801-9803 keep 377-500 m, no other value
  changed, a second pass changes nothing. Nothing fills the depth again: the OBIS MoF of the dataset has only individualCount, instrument and
  area; no verbatimDepth; GEBCO never fills. Not yet in `Final/`: needs a run from step 9.
- `workflow.xlsx` does not mention the empty `new_value` yet (edit by hand).

## Falk 1976: SampleSize is biomass (2026-12-22, user decision; NOT committed)

- Found: Recovery read the ArcOD `samplesize=` of Falk 1976 (BenthosChukchiFN762_1976_Falk5, OBIS 392bc81f, GBIF 40ee219d) as `areaSampled`
  without unit; every record's `occurrenceRemarks` says "Sample size: wet wt kg km2", confirmed by Feder et al. 2005 (doi
  10.1007/s00300-004-0683-4, `Recovery/Evidence/s00300-004-0683-4.pdf`, p. 404, Tables 2-3; SOURCE_ERRORS OG-69). No other dataset of the
  harvests has a "Sample size:" remark.
- Built (user: changes 1-3 with flaggedComments, no pipeline run yet):
  1. `Recovery/recovery.ipynb`: `SAMPLE_SIZE_BIOMASS` (settings) -> biomass g/1000 m2 (= kg/km2), stops if a record of the dataset has another
     remark; excluded from the SampleSize area (section "Sampled area"); `BIOMASS_TYPE_BY_DATASET` wet; flag "SAMPLE_SIZE_BIOMASS flag".
  2. Gear "modified Eastern otter trawl, 17 m horizontal opening" in `DATASET_GEAR_CHECKED`, flagged through the new
     `DATASET_GEAR_CHECKED_FLAGGED` (the other four checked datasets stay unflagged); row in `Gear/gear_categories_manual.xlsx` (trawl,
     epibenthic, as "otter trawl").
  3. `Date/date.ipynb`: `MANUAL_DATASET_DATES` (replaces the Falk entries of `MANUAL_DATASET_YEARS`): 1976-09-05/1976-09-16 for undated
     records, flagged (the whole survey, not the station's day; station dates would be in the paper's Appendix S1, not read).
- Not done (user: optional): `areaSampled` about 54,000 m2 per tow (17 m x mean 3.176 km, Table 4). The paper's abundance (ind/km2) is not in
  the dataset.

## Decision words (2026-12-22, user: "apply 1-4 at b level"; NOT committed)

One word per meaning in the manual files, their readme sheets, the stop messages and the file names. The convention is in
`MIGRATION.md`, "Shared data conventions". This file, the archives and old logs keep the old words (history).

| file | before | now |
|---|---|---|
| `Deduplicate/copy_pairs_manual.xlsx` (git mv) | name; pairs copy / not a copy | `Deduplicate/duplicate_pairs_manual.xlsx`; duplicate / not a duplicate (pairs 12 / 19, not_current 2) |
| `Deduplicate/station_duplicates_manual.xlsx` | undated_pairs copy / not a copy | duplicate / not a duplicate (stations already were) |
| `Filters/low_resolution_manual.xlsx` | accept / reject (decision 114 / 71, suggestion 72 / 4) | keep / remove; info column low_resolution_decision in medusa and plankton files too |
| `Datasets/datasets_GBIF_OBIS_manual.xlsx` | column `Keep` | column `decision` (in the data as datasetDecision, dropped right after the removal in merge_all; `Keep` used to travel to final.ipynb, which removed it); plankton file info column `Keep` -> `dataset_decision` |
| `GBIF/gbif_taxon_keys_manual.xlsx` | drop (= key not used, taxon NOT left out at GBIF; 9 rows in sheet retired) | skip (remove would have said the opposite) |
| `Corrections/record_corrections_manual.xlsx` | apply / anything else (2 rows keep) | apply / skip / empty, anything else stops |

Each reader stops with a "renamed on 2026-12-22" message when it meets an old word, column or file name
(`dedup_fill.py`, `dedup_stations.py`, `deduplicate.ipynb`, `low_resolution_review.py`, `dataset_decisions.py`, `gbif_taxon_keys.py`,
`GBIFharvest.R`, `record_corrections.py`). Left alone (different choices, not stays-or-goes): count / density / per reference area /
leave empty, hydroid / medusa / both, gbif / original, plankton "remove dataset" / "remove pelagic stages", table datasets "remove dataset" / "keep".
The noun "copy" (one source's version of a dataset: copy_a/copy_b, `filledFromDuplicate` "GBIF copy ...") stays; the glossary says what it means.
Backups of every changed file before the change: session scratchpad `vocab/before/` (not kept after the session).
Test: `tests/sample_run.py` 2026-12-22 16:20 passed all 23 steps (23 min); final file IDENTICAL to the sample run of 15:54 (516,763 records, 75 columns).

## Next review: where to look (updated 2026-12-20, after the review of gbif_aphiaid.py)

**Order, most important first.** None of these was read line by line yet.
1. `Filters/taxon_filter_check.py`, `Final/dataset_metadata.py`: less risk for the data. (`GBIF/GBIF.ipynb`: reviewed 2026-12-21, above.)

**The kinds of error found in the first review; look for the same ones:** numbers compared as text; a check and an action that round differently; a join key
changed on one side only (longitude 180); a dataset key listed for OBIS but not for the GBIF copy; lists in the code that bypass the manual files; records that vanish without a log or count; a
file left from an earlier run that is read as if it were new.

**Not proven by the tests:** the simplified code was compared with the old code. An error that was in both is still there.

**Changes per dataset between the run of 2026-12-15 and the scratch run, explained:**

| Dataset | Change | Cause |
|---|---|---|
| DNV Environmental Monitoring (GBIF) | +3,344 | new harvest: *Paracratis minuta* (3,308) and *Novocrania* (36), left out by the old exclusion lists |
| Swedish Museum of Natural History | -716 | positions on land (fix 2) |
| Arctic Ocean Diversity | about +554 | benthic Cyclopoida are now an exception and kept |
| Vulnerable Marine Ecosystems (OBIS) | -409 | pair with "Lophelia pertusa reefs in Norwegian seawaters" marked "copy" in `Deduplicate/station_duplicates_manual.xlsx` |
| Vannmiljø | +197 | *Novocrania* (177) and *Paracratis* (20) |
| Canadian Museum of Nature, General Invertebrates | +129 | new harvest; 112 are Cubozoa, which the rule of 2026-12-17 removes again |

About 139 records of the total could not be assigned; probably the taxa that came back with fix 1.

**How to test:** on a scratch copy of the repo, old and new code side by side, then `tests/compare_parquet.py old new`. `tests/sample_run.py` takes
about 15 minutes, but stops at step 13 until the open names are decided (in a scratch copy, use test values). Inputs that are not in git: the harvest files and
`EXTRA` in `tests/sample_run.py`.

## Open

- **OGSL download:** checked since 2026-12-21 (zip, size, rows; MD5 of the known version), not yet against the live server (503 that night).
- Not reviewed in detail: see the top of this file.

## Decided
- No automatic warning for positions that GEBCO has above sea level (2026-12-17).
- Issungnak 1981-1982 (OBIS 4b3c7211-bb96-4373-9ddf-73424e92c882, about 632 records): no exception to the coordinate limit for now, so it stays out
  (user 2026-12-17; SOURCE_ERRORS OG-40).
- E-mail addresses are replaced by "[e-mail removed]", also in the two manual dataset files and in the dataset list of step 3; the rest of the text stays.
