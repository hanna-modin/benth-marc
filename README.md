# BENTH-MARC: Georeferenced zoobenthic biodiversity data from the marine Arctic 

# Authors 
Hanna Modin<sup>1</sup>, Jannik Schnier<sup>2</sup>, Jennifer Dannheim<sup>2</sup>, Paul Renaud<sup>3</sup>, Raul Primicerio<sup>1</sup>, Mikael Sejr<sup>4</sup>, Camille Poitrimol<sup>5</sup>, Cindy Grant<sup>5</sup>, Lisa Treau De Coeli<sup>5</sup>, Philippe Archambault<sup>5</sup>, Bodil Bluhm<sup>1</sup>.

<sup>1</sup> The Arctic University of Norway, Tromsø, 9037, Norway  
<sup>2</sup> Alfred Wegener Institute, Bremerhaven, 27570, Germany  
<sup>3</sup> Akvaplan-niva, Tromsø, 9296, Norway  
<sup>4</sup> Aarhus University, Aarhus, 8000, Denmark  
<sup>5</sup> Université Laval, Québec, G1V 0A6, Canada

*Correspondence to:* Hanna Modin (hanna.m.modin@uit.no)

# Funding
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="Figures/EN_FundedbytheEU_RGB_NEG.png">
  <img width="360" alt="Emblem of the European Union: Funded by the European Union" src="Figures/EN_FundedbytheEU_RGB_POS.png">
</picture>

**Grant Agreement no. 101136875**

This work was funded by the Horizon Europe project POMP (Polar Ocean Mitigation Potential), grant agreement 101136875.

Funded by the European Union. Views and opinions expressed are however those of the author(s) only and do not necessarily reflect those of the European Union or the European Research Executive Agency (REA). Neither the European Union nor the granting authority can be held responsible for them.

# Abstract 
As the Arctic Ocean undergoes rapid environmental change and is subjected to increasing anthropogenic pressures, there is a growing need for comprehensive baseline data on its biodiversity. Although sampling efforts have been considerable over the past decades, the existing biodiversity records are often fragmented and scattered across multiple databases. We present BENTH-MARC, an open pan-Arctic database with BENTHos in the Marine ARCtic. BENTH-MARC (version 2) contains 2,610,873 georeferenced zoobenthic taxon records of 8,306 species and 3,297 taxa at other taxonomic levels from 635 datasets and 202,792 stations (Figure 1). Data span across the entire pan-Arctic realm and integrate regional and global biodiversity databases as well as previously unpublished datasets. The records in BENTH-MARC come from two and a half centuries of sampling, from 1773-2026, and are based on morphological identification. By providing harmonized and accessible data, BENTH-MARC can support the assessment of biological consequences of ongoing environmental change, aid in the identification of biodiversity hotspots and evaluation of conservation targets. The database can also be used to guide future sampling efforts.

<img width="1910" height="1907" alt="map_stations" src="https://github.com/user-attachments/assets/4329de71-93ff-4735-bcd9-58799b2930d4" />
<I><B>Figure 1.</B> Spatial distribution of sampling stations in the BENTH-MARC database. The Arctic Large Marine Ecosystems (purple lines) define the main study area. The Large Marine Ecosystems are Labrador Sea (LS), Hudson Bay (HB), Baffin Bay (BB), Beaufort Sea (BeS), Chukchi Sea (CS), West Bering Sea (WBS), East Bering Sea (EBS), Aleutian Islands (AI), East Siberian Sea (ESS), Laptev Sea (LS), Kara Sea (KS), Barents Sea (BaS), Norwegian Sea (NS), Iceland (I), Faroe Plateau (FP), Greenland Sea (GS), North Canadian Archipelago (NCA) and Central Arctic Ocean (CAO).</I>

# Data sources
BENTH-MARC includes publicly available, and previously unpublished, georeferenced and morphologically identified metazoan datasets of meio-, macro- and megabenthos in the Arctic LMEs. Only invertebrates were included, more specifically from the following phyla: Annelida, Mollusca, Arthropoda, Echinodermata, Cnidaria, Porifera, Bryozoa, Chordata, Brachiopoda, Nematoda, Nemertea, Tardigrada, Platyhelminthes, Hemichordata, Kinorhyncha, Priapulida, Loricifera, Phoronida, Gastrotricha and Entoprocta (Sipuncula are part of Annelida, as in WoRMS). Data were extracted from GBIF and OBIS on 2026-12-18. The records were downloaded using the R packages rGBIF and robis, which offer programmatic access to the application programming interface (API) of GBIF and OBIS. To access associated metadata and information, complementary downloads targeted the related Extended Measurement or Fact (eMoF) extensions. The GBIF downloads are available at https://doi.org/10.15468/dl.8ruzrq and https://doi.org/10.15468/dl.956jpu. Data from CRITTERBASE were downloaded through Alfred Wegener’s Institute’s dedicated web portal on 2026-02-06. Data from OGSL were downloaded from its data catalogue as a Darwin Core export on 2026-12-11 (https://doi.org/10.26071/805a32b6-347b-49e0). References to all included datasets are in the dataset table (`Final/datasets.xlsx`).

# Counts, densities and biomass (from version 2, in preparation)
Sources report quantities in different ways: as numbers of animals in a sample, as numbers per square metre, as percentages, or as weights with or without a stated unit. The Recovery step (`Recovery/recovery.ipynb`) fills missing values from the source records, the eMoF extensions, CRITTERBASE and the datasets' publications, and keeps them apart as follows:

- `individualCount` holds only whole animals counted in the sample. Values that are not counts (e.g. percentages) are removed and kept in `flaggedComment`.
- In museum records (`basisOfRecord` = `PreservedSpecimen`) `individualCount` is the number of specimens in the museum's lot (jar), as the museum publishes it. That may be only the animals that were kept, so do not use these counts as abundance or divide them by `areaSampled`. Museum records that also have a sampled area are flagged, unless their `density` confirms the count, and the deduplication does not copy a museum's count into a survey record (`specimen_counts.py`, with the datasets that are known to be labelled `PreservedSpecimen` by mistake).
- `density` and `densityUnit` (`ind/m2` or `ind/m3`) hold numbers per area or volume, converted to per m2 or per m3 where the source states the reference area (e.g. counts in a 0.25 m2 box core given per m2). For a few datasets the source gives no reference area; their densities are stored as given with an empty `densityUnit`, and the records are flagged.
- `areaSampled` and `volumeSampled_m3` hold the area or volume actually sampled, never the reference area of a density.
- In a few datasets that publish only densities, `individualCount` was calculated as `density` x `areaSampled`: only where the area sampled is documented and every result is a whole number. The density is kept (datasets and sources: `COUNT_FROM_DENSITY` in `Recovery/recovery.ipynb`).
- Two trawl surveys publish their catches per standard tow, not as caught (DFO Quebec Region Ecosystemic bottom trawl surveys, 1990-2005 and 2004-2022). They are stored per area of that standard tow, as `density` (`ind/m2`) and `biomass` (`g/m2`); `individualCount`, `areaSampled` and `trawlingDistance_m` are empty.
- `biomass` with `biomassUnit` keeps the unit of the source, e.g. `g`, `mg`, `g/m2`, `mg/m2` or `g/1000 m2`; `biomassType` gives the weight basis (`wet`, `dry` or `AFDM`, ash-free dry mass) where the source, its publication or the unit states it, and is empty otherwise. A unit without an area (`g`, `mg`) means the biomass in the whole sample, not per m2; `areaSampled` gives the size of the sample where it is known. Units that the data do not state were taken from the dataset's publication. A biomass of 0 is kept: it means below weighing precision, not absence.
- Whether a value is a count or a density was decided per dataset, using the dataset's publication where one could be found, in `Recovery/observedindividualcount_manual.xlsx` and `Recovery/count_density_manual.xlsx`. Each decision lists the publication and the evidence.
- `filledFromDocumentation` names the document when a value, or its unit, was taken from the dataset's description or from a publication and not from the record, e.g. `publication (Feder et al. 2005, doi 10.1007/s00300-004-0683-4): eventDate, gear, biomassType`. It is not a sign of doubt.
- Records whose value rests on an assumption or an uncertain reading get `flagged` = True. `flaggedComment` gives the reason, and several reasons are separated by "; ". `flagCategories` says what the flags are about (position, depth, date, gear, taxonomy, abundance, biomass, area, dead), so records can be filtered by the kind of doubt; the patterns that assign them are in `Final/flag_categories_manual.xlsx`. `Recovery/recovered_values.parquet` logs every filled or changed value with its source.

# Running the pipeline

The pipeline is meant to be rerun at intervals with the newest data from the same sources. Everything runs from the
repository root with `run_pipeline.py`; steps that need a curator's decision stop and name the file to fill in.
This section is the short guide; `workflow.xlsx` is the full description: sheets Overview (the steps at a glance: stages,
sources, records removed, where a step stops), Setup, Steps (what each step reads, writes, where it stops and what to do), Files
(every input, decision, cache and output file) and Assumptions (with sources).

## Setup (once)

1. Get the code (version 2 is in the branch `v2`; `--depth 1` leaves out the history, which is about 1 GB):
   ```
   git clone --depth 1 -b v2 https://github.com/hanna-modin/benth-marc.git
   cd benth-marc
   ```
2. Python: `conda env create -f environment.yml`, `conda activate benth-marc`, then
   `python -m ipykernel install --user --name benth-marc` (the Jupyter kernel the runner uses; set the environment
   variable `BENTH_MARC_KERNEL` to use another kernel).
3. R (4.5), with `Rscript` on the PATH: `Rscript install_R_packages.R`.
4. GBIF account (https://www.gbif.org): set the environment variables `GBIF_USER`, `GBIF_PWD` and `GBIF_EMAIL`, e.g. in
   `~/.Renviron`. Needed for the GBIF download only.

## Inputs that are not downloaded by a script

| Input | Where to get it | Put it in |
|---|---|---|
| CRITTERBASE | Export of the datasets from the CRITTERBASE portal of the Alfred Wegener Institute (https://critterbase.awi.de) as one Excel file with the sheets Cruise, Station, Device, Sample, Subsample, Subset, Biota, Dataset, Gear, Taxon, ... | `CB/original.xlsx` (the current export is in git; read "A new CRITTERBASE export" below before replacing it) |
| OGSL | Archambault, P., Grant, C. and Treau De Coeli, L. (2026) "Ecological Characterization of Benthos and Physicochemical Properties of Sediments (Granulometry, Organic Matter, Pigments) from the Amundsen Missions (2007-2024)." doi:10.26071/805a32b6-347b-49e0 (CC-BY 4.0). Darwin Core archive from the OGSL catalogue: `OGSL/OGSL.ipynb` downloads version 1 itself when its input files are missing. For a newer version, look up its zip file and file names in the catalogue and change `DOWNLOAD_URL`, `INPUT_DIR` and the file names at the top of the notebook | `OGSL/DwC_ulaval_biome_amd_v1/` (folder name `INPUT_DIR` in `OGSL/OGSL.ipynb`); dataset metadata in `OGSL/dataset_info.xlsx` |
| GEBCO grid | Downloaded by `GEBCO/gebco_download.py` (step 15, before Recovery) via OPeNDAP from CEDA (study area 49-90 N; set `GEBCO_YEAR` at the top of the script to the newest release, https://www.gebco.net) | `GEBCO/gebco_merged.tif` |
| LME boundaries | The 18 Arctic Large Marine Ecosystems of PAME (Arctic Council), revision of 15 May 2013 (http://hdl.handle.net/11374/61). `LME_boundaries_2014/lme_download.py` downloads `LME_boundaries_2014.zip` from the [Arctic Biodiversity Data Service](https://geo.abds.is/geonetwork/cbmp/api/records/4572e579-6e05-4365-85d7-b8db81a641d7), builds the files and corrects five names; it runs before steps 6, 19 and 21 when the files are missing. They are not in git, because no license is stated. Don't use `LME.shp.zip` of the same record (December 2026): its boundaries follow the coastline and differ off Labrador | `LME_boundaries_2014/` |
| Coastline | Global Self-consistent Hierarchical High-resolution Geography (GSHHG) 2.3.7, University of Hawaii and NOAA (Wessel and Smith 1996, https://doi.org/10.1029/96JB00104; GNU LGPL). `Spatial_checks/coastline_download.py` downloads the zip file (149 MB) when the coastline is missing (before step 19) | `Spatial_checks/coastline_GSHHG.parquet` |
| Seafloor geomorphology | Global Seafloor Geomorphic Features Map (Harris et al. 2014, Marine Geology 352: 4-24, https://doi.org/10.1016/j.margeo.2014.01.011). `Geo/geo_download.py` downloads the zip file (405 MB) linked on the [Blue Habitats download page](https://bluehabitats.org/?page_id=58), writes the ten layers that are needed (nine for the categories, `Abyss` only for the map in the manuscript) and repairs one damaged polygon in `Shelf_Classification`; it runs before step 23 when layers are missing. If the link is gone: `python Geo/geo_download.py --zip <file>`. The layers are not in git, because the page (CC BY 4.0) and the readme in the zip (no copying or transfer) contradict each other on the license | `Geo/` |

The study-area polygons (`east.wkt`, `west.wkt`) and all decision files are in git. The runner checks before it starts that the inputs of the chosen steps are
there, and lists what is missing.

**A new CRITTERBASE export.** Export all datasets that are available in the portal. `CB/original.xlsx` is the export plus changes made by hand, and a new export does not have
them. Before you replace the file:
1. Copy the rows with a text in column `BENTHMARC_note` (sheets Station, Device, Sample, Subsample, Subset and Biota) into the
   new file, with the column itself. They were added from publications (45 stations, 249 Biota rows) and have IDs from 9000001 up.
   If the new export does not have their datasets, also copy the rows of "Benthos European Arctic ArcOD Kröncke (1994)" and
   "(1998)" in the sheet Dataset (these have no note).
2. Compare the projects in the sheet Dataset with those in the old file. A project that is only in the new file is either new or
   was removed by hand earlier because of its licence. Check the licence before you keep it.
3. Delete e-mail addresses from the sheet Person.

## Run

```
python run_pipeline.py --list        # the 24 steps
python run_pipeline.py --from 1      # FIRST RUN, or new data: harvests from GBIF (download DOIs written to GBIF/harvest_*.txt) and OBIS, then everything else
python run_pipeline.py               # later runs without new harvests: from Datasets/datasets.ipynb (step 3) to the final file
python run_pipeline.py --from 16     # restart at a step after filling a review file
```

The harvest files are too large for git, so the first run on a fresh clone must start with `--from 1`. The harvests took about
5 hours (GBIF 1.5 h, OBIS 3.5 h); how they work and what to compare after a new harvest is in `HARVEST.md`.

Logs: `logs/pipeline/<date_time>/`. From the merge to the final file the run took about one hour (2026-12-11, a laptop). Steps that
query web services (WoRMS, OBIS, GBIF, PANGAEA, CRITTERBASE) keep caches in git (`Recovery/cache/`, `Date/*_cache.parquet`, `GBIF/*_cache.csv`,
`Filters/*_worms_cache.csv`); only records that are not in a cache are fetched.

**Check the result.** After the last step, `Final/records_per_dataset.xlsx` shows how many records each dataset has after every step, and
compared with earlier versions. After a harvest, look at `OBIS/harvest_filter_counts.csv` and `GBIF/harvest_filter_counts.csv`: records per dataset before and
after each harvest filter, the datasets that lost most records to the coordinate and fossil filters first. A harvest with less than
80 % of the records of the previous one stops with a message.

**After changing code**, before a real run: `python tests/sample_run.py` runs steps 3-24 on a small sample in its own folder
(`logs/sample_run/`) and compares the result with the previous sample run. For a change that should not change the data, compare a step's old
and new output with `python tests/compare_parquet.py old.parquet new.parquet`.

## Rerunning with new data: decisions

New harvests bring new datasets, names, gear strings and quantities. The decision files (`*_manual.xlsx`) keep all
earlier decisions; only new cases need one. Run the review scripts from the repository root. Close the files in Excel
before running a step.

The steps add new cases to the decision files by themselves, go on when nothing is undecided, and otherwise stop with instructions on
screen.
Some steps also give a WARNING that does not stop the run: the runner shows it after the step and at the end, and keeps it in
`logs/pipeline/<date_time>/warnings.txt`. Step 24 warns when a flag comment that records had in its last run is on no record
now (`Final/flag_comments_disappeared.csv`): a flag disappears without a word when the step that wrote it no longer does, e.g.
a correction that finds the value already right. Check that this is meant.

| Step (number in `--list`) | What is new | What happens | What to do, then rerun with `--from` |
|---|---|---|---|
| 3 `Datasets/datasets.ipynb` | datasets | appended automatically to `Datasets/datasets_GBIF_OBIS_manual.xlsx` with `decision` empty; stops until all are decided (step 9 checks it too) | fill `decision` = `keep` (wholly or partly benthic) or `remove`; optional `uncertain` = x, 3 |
| 4 `GBIF/GBIF.ipynb` | datasets that publish one observation as two records (`PAIRED_MEASUREMENTS`) | stops when the dataset is gone or its records no longer form pairs | update or delete the rule in the notebook, 4 |
| 6 `CB/CB.ipynb` | CRITTERBASE datasets (per `ReferenceArea`) whose `Abundance` may be per another area than 1 m2 | adds the rows to sheet `critterbase` of `Recovery/count_density_manual.xlsx`; stops while a row with suggestion "check" has no decision | fill `decision` (`per m2` / `per reference area` / `leave empty`; sheet `readme` explains it), 6. If you change a decision later, rerun from 6 (step 16 stops when you forget) |
| 8 `GBIF/gbif_aphiaid.py` | names of GBIF publishers that WoRMS does not settle (several taxa, no valid name, uncertain name, another author, similar spelling); for records that GBIF could not place (empty `phylum`) also names shared with a plant or an alga, and names from bottom-fauna samples that WoRMS does not know | adds the names to the file, stops | type an AphiaID, or `gbif` (GBIF's accepted name decides; a record with an empty `phylum` is then left out), in column `decision` of `GBIF/publisher_names_manual.xlsx`, 8 |
| 9 `All_data/merge_all.ipynb` | GBIF taxa without AphiaID | appended to `GBIF/gbif_missing_aphiaID_manual.xlsx`; names that a taxon rule removes get `remove` = x by themselves (`decided_by` = auto); stops for the others | fill `aphiaID` or `remove` = x, 9 |
| 10 `validate_nomenclature.r` | AphiaIDs | looked up in WoRMS and appended to `Validate_nomenclature/validated_nomenclature_manual.xlsx`; taxa that your rules settle are decided by themselves (`decided_by` = auto, worked out again on every run) | nothing here: step 11 stops for the others |
| 11 `functional_groups.r` | accepted taxa | functional groups appended to `Functional_groups/functional_groups_manual.xlsx`; stops while a taxon has no decision | type `keep` or `remove` in column `decision` of `validated_nomenclature_manual.xlsx` (help: `worms_info`, `suggestion`), 11 |
| 12 `Filters/taxon_filter_check.py` | taxa where the taxon filter (including the taxa left out at the harvests) and WoRMS (functional group, marine / brackish / freshwater / terrestrial, extinct, parasitic) do not agree; taxa removed only because of a doubtful functional group that WoRMS inherits from a higher group | stops; full tables in `Filters/logs/taxon_filter_check.xlsx` | type what should happen to each taxon (`keep` / `remove` / `later`; sheet `readme` explains it) in `Filters/taxon_filter_manual.xlsx`, or change the rule or manual file named there, 12 |
| 13 `Filters/filters.ipynb` | taxa without a decision | safety net: steps 9-11 already stop for these (`Filters/logs/taxa_without_decision.csv`) | see the rows of steps 9-11 |
| 13 `Filters/filters.ipynb` | taxa that should be removed (pelagic, parasitic, non-marine, ...) | not detected here: step 12 compares the lists with WoRMS | optional: add rules to `Filters/taxon_removals_manual.xlsx`, 12 |
| 14 `Date/date.ipynb` | year conflicts | listed in `Date/date_conflicts.csv` | optional: lists in the notebook's first code cell, 14 |
| 16 `Recovery/recovery.ipynb` | GBIF records whose coordinate sign GBIF changed (`PRESUMED_NEGATED_LONGITUDE` / `_LATITUDE`), after the dataset and taxon filters | each record is checked against GEBCO (`GBIF/negated_coordinates.py`): GBIF's or the publisher's position, whichever fits the record's depth (wrong in about 3 % of these decisions, test in `troubleshoot.md`); GBIF's when the publisher's is on land; the rest keep GBIF's position (GBIF's position on land is no reason against it: museum positions are often a town or island centre); all are flagged; every record in `GBIF/logs/negated_coordinates.csv`; stops only for unclear records whose publisher's position is south of the study area, and lists only those datasets in `GBIF/negated_coordinates_manual.xlsx` | type `gbif` or `original` in column `decision` (original south of the study area: the record leaves the data at the LME step); optional: add a row for another dataset to decide its unclear records, or a row in sheet `records` (sourceID + decision) for a record the rule gets wrong, 16 |
| 16 `Recovery/recovery.ipynb` | counts with decimals or density units | adds them to the file, stops | decide in `Recovery/count_density_manual.xlsx`, sheet `datasets`, 16 |
| 16 `Recovery/recovery.ipynb` | datasets with `observedindividualcount` | adds them to the file, stops | decide in `Recovery/observedindividualcount_manual.xlsx`, 16 |
| 16 `Recovery/recovery.ipynb` | datasets with organismQuantityType "individuals per area" | adds them to the file, stops | check the PANGAEA unit and fill `pangaea_units` and `checked` in `Recovery/individuals_per_area_units.csv`, 16 |
| 16 `Recovery/recovery.ipynb` | a decided dataset republished under a new key | stops (decision matches no record) | add the new key to the decision or setting, 16 |
| 17 `Gear/gear.ipynb` | gear strings | adds them to the file, stops | decide the rows with `status` = new in `Gear/gear_categories_manual.xlsx` and clear `status`, 17 (16 if a string is marked `not a gear`) |
| 17 `Gear/gear.ipynb` | datasets with records named only by a phylum or Copepoda (the review shows this run's gear) | adds the datasets to the file, stops | fill `decision` = `keep` or `remove` in `Filters/low_resolution_manual.xlsx`, 17 |
| 17 `Gear/gear.ipynb` | new original names of medusa-dominated hydrozoans | adds the names to the file, stops | fill `decision` (hydroid / medusa / both) in `Filters/hydroid_names_manual.xlsx`, sheet `names`, 17 |
| 17 `Gear/gear.ipynb` | datasets with records of medusa-dominated hydrozoans | adds the datasets to the file, stops | fill `decision` (`keep` / `remove`) in `Filters/medusa_manual.xlsx`, sheet `datasets`, 17 |
| after 17, not run by the runner | datasets that may be plankton samples | nothing stops: run `python Filters/plankton_review.py` yourself after a new harvest | look at the new rows in `Filters/plankton_manual.xlsx`; for a plankton dataset set `decision` = `remove` in `Datasets/datasets_GBIF_OBIS_manual.xlsx`, 3 |
| 18 `Filters/absences.ipynb` | station x taxon tables without counts or biomass | adds them to the file, stops | type `remove dataset` or `keep` in `Filters/table_datasets_manual.xlsx`, 18 |
| 19 `Spatial_checks/spatial_checks.ipynb` | GBIF and OBIS records whose country does not fit their position (a country outside the Arctic and North Atlantic; in GBIF only with the issue `COUNTRY_COORDINATE_MISMATCH`) | adds the records to the file (`Spatial_checks/country_mismatch.py`), stops while one has no decision; a decided record that the source moves gets its decision cleared | type `remove` (wrong coordinates: the record goes, and the OBIS copies of a GBIF record) or `keep` (right position, wrong country) in `Spatial_checks/country_mismatch_manual.xlsx`, sheet `records` (help: `locality`, `swappedPosition`, `suggestion`), 19 |
| 19 `Spatial_checks/spatial_checks.ipynb` | positions on land | decided by a rule, does not stop: more than 2 km inland in both GEBCO and GSHHG = on land. All other new positions are kept (listed in `Spatial_checks/logs/positions_new.csv`) | nothing. Optional: a real station that the rule removes gets a row with `decision` = `keep` in `Spatial_checks/inland_positions_manual.xlsx` (the step stops while a row there has no decision); a position on land that the rule misses gets a row with `remove` = x in `Spatial_checks/unique_stations_manual.xlsx`, 19 |
| 20 `Deduplicate/deduplicate.ipynb` | copies of a dataset (same dataset title or same record-level `datasetName`) whose records match less than 90 %; pairs linked only by a `datasetName` and matching < 5 % are treated as not a duplicate | stops; the copy with most records is kept and filled from the others (`filledFromDuplicate`); a copy with a non-commercial licence (NC) is kept only when no other copy has a freer one (`Deduplicate/dataset_licenses.py`), and records of freer datasets are not filled from non-commercial ones; the same for the stations and shared records below | decide `duplicate` / `not a duplicate` in `Deduplicate/duplicate_pairs_manual.xlsx` sheet `pairs` (the step adds new pairs); optional: sheet `titles`, column `keep` + `keep_why`, to keep another copy than the largest (`kept_because` says why each copy is kept); sheet `extra_pairs` for copies whose names differ; sheet `unmatched` (filled by the step, no stop): records of a removed copy without a counterpart in the kept copy are removed unless `decision` = `keep` (column `unmatched_kept_nearby` tells how many have a kept record within about 5 km in the same year), 20 |
| 20 `Deduplicate/deduplicate.ipynb` | the same station (position, date, complete taxon list) in two datasets with different titles, but values that contradict; or only one taxon and no date, in datasets that share few other stations | both stations are kept; does not stop (other duplicate stations are removed record by record, and the kept record is filled from the removed one as for copies, except `verbatimDepth` and `verbatimDate`: `filledFromDuplicate` "... (same station)") | decide in `Deduplicate/station_duplicates_manual.xlsx`: sheet `stations` (`duplicate` / `not a duplicate`; `kept_if_duplicate` = the station that stays: not a non-commercial one when the other has a freer licence, then the one with most records, then the larger share of records with area, volume, trawl distance, biomass, gear, depth, count, density, then, on a full tie, the dataset title that sorts first, which decides only which dataset is credited; `kept_because` says which rule decided), sheet `undated_pairs` (`duplicate` / `not a duplicate`), 20 |
| 20 `Deduplicate/deduplicate.ipynb` | records that datasets with different titles share (compilations, museum collections, survey databases), in the pairs of datasets listed in `Deduplicate/shared_records_manual.xlsx` | matched one to one (`Deduplicate/dedup_records.py`): the record of the larger dataset is kept (a non-commercial one only when no other has a freer licence) and filled from the other (`filledFromDuplicate` "... (same record)"), records without a counterpart stay; does not stop; does not look for new pairs itself; numbers per pair in `Deduplicate/shared_records_log.csv`. Without a row in the file: records of the "PANGAEA - Data from ..." compilations that are also in the own dataset of their table (`Datasets/pangaea_tables.py`), and parts of one museum specimen (`SPECIMEN_PARTS`) | in sheet `pairs`: `copy_a`, `copy_b` (`sourceDatabase\|datasetKey`), `decision` = `duplicate` / `not a duplicate`; optional `keep` + `keep_why` to keep the other dataset's record (a survey kept instead of a museum collection takes in the jars of all collections that match its record), 20 |
| 20 `Deduplicate/deduplicate.ipynb` | datasets that hold the same sample more than once (e.g. a survey published twice in one dataset, or station means written for every grab): events with the same position and date and at least 90 % equal rows (`Deduplicate/dedup_events.py`) | adds the datasets to the file, stops; in decided datasets one event of each set is kept (all removed events: `Deduplicate/repeated_events_log.csv`) | fill `decision` (`duplicate` / `not a duplicate`) in `Deduplicate/repeated_events_manual.xlsx`, sheet `datasets`; optional `comment` = a flag for the records that are kept, 20 |
| 24 `Final/final.ipynb` | flag comments that `Final/flag_categories_manual.xlsx` does not know (`flagCategories`) | adds them to the file; decided by themselves when their words point to one category (`decided_by` = auto), else stops | type the category in column `category` of sheet `patterns` and `curator` in `decided_by`, 24 |

**Positions on land** (step 19, before the duplicates are removed, so that a copy on land cannot be kept instead of one at sea). A record is removed when its position
1. was marked as land by hand (`remove` = x in `Spatial_checks/unique_stations_manual.xlsx`: 216,584 positions looked at in a GIS until December 2026, 2,374 on land), or lies less than 1 m from
   such a position (the same station, rounded differently in OBIS and GBIF); or
2. lies more than 2 km inland in both the GEBCO grid and the GSHHG coastline. Two sources and a margin, because the grid (15 arc-seconds) misses narrow fjords and the coastline is shifted in places.
   The rule finds 2,066 of the 2,374 positions marked by hand; the others are mostly closer to the sea.

Positions closer to the sea are kept: there a mismatch is often due to the low precision of the coordinates. Exceptions to the rule, e.g. stations in narrow fjords, are in
`Spatial_checks/inland_positions_manual.xlsx`. Removed records are listed in `Spatial_checks/logs/land_removed.csv` with the reason and both distances.

**Taxa to leave out** are listed in one place: `Filters/taxon_removals_manual.xlsx`, sheet `remove`. Every rule is applied in step 13; rules
with `harvest` = x (large groups such as birds, fish and insects) are also left out at the OBIS and GBIF harvests.
Sheet `exceptions` lists taxa inside a rule's group that are kept (e.g. Arachnida, except the marine mites Halacaridae).
Prefer rules for whole groups. Sheet `covered` is a record only: rules that a rule for a higher group made unnecessary.

**Names that WoRMS has changed:** step 10 prints a note. `Validate_nomenclature/worms_refresh_apply.py` then updates the nomenclature file (commands at its top).

Record errors found in the source data in `SOURCE_ERRORS.md`. Position and depth corrections go in
`Corrections/record_corrections_manual.xlsx` (applied in steps 9 and 17), and so do wrong AphiaIDs of one name in a dataset
(column `verbatimScientificName`) and densities that are really the number in the sample (column `density`, `new_value` = `individualCount`). One error in all positions of a dataset (decimal minutes read as seconds) has one row per dataset in its sheet `position_rules`. Rows of one published table whose numbers belong to another taxon or station are listed in `Corrections/misplaced_rows.py` and removed in step 9. Single records that must be removed go in
`Corrections/record_removals_manual.xlsx`, one row per record with `decision` = `remove`, or `flag` to keep the record with a flag (applied in step 9). A record that is in both GBIF and OBIS
needs a row for each, because otherwise the copy takes its place. Step 9 stops when a listed record has got another position in the source.

# Data availability
The data is primarily available as two separate files; one Parquet file with all occurrence records in a long format, and one table with dataset-level metadata. The column datasetKey links these two files. Parquet is a column-oriented data storage format that facilitates efficient data processing and retrieval of big data. Unlike row-based formats like CSV, Parquet organizes data by columns, which allows for better compression and faster analytical queries of big datasets. Although there are no strict upper limits to how much data you can store in a CSV file, analyzing large CSV files requires significantly more processing power than Parquet files. To accommodate users who cannot access the data in Parquet format, the occurrence records are also available as one CSV file per LME. 

Version 1 (2,812,548 records) is available on Zenodo at https://doi.org/10.5281/zenodo.20782806, under the Creative Commons Attribution-NonCommercial 4.0 International License (CC BY-NC 4.0). Version 2 is in preparation. It will have two licence versions, because some source datasets may only be used non-commercially: one with all datasets (2,610,873 records from 635 datasets) under CC BY-NC 4.0, and one without the non-commercial datasets and records (2,539,243 records from 569 datasets) under CC BY 4.0. `Final/cc_by_version.py` makes the second one; it repeats steps 20-24 without the non-commercial records, so that the freer copy of a record is kept wherever there is one.

# Code availability
The R, Python and LaTeX code that was used to create the database BENTH-MARC and to generate this manuscript can be found in the GitHub repository benth-marc at https://github.com/hanna-modin/benth-marc. The workflow behind the database has 24 steps in R and Python, run in order by `run_pipeline.py` (see "Running the pipeline"). Note that certain scripts are computationally intensive and require substantial CPU and memory resources. In the main folder of the GitHub repository and on Zenodo are also Excel files that give an overview of the workflow, glossary, and mapping of columns from source databases to BENTH-MARC. In workflow.xlsx, we have described the execution order, purpose, location, potential input and output files, and potential requirement of manual work associated with each script. The full process can be repeated without any new manual work if the same input occurrence data is used, but if new harvests from OBIS and GBIF are performed, new datasets, taxa and gear types need a decision (see "Rerunning with new data: decisions"). In glossary.xlsx, there is an overview of all 75 columns in BENTH-MARC's main occurrence file and the 21 columns in the dataset-level file. We have specified the data types and data coverage of each column, added explanations, and marked which columns are valid Darwin Core terms. The file column_mapping.xlsx describes which column in the source databases has been mapped to which column in BENTH-MARC. The taxonomic filter is in `Filters/taxon_removals_manual.xlsx`, and `Filters/taxon_filter_check.py` checks it against WoRMS; taxonomic_filter.xlsx is the older overview made for version 1.

# License and citation
- **Code** (scripts and notebooks): GNU General Public License, version 3 or later (GPL-3.0-or-later), see `LICENSE`. Copyright (c) 2027 Hanna Modin and UiT The Arctic University of Norway. The pipeline was developed by Hanna Modin, Jannik Schnier and Bodil Bluhm; this attribution must be preserved in all copies and modified versions (additional term under section 7(b) of the license, see `NOTICE`).
- **Curated tables and documentation made for BENTH-MARC** (the decisions in the `*_manual.xlsx` files, the glossary, the workflow and column overviews, and the `.md` files): [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), by Hanna Modin, Jannik Schnier and Bodil Bluhm.
- **Material from others** is not covered by these licenses and keeps its own terms. This includes the CRITTERBASE export (`CB/original.xlsx`) and files derived from it, the OGSL files (`OGSL/`), cached answers from GBIF, OBIS, WoRMS, PANGAEA and DataCite, the citation style and LaTeX packages in `Manuscript/`, and the emblem of the European Union in `Figures/`.
- **The BENTH-MARC database** is published separately on Zenodo under its own license, see "Data availability".

To cite the software, use `CITATION.cff` (on GitHub: "Cite this repository"). If you use the data, cite the database: https://doi.org/10.5281/zenodo.20782806.

 	Hanna Modin
PhD Candidate
P: +47 77 64 50 27
hanna.m.modin@uit.no
Faculty of Biosciences, Fisheries and Economics
UiT The Arctic University of Norway
