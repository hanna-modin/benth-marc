# Release of BENTH-MARC version 2: is it ready, and what remains

Written 2026-12-30, renewed after the run of 2026-12-31 (from step 3). Keep it current: delete what is done, add what is new. State, decisions in force and pitfalls: `MIGRATION.md`. Evidence: `MIGRATION_ARCHIVE.md` (last sections), errors in the
sources: `SOURCE_ERRORS.md`.

## Judgement: not ready to publish yet

The data file is in good shape and holds everything decided until 2026-12-31. Four things stand in the way:

1. **The two licence versions are not built** (question 6).
2. **The texts describe version 1**: README (abstract, numbers, licence), manuscript, figures.
3. **Permissions are open**: answers on licence and authorship from UiT, Bodil Bluhm and Jannik Schnier.
4. **104 counts are densities** (question 13): small, but wrong values.

Suggested order: answer questions 6, 8, 9 and 13; build what they need; one run (from step 16); build the CC BY version; numbers, README and manuscript; release steps (last section).

## What was checked (final file of 2026-12-31: 2,604,997 records, 625 datasets, 77 columns)

- Against the file of 2026-12-30, record by record: 50,542 records gone, all explained (34,081 single-record duplicates, 3 station duplicates, 16,422 kelp, 36 snailfish), 1,680 back (their duplicate goes instead). Values lost with the removed duplicates: the 945 station
  densities and 932 biomasses that were meant to go; area and gear of 21 records, whose source is non-commercial and may not fill a freer record; 16 depths.
- Complete and consistent: ids unique; position, taxon, phylum, licence and citation in every record; no minimum depth below the maximum's, no negative depth, no future date; `year` agrees with `eventDate`; every flag has a comment and a
  category; the dataset table fits the records; no freer record is filled from a non-commercial dataset.
- Checked on the file of 2026-12-30, not repeated: 301 random GBIF and OBIS records (and 250 of the file before it) against the GBIF and OBIS APIs, every difference explained; one-word names whose genus changed against WoRMS (338 names: OG-99, OG-100, OG-101).
- Not checked: whether the source values themselves are right, beyond what `SOURCE_ERRORS.md` lists; CRITTERBASE and OGSL records against their portals.

What a user of the data should be told (usage notes, Technical validation):

- 60 % of the records come from two Norwegian monitoring databases: Vannmiljø (823,932) and MOD of DNV (732,497). Record density is not effort across the Arctic.
- All counts of Vannmiljø are 1 and probably mean "present"; it has no depths. 43 % of all records have no depth.
- 37.8 % of the records can be standardized per area (11.0 % before the DNV grab area was filled). That area is derived: 0.5 m2 per station / five grabs.

## Questions for the user

Suggestion first. Where to type the decision is given, so that the next run uses it. Numbers stay the same. Answered and in the data: 2, 3, 4, 5, 7 (archive, "Answers of 2026-12-31" and "Run from step 3, 2026-12-31").

1. Dataset removed. Still open: add a note on the 16,422 kelp records (recorded as the snail *Thala*) to version 1 on Zenodo?
6. **CC BY version.** The global brittle-star dataset (OBIS c80e637a) is CC BY 4.0 since 2026-12-31. How the version is built is still open. Suggested: take the non-commercial records out before step 20 and run steps 20-24 a second time into another folder
   (archive, "Two licence versions"), so that freer duplicates of non-commercial records come back. Now 73,091 non-commercial records in 65 datasets (97,176 in 67 before).
8. **Depths that cannot be right**: 2,660 unflagged records differ by more than 1,000 m from the GEBCO depth, mostly museum records (USNM 1,019, CAS 470). Suggested: a flag "depth does not fit the position", no change of values.
9. **`basisOfRecord` is empty for all 115,145 CRITTERBASE records.** The export does not give it. Suggested: leave it empty and say so in `glossary.xlsx`.
10. **Philadelphia shells**: 98 records exist only in the non-commercial GBIF copy (86b50d88) and are gone; 78 have a kept record nearby. Suggested: leave them out. To keep them: `keep` in sheet `unmatched` of `Deduplicate/duplicate_pairs_manual.xlsx`.
11. Look over `Final/flag_categories_manual.xlsx` (new category `dead`) and sheet `Overview` of `workflow.xlsx`. Its phase names are older than those of the flowchart ("Filter taxa"; "Complete, clean and deduplicate records"): change them?
12. Dataset metadata, `Final/datasets_metadata_manual.xlsx` (column `issue`, guide `MANUAL_LOOKUPS_2026-12-14.md`): licence conflicts first, then datasets with only a paper's DOI and the CRITTERBASE entries that name a user instead of a person. 116 datasets have no DOI
    (108 of them from OBIS), 6 no publisher.
13. **Counts that are densities in the brittle-star dataset** (OBIS c80e637a, OG-104; found in the check of this run, older than it): 104 records of three surveys. 59 could be compared with the survey's own dataset, and all 59 equal its density. Suggested: move the 43 of
    Chukchi and the 16 of the Beaufort grabs to `density` (ind/m2), and empty the 45 counts of the ROV images, whose density is there already without a unit. By survey name (`occurrenceRemarks`) in step 16.

## To build or fix (Claude, after the answers)

- What questions 6, 8, 9 and 13 decide; the CC BY version; README for version 2 (abstract, numbers, licence, both versions).
- Five accepted names with two AphiaIDs: Chromadorina, Limatula subauriculata, Odontophora, Pseudotanais forcipatus, Sosane wireni. Homonyms or one taxon twice in WoRMS: look up each.
- 31 records of OBIS c80e637a that were matched to the removed Pechora copy (OBIS f7328e9a) no longer match CRITTERBASE Renaud, whose positions differ: they stay as duplicates. Step 20 warns about this pair on every run: delete its row, or leave it.
- One new search for duplicate datasets after the next harvest (step 20 does not search for pairs itself).

## Manuscript

- Text `Manuscript/data_paper_manuscript.ipynb`, numbers `Manuscript/manuscript_figures.ipynb` (run it first after every run), number of source errors live from `SOURCE_ERRORS.md`, changes for the editor `Manuscript/manuscript_change_log.xlsx`.
  `BENTH-MARC_original_version.docx`: never edit.
- Three drafts wait to be put in: `Manuscript/draft_methods_deduplication.md`, `draft_counts_density_biomass.md`, `draft_reply_taxon_filter_rates.md` (change log row 74). Their numbers are those of the run of 2026-12-31.
- Usage notes on `flaggedComment` + `flagCategories` (row 72), on `filledFromDocumentation`, and on the three points under "What a user of the data should be told".
- "Adding spatial context and removing stations on land": rewrite. The check now comes before the deduplication, with the country check, and is a rule (> 2 km inland in GEBCO and GSHHG); the text argues for a manual check. Dai et al. water maps only as validation.
- Data filtering still says "> 0.01 degrees" (now 0.0898 degrees = 10 km, `coordinatePrecision`), and names the 28 groups left out for GBIF only: they are also removed from OBIS, right after the download.
- Flowchart caption: add "Numbers in the lower right corners (n) are the records obtained from each source or left after each step; boxes without a number do not remove records."
- Flowchart, box "Remove duplicates": add the licence rule and the fourth stage (repeated samples inside one dataset). `python Manuscript/pipeline_flowchart.py` after every run (done for 2026-12-31).
- "Data records" and "Data availability": two versions, two licences, new column count.
- OGSL: now the public Darwin Core export, box cores, assumed 0.125 m2, doi 10.26071/805a32b6-347b-49e0.

## Waiting for others (does not block the release unless marked)

- **Blocks**: licence and authorship: UiT, Bodil Bluhm, Jannik Schnier.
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

1. Questions answered, last run done, both versions built; `environment.yml` compared with the environment.
2. README, glossary (coverage %), `workflow.xlsx` Overview, `CITATION.cff` (version, date), manuscript and figures; `Final/dataset_counts.py --add-reference`.
3. Zenodo: two records that link to each other (CC BY-NC with all datasets; CC BY), `IsDerivedFrom` links to all source datasets (URL where there is no DOI), GBIF derived dataset; what changed since version 1.
4. Git history rewrite: LAST, when everything else is committed (archive, "Git history rewrite"). Then merge `v2` into `main`; README setup step 1: remove `-b v2` and the branch note.
5. Software DOI (GitHub release on Zenodo) and its DOI in `CITATION.cff`.
6. After the release delete `*/harvest_2026-05/` and `Zenodo upload_v1/` (check it against Zenodo version 1 first); keep `OBIS/harvest_2026-12-12/` until the next harvest. Three more files not decided: archive, "Release checklist and old files"; also
   `Date/gbif_verbatim_dates_cache.parquet` (in git, no longer read since 2026-12-31).
