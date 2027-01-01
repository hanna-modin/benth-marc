# Release of BENTH-MARC version 2: is it ready, and what remains

Written 2026-12-30, renewed 2026-12-31 after the last run of that day (22:56, from step 9). Keep it current: delete what is done, add what is new. State, decisions in force and pitfalls: `MIGRATION.md`. Evidence: `MIGRATION_ARCHIVE.md` (last sections), errors in the
sources: `SOURCE_ERRORS.md`.

## Judgement (2026-12-31, after the run of 22:56): the data file is ready, the release is not

Every answer given so far is in the data, and no check found an error that makes the file unusable. The only decisions left open in the data are 191 dataset pairs (below); they do not block. What stands in the way:

1. **Permissions (blocks, waits for others)**: answers on licence and authorship from UiT, Bodil Bluhm and Jannik Schnier.
2. **The CC BY version**, built from this run (`python Final/cc_by_version.py --save`, 27 minutes). Tested, not built.
3. **The texts describe version 1**: README (abstract, numbers, licence), manuscript, figures. `glossary.xlsx` says GEBCO 2025 for `gebcoDepth`, the grid is 2026.

Order: CC BY version; README, manuscript, figures; release steps (last section). A change to the data after this means a new run from the step concerned and the CC BY version again.

Weak points that do not block, but that a reviewer or user may ask about:

- **Duplicates left between datasets.** 191 of 353 pairs in `Deduplicate/shared_records_manual.xlsx` have no decision, so nothing happens to their records. At most about 7,000 records (0.3 %) share taxon, day and position (0.01 degrees) with a record of the other dataset and have the same or an unknown gear.
  For most of them there are no values to compare; 301 records have an equal density, biomass or count above 1. Also: 41 matches of Sirenko (b) with museum collections and the brittle-star dataset, decided "not a duplicate" because it cannot be proved.
- **Rules without a source.** 68 of the 268 rules in `Filters/taxon_removals_manual.xlsx` (sheet `remove`) and 42 rows of sheet `covered` still say "general knowledge; not checked". The 26 parasite rules are checked now. The others are mostly freshwater and land animals, fossils and plankton: WoRMS confirms
  30 of the 68, 31 cannot be tested or have no information there, 2 have another reason in WoRMS, and 5 contradict it (Limnodrilus, Varichaetadrilus, Zoea, Alciopini, *Japetella diaphana*; decided before in `Filters/taxon_filter_manual.xlsx`). Table: `Filters/logs/taxon_filter_check.xlsx`, sheet `rules`.
- **Source values are not verified**, beyond what `SOURCE_ERRORS.md` lists. CRITTERBASE and OGSL records were not compared with their portals. Most errors are not reported to the data holders.
- **Uneven data**: see "What a user of the data should be told".

## What was checked (final file of 2026-12-31, 23:48: 2,605,162 records, 622 datasets, 77 columns)

- Against the file of the evening run (2,605,211 records), record by record: 103 gone (72 listed as removed duplicates, 31 brittle stars removed by hand), 54 new (50 of the taxa kept since question 17, 4 whose duplicate goes instead); changed values only where the
  decisions meant it (archive, "Questions 17-20 and the run of 22:56"). The evening file against the morning's: archive, "Night of 2026-12-31".
- Complete and consistent: ids unique; position, taxon, phylum, licence, citation and LME in every record; no minimum depth below the maximum's, no negative value, no future date; `year` agrees with `eventDate`; every flag has a comment and a category; no freer record is filled from
  a non-commercial dataset; dataset table and records agree for all 622 datasets; the 18 LME csv files hold the same 2,605,162 records; `glossary.xlsx` has every column.
- New in this round: largest counts, densities, biomasses and areas looked at per unit (plausible for their gear; zeros all flagged); no e-mail addresses or broken characters in the text columns; html tags (`<i>`) in 303 `validAuthority` and 213 `taxonomicIssue`, from WoRMS; no position uncertainty above 10 km;
  6,087 records more than 500 m from the GEBCO depth without a flag, mostly steep places (corals, seamounts); 642 records dated 1 January, all flagged (OG-107); no citation with a placeholder left.
- Identical rows inside a dataset are samples of their own where there is an `eventID` (MOD of DNV, Vannmiljø). In museum collections without one (e.g. NTNU 24,387 records) it cannot be decided.
- Checked on the file of 2026-12-30, not repeated: 301 random GBIF and OBIS records (and 250 of the file before it) against the GBIF and OBIS APIs, every difference explained; one-word names whose genus changed against WoRMS (338 names: OG-99, OG-100, OG-101).

What a user of the data should be told (usage notes, Technical validation):

- 60 % of the records come from two Norwegian monitoring databases: Vannmiljø (823,932) and MOD of DNV (732,497). Record density is not effort across the Arctic.
- All counts of Vannmiljø are 1 and probably mean "present"; it has no depths. 43 % of all records have no depth.
- 37.8 % of the records can be standardized per area (11.0 % before the DNV grab area was filled). That area is derived: 0.5 m2 per station / five grabs.

## Questions for the user

Numbers stay the same. Answered and in the data: 2-20 (archive, "Answers of 2026-12-31", "Answers to questions 6, 8, 9, 13-16", "Questions 1, 10, 11 and 12 looked into", "Night of 2026-12-31", "Questions 17-20 and the run of 22:56").

1. **Note on version 1 at Zenodo** (user 2026-12-31: yes; waits for the user, who has to paste it). Of the 16,422 kelp records (listed as the snail *Thala*) 14,042 lie in the Aleutian Islands LME: 15 % of its records and 87 % of its molluscs in version 1, which has 824 downloads. Second point for the same note:
   `README.txt` in the record still says CC BY 4.0, the Zenodo page says CC BY-NC 4.0 (since 2026-12-12). Text to paste: archive, "Questions 1, 10, 11 and 12 looked into". The DOI stays.

## To build or fix (Claude, after the answers)

- CC BY version: `python Final/cc_by_version.py --save`.
- README for version 2 (abstract, numbers, licence, both versions). `glossary.xlsx` still says GEBCO 2025 for `gebcoDepth`: the grid is 2026.
- Five accepted names with two AphiaIDs: Chromadorina, Limatula subauriculata, Odontophora, Pseudotanais forcipatus, Sosane wireni. Homonyms or one taxon twice in WoRMS: look up each.
- One new search for duplicate datasets after the next harvest (step 20 does not search for pairs itself). No new harvest before the release of version 2 (user 2026-12-31).

## Manuscript

- Text `Manuscript/data_paper_manuscript.ipynb`, numbers `Manuscript/manuscript_figures.ipynb` (run it first after every run), number of source errors live from `SOURCE_ERRORS.md`, changes for the editor `Manuscript/manuscript_change_log.xlsx`.
  `BENTH-MARC_original_version.docx`: never edit.
- Three drafts wait to be put in: `Manuscript/draft_methods_deduplication.md`, `draft_counts_density_biomass.md`, `draft_reply_taxon_filter_rates.md` (change log row 74). Their numbers are those of the morning run of 2026-12-31, except `draft_reply_taxon_filter_rates.md` (run of 22:56); it also has a suggested change to the definition of parasites in the manuscript.
- Usage notes on `flaggedComment` + `flagCategories` (row 72), on `filledFromDocumentation`, and on the three points under "What a user of the data should be told".
- "Adding spatial context and removing stations on land": rewrite. The check now comes before the deduplication, with the country check, and is a rule (> 2 km inland in GEBCO and GSHHG); the text argues for a manual check. Dai et al. water maps only as validation.
- Data filtering still says "> 0.01 degrees" (now 0.0898 degrees = 10 km, `coordinatePrecision`), and names the 28 groups left out for GBIF only: they are also removed from OBIS, right after the download.
- Flowchart caption: add "Numbers in the lower right corners (n) are the records obtained from each source or left after each step; boxes without a number do not remove records."
- Flowchart, box "Remove duplicates": add the licence rule and the fourth stage (repeated samples inside one dataset). `python Manuscript/pipeline_flowchart.py` after every run (done for the morning run of 2026-12-31, not for the runs after it).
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
