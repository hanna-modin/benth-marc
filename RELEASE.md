# Release of BENTH-MARC version 2: is it ready, and what remains

Written 2026-12-30, renewed 2027-01-02 after the run of 07:38 (from step 20) and the CC BY version built with it. Keep it current: delete what is done, add what is new. State, decisions in force and pitfalls: `MIGRATION.md`. Evidence: `MIGRATION_ARCHIVE.md` (last sections), errors in the
sources: `SOURCE_ERRORS.md`.

## Judgement (2027-01-02): both data files are ready, the release is not

Every answer given so far is in the data, and no check found an error that makes a file unusable. What stands in the way:

1. **Code licence (blocks, waits for UiT)**: GPL v3 or later instead of MIT since 2027-01-02 (`LICENSE`, `NOTICE`, `README.md`, `CITATION.cff`), copyright line as agreed with UiT. Still to come: UiT's OK on the attribution term in `NOTICE` (GPL section 7(b)). Only `run_pipeline.py` points to `LICENSE` and `NOTICE` at its top, not every script and notebook (user 2027-01-02). Bodil Bluhm and Jannik Schnier agreed to be authors of the software citation and to CC BY 4.0 for the tables.
2. **The manuscript describes version 1.** `Manuscript/draft_methods_full.md` is a full draft of the Methods for version 2, with the numbers of this run, to compare with the manuscript. Results, usage notes and captions are still to be updated.

Order: manuscript; release steps (last section). A change to the data after this means a new run from the step concerned and the CC BY version again.

Weak points that do not block, but that a reviewer or user may ask about:

- **Duplicates left between datasets.** All pairs in `Deduplicate/shared_records_manual.xlsx` are decided except 24 that have no matching records left. The fourth stage cannot see a sample that one dataset holds twice with fewer than five taxa.
- **Rules without a source.** 68 of the 268 rules in `Filters/taxon_removals_manual.xlsx` (sheet `remove`) and 42 rows of sheet `covered` still say "general knowledge; not checked". The 26 parasite rules are checked now. The others are mostly freshwater and land animals, fossils and plankton: WoRMS confirms
  30 of the 68, 31 cannot be tested or have no information there, 2 have another reason in WoRMS, and 5 contradict it (Limnodrilus, Varichaetadrilus, Zoea, Alciopini, *Japetella diaphana*; decided before in `Filters/taxon_filter_manual.xlsx`). Table: `Filters/logs/taxon_filter_check.xlsx`, sheet `rules`.
- **Source values are not verified**, beyond what `SOURCE_ERRORS.md` lists. CRITTERBASE and OGSL records were not compared with their portals. Most errors are not reported to the data holders.
- **Uneven data**: see "What a user of the data should be told".

## What was checked (final file of 2027-01-02, 08:07: 2,592,994 records, 635 datasets, 77 columns)

- Compared with the run of 2027-01-01, 22:02 (2,593,096 records): exactly the 102 double records of question 21 are gone, 5 densities filled, nothing else changed. That run against the file of 2026-12-31 (2,605,162): every difference explained (archive, "Misplaced rows of Deubel 2000, the run of 2027-01-01, 22:02").
- `benthmarcID` unique; position, taxon, phylum, licence, citation and LME in every record; no negative values; minimum depth never below the maximum; no date after the harvest; `year` agrees with `eventDate`; every flag has a comment and a category, no comment without a flag; no density without a unit that is not flagged.
- Dataset table, records and LME csv files agree. No record under a freer licence is filled from a non-commercial dataset. No contradicting densities were joined; 131 duplicate pairs have different counts, left on purpose.
- Every decision in the manual files is still there, none is open. Sample run passed on 2027-01-01 (no code changed since).
- Three counts with decimals (LACM Echinoderms) are kept and flagged by decision. 1 January without a time: 642 records flagged, 1,602 of Vannmiljø not (OG-107).
- CC BY version: no non-commercial record, no free record missing (2,519,288 records in both versions, 2,089 only in the CC BY version); same checks as above passed.
- Identical rows inside a dataset are samples of their own where there is an `eventID` (MOD of DNV, Vannmiljø). In museum collections without one (e.g. NTNU 24,387 records) it cannot be decided.
- Checked on the file of 2026-12-30, not repeated: 301 random GBIF and OBIS records (and 250 of the file before it) against the GBIF and OBIS APIs, every difference explained; one-word names whose genus changed against WoRMS (338 names: OG-99, OG-100, OG-101).

What a user of the data should be told (usage notes, Technical validation):

- 60 % of the records come from two Norwegian monitoring databases: Vannmiljø (823,497) and MOD of DNV (732,497). Record density is not effort across the Arctic.
- All counts of Vannmiljø are 1 and probably mean "present"; it has no depths. 43.3 % of all records have no depth.
- 37.9 % of the records can be standardized per area (11.0 % before the DNV grab area was filled). That area is derived: 0.5 m2 per station / five grabs.

## Questions for the user

Numbers stay the same. Answered and in the data: 2-21 (archive, "Answers of 2026-12-31", "Answers to questions 6, 8, 9, 13-16", "Questions 1, 10, 11 and 12 looked into", "Night of 2026-12-31", "Questions 17-20 and the run of 22:56", "Question 21 and the run of 2027-01-02, 07:38").

1. **Note on version 1 at Zenodo** (user 2026-12-31: yes; waits for the user, who has to paste it). Of the 16,422 kelp records (listed as the snail *Thala*) 14,042 lie in the Aleutian Islands LME: 15 % of its records and 87 % of its molluscs in version 1, which has 824 downloads. Second point for the same note:
   `README.txt` in the record still says CC BY 4.0, the Zenodo page says CC BY-NC 4.0 (since 2026-12-12). Text to paste: archive, "Questions 1, 10, 11 and 12 looked into". The DOI stays.

## To build or fix (Claude, after the answers)

- Five accepted names with two AphiaIDs: Chromadorina, Limatula subauriculata, Odontophora, Pseudotanais forcipatus, Sosane wireni. Homonyms or one taxon twice in WoRMS: look up each.
- One new search for duplicate datasets after the next harvest (step 20 does not search for pairs itself). No new harvest before the release of version 2 (user 2026-12-31).

## Manuscript

- Text `Manuscript/data_paper_manuscript.ipynb`, numbers `Manuscript/manuscript_figures.ipynb` (run it first after every run), number of source errors live from `SOURCE_ERRORS.md`, changes for the editor `Manuscript/manuscript_change_log.xlsx`.
  `BENTH-MARC_original_version.docx`: never edit.
- Drafts that wait to be put in, all with the numbers of the run of 2027-01-02, 07:38: `Manuscript/draft_methods_full.md` (whole Methods; replaces the Methods parts of the next two; part 2 lists every difference from the manuscript and what to decide), `draft_methods_deduplication.md` (notes),
  `draft_counts_density_biomass.md` (results and usage notes), `draft_reply_taxon_filter_rates.md` (reply, Technical validation; change log row 74).
- Usage notes on `flaggedComment` + `flagCategories` (row 72), on `filledFromDocumentation`, and on the three points under "What a user of the data should be told".
- Flowchart caption: add "Numbers in the lower right corners (n) are the records obtained from each source or left after each step; boxes without a number do not remove records."
- Flowchart: box "Remove duplicates" has the licence rule and the fourth stage, numbers of this run. Draw it again after every run (`python Manuscript/pipeline_flowchart.py`).
- "Data records" and "Data availability": two versions, two licences, new column count.
- OGSL: now the public Darwin Core export, box cores, assumed 0.125 m2, doi 10.26071/805a32b6-347b-49e0.
- Funding: the section has project and grant number, but not yet "Funded by the European Union" and the disclaimer (grant agreement, Article 17.3; text in the README, section Funding).

## Waiting for others (does not block the release unless marked)

- PAME (pame@pame.is): permission and citation for the LME boundaries. They are not redistributed; the LME names in the data come from them.
- IMR: wet weight of the MAREANO RP-sledge (`biomassType` stays empty, OG-46); the missing king crab weights (OG-4). Syomin / Dannheim / Piepenburg: tube area of the multicorer.
- ICES: the lost dates of the Vulnerable Marine Ecosystems (OG-102). BIOICE, ICES, RBINS, IMR: `troubleshoot.md`, "Review of Recovery".
- White Sea Branch of ZMMU (GBIF f49dd893): 232 records of marine animals at six positions near 66.32 N, 33.1 E lie 3-7 km inland and were removed by the land rule: typing error in the latitude?
- Report `SOURCE_ERRORS.md` to the data holders (most entries: not reported).

## Can wait until after the release

- Biomass zeros of Benthos Chukchi Sea Blanchard (CRITTERBASE, kept as "below precision"): compare with the original data (CB-12).
- OGSL download: the new code was tested with local zips only (server error 503 on 2026-12-21).
- New exports: OGSL may add the box cores of CRITTERBASE Archambault Beaufort 2009-2011 (check duplicates); CRITTERBASE would bring back Vedenin 2015 and 2022 (no licence; removed by hand from `CB/original.xlsx`).

## Release steps, in this order

1. Questions answered; a change to the data means a run from the step concerned and the CC BY version again (`python Final/cc_by_version.py --save`, results in `Final/CC_BY/`); `environment.yml` compared with the environment.
2. README, glossary (coverage %) and `workflow.xlsx` Overview (up to date for the run of 2027-01-02: check again after another run), `CITATION.cff` (version, date), manuscript and figures; `Final/dataset_counts.py --add-reference`.
3. Zenodo: two records that link to each other (CC BY-NC with all datasets; CC BY), `IsDerivedFrom` links to all source datasets (URL where there is no DOI), GBIF derived dataset; what changed since version 1. Both records: EU funding in the field Funding (Horizon Europe, POMP, grant 101136875; the grant agreement, Annex 5, asks for programme, acronym and number in the metadata) and the disclaimer of the README in the description.
4. Git history rewrite: LAST, when everything else is committed (archive, "Git history rewrite"). Then merge `v2` into `main`; README setup step 1: remove `-b v2` and the branch note.
5. Software DOI (GitHub release on Zenodo) and its DOI in `CITATION.cff`; add the EU funding to this record too (same field).
6. After the release delete `*/harvest_2026-05/` and `Zenodo upload_v1/` (check it against Zenodo version 1 first); keep `OBIS/harvest_2026-12-12/` until the next harvest. Three more files not decided: archive, "Release checklist and old files"; also
   `Date/gbif_verbatim_dates_cache.parquet` (in git, no longer read since 2026-12-31).
