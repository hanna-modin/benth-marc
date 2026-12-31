# Release of BENTH-MARC version 2: is it ready, and what remains

Written 2026-12-30, renewed after the run of 2026-12-31 (from step 3). Keep it current: delete what is done, add what is new. State, decisions in force and pitfalls: `MIGRATION.md`. Evidence: `MIGRATION_ARCHIVE.md` (last sections), errors in the
sources: `SOURCE_ERRORS.md`.

## Judgement: not ready to publish yet

The data file is in good shape and holds everything decided until 2026-12-31. Four things stand in the way:

1. **The CC BY version is tested, but has to be built from the final run** (`Final/cc_by_version.py`, 27 minutes; question 6).
2. **The texts describe version 1**: README (abstract, numbers, licence), manuscript, figures.
3. **Permissions are open**: answers on licence and authorship from UiT, Bodil Bluhm and Jannik Schnier.
4. **Wrong values found on 2026-12-31 are still in the file**: the corrections are built (questions 8, 13, 14 and 15) and need a run from step 9.

Suggested order: the run from step 9; then the CC BY version (`python Final/cc_by_version.py --save`); numbers, README and manuscript; release steps (last section).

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

1. **Note on version 1 at Zenodo**: looked into 2026-12-31, suggested: yes. Of the 16,422 kelp records (listed as the snail *Thala*) 14,042 lie in the Aleutian Islands LME: 15 % of its records and 87 % of its molluscs in version 1, which has 824 downloads. Second point for the same note:
   `README.txt` in the record still says CC BY 4.0, the Zenodo page says CC BY-NC 4.0 (since 2026-12-12). Text to paste: archive, "Questions 1, 10, 11 and 12 looked into". Only the user can edit the page; the DOI stays.
6. Answered 2026-12-31: yes. `Final/cc_by_version.py` takes the non-commercial records out before step 20, runs steps 20-24 a second time in `logs/cc_by_run/` and compares the result with the whole version. Test on the file of 2026-12-31: 2,533,994 records, 560 datasets (CC BY, CC0,
   OGL Canada) = the 2,531,906 freer records + 2,088 of Kokorin et al. 2024, which the whole version replaces by the non-commercial GBIF dbd8a5e8. No freer record is missing, no non-commercial dataset is named in the lists of duplicates.
8. Answered 2026-12-31: yes. Step 22 flags records whose recorded depth range is more than 1,000 m from the GEBCO depth ("position or depth doubtful", values unchanged; category `position, depth`): 3,234 in the file of 2026-12-31, 2,646 of them not flagged before.
9. Answered 2026-12-31: stays empty for CRITTERBASE; the reason is in `glossary.xlsx`.
10. **Philadelphia shells: the licence was read wrongly**, looked into 2026-12-31. The OBIS copy (8ea620e9) is CC BY-NC 4.0 like the GBIF copy (86b50d88), not CC0: OBIS cuts the licence link off the rights text (`SOURCE_ERRORS.md`, licence conflicts). So the licence rule chose the smaller copy without reason,
    and the CC BY version would hold 599 non-commercial records. The 94 records missing now (98 before) are museum lots of their own, not duplicates with a changed value: 675 of 680 pairs match on occurrenceID, and OBIS dropped 91 of the 94 because of misspelled names. 80 lie in the Arctic LMEs.
    Suggested: `license` = CC-BY-NC-4.0 for OBIS 8ea620e9 in `Final/datasets_metadata_manual.xlsx`, and `license_code()` in `Final/dataset_metadata.py` no longer reads "waived all rights" alone as CC0 (tested on all 42 licence texts: only this sentence changes). Then the GBIF copy is kept again
    (675 records in the LMEs instead of 600, before the later duplicate stages). `keep` in sheet `unmatched` is not needed. Do it before the run from step 9.
11. **Flag categories**: checked 2026-12-31: every comment in the final file gets a category, and the frequent wordings (read one by one) get a fitting one; nothing to change (`dead`: 99 records). **`workflow.xlsx`, sheet `Overview`**: suggested: use the names of the flowchart ("3  Filter taxa", "4  Complete, clean and deduplicate records"); the steps
    in each phase are the same. To add at the same time: the rules of 2026-12-31 (questions 8, 13, 14, 15) in sheet `Assumptions`, the new depth flag at step 22, `Final/cc_by_version.py` in sheet `Files`.
12. **Dataset metadata**, `Final/datasets_metadata_manual.xlsx`, looked into 2026-12-31. Suggested values (user decides):
    - Licence: Philadelphia, see 10. DMNS invertebrates (OBIS 4a606f86): CC-BY-NC-4.0 (the museum's IPT and GBIF; the records say 3.0). SponGES (8e8fa6e1): CC-BY-4.0 (its Zenodo DOI; VLIZ's IPT says CC0). Leave as they are: amphipods (88bb5351) and Pan-Atlantic macrobenthos (8206e021) CC-BY-4.0,
      Concepción chitons (971187c0, 1 record) CC-BY-NC-4.0. Already decided: TUNU, brittle stars (c80e637a).
    - Only a paper's DOI: nothing to do. The five CRITTERBASE datasets are done (checked HM, the paper's citation with authors; the text in `issue` is out of date). For the five OBIS and two GBIF datasets the DOI is a paper or report; no dataset DOI found.
    - No publisher (6, all OBIS): Arctic Ostracoda 2010 = Intergovernmental Oceanographic Commission of UNESCO; the two ICM-CSIC collections = Institute of Marine Sciences (ICM-CSIC); Seto = Seto Marine Biological Laboratory, Kyoto University; JAMSTEC = Japan Agency for Marine-Earth Science and Technology;
      DASSH = The Archive for Marine Species and Habitats Data (DASSH).
    - 116 datasets without a DOI (108 OBIS, 6 CRITTERBASE, 2 GBIF): accept. Four OBIS datasets have a DOI that GBIF minted (f3d7798e, 71748d53, 6e5e5df0, 1cf6168c), against the rule "never GBIF's": empty them? Five citations still hold a placeholder for the access date (df8e3fb8, 2f7c33b3,
      62b1e8fb, 6963aa86, 10fe54bb).
13. Answered 2026-12-31: yes. Step 16 (`SURVEY_DENSITIES`) empties the 102 numbers of the brittle-star dataset (OBIS c80e637a, OG-104) that are rounded densities (Chukchi 43, Beaufort 13, ROV images 45, one box core), flagged with the old value; step 20 fills in the exact density of the
    survey's own dataset. Not moved to `density`, as first suggested: 8 for 7.5 would contradict the survey's record and both would stay. The 3 dredge counts stay. Pair with OBIS 3dbbeff2: `keep` = the survey's dataset. Swapped longitudes of three records: OG-19.
14. Answered 2026-12-31: yes. Rule "minutes read as decimals" for CRITTERBASE Benthos ArcOD Sirenko (b) (CB-25) in `Corrections/record_corrections_manual.xlsx`, sheet `position_rules`; station IK9361-7 in sheet `corrections`.
15. Answered 2026-12-31: yes. Step 9 (`NOT_A_DEPTH_BY_DATASET`) empties the depth of 1 m in Macrobenthos Chukchi Sea, 1986 (OG-105). Left as it is: Tuktoyaktuk Harbor NOGAP (OBIS acb3f792, 4,580 records, also 1 m everywhere): GEBCO has 2 m there (median).
16. Answered 2026-12-31: "not a duplicate" for the seven datasets that share records with Sirenko (b) at its corrected positions (`Deduplicate/shared_records_manual.xlsx`, pairs 355-361). Four have other samples from the same stations (trawl against box corer, or other
    densities). For the two museum collections and the brittle-star dataset it cannot be proved (99 matches, 41 of them in the final file; no values to compare, 17 of the 31 with a known gear come from another gear): some of these 41 may be in the file twice.

## To build or fix (Claude, after the answers)

- README for version 2 (abstract, numbers, licence, both versions). `glossary.xlsx` still says GEBCO 2025 for `gebcoDepth`: the grid is 2026.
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

1. Questions answered, last run done, CC BY version built from it (`python Final/cc_by_version.py --save`, results in `Final/CC_BY/`); `environment.yml` compared with the environment.
2. README, glossary (coverage %), `workflow.xlsx` Overview, `CITATION.cff` (version, date), manuscript and figures; `Final/dataset_counts.py --add-reference`.
3. Zenodo: two records that link to each other (CC BY-NC with all datasets; CC BY), `IsDerivedFrom` links to all source datasets (URL where there is no DOI), GBIF derived dataset; what changed since version 1.
4. Git history rewrite: LAST, when everything else is committed (archive, "Git history rewrite"). Then merge `v2` into `main`; README setup step 1: remove `-b v2` and the branch note.
5. Software DOI (GitHub release on Zenodo) and its DOI in `CITATION.cff`.
6. After the release delete `*/harvest_2026-05/` and `Zenodo upload_v1/` (check it against Zenodo version 1 first); keep `OBIS/harvest_2026-12-12/` until the next harvest. Three more files not decided: archive, "Release checklist and old files"; also
   `Date/gbif_verbatim_dates_cache.parquet` (in git, no longer read since 2026-12-31).
