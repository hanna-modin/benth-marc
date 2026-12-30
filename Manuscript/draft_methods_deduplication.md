# Draft text: deduplication (for version 2 of the data paper)

Proposed replacement for the deduplication paragraph in the Methods (`Manuscript/data_paper_manuscript.ipynb`, the paragraph that starts
"CRITTERBASE, GBIF and OBIS have considerable data overlap" and ends "...that had not been identified programmatically."). The submitted text
describes the old rule (coverage first, stations on the taxon list alone, a manual audit at the end). Claude's draft of 2026-12-21, third stage 2026-12-27, numbers of the run of 2026-12-28, fourth stage 2026-12-29 with the numbers of a test on the same input (not yet in `Final/`); nothing in
the Word files or the notebook was changed.

Numbers: deduplication step of the run of 2026-12-28 (log `logs/pipeline/2026-12-28_2137/20_deduplicate.log`, `Deduplicate/duplicates.parquet`,
`Deduplicate/stations.parquet`, `Deduplicate/shared_records_log.csv`). They count every record the step removed, also duplicates of records that a later step
removes (outside the LMEs). Records on land are removed before the deduplication since this run. Recount them at the release; a later decision in `Deduplicate/station_duplicates_manual.xlsx` or
`Deduplicate/shared_records_manual.xlsx` changes them.
The first sentence of the old paragraph about the eMoF files is replaced by the text in `draft_counts_density_biomass.md`; the draft below starts after it.

## Methods: replaces the deduplication paragraph

CRITTERBASE, GBIF and OBIS overlap considerably, and different copies of the same record often carry different amounts of associated
information, such as abundance, biomass and gear. Duplicates were removed in four stages (1,584,567 records in total), and every removed record is documented.

The first stage targeted copies of whole datasets. Two datasets were treated as candidate copies when they shared a dataset title or a
record-level datasetName, or when they had been paired manually because they were published under different names (e.g. the OBIS and GBIF
versions of the MAREANO data). Each candidate pair was matched record by record, by occurrenceID where both datasets used the same one and
otherwise by taxon, date, position, depth and quantities. Where one copy had a row per grab and the other one row per station (six copies of
the Barents and Pechora Seas data of Andrade et al. 2017, https://doi.org/10.1594/PANGAEA.877932), records were matched by taxon at the
best-fitting station, and no values were filled. A pair was considered a copy when at least 90% of the records of the smaller dataset
had a match in the larger one. Pairs below this threshold (32 in this version) were decided manually, except pairs that shared only a
datasetName and matched less than 5%, which were treated as unrelated. Copies were then joined into groups (200). In each group the copy
with the most records was kept, unless a curator chose another copy because it carried more information (two groups). A copy under a
non-commercial licence was kept only when no other copy had a freer licence; the same applied to stations and single records in the next
stages. Values from datasets under a non-commercial licence were never filled into records under a freer licence. Before the other copies
were removed (1,432,689 records), their values were used to fill empty fields of the matching kept records where the values agreed
(131,013 records; column filledFromDuplicate).

The second stage targeted single stations that were published in more than one dataset. A station was defined as a unique combination of
position (four decimals), year and day of the year. Stations in datasets with different titles were candidate duplicates when they had the
same complete list of accepted taxa. Because a missing year or day was treated as matching a missing year or day, stations without a date
were compared on position and taxa alone. Three safeguards limit the removal of separate samples. First, records were paired one to one,
so only records with their own counterpart of the same taxon at the kept station were removed. Second, stations whose counts, densities,
biomass or depths contradicted those of the kept station were removed only after manual review (87 stations, all judged to be
duplicates). Third, single-taxon stations without a year were removed only when the two datasets shared at least ten better-supported duplicate
stations (three or more taxa, or two or more taxa and a full date), or when a curator had confirmed that the two datasets were copies
(39 pairs of datasets; one station retained). From each group, the station with the most records was kept. Ties were broken by the share of records with sampled
area, sampled volume, trawling distance, biomass, gear, depth, number of individuals and density, and finally by dataset title. Empty values of
kept records were filled from their removed counterparts, as in the first stage, but the publisher's verbatim depth and date were never
filled. In total, 7,224 stations (19,323 records) were removed. Of these, 4,293 (11,314 records) had no year, and 2,294 of those held a
single taxon.

The third stage targeted single records shared by datasets that are neither copies of each other nor share complete stations, such as
compilations, museum collections and survey databases. The data left after the second stage were searched for pairs of datasets with
different titles that had many records of the same accepted taxon, position and date in common (at least ten, or five if these made up 20% of
the smaller dataset). Of the 346 pairs found, 92 were treated as overlapping, because their catalogue numbers (at least 80% of those
compared) or their counts, densities or biomass (at least 85%) were equal, or for another reason documented for the pair. Within these
pairs, records were matched one to one by occurrenceID, by catalogue number, or by taxon, year, position and day, provided that depth, counts,
densities and biomass did not contradict each other. The record of the larger dataset was kept, unless a curator chose the other
one, and its empty values were filled from its counterpart. In total, 42,696 records were removed: 22,701 with an equal count, density or
biomass, 15,333 with the same catalogue number, 898 with the same occurrenceID, and 3,764 without a value to compare. The other 254 pairs
were left unchanged, so some duplicates remain: 62 of these pairs probably overlap (about 34,000 records).

The fourth stage targeted samples that a single dataset contained more than once, which comparisons between datasets cannot detect. Two sampling
events of one dataset were candidates when they had the same position and date, both had at least five taxa with a count, density or biomass, and at
least 90% of their rows (taxon, count, density and biomass) were equal. Events with no values other than counts of one, which may only indicate
presence, needed at least 20 taxa. In datasets with such events, events with three or four taxa were also included when all rows were equal.
Candidates were found in three datasets and all were judged to be repeated. One event of each set was kept and 2,025 events (89,859 records) were
removed. Of these, 1,626 (67,106 records) were in the Environmental Monitoring database (MOD) of DNV, mostly a survey from 2021 that had been
published twice with the same field, station and grab numbers. Another 397 (22,548 records) were van Veen grabs taken in the Chukchi Sea in
2008–2010, for which the source repeats the same values for each of the replicate grabs at a station. These values appear to be station means, because
they correspond to whole numbers of individuals in the combined area of the three 0.1 m2 grabs taken per station (Blanchard et al., 2013); the
grab that was kept is flagged accordingly. The remaining two events (205 records) were identical species lists registered under two station numbers
in the Norwegian database Vannmiljø.

Each kept record lists the records removed in its place (column duplicateRecords). A separate table gives, for every removed record, the
record kept in its place, the stage, the fields it was matched on and the basis of the match (e.g. "same occurrence ID", "same station,
date and taxa", "same station and taxa, no date" or "same record: catalogue number"), so users can review or reverse these decisions.

## Notes for the user

- Name of the separate table in the Zenodo upload: in the repository it is `Final/duplicates.parquet`. Add the file name used on Zenodo.
- The reviewer reply on undated stations (Claude memory note of 2026-12-15) used the numbers of 2026-12-15: 3,908 undated stations removed
  (11,114 records, 1,862 with a single taxon) and 498 retained. The run of 2026-12-28 gives 4,293 (11,314 records, 2,294 with a single
  taxon) and 1 single-taxon station retained: you have since decided the 87 contradicting stations and the 39 pairs of undated stations, all as
  duplicate. Update the reply to these numbers, or to the release numbers.
- "MAREANO" as the example of manually paired copies: these are the pairs in sheet `extra_pairs` of `Deduplicate/duplicate_pairs_manual.xlsx`.
  Check that the example still holds at the release.
- The tie-break by dataset title is arbitrary. It decided 5,290 of the 7,224 removed stations. It only decides which dataset is credited for
  the kept records, because both stations have the same taxa and records with the same kinds of values. Say so in the paper only if a
  reviewer asks.
- Third stage: pair 37 (Archambault Cusson / OBIS 8dbd0669, same data) was decided duplicate on 2026-12-29, pairs 190 and 354 (new, GBIF 31c8db7d) on 2026-12-30: 95 of 347 pairs, 252 open. The numbers in the text are still those of 92 pairs: recount after the run.
- Fourth stage: no publisher was asked. Vannmiljø is the least certain case (all counts are 1; stations 102285 / 102916 and 116231 / 116353 can be looked up). New reference:
  Blanchard, A. L., Parris, C. L., Knowlton, A. L., & Wade, N. R. (2013), Continental Shelf Research 67, 52-66, https://doi.org/10.1016/j.csr.2013.04.021. It gives three replicate
  grabs per station but does not say that the published data are means.
- Third stage: no publisher was asked whether two datasets overlap; the evidence is per pair in `Deduplicate/shared_records_manual.xlsx`. The step does
  not search for new pairs: repeat the search of 2026-12-27 after a new harvest. The number for the 62 undecided pairs (34,407 records, about 1.2 % of
  the database) is an estimate from that search.
