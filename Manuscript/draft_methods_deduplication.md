# Draft text: deduplication (for version 2 of the data paper)

Proposed replacement for the deduplication paragraph in the Methods (`Manuscript/data_paper_manuscript.ipynb`, the paragraph that starts
"CRITTERBASE, GBIF and OBIS have considerable data overlap" and ends "...that had not been identified programmatically."). The submitted text
describes the old rule (coverage first, stations on the taxon list alone, a manual audit at the end). Claude's draft of 2026-12-21; nothing in
the Word files or the notebook was changed.

Numbers: deduplication step of the real run of 2026-12-21 (log `logs/pipeline/2026-12-21_1811/19_deduplicate.log`, `Deduplicate/stations.parquet`).
Recount them in `manuscript_figures.ipynb` at the release; a later decision in `Deduplicate/station_duplicates_manual.xlsx` changes the station numbers.
The first sentence of the old paragraph about the eMoF files is replaced by the text in `draft_counts_density_biomass.md`; the draft below starts after it.

## Methods: replaces the deduplication paragraph

CRITTERBASE, GBIF and OBIS overlap considerably, and different copies of the same record often carry different amounts of associated
information, such as abundance, biomass and gear. Duplicates were removed in two stages, and every removed record is documented.

The first stage targeted copies of whole datasets. Two datasets were treated as candidate copies when they shared a dataset title or a
record-level datasetName, or when they had been paired manually because they were published under different names (e.g. the OBIS and GBIF
versions of the MAREANO data). Each candidate pair was matched record by record, by occurrenceID where both datasets used the same one and
otherwise by taxon, date, position, depth and quantities. A pair was considered a copy when at least 90% of the records of the smaller dataset
had a match in the larger one. Pairs below this threshold (31 in this version) were decided manually, except pairs that shared only a
datasetName and matched less than 5%, which were treated as unrelated. Copies were then joined into groups (199). In each group the copy
with the most records was kept, unless a curator chose another copy because it carried more information (one group). Before the other copies
were removed (1,431,623 records), their values were used to fill empty fields of the matching kept records where the values agreed
(130,731 records; column filledFromDuplicate).

The second stage targeted single stations that were published in more than one dataset. A station was defined as a unique combination of
position (four decimals), year and day of the year. Stations in datasets with different titles were candidate duplicates when they had the
same complete list of accepted taxa. Because a missing year or day was treated as matching a missing year or day, stations without a date
were compared on position and taxa alone. Three safeguards limit the removal of separate samples. First, records were paired one to one,
so only records with their own counterpart of the same taxon at the kept station were removed. Second, stations whose counts, densities,
biomass or depths contradicted those of the kept station were retained unless manual review showed them to be duplicates (88 stations
retained). Third, single-taxon stations without a year were removed only when the two datasets shared at least ten better-supported duplicate
stations (three or more taxa, or two or more taxa and a full date), or when a curator had confirmed that the two datasets were copies
(85 stations retained). From each group, the station with the most records was kept. Ties were broken by the share of records with sampled
area, sampled volume, trawling distance, biomass, gear, depth, number of individuals and density, and finally by dataset title. Empty values of
kept records were filled from their removed counterparts, as in the first stage, but the publisher's verbatim depth and date were never
filled. In total, 7,242 stations (19,592 records) were removed. Of these, 4,342 (11,665 records) had no year, and 2,280 of those held a
single taxon.

Each kept record lists the records removed in its place (column duplicateRecords). A separate table gives, for every removed record, the
record kept in its place, the stage, the fields it was matched on and the basis of the match (e.g. "same occurrence ID", "same station,
date and taxa" or "same station and taxa, no date"), so users can review or reverse these decisions.

## Notes for the user

- Name of the separate table in the Zenodo upload: in the repository it is `Final/duplicates.parquet`. Add the file name used on Zenodo.
- The reviewer reply on undated stations (Claude memory note of 2026-12-15) used the numbers of 2026-12-15: 3,908 undated stations removed
  (11,114 records, 1,862 with a single taxon) and 498 retained. The run of 2026-12-21 gives 4,342 (11,665 records, 2,280 with a single
  taxon), and 85 single-taxon stations and 88 contradicting stations retained. Update the reply to these numbers, or to the release numbers.
- "MAREANO" as the example of manually paired copies: these are the pairs in sheet `extra_pairs` of `Deduplicate/duplicate_pairs_manual.xlsx`.
  Check that the example still holds at the release.
- The tie-break by dataset title is arbitrary. It decided 5,458 of the 7,242 removed stations. It only decides which dataset is credited for
  the kept records, because both stations have the same taxa and records with the same kinds of values. Say so in the paper only if a
  reviewer asks.
