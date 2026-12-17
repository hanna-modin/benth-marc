# Troubleshooting: pipeline review of 2026-12-17

Findings of a review of all 23 steps: what was wrong, how it was found, what is fixed and what is open. Numbers are from the
harvest of 2026-12-17 and the final file of 2026-12-15 (2,792,551 records).

**Not reviewed in detail:** `Deduplicate/dedup_fill.py`, `Deduplicate/dedup_stations.py`, `GBIF/gbif_aphiaid.py`, `Final/dataset_metadata.py`,
`Filters/taxon_filter_check.py`. Recovery was reviewed on 2026-12-17 (section "Review of Recovery"). Review deduplication next.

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

## Next review: where to look (updated 2026-12-17, after the review of Recovery)

**Order, most important first.** None of these was read line by line yet.
1. `Deduplicate/deduplicate.ipynb`, `dedup_fill.py`, `dedup_stations.py` (16 min): removes 1.45 million records. A mistake here loses data or keeps doubles.
2. `GBIF/gbif_aphiaid.py`: gives GBIF records their taxon.
3. `Filters/taxon_filter_check.py`, `Final/dataset_metadata.py`: less risk for the data.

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

- **OGSL download:** not checked with a checksum (the Geo and LME downloads are).
- **Notes "matches no record"** in `Filters/taxon_removals_manual.xlsx`, sheet `not_removed`: wrong for 4 of the 5 taxa. Records at the merge now:
  *Paracratis minuta* 7,095, *Oligobrachia haakonmosbiensis* 41, Canuelloida 25, Misophrioida 16, Platycopioida 0.
- Not reviewed in detail: see the top of this file.

## Decided
- No automatic warning for positions that GEBCO has above sea level (2026-12-17).
- Issungnak 1981-1982 (OBIS 4b3c7211-bb96-4373-9ddf-73424e92c882, about 632 records): no exception to the coordinate limit for now, so it stays out
  (user 2026-12-17; SOURCE_ERRORS OG-40).
- E-mail addresses are replaced by "[e-mail removed]", also in the two manual dataset files and in the dataset list of step 3; the rest of the text stays.
