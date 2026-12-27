# Draft text: deduplication (for version 2 of the data paper)

Proposed replacement for the deduplication paragraph in the Methods (`Manuscript/data_paper_manuscript.ipynb`, the paragraph that starts
"CRITTERBASE, GBIF and OBIS have considerable data overlap" and ends "...that had not been identified programmatically."). The submitted text
describes the old rule (coverage first, stations on the taxon list alone, a manual audit at the end). Claude's draft of 2026-12-21, third stage and new numbers 2026-12-27; nothing in
the Word files or the notebook was changed.

Numbers: deduplication step of the run of 2026-12-27 (log `logs/pipeline/2026-12-27_1602/19_deduplicate.log`, `Deduplicate/duplicates.parquet`,
`Deduplicate/stations.parquet`, `Deduplicate/shared_records_log.csv`). They count every record the step removed, also duplicates of records that later steps
remove (outside the LMEs, on land). Since then the positions on land are removed before the deduplication, so its numbers will be about
2,500 records lower after the next run. Recount them at the release; a later decision in `Deduplicate/station_duplicates_manual.xlsx` or
`Deduplicate/shared_records_manual.xlsx` changes them.
The first sentence of the old paragraph about the eMoF files is replaced by the text in `draft_counts_density_biomass.md`; the draft below starts after it.

## Methods: replaces the deduplication paragraph

CRITTERBASE, GBIF and OBIS overlap considerably, and different copies of the same record often carry different amounts of associated
information, such as abundance, biomass and gear. Duplicates were removed in three stages (1,497,207 records in total), and every removed record is documented.

The first stage targeted copies of whole datasets. Two datasets were treated as candidate copies when they shared a dataset title or a
record-level datasetName, or when they had been paired manually because they were published under different names (e.g. the OBIS and GBIF
versions of the MAREANO data). Each candidate pair was matched record by record, by occurrenceID where both datasets used the same one and
otherwise by taxon, date, position, depth and quantities. A pair was considered a copy when at least 90% of the records of the smaller dataset
had a match in the larger one. Pairs below this threshold (32 in this version) were decided manually, except pairs that shared only a
datasetName and matched less than 5%, which were treated as unrelated. Copies were then joined into groups (200). In each group the copy
with the most records was kept, unless a curator chose another copy because it carried more information (two groups). Before the other copies
were removed (1,434,491 records), their values were used to fill empty fields of the matching kept records where the values agreed
(132,317 records; column filledFromDuplicate).

The second stage targeted single stations that were published in more than one dataset. A station was defined as a unique combination of
position (four decimals), year and day of the year. Stations in datasets with different titles were candidate duplicates when they had the
same complete list of accepted taxa. Because a missing year or day was treated as matching a missing year or day, stations without a date
were compared on position and taxa alone. Three safeguards limit the removal of separate samples. First, records were paired one to one,
so only records with their own counterpart of the same taxon at the kept station were removed. Second, stations whose counts, densities,
biomass or depths contradicted those of the kept station were removed only after manual review (88 stations, all judged to be
duplicates). Third, single-taxon stations without a year were removed only when the two datasets shared at least ten better-supported duplicate
stations (three or more taxa, or two or more taxa and a full date), or when a curator had confirmed that the two datasets were copies
(39 pairs of datasets; one station retained). From each group, the station with the most records was kept. Ties were broken by the share of records with sampled
area, sampled volume, trawling distance, biomass, gear, depth, number of individuals and density, and finally by dataset title. Empty values of
kept records were filled from their removed counterparts, as in the first stage, but the publisher's verbatim depth and date were never
filled. In total, 7,418 stations (19,889 records) were removed. Of these, 4,429 (11,756 records) had no year, and 2,367 of those held a
single taxon.

The third stage targeted single records shared by datasets that are neither copies of each other nor share complete stations, such as
compilations, museum collections and survey databases. The data left after the second stage were searched for pairs of datasets with
different titles that had many records of the same accepted taxon, position and date in common (at least ten, or five if these made up 20% of
the smaller dataset). Of the 346 pairs found, 92 were treated as overlapping, because their catalogue numbers (at least 80% of those
compared) or their counts, densities or biomass (at least 85%) were equal, or for another reason documented for the pair. Within these
pairs, records were matched one to one by occurrenceID, by catalogue number, or by taxon, year, position and day, provided that depth, counts,
densities and biomass did not contradict each other. The record of the larger dataset was kept, unless a curator chose the other
one, and its empty values were filled from its counterpart. In total, 42,827 records were removed: 22,701 with an equal count, density or
biomass, 15,464 with the same catalogue number, 898 with the same occurrenceID, and 3,764 without a value to compare. The other 254 pairs
were left unchanged, so some duplicates remain: 62 of these pairs probably overlap (about 34,000 records).

Each kept record lists the records removed in its place (column duplicateRecords). A separate table gives, for every removed record, the
record kept in its place, the stage, the fields it was matched on and the basis of the match (e.g. "same occurrence ID", "same station,
date and taxa", "same station and taxa, no date" or "same record: catalogue number"), so users can review or reverse these decisions.

## Notes for the user

- Name of the separate table in the Zenodo upload: in the repository it is `Final/duplicates.parquet`. Add the file name used on Zenodo.
- The reviewer reply on undated stations (Claude memory note of 2026-12-15) used the numbers of 2026-12-15: 3,908 undated stations removed
  (11,114 records, 1,862 with a single taxon) and 498 retained. The run of 2026-12-27 gives 4,429 (11,756 records, 2,367 with a single
  taxon) and 1 single-taxon station retained: you have since decided the 88 contradicting stations and the 39 pairs of undated stations, all as
  duplicate. Update the reply to these numbers, or to the release numbers.
- "MAREANO" as the example of manually paired copies: these are the pairs in sheet `extra_pairs` of `Deduplicate/duplicate_pairs_manual.xlsx`.
  Check that the example still holds at the release.
- The tie-break by dataset title is arbitrary. It decided 5,458 of the 7,418 removed stations. It only decides which dataset is credited for
  the kept records, because both stations have the same taxa and records with the same kinds of values. Say so in the paper only if a
  reviewer asks.
- Third stage: no publisher was asked whether two datasets overlap; the evidence is per pair in `Deduplicate/shared_records_manual.xlsx`. The step does
  not search for new pairs: repeat the search of 2026-12-27 after a new harvest. The number for the 62 undecided pairs (34,407 records, about 1.2 % of
  the database) is an estimate from that search.
