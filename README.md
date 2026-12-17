# BENTH-MARC: Georeferenced zoobenthic biodiversity data from the marine Arctic 

# Authors 
Hanna Modin<sup>1</sup>, Jannik Schnier<sup>2</sup>, Jennifer Dannheim<sup>2</sup>, Paul Renaud<sup>3</sup>, Raul Primicerio<sup>1</sup>, Mikael Sejr<sup>4</sup>, Camille Poitrimol<sup>5</sup>, Cindy Grant<sup>5</sup>, Lisa Treau De Coeli<sup>5</sup>, Philippe Archambault<sup>5</sup>, Bodil Bluhm<sup>1</sup>.

<sup>1</sup> The Arctic University of Norway, Tromsø, 9037, Norway  
<sup>2</sup> Alfred Wegener Institute, Bremerhaven, 27570, Germany  
<sup>3</sup> Akvaplan-niva, Tromsø, 9296, Norway  
<sup>4</sup> Aarhus University, Aarhus, 8000, Denmark  
<sup>5</sup> Université Laval, Québec, G1V 0A6, Canada

*Correspondence to:* Hanna Modin (hanna.m.modin@uit.no)

# Abstract 
As the Arctic Ocean undergoes rapid environmental change and is subjected to increasing anthropogenic pressures, there is a growing need for comprehensive baseline data on its biodiversity. Although sampling efforts have been considerable over the past decades, the existing biodiversity records are often fragmented and scattered across multiple databases. We present BENTH-MARC, an open pan-Arctic database with BENTHos in the Marine ARCtic. BENTH-MARC contains 2,812,548 georeferenced zoobenthic taxon records of 8,331 species and 3,285 taxa at other taxonomic levels from 684 datasets and 210,867 stations (Figure 1). Data span across the entire pan-Arctic realm and integrate regional and global biodiversity databases as well as previously unpublished datasets. The records in BENTH-MARC come from two and a half centuries of sampling, from 1773-2026, and are based on morphological identification. By providing harmonized and accessible data, BENTH-MARC can support the assessment of biological consequences of ongoing environmental change, aid in the identification of biodiversity hotspots and evaluation of conservation targets. The database can also be used to guide future sampling efforts.

<img width="1910" height="1907" alt="map_stations" src="https://github.com/user-attachments/assets/4329de71-93ff-4735-bcd9-58799b2930d4" />
<I><B>Figure 1.</B> Spatial distribution of sampling stations in the BENTH-MARC database. The Arctic Large Marine Ecosystems (purple lines) define the main study area. The Large Marine Ecosystems are Labrador Sea (LS), Hudson Bay (HB), Baffin Bay (BB), Beaufort Sea (BeS), Chukchi Sea (CS), West Bering Sea (WBS), East Bering Sea (EBS), Aleutian Islands (AI), East Siberian Sea (ESS), Laptev Sea (LS), Kara Sea (KS), Barents Sea (BaS), Norwegian Sea (NS), Iceland (I), Faroe Plateau (FP), Greenland Sea (GS), North Canadian Archipelago (NCA) and Central Arctic Ocean (CAO).</I>

# Data sources
BENTH-MARC includes publicly available, and previously unpublished, georeferenced and morphologically identified metazoan datasets of meio-, macro- and megabenthos in the Arctic LMEs. Only invertebrates were included, more specifically from the following phyla: Annelida, Mollusca, Arthropoda, Echinodermata, Cnidaria, Porifera, Sipuncula, Bryozoa, Chordata, Brachiopoda, Nematoda, Nemertea, Tardigrada, Platyhelminthes, Hemichordata, Kinorhyncha, Priapulida, Loricifera, Phoronida and Entoprocta. Data were extracted from GBIF and OBIS on 2026-05-05. The records were downloaded using the R packages rGBIF and robis, which offer programmatic access to the application programming interface (API) of GBIF and OBIS. To access associated metadata and information, complementary downloads targeted the related Extended Measurement or Fact (eMoF) extensions. The GBIF downloads are available at at https://doi.org/10.15468/dd.a8vs9g26 and https://doi.org/10.15468/dd.qvy3m627. Data from CRITTERBASE were downloaded through Alfred Wegener’s Institute’s dedicated web portal on 2026-02-06. Data from OGSL were obtained from the laboratory of P. Archambault (personal communication, 11 March 2026). References to all included datasets are available in the datasets.csv file.

# Counts, densities and biomass (from version 2, in preparation)
Sources report quantities in different ways: as numbers of animals in a sample, as numbers per square metre, as percentages, or as weights with or without a stated unit. The Recovery step (`Recovery/recovery.ipynb`) fills missing values from the source records, the eMoF extensions, CRITTERBASE and the datasets' publications, and keeps them apart as follows:

- `individualCount` holds only whole animals counted in the sample. Values that are not counts (e.g. percentages) are removed and kept in `flaggedComment`.
- `density` and `densityUnit` (`ind/m2` or `ind/m3`) hold numbers per area or volume, converted to per m2 or per m3 where the source states the reference area (e.g. counts in a 0.25 m2 box core given per m2). For a few datasets the source gives no reference area; their densities are stored as given with an empty `densityUnit`, and the records are flagged.
- `areaSampled` and `volumeSampled_m3` hold the area or volume actually sampled, never the reference area of a density.
- `biomass` with `biomassUnit` keeps the unit of the source, e.g. `g`, `mg`, `g/m2`, `mg/m2` or `g/1000 m2`; `biomassType` gives the weight basis (`wet`, `dry` or `AFDM`, ash-free dry mass) where the source, its publication or the unit states it, and is empty otherwise. A unit without an area (`g`, `mg`) means the biomass in the whole sample, not per m2; `areaSampled` gives the size of the sample where it is known. Units that the data do not state were taken from the dataset's publication. A biomass of 0 is kept: it means below weighing precision, not absence.
- Whether a value is a count or a density was decided per dataset, using the dataset's publication where one could be found, in `Recovery/observedindividualcount_manual.xlsx` and `Recovery/count_density_manual.xlsx`. Each decision lists the publication and the evidence.
- Records whose value rests on an assumption or an uncertain reading get `flagged` = True. `flaggedComment` gives the reason, and several reasons are separated by "; ". `Recovery/recovered_values.parquet` logs every filled or changed value with its source.

# Running the pipeline

The pipeline is meant to be rerun at intervals with the newest data from the same sources. Everything runs from the
repository root with `run_pipeline.py`; steps that need a curator's decision stop and name the file to fill in.

## Setup (once)

1. Python: `conda env create -f environment.yml`, `conda activate benth-marc`, then
   `python -m ipykernel install --user --name benth-marc` (the Jupyter kernel the runner uses; set the environment
   variable `BENTH_MARC_KERNEL` to use another kernel).
2. R (4.5): `Rscript install_R_packages.R`.
3. GBIF account (https://www.gbif.org): set the environment variables `GBIF_USER`, `GBIF_PWD` and `GBIF_EMAIL`, e.g. in
   `~/.Renviron`. Needed for the GBIF download only.

## Inputs that are not downloaded by a script

| Input | Where to get it | Put it in |
|---|---|---|
| CRITTERBASE | Export of the datasets from the CRITTERBASE portal of the Alfred Wegener Institute (https://critterbase.awi.de) as one Excel file with the sheets Cruise, Station, Device, Sample, Subsample, Subset, Biota, Dataset, Gear, Taxon, ... | `CB/original.xlsx` (the current export is in git) |
| OGSL | Archambault, P., Grant, C. and Treau De Coeli, L. (2026) "Ecological Characterization of Benthos and Physicochemical Properties of Sediments (Granulometry, Organic Matter, Pigments) from the Amundsen Missions (2007-2024)." doi:10.26071/805a32b6-347b-49e0 (CC-BY 4.0). Darwin Core archive from the OGSL catalogue: `OGSL/OGSL.ipynb` downloads it itself when its input folder is missing (delete or rename the folder to get a newer version) | `OGSL/DwC_ulaval_biome_amd_v1/` (folder name `INPUT_DIR` in `OGSL/OGSL.ipynb`); dataset metadata in `OGSL/dataset_info.xlsx` |
| GEBCO grid | Downloaded by `GEBCO/gebco_download.py` (step 15, before Recovery) via OPeNDAP from CEDA (study area 49-90 N; set `GEBCO_YEAR` at the top of the script to the newest release, https://www.gebco.net) | `GEBCO/gebco_merged.tif` |
| Seafloor geomorphology | Global Seafloor Geomorphic Features Map (Harris et al. 2014, Marine Geology 352: 4-24, https://doi.org/10.1016/j.margeo.2014.01.011), shapefiles from https://www.bluehabitats.org (its licence does not allow redistribution) | `Geo/*.shp` |

The LME boundaries (`LME_boundaries_2014/LME_2013_polygon_projected.*`), the study-area polygons (`east.wkt`,
`west.wkt`) and all decision files are in git.

## Run

```
python run_pipeline.py --list        # the 23 steps
python run_pipeline.py --from 1      # new harvests from GBIF (download DOIs written to GBIF/harvest_*.txt) and OBIS, then everything else
python run_pipeline.py               # without new harvests: from Datasets/datasets.ipynb (step 3) to the final file
python run_pipeline.py --from 16     # restart at a step after filling a review file
```

Logs: `logs/pipeline/<date_time>/`. From the merge to the final file the run took about one hour (2026-12-11, a laptop). Steps that
query web services (WoRMS, OBIS, GBIF, PANGAEA, CRITTERBASE) keep caches in git (`Recovery/cache/`, `Date/*_cache.parquet`, `GBIF/gbif_aphiaid_cache.csv`,
`Filters/*_worms_cache.csv`); only records that are not in a cache are fetched.

## Rerunning with new data: decisions

New harvests bring new datasets, names, gear strings and quantities. The decision files (`*_manual.xlsx`) keep all
earlier decisions; only new cases need one. Run the review scripts from the repository root. Close the files in Excel
before running a step.

The steps add new cases to the decision files by themselves, go on when nothing is undecided, and otherwise stop with instructions on
screen. Only new positions for the land check stay in a separate file.

| Step (number in `--list`) | What is new | What happens | What to do, then rerun with `--from` |
|---|---|---|---|
| 3 `Datasets/datasets.ipynb` | datasets | appended automatically to `Datasets/datasets_GBIF_OBIS_manual.xlsx` with `Keep` empty; stops until all are decided (step 9 checks it too) | fill `Keep` = `keep` (wholly or partly benthic) or `remove`; optional `uncertain` = x, 3 |
| 4 `GBIF/GBIF.ipynb` | datasets that publish one observation as two records (`PAIRED_MEASUREMENTS`) | stops when the dataset is gone or its records no longer form pairs | update or delete the rule in the notebook, 4 |
| 9 `All_data/merge_all.ipynb` | GBIF taxa without AphiaID | appended to `GBIF/gbif_missing_aphiaID_manual.xlsx`; names that a taxon rule removes get `remove` = x by themselves (`decided_by` = auto); stops for the others | fill `aphiaID` or `remove` = x, 9 |
| 10 `validate_nomenclature.r` | AphiaIDs | looked up in WoRMS and appended to `Validate_nomenclature/validated_nomenclature_manual.xlsx`; taxa that your rules settle are decided by themselves (`decided_by` = auto, worked out again on every run) | nothing here: step 11 stops for the others |
| 11 `functional_groups.r` | accepted taxa | functional groups appended to `Functional_groups/functional_groups_manual.xlsx`; stops while a taxon has no decision | type `keep` or `remove` in column `decision` of `validated_nomenclature_manual.xlsx` (help: `worms_info`, `suggestion`), 11 |
| 12 `Filters/taxon_filter_check.py` | taxa where the taxon filter (including the taxa left out at the harvests) and WoRMS (functional group, marine / brackish / freshwater / terrestrial, extinct, parasitic) do not agree | stops; full tables in `Filters/taxon_filter_check.xlsx` | type what should happen to each taxon (`keep` / `remove` / `later`; sheet `readme` explains it) in `Filters/taxon_filter_manual.xlsx`, or change the rule or manual file named there, 12 |
| 13 `Filters/filters.ipynb` | taxa without a decision | safety net: steps 9-11 already stop for these (`Filters/taxa_without_decision.csv`) | see the rows of steps 9-11 |
| 13 `Filters/filters.ipynb` | datasets with records named only by a phylum or Copepoda | adds the datasets to the file, stops | fill `decision` in `Filters/low_resolution_manual.xlsx`, 13 |
| 13 `Filters/filters.ipynb` | new original names of medusa-dominated hydrozoans | adds the names to the file, stops | fill `decision` (hydroid / medusa / both) in `Filters/hydroid_names_manual.xlsx`, sheet `names`, 13 |
| 13 `Filters/filters.ipynb` | taxa that should be removed (pelagic, parasitic, non-marine, ...) | not detected here: step 12 compares the lists with WoRMS | optional: add rules to `Filters/taxon_removals_manual.xlsx`, 12 |
| 14 `Date/date.ipynb` | year conflicts | listed in `Date/date_conflicts.csv` | optional: lists in the notebook's first code cell, 14 |
| 16 `Recovery/recovery.ipynb` | counts with decimals or density units | adds them to the file, stops | decide in `Recovery/count_density_manual.xlsx`, 16 |
| 16 `Recovery/recovery.ipynb` | datasets with `observedindividualcount` | adds them to the file, stops | decide in `Recovery/observedindividualcount_manual.xlsx`, 16 |
| 16 `Recovery/recovery.ipynb` | datasets with organismQuantityType "individuals per area" | adds them to the file, stops | check the PANGAEA unit and fill `pangaea_units` and `checked` in `Recovery/individuals_per_area_units.csv`, 16 |
| 16 `Recovery/recovery.ipynb` | a decided dataset republished under a new key | stops (decision matches no record) | add the new key to the decision or setting, 16 |
| 17 `Gear/gear.ipynb` | gear strings | adds them to the file, stops | decide the rows with `status` = new in `Gear/gear_categories_manual.xlsx` and clear `status`, 17 (16 if a string is marked `not a gear`) |
| 18 `Filters/absences.ipynb` | station x taxon tables without counts or biomass | adds them to the file, stops | type `remove dataset` or `keep` in `Filters/table_datasets_manual.xlsx`, 18 |
| 19 `Deduplicate/deduplicate.ipynb` | copies of a dataset (same dataset title or same record-level `datasetName`) whose records match less than 90 %; pairs linked only by a `datasetName` and matching < 5 % are treated as not a copy | stops; the copy with most records is kept and filled from the others (`filledFromDuplicate`) | decide `copy` / `not a copy` in `Deduplicate/copy_pairs_manual.xlsx` sheet `pairs` (the step adds new pairs); optional: sheet `titles`, column `keep` + `keep_why`, to keep another copy than the largest (`kept_because` says why each copy is kept); sheet `extra_pairs` for copies whose names differ, 19 |
| 19 `Deduplicate/deduplicate.ipynb` | the same station (position, date, complete taxon list) in two datasets with different titles, but values that contradict; or only one taxon and no date, in datasets that share few other stations | both stations are kept; does not stop | decide in `Deduplicate/station_duplicates_manual.xlsx`: sheet `stations` (`duplicate` / `not a duplicate`), sheet `undated_pairs` (`copy` / `not a copy`), 19 |
| 20 `LME_boundaries_2014/lme.ipynb` | positions not checked for land | stops; new positions are in their own file, `LME_boundaries_2014/unique_stations_unreviewed.csv` | check them in GIS, add them to `unique_stations_manual.csv` (`remove` = x on land), 20 |

**Taxa to leave out** are listed in one place: `Filters/taxon_removals_manual.xlsx`, sheet `remove`. Every rule is applied in step 13; rules
with `harvest` = x (large groups such as birds, fish and insects) are also left out at the OBIS and GBIF harvests.
Sheet `exceptions` lists taxa inside a rule's group that are kept (e.g. Arachnida, except the marine mites Halacaridae).
Prefer rules for whole groups. Sheet `covered` is a record only: rules that a rule for a higher group made unnecessary.

Record errors found in the source data in `SOURCE_ERRORS.md`. Position and depth corrections go in
`Corrections/record_corrections_manual.xlsx` (applied in steps 9 and 17).

# Data availability
The data is primarily available as two separate files; one Parquet file with all occurrence records in a long format, and one CSV file with dataset-level metadata. The column datasetKey links these two files. Parquet is a column-oriented data storage format that facilitates efficient data processing and retrieval of big data. Unlike row-based formats like CSV, Parquet organizes data by columns, which allows for better compression and faster analytical queries of big datasets. Although there are no strict upper limits to how much data you can store in a CSV file, analyzing large CSV files requires significantly more processing power than Parquet files. To accommodate users who cannot access the data in Parquet format, the occurrence records are also available as one CSV file per LME. 

All files are available on Zenodo at https://doi.org/10.5281/zenodo.20782806. Usage license is under the Creative Commons Attribution-NonCommercial 4.0 International License (CC BY-NC 4.0).

# Code availability
The R, Python and LaTeX code that was used to create the database BENTH-MARC and to generate this manuscript can be found in the GitHub repository benth-marc at https://github.com/hanna-modin/benth-marc. The workflow behind the database includes 19 scripts, of which five are in R and 14 in Python. Note that certain scripts are computationally intensive and require substantial CPU and memory resources. In the main folder of the GitHub repository and on Zenodo are also Excel files that give an overview of the workflow, glossary, mapping of columns from source databases to BENTH-MARC, and the main taxonomic filter. In workflow.xlsx, we have described the execution order, purpose, location, potential input and output files, and potential requirement of manual work associated with each script. The full process can be repeated without any new manual work if the same input occurrence data is used, but if new harvests from OBIS and GBIF are performed, there will be a need to manually update the filters and MoF selection based on the new datasets. In glossary.xlsx, there is an overview of all 67 columns in BENTH-MARC's main occurrence file and the 12 columns in the dataset-level file. We have specified the data types and data coverage of each column, added explanations, and marked which columns are valid Darwin Core terms. The file column_mapping.xlsx describes which column in the source databases has been mapped to which column in BENTH-MARC, whereas taxonomic_filter.xlsx gives an overview of the main taxonomic filter and its validation through WoRMS.

# License and citation
- **Code** (scripts and notebooks): MIT License, see `LICENSE`.
- **Curated tables and documentation made for BENTH-MARC** (the decisions in the `*_manual.xlsx` files, the glossary, the workflow and column overviews, and the `.md` files): [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), by Hanna Modin, Jannik Schnier and Bodil Bluhm.
- **Material from others** is not covered by these licenses and keeps its own terms. This includes the CRITTERBASE export (`CB/original.xlsx`) and files derived from it, the OGSL files (`OGSL/`), the Large Marine Ecosystem boundaries (`LME_boundaries_2014/`), cached answers from GBIF, OBIS, WoRMS, PANGAEA and DataCite, and the citation style and LaTeX packages in `Manuscript/`.
- **The BENTH-MARC database** is published separately on Zenodo under its own license, see "Data availability".

To cite the software, use `CITATION.cff` (on GitHub: "Cite this repository"). If you use the data, cite the database: https://doi.org/10.5281/zenodo.20782806.

 	Hanna Modin
PhD Candidate
P: +47 77 64 50 27
hanna.m.modin@uit.no
Faculty of Biosciences, Fisheries and Economics
UiT The Arctic University of Norway
