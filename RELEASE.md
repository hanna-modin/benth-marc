# Release of BENTH-MARC version 2: is it ready, and what remains

Written 2026-12-30, renewed 2027-01-02 after the run of 14:41 (steps 12-24; steps 4-11: 13:55). The CC BY version is made from the same run. Keep it current: delete what is done, add what is new. State, decisions in force and pitfalls: `MIGRATION.md`. Evidence: `MIGRATION_ARCHIVE.md` (last sections), errors in the
sources: `SOURCE_ERRORS.md`.

## Judgement (2027-01-02): both data files are ready, the release is not

Every answer given so far is in both versions (`Final/`, `Final/CC_BY/`), and no check found an error that makes them unusable. What stands in the way:

1. **Code licence (blocks, waits for UiT)**: GPL v3 or later instead of MIT since 2027-01-02 (`LICENSE`, `NOTICE`, `README.md`, `CITATION.cff`), copyright line as agreed with UiT. Still to come: UiT's OK on the attribution term in `NOTICE` (GPL section 7(b)). Only `run_pipeline.py` points to `LICENSE` and `NOTICE` at its top, not every script and notebook (user 2027-01-02). Bodil Bluhm and Jannik Schnier agreed to be authors of the software citation and to CC BY 4.0 for the tables.
2. **The manuscript describes version 1.** `Manuscript/draft_methods_full.md` is a full draft of the Methods for version 2, with the numbers of the run of 14:41, to compare with the manuscript. Results, usage notes and captions are still to be updated.
3. **Licence of four datasets**: the source of the licence is not written down (question 22).

Order: questions 22 and 23; manuscript; release steps (last section). A change to the data after this means a new run from the step concerned and the CC BY version again.

Weak points that do not block, but that a reviewer or user may ask about:

- **Duplicates left between datasets.** All pairs in `Deduplicate/shared_records_manual.xlsx` are decided except 24 that have no matching records left. The fourth stage cannot see a sample that one dataset holds twice with fewer than five taxa.
- **Sources of the taxon rules.** Every rule in `Filters/taxon_removals_manual.xlsx` has a source since 2027-01-02, with what was read in brackets, mostly abstracts. Not confirmed by a publication for the whole group: Mononchidae, Milnesiidae, Macrobiotidae, Flosculariaceae. Sources disagree about *Cyclocaris* (pelagic or near the bottom; removed by decision), and say that *Apherusa glacialis* and two *Onisimus* leave the sea ice for a time.
- **Source values are not verified**, beyond what `SOURCE_ERRORS.md` lists. CRITTERBASE and OGSL records were not compared with their portals. Most errors are not reported to the data holders.
- **Uneven data**: see "What a user of the data should be told".

## What was checked (final file of 2027-01-02, 15:32: 2,610,873 records, 635 datasets, 77 columns)

- Compared with the run of 07:38 (2,592,994 records), value by value: 19,454 new, 1,575 gone, every difference explained (archive, "Taxonomic filter: inherited groups, sources"). Earlier runs: archive.
- `benthmarcID` unique; position, taxon, phylum, licence, citation and LME in every record; no negative values; minimum depth never below the maximum; no date after the harvest; `year` agrees with `eventDate`; every flag has a comment and a category, no comment without a flag; no density without a unit that is not flagged.
- Dataset table, records and LME csv files agree. No record under a freer licence is filled from a non-commercial dataset. No contradicting densities were joined; 131 duplicate pairs have different counts, left on purpose.
- Every decision in the manual files is still there, none is open. Sample run passed on 2027-01-02 with the code of this run.
- Three counts with decimals (LACM Echinoderms) are kept and flagged by decision. 1 January without a time: 643 records flagged, 1,602 of Vannmiljø not (OG-107).
- CC BY version of the same run (2,539,243 records, 569 datasets): no non-commercial record, no free record missing (2,537,154 records in both versions, 2,089 only in the CC BY version); same checks as above passed.
- Identical rows inside a dataset are samples of their own where there is an `eventID` (MOD of DNV, Vannmiljø). In museum collections without one (e.g. NTNU 24,387 records) it cannot be decided.
- Checked on the file of 2026-12-30, not repeated: 301 random GBIF and OBIS records (and 250 of the file before it) against the GBIF and OBIS APIs, every difference explained; one-word names whose genus changed against WoRMS (338 names: OG-99, OG-100, OG-101).

What a user of the data should be told (usage notes, Technical validation):

- 60 % of the records come from two Norwegian monitoring databases: Vannmiljø (822,554) and MOD of DNV (732,533). Record density is not effort across the Arctic.
- All counts of Vannmiljø are 1 at the source and mean "present": emptied from the run on the new harvest on (user 2027-01-02; records with a count 78 % -> 47 %, flagged 36 % -> 4 %). It has no depths. 43.0 % of all records have no depth.
- 37.6 % of the records can be standardized per area (11.0 % before the DNV grab area was filled). That area is derived: 0.5 m2 per station / five grabs.

## Questions for the user

Numbers stay the same. Answered and in the data: 2-21 and 24 (archive, "Answers of 2026-12-31", "Answers to questions 6, 8, 9, 13-16", "Questions 1, 10, 11 and 12 looked into", "Night of 2026-12-31", "Questions 17-20 and the run of 22:56", "Question 21 and the run of 2027-01-02, 07:38", "Taxonomic filter: inherited groups, sources").

1. **Note on version 1 at Zenodo** (user 2026-12-31: yes; waits for the user, who has to paste it). Of the 16,422 kelp records (listed as the snail *Thala*) 14,042 lie in the Aleutian Islands LME: 15 % of its records and 87 % of its molluscs in version 1, which has 824 downloads. Second point for the same note:
   `README.txt` in the record still says CC BY 4.0, the Zenodo page says CC BY-NC 4.0 (since 2026-12-12). Text to paste: archive, "Questions 1, 10, 11 and 12 looked into". The DOI stays.
22. **Licence of four CRITTERBASE datasets** (asked 2027-01-02; before the release): 12,842 records, marked as checked (HM) in `Final/datasets_metadata_manual.xlsx`, but the files do not say where the licence comes from. Please confirm it, or give the source (column `curatorSource`).
   - AMBON 2017 (CC BY 4.0, 2,336 records, doi 10.25921/py0j-mz96) and ANIMIDA III Benthos-Fish (CC BY 3.0, 3,252, doi 10.7289/v5vq30r3): source "NCEI", but NCEI states no licence, only "accessLevel: public" (looked up 2026-12-11).
   - AMBON 2015 (CC BY 4.0, 4,957, doi 10.25921/jxyb-c019): source "NCEI"; its page could not be read (timeout).
   - BLE-LTER 2024 (CC0, 2,297, doi 10.6073/pasta/39096adb4802bf7da77a2b13be9f7308): no source noted; the EDI page cannot be read by a script.
   - All four are in both licence versions. Another licence means a run from the step concerned and the CC BY version again.
23. **Manuscript** (asked 2027-01-02; rows of `Manuscript/manuscript_change_log.xlsx` with status "your decision", and two drafts). Claude's suggestion in brackets.
   - Answered 2027-01-02: row 2 (all taxa are counted by `acceptedAphiaID`: done) and row 3 (the user deletes "previously unpublished datasets").
   - Row 4: your sentence on the added value (only benthic taxa), in `BENTH-MARC_edited.docx`: move it to the text?
   - Row 12: the dataset table as csv or xlsx? The text says `datasets.csv`, the pipeline writes `Final/datasets.xlsx`.
   - Row 31: publish the table of removed duplicates (`Final/duplicates.parquet`) on Zenodo? (yes)
   - Row 43: a figure of the gear types? (optional)
   - `draft_methods_full.md`: the wording on parasites ("WoRMS or another published source"), and what goes to the supplement (details of the second and third deduplication stage, absences, dates).
   - `draft_reply_taxon_filter_rates.md`: *Laminariocolax aecidioides*, a brown alga, stays removed? (yes: metazoans only)
25. **Shelf categories**: answered 2027-01-02 (user): renamed from Deep, Medium and Shallow shelf to High-relief, Medium-relief and Low-relief shelf, the classes of `Shelf_Classification` (height differences > 50 m, 10-50 m, < 10 m; metadata of the layer, Harris et al. 2014, doi 10.1016/j.margeo.2014.01.011). They are not depth:
   median GEBCO depth of the records 111, 295 and 49 m. Changed in step 23, `glossary.xlsx`, the methods draft, `data_paper_manuscript.ipynb` and `manuscript_figures.ipynb`. `Final/` and the figures get the new names with the run on the new harvest; version 1 keeps the old ones (mention it in the release notes).

## To build or fix (Claude, after the answers)

- Five accepted names with two AphiaIDs: Chromadorina, Limatula subauriculata, Odontophora, Pseudotanais forcipatus, Sosane wireni. Homonyms or one taxon twice in WoRMS: look up each.
- One new search for duplicate datasets after the next harvest (step 20 does not search for pairs itself). The harvest of 2027-01-02 (user) goes into version 2.

## Manuscript

- Text `Manuscript/data_paper_manuscript.ipynb`, numbers `Manuscript/manuscript_figures.ipynb` (run it first after every run), number of source errors live from `SOURCE_ERRORS.md`, changes for the editor `Manuscript/manuscript_change_log.xlsx`.
  `BENTH-MARC_original_version.docx`: never edit.
- Figures, `manuscript_numbers.json`, flowchart and the drafts below have the numbers of the run of 2027-01-02, 14:41. The manuscript itself does not.
- **To decide: lancelets** (Leptocardii) are missing from version 2, because they were left out of the downloads (about 47 benthic records at GBIF, 44 of them from grabs in Vannmiljø; they come with the next harvest). Say so in the Methods or the usage notes? (`draft_methods_full.md`, part 2, point 11)
- Drafts that wait to be put in, all with the numbers of the run of 2027-01-02, 14:41: `Manuscript/draft_methods_full.md` (whole Methods; replaces the Methods parts of the next two; part 2 lists every difference from the manuscript and what to decide), `draft_methods_deduplication.md` (notes),
  `draft_counts_density_biomass.md` (results and usage notes), `draft_reply_taxon_filter_rates.md` (reply, Technical validation; change log row 74).
- **Flags paragraph of the Methods, after the run on the new harvest (user 2027-01-02):** add how many flagged records were corrected, have an issue that could not be corrected, or rest only on an assumption. Numbers: `python Manuscript/flag_kinds.py`
  (it stops on a new comment without a group). In `draft_methods_full.md` and `data_paper_manuscript.ipynb`, in place of "About 4% of the records are flagged." Draft: "In total, [n] records ([x]%) are flagged. Of these, [a] were corrected, and [b] have a known or suspected issue that could not be
  corrected ([c] records belong to both groups). The other [d] contain no known error, but rest on an assumption or carry additional information." Run of 2027-01-02, 14:41, without the flag of Vannmiljø's counts: 115,650 (4.4 %); 52,705; 24,203; 4,790; 43,532.
- Usage notes on `flaggedComment` + `flagCategories` (row 72), on `filledFromDocumentation`, and on the three points under "What a user of the data should be told".
- Flowchart caption: add "Numbers in the lower right corners (n) are the records obtained from each source or left after each step; boxes without a number do not remove records."
- Flowchart: box "Remove duplicates" has the licence rule and the fourth stage, numbers of this run. Draw it again after every run (`python Manuscript/pipeline_flowchart.py`).
- "Data records" and "Data availability": two versions, two licences, new column count. In "Data availability": 66 datasets are non-commercial ("xx" in the text); delete the old last sentence (CC-BY-4.0 at zenodo.20782806); the two addresses at the release.
- `references.bib`, entry `githubrep`: the address is github.com/hanna-modin/benth-marc.
- "Data overview": "the total number of unique AphiaIDs" -> "the total number of unique accepted AphiaIDs" (all taxa are counted by `acceptedAphiaID` since 2027-01-02: 11,603, of which 8,306 species).
- "as well as previously unpublished datasets": the user deletes it in the abstract; the README has the same sentence, and "previously unpublished" once more in its description of the data.
- "Code availability": number of scripts, in R and in Python ("xx" in the text).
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

- Related publications: 180 datasets have a suggestion in `Final/datasets_metadata_manual.xlsx` (column `suggestion`) and none in the table. Optional: copy the right ones into `relatedPublicationDOI` or `relatedPublication`.

## Release steps, in this order

1. Questions answered; a change to the data means a run from the step concerned and the CC BY version again (`python Final/cc_by_version.py --save`, results in `Final/CC_BY/`); `environment.yml` compared with the environment.
2. README, glossary (coverage %) and `workflow.xlsx` Overview (up to date for the run of 2027-01-02: check again after another run), `CITATION.cff` (version, date), manuscript and figures; `Final/dataset_counts.py --add-reference`.
3. Zenodo: two records that link to each other (CC BY-NC with all datasets; CC BY), `IsDerivedFrom` links to all source datasets (URL where there is no DOI), GBIF derived dataset; what changed since version 1. Both records: EU funding in the field Funding (Horizon Europe, POMP, grant 101136875; the grant agreement, Annex 5, asks for programme, acronym and number in the metadata) and the disclaimer of the README in the description.
4. Git history rewrite: LAST, when everything else is committed (archive, "Git history rewrite"). Then merge `v2` into `main`; README setup step 1: remove `-b v2` and the branch note.
5. Software DOI (GitHub release on Zenodo) and its DOI in `CITATION.cff`; add the EU funding to this record too (same field).
6. After the release delete `*/harvest_2026-05/` and `Zenodo upload_v1/` (check it against Zenodo version 1 first); keep `OBIS/harvest_2026-12-12/` until the next harvest. Not decided by the user: `CB/original_with_Vedenin.xlsx` and `Review_2026-12-17/` (archive, "Release checklist and old files"); also
   `Date/gbif_verbatim_dates_cache.parquet` (in git, no longer read since 2026-12-31).
