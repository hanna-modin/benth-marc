# Draft text: deduplication (for version 2 of the data paper)

The text itself is now part of the full draft of the Methods, `draft_methods_full.md` ("Deduplication"), with the numbers of the run of 2027-01-01, 22:02. It replaces the paragraph of `data_paper_manuscript.ipynb` that starts
"CRITTERBASE, GBIF and OBIS have considerable data overlap" and ends "...that had not been identified programmatically.". Older versions of the text: git history of this file. Here are only the notes that belong to it.

## Notes for the user

- Name of the separate table in the Zenodo upload: in the repository it is `Final/duplicates.parquet`. Add the file name used on Zenodo.
- The reviewer reply on undated stations (Claude memory note of 2026-12-15) used the numbers of 2026-12-15: 3,908 undated stations removed
  (11,114 records, 1,862 with a single taxon) and 498 retained. The run of 2027-01-01 gives 4,243 (11,170 records, 2,269 with a single
  taxon) and 1 single-taxon station retained: you have since decided the contradicting stations (86 in this run) and the 39 pairs of undated stations, all as
  duplicate. Update the reply to these numbers, or to the release numbers.
- "MAREANO" as the example of manually paired copies: these are the pairs in sheet `extra_pairs` of `Deduplicate/duplicate_pairs_manual.xlsx`.
  Check that the example still holds at the release.
- The tie-break by dataset title is arbitrary. It decided 5,233 of the 7,172 removed stations. It only decides which dataset is credited for
  the kept records, because both stations have the same taxa and records with the same kinds of values. Say so in the paper only if a
  reviewer asks.
- Third stage: 255 of the 354 pairs are decided duplicate, 75 not a duplicate, 24 have no matching records left and no decision. The bundle "PANGAEA - Data from marine animal ecology @ AWI" still has about 100 records that are
  also in ArcOD 2009B2 or Arctic Ocean Diversity (`RELEASE.md`, question 21).
- Fourth stage: no publisher was asked. Vannmiljø is the least certain case (all counts are 1; stations 102285 / 102916 and 116231 / 116353 can be looked up). New reference:
  Blanchard, A. L., Parris, C. L., Knowlton, A. L., & Wade, N. R. (2013), Continental Shelf Research 67, 52-66, https://doi.org/10.1016/j.csr.2013.04.021. It gives three replicate
  grabs per station but does not say that the published data are means.
- Third stage: no publisher was asked whether two datasets overlap; the evidence is per pair in `Deduplicate/shared_records_manual.xlsx`. The step does
  not search for new pairs: repeat the search of 2026-12-27 after a new harvest.
