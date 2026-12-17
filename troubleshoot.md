# Troubleshooting: pipeline review of 2026-12-17

Findings of a review of all 23 steps: what was wrong, how it was found, what is fixed and what is open. Numbers are from the
harvest of 2026-12-17 and the final file of 2026-12-15 (2,792,551 records).

**Not reviewed in detail:** `Recovery/recovery.ipynb` (only outlined), `Deduplicate/dedup_fill.py`, `Deduplicate/dedup_stations.py`,
`GBIF/gbif_aphiaid.py`, `Final/dataset_metadata.py`, `Filters/taxon_filter_check.py`. Review Recovery and deduplication next.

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

## Open

- **Issungnak 1981-1982** (macrobenthos, OBIS 4b3c7211-bb96-4373-9ddf-73424e92c882, about 632 records) is left out at the harvest because its
  `coordinatePrecision` is 0.16 degrees, although the position is given to 0.01 degrees. Probably an error in the source (SOURCE_ERRORS OG-40). Make an
  exception?
- **E-mail addresses in your own files**, not changed: `Datasets/datasets_GBIF_OBIS_manual.xlsx` (1 abstract, 1 citation) and
  `Final/datasets_metadata_manual.xlsx` (4 abstracts).
- **OGSL download:** not checked with a checksum (the Geo and LME downloads are).
- **Notes "matches no record"** in `Filters/taxon_removals_manual.xlsx`, sheet `not_removed`: wrong for 4 of the 5 taxa. Records at the merge now:
  *Paracratis minuta* 7,095, *Oligobrachia haakonmosbiensis* 41, Canuelloida 25, Misophrioida 16, Platycopioida 0.
- Not reviewed in detail: see the top of this file.

## Decided
- No automatic warning for positions that GEBCO has above sea level (2026-12-17).
