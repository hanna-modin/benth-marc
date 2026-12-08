"""Builds arctic-benthic-biodiversity/Recovery/recovery.ipynb (merge of MoF/mof.ipynb and a-b-h Recovery/recovery.ipynb)."""
import nbformat as nbf

OUT = r"C:\Users\hamod4691\Code\arctic-benthic-biodiversity\Recovery\recovery.ipynb"
cells = []


def md(text):
    cells.append(nbf.v4.new_markdown_cell(text.strip("\n")))


def code(text, tags=None):
    cell = nbf.v4.new_code_cell(text.strip("\n"))
    if tags:
        cell.metadata["tags"] = tags
    cells.append(cell)


md(r"""
# Recover counts, biomass, sampled area, gear and sampling fields

Fills **missing** values in the merged records from source fields that the per-source notebooks did not use:
`individualCount`, `biomass`/`biomassUnit`, `areaSampled`/`areaSampledUnit`, `volumeSampled_m3`, `gear`,
`samplingEffort`, `sex`, `lifeStage`, `meshSize_mm`, depth (`depthA_m`/`depthB_m` with their types), end coordinates
(`decimalLatitudeStop`/`decimalLongitudeStop`) and `trawlingDistance_m`. It also puts the units of existing values on one
standard.

It reads `Filters/merged_all_lowres.parquet` and writes `Recovery/merged_recovered.parquet`, which
`Filters/absences.ipynb` reads.

Written 2026-12-08: a merge of the old `MoF/mof.ipynb` (fixed list of measurement-or-fact types, run on BENTH-MARC v1)
and arctic-benthic-hotspots `Recovery/recovery.ipynb` (the rest, run afterwards on BENTH-MARC). Its rules come first, in
the order the old notebook applied them. What changed compared with `MoF/mof.ipynb` is listed at the end of this
description.

**Rules**
- Existing values are never overwritten. Only empty values (NA, empty string, `nan`, `-999`) are filled. One exception
  is logged: existing `gear` values listed in `EMPTY_GEAR` are not gears and are emptied.
- Count and biomass are only taken from occurrence-level measurements. OBIS MoF rows with `level` 1 belong to the
  event, e.g. "Total macrofaunal biomass" of the whole sample, and are not a taxon's count or biomass. Event-level rows
  still give sampling fields: gear, depth, mesh size and area.
- Zeros found in the sources (a count or biomass of 0) are filled last, only where no source gave a positive value. They
  are logged with the source label plus ` (zero)`. `Filters/absences.ipynb` then decides whether they are absences.
- Densities follow the convention used in the data: a density is stored as `individualCount` with the reference area in
  `areaSampled`/`areaSampledUnit`, e.g. 12 individuals/m² → `individualCount` 12, `areaSampled` 1, `m2`. Per-volume
  densities use `volumeSampled_m3` instead. A density is only filled where the reference field is empty or already
  holds the same reference. Biomass densities keep their unit in `biomassUnit` (e.g. `g/100 m2`).
- `observedindividualcount` in `dynamicProperties` (OBIS schema 1.x) is a count in some datasets and a density in
  others. It is used per dataset, as decided in `Recovery/observedindividualcount_manual.xlsx`. The step stops while a
  dataset that needs it has no decision; `Recovery/observedindividualcount_review.py` adds new datasets to that file.
- Gear: recovered strings are written to `gear` as found (case kept), after `GEAR_CORRECTIONS`. `gear` is part of the
  station definition, so a recovered gear is spread to the other records of the same station (dataset, position, date)
  when they lack gear and the station has exactly one recovered gear. Records whose gear rests on an assumption (an
  assumed gear source) get `flagged` = True and a `flaggedComment`. **Gear categories are not assigned here.** The gear
  step after this one assigns them from the manual gear file, flags uncertain categories and removes the records its
  gear file marks for removal. `Recovery/recovered_gear_strings.csv` lists the recovered strings for that step.

**Sources:** the record itself (`dynamicProperties`, `gear`); the OBIS and GBIF harvests of 2026-05-05
(`OBIS/merged_OBIS.parquet`, `GBIF/merged_GBIF.parquet`, `OBIS/mof_OBIS.parquet`,
`GBIF/*/verbatim/dwc_measurementorfact.txt`); CRITTERBASE (`CB/original.xlsx`); and PANGAEA event metadata and dataset
pages, read online and cached in `Recovery/cache/`. Delete a cache file to rebuild it; the online sources reflect the
day they were read, not the harvest date.

**Sources and assumptions:** every filled or changed value is logged with its `source`. `RECOVERY_SOURCES` (next
section) and `Recovery/recovery_sources.xlsx` say what each source is, how reliable it is and what was assumed. Check
the rows with confidence **assumed** before relying on those values.

**Outputs:**
- `Recovery/merged_recovered.parquet`: the data.
- `Recovery/recovered_values.parquet`: one row per filled or changed value (`sourceDatabase`, `sourceID`, `datasetKey`,
  `column`, `old`, `new`, `source`, `confidence`).
- `Recovery/recovery_sources.xlsx`: per source and column, the values filled, datasets, confidence and assumption.
- `Recovery/recovery_summary_by_dataset.csv`, `Recovery/recovered_zeros.csv`, `Recovery/recovered_gear_strings.csv`.

**Changes compared with `MoF/mof.ipynb`** (bugs fixed and assumptions removed; each is logged under its source):
- `observedindividualcount`: the old cell filled 12,908 counts, but the next cell started again from the unfilled input,
  so none reached BENTH-MARC v1. Several of the datasets give densities there. They are now used per dataset decision.
- Density units are no longer written into `areaSampledUnit`. The old step wrote e.g. "Number per 100 square meter"
  (OBIS abundance) or "Number per m3" there; now the reference area (100 m2) or volume (1 m3) is filled instead.
- GBIF "biomass" in "Gram biomass per 100 square meter" now gets `biomassUnit` `g/100 m2` (old: `g`), like the same
  measurement in OBIS. The old step's `areaSampled` 100 m2 on biomass-only records is not set.
- Event-level OBIS measurements are no longer read as a taxon's count or biomass. Examples: "Total macrofaunal biomass"
  of the sample was the biomass of 497 polychaete records; in a Beaufort Sea beam-trawl dataset the station total
  abundance (e.g. 29,971 per 1000 m2) was the count of 40 records whose own value is "n/a".
- Where a record has two values of one measurement type, the unit decides which rule applies. The old step took the
  first row: 181 records got an abundance ("biomass" in "Individuals per 1000 square meter") as their biomass. They now
  get it as a count per 1000 m2, and their real biomass (g/1000 m2).
- organismQuantityType "m2" and "square metre" (ROV mosaics) is the area an organism covers, not a density: no longer
  read as individuals per m2 (11 records).
- 'Mass (kg)=' in dynamicProperties is now read (the old regex never matched) and comes before the MoF "Mass" value. In
  one dataset (623 records) the MoF values lost their decimal point (115 kg for 11.5 kg).
- A density whose record already holds a different sampled area is not filled (the old step filled the count and kept
  the other area). The organismQuantity "individuals per square metre" rule no longer adds 1 to an existing area.
- `sex`/`lifeStage` values that carry no information (`undefined`, `unknown`, ...) are not filled.
- Trawl distances written with their unit ("360 m") are read. Mesh sizes in µm are converted to mm, as before, but
  only where `meshSize_mm` is empty.
- GBIF "Sample collecting device" is read as gear, not as `samplingEffort` (it filled nothing before).
- Not ported: `SubSampleNumbers` → `individualCount`. It filled nothing, because every record that has it already has a
  count, and the two differ in 479 of 749 records, so it is not the count.
""")

code(r'''
# Parameters (papermill can override these, e.g. to test on scratch copies)
DATA_PATH = "Filters/merged_all_lowres.parquet"
OUTPUT_PATH = "Recovery/merged_recovered.parquet"
RECOVERY_DIR = "Recovery"
CACHE_DIR = "Recovery/cache"
OBSERVED_COUNT_MANUAL = "Recovery/observedindividualcount_manual.xlsx"
# Scratch tests only: True leaves datasets without a decision in OBSERVED_COUNT_MANUAL empty instead of stopping
ALLOW_UNDECIDED = False
''', tags=["parameters"])

code(r'''
import math
import os
import re
import sys
import time
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

os.chdir(r"C:\Users\hamod4691\Code\arctic-benthic-biodiversity")
sys.path.insert(0, os.getcwd())
from station_definition import STATION_COLUMNS, normalize_station_columns

RECOVERY_DIR = Path(RECOVERY_DIR)
CACHE_DIR = Path(CACHE_DIR)
CACHE_DIR.mkdir(parents=True, exist_ok=True)
CHANGES_PATH = RECOVERY_DIR / "recovered_values.parquet"
SUMMARY_PATH = RECOVERY_DIR / "recovery_summary_by_dataset.csv"
ZEROS_PATH = RECOVERY_DIR / "recovered_zeros.csv"
GEAR_STRINGS_PATH = RECOVERY_DIR / "recovered_gear_strings.csv"
SOURCES_PATH = RECOVERY_DIR / "recovery_sources.xlsx"

OBIS_HARVEST = Path("OBIS/merged_OBIS.parquet")
GBIF_HARVEST = Path("GBIF/merged_GBIF.parquet")
OBIS_MOF = Path("OBIS/mof_OBIS.parquet")
GBIF_MOF = [Path("GBIF/east_data/verbatim/dwc_measurementorfact.txt"), Path("GBIF/west_data/verbatim/dwc_measurementorfact.txt")]
CRITTERBASE = Path("CB/original.xlsx")
DATASET_TITLES = Path("Datasets/datasets_GBIF_OBIS.xlsx")
SCHEMA_PATH = Path("column_data_types.xlsx")
''')

md(r"""
## Sources and assumptions

Every value this notebook fills or changes is logged with a `source` label. `RECOVERY_SOURCES` describes each label
(regex on the label, first match wins):

- **direct**: copied from a field whose meaning and unit are given in the source record.
- **derived**: parsed from free text, computed (e.g. distance × width) or reinterpreted by a rule that follows from the
  source (e.g. a mislabelled abundance); the rule is stated.
- **assumed**: relies on an assumption that is not stated in the source (a unit, a gear, a match). Check these.
- **manual**: a decision recorded in the settings or a manual file.

A label without a row here is reported as "not described" when the notebook saves; add a row for it.
""")

code(r'''
# (regex on the source label, confidence, assumption / what was done)
RECOVERY_SOURCES = [
    # ---------------------------------------------------------------- zeros (checked first: label = source + " (zero)")
    (r" \(zero\)$", "direct",
     "A count or biomass of 0 in the source (the label before '(zero)' names it). Filled last, only where no source "
     "gave a positive value. A zero is an absence or a placeholder, not an occurrence: Filters/absences.ipynb removes "
     "it when it follows the station x taxon table pattern."),
    # ---------------------------------------------------------------- gear
    (r"^(OBIS|GBIF) MoF gear$", "direct",
     "Gear from a measurement-or-fact whose type names the gear or sampling device (GEAR_MOF_TYPES), event or "
     "occurrence level, copied as written."),
    (r"^(OBIS|GBIF) samplingProtocol$", "direct",
     "Gear string copied from the record's samplingProtocol field. Strings in GEAR_CORRECTIONS are corrected after "
     "checking the source (e.g. Young Sound 1996 '04 m2 van veen grab' -> 0.04 m2)."),
    (r"occurrenceRemarks geartype$|occurrenceRemarks collectingmethod$", "derived",
     "Gear parsed from the free text in occurrenceRemarks ('geartype: ...' or 'collectingMethod=...'). Strings in "
     "GEAR_CORRECTIONS are corrected after checking the source."),
    (r"^GBIF occurrenceRemarks$", "derived",
     "'underwater video' found in the free text of occurrenceRemarks."),
    (r"^PANGAEA event metadata \(dataset\)$", "derived",
     "The dataset's PANGAEA DOI (from the GBIF/OBIS dataset page) has events that all use one method/device; that "
     "method is given to every record of the dataset that lacks gear."),
    (r"^PANGAEA event metadata \(by coordinates\)$", "assumed",
     "The PANGAEA events use several methods; a record gets the method of the event at the same position, matched on "
     "latitude/longitude rounded to 0.01 degree (about 1 km), but only where all events at that position used the "
     "same method (positions with two or more gears are left without gear). Assumes the record belongs to that "
     "event."),
    (r"^dataset gear checked in publication$", "derived",
     "One gear for the whole dataset, checked in its publication or report (DATASET_GEAR_CHECKED, with the reference). "
     "Not flagged."),
    (r"^dataset gear assumed \(DATASET_GEAR_ASSUMED\)$", "assumed",
     "One gear for the whole dataset, assumed from sampling guidelines because the dataset itself gives no gear "
     "(DATASET_GEAR_ASSUMED): Offshore reference stations (Finnmark; Norwegian/Barents Sea) = grab, from the "
     "Norwegian offshore petroleum monitoring guidelines (0.1 m2 Day or van Veen grab; ICES/OSPAR, TA-2849) and "
     "0.1 m2 in all records. Records are flagged = True with the reason in flaggedComment."),
    (r"^dataset metadata \(EML/title\)$", "assumed",
     "One gear for the whole dataset, read from its abstract, methods or title (DATASET_GEAR). Assumes the dataset "
     "used only that gear. Records are flagged = True."),
    (r"^same station$", "derived",
     "Gear recovered for other records of the same station (dataset, position, date), where only one gear was "
     "recovered for that station."),
    (r"^not a gear \(EMPTY_GEAR\)$", "manual",
     "Existing gear value that is not a gear (EMPTY_GEAR: a cruise name, 'unknown', 'Ukjent metode') emptied."),
    (r"^gear assumption flag$", "assumed",
     "flagged = True and a flaggedComment for records whose recovered gear comes from an assumed source "
     "(GEAR_SOURCE_FLAGS, DATASET_GEAR_ASSUMED). Uncertain gear categories are flagged by the gear step."),
    # ---------------------------------------------------------------- dynamicProperties of the record
    (r"dynamicProperties observedweight$", "direct",
     "'ObservedWeight=' in dynamicProperties (OBIS schema 1.x), the weight of the taxon in the sample. Its unit is "
     "set by 'OBIS schema ObservedWeight unit'."),
    (r"dynamicProperties SubSampleWeightInGrams$", "direct",
     "'SubSampleWeightInGrams=' in dynamicProperties, unit g."),
    (r"dynamicProperties Mass \(kg\)$", "direct", "'Mass (kg)=' in dynamicProperties, unit kg."),
    (r"^observedindividualcount: count", "manual",
     "'observedindividualcount=' in dynamicProperties, read as the number of individuals in the sample for the datasets "
     "decided 'count' in Recovery/observedindividualcount_manual.xlsx (decision and evidence there)."),
    (r"^observedindividualcount: density", "derived",
     "'observedindividualcount=' in dynamicProperties is a density for the datasets decided 'density' in "
     "Recovery/observedindividualcount_manual.xlsx (reference area and the publication checked there). Stored as "
     "individualCount with the reference area in areaSampled; the records get flagged = True and a flaggedComment."),
    # ---------------------------------------------------------------- counts and biomass
    (r"^(OBIS|GBIF) individualCount$", "direct",
     "individualCount of the source record, lost when the data were merged."),
    (r"organismQuantity \(abundance\)$", "assumed",
     "organismQuantityType 'abundance' with no unit: read as the number of individuals in the sample, not a density."),
    (r"organismQuantity \(individuals per area\)$", "assumed",
     "organismQuantityType 'individuals per area' names no area: stored as individualCount; areaSampled is left as "
     "it is (old MoF step rule). The value may be a density for an area that is not given."),
    (r"organismQuantity \((individuals|individual|individualcount|count|number of individuals|number|antall)\)$", "direct",
     "organismQuantity whose type says it is a number of individuals in the sample."),
    (r"organismQuantity \((biomass.*|grams?|kg|g|g/m2|wet weight g/m2)\)$", "direct",
     "organismQuantity that is a biomass; the unit is taken from organismQuantityType."),
    (r"organismQuantity \(.*(/|per ).*\)( \(reference (area|volume)\))?$", "derived",
     "organismQuantity that is a density (individuals per area or volume): stored as individualCount with the "
     "reference area in areaSampled/areaSampledUnit (or volume in volumeSampled_m3), as elsewhere in the data."),
    (r"MoF wtmea \[kg\]$", "derived",
     "ICES VME measurement 'WTMEA' (measured weight) in kg, read as the wet weight of the taxon in the catch."),
    (r"MoF biomass \[individuals per 1000 square meter\]( \(reference area\))?$|^abundance stored as biomass$", "derived",
     "A value labelled biomass but with the unit 'individuals per 1000 square meter' is an abundance: moved to "
     "individualCount with areaSampled 1000 m2, and biomass/biomassUnit emptied."),
    (r"MoF abundance of biological entity specified elsewhere per unit volume of the water body \[number per square metre\]"
     r"( \(reference area\))?$", "assumed",
     "Type says per volume of water, unit says per square metre: read by its unit, as individuals per m2 (55 records)."),
    (r"MoF standardized (number|weight).*tow( \[kg\])?( \(samplingEffort\))?$", "direct",
     "Standardized catch for a 15 or 24 min tow (number or kg); samplingEffort gets the measurement type where empty."),
    (r"MoF (count|individualcount|abundnr|observedindividualcount|taxon abundance|count \(in assayed sample\).*)$", "direct",
     "Measurement-or-fact count of individuals."),
    (r"MoF (abundance.*|count_per_1000m2.*)", "derived",
     "Measurement-or-fact abundance per area or volume: stored as individualCount with the reference area in "
     "areaSampled/areaSampledUnit (or volume in volumeSampled_m3)."),
    (r"MoF (mass|wet weight|polychaete biomass|biomass|weight_whole|weight_g_per_1000m2).*\[.*\]$", "direct",
     "Measurement-or-fact biomass; unit from measurementUnit."),
    (r"^CRITTERBASE Abundance per ReferenceArea( \(reference area\))?$", "derived",
     "CRITTERBASE Abundance (a density) where Count is empty: stored as individualCount with ReferenceArea in "
     "areaSampled (m2)."),
    (r"^CRITTERBASE SumWet$", "direct",
     "CRITTERBASE SumWet, wet weight per reference area, unit g/m2."),
    # ---------------------------------------------------------------- other sampling fields from MoF
    (r"MoF (sex|lifeStage)$", "direct",
     "Measurement-or-fact sex or life stage, copied as written (values without information such as 'unknown' skipped)."),
    (r"MoF mesh size \[mm\]$", "direct", "Measurement-or-fact sieve or mesh size in mm."),
    (r"MoF mesh size \[um -> mm\]$", "direct", "Measurement-or-fact net or sieve mesh size in micrometres, divided by 1000."),
    (r"MoF depth ", "direct",
     "Measurement-or-fact depth in m (depth_end -> depthB_m 'end', sampling_depth -> depthA_m 'unknown', "
     "sampling_depth_max / Depth max -> depthA_m 'maximum', sampling_depth_min / Depth min -> depthB_m 'minimum')."),
    (r"MoF end (latitude|longitude)$", "direct", "Measurement-or-fact EndLatitude/EndLongitude of the haul."),
    (r"MoF trawling distance$", "direct",
     "Measurement-or-fact trawl distance or haul length in m (the number at the start of the value)."),
    # ---------------------------------------------------------------- sampled area and volume
    (r"MoF aperture area \[m\^2\]$|MoF area \[squared metres\]$", "direct",
     "Measurement-or-fact sampler area in m2."),
    (r"MoF sampling device aperture diameter$", "derived",
     "Sampled area = pi * (diameter / 2)^2 from the sampler's aperture diameter in cm; assumes a round opening (corer)."),
    (r"sampleSizeValue/Unit$", "direct",
     "sampleSizeValue with an area unit in sampleSizeUnit (converted where needed, e.g. hectare to m2)."),
    (r"sampleSizeValue distance x width$", "derived",
     "Trawl area = towed distance x width of the trawl opening, from 'Distance X x width of the trawl opening Y'; "
     "both read as metres (not stated in the text)."),
    (r"samplingEffort AreaSweptkm2$", "direct",
     "Swept area from samplingEffort 'AreaSweptkm2=...', unit km2."),
    (r"dynamicProperties SampleSize$", "direct",
     "Value and unit from 'SampleSize=...' in dynamicProperties. A value without a unit is filled without unit; see "
     "'OBIS schema SampleSize unit'."),
    (r"^gear string area \(m2\)$", "direct",
     "Area of the sampler written in the gear string (e.g. 'van veen grab 0.1m2', 'grab, grabb 0,1 m²'). It is the "
     "area of one deployment: if a sample pools several grabs, the sampled area is a multiple of it."),
    (r"^gear string area \(dimensions\)$", "derived",
     "Area computed from sampler dimensions in the gear string: width x length ('box corer 50cm x 50cm') or "
     "pi * (diameter / 2)^2 ('core: 15cm high x 10cm diameter'). Area of one deployment, as above."),
    (r"^CRITTERBASE SampledArea$", "direct",
     "CRITTERBASE SampledArea of the sample, m2."),
    (r"^CRITTERBASE gear area$", "assumed",
     "The sample has no area of its own; the area of its gear from the CRITTERBASE gear table is used (e.g. Ponar "
     "0.0232 m2, SIPRE corer 0.0046 m2). Assumes one deployment of the gear per sample."),
    # ---------------------------------------------------------------- units
    (r"^standard unit spelling$", "direct",
     "Unit spelling put on the standard (e.g. 'squared metres' -> m2, 'Kilograms' -> kg); value unchanged."),
    (r"^'not available' removed$", "direct", "areaSampledUnit 'Not available' is no unit: emptied."),
    (r"^density unit .* removed", "derived",
     "A density per volume stored in areaSampledUnit is not an area unit: removed (the volume is in "
     "volumeSampled_m3)."),
    (r"^density unit .* -> reference area$", "derived",
     "A density unit stored in areaSampledUnit (e.g. 'Individuals per 1000 square meter'): the value is a density, "
     "so areaSampled/areaSampledUnit get the reference area (1000 m2, 100 m2, 1 m2)."),
    (r"^OBIS schema SampleSize unit$", "assumed",
     "Area values from the OBIS schema 1.x 'SampleSize' (ArcOD datasets) have no unit. Read as m2 only for grab or "
     "corer samples (gear string matches SAMPLE_SIZE_M2_GEAR_PATTERN) with a value of 0.005-1 (one grab/core up to a "
     "few pooled replicates; e.g. Southern Beaufort Sea 1971-75, Ekman/Petersen/Ponar grabs, 0.07-0.39). Other values "
     "(e.g. Chukchi 1976, no gear, 0.01-8,178) keep no unit."),
    (r"^OBIS schema ObservedWeight unit$", "assumed",
     "Biomass from the OBIS schema 1.x 'ObservedWeight' (ArcOD datasets) has no unit; read as grams "
     "(OBIS_SCHEMA_WEIGHT_UNIT)."),
    (r"^dataset biomass unit \(BIOMASS_UNIT_BY_DATASET\)$", "assumed",
     "Biomass without a unit, unit set per dataset (BIOMASS_UNIT_BY_DATASET)."),
]


def describe_source(label):
    for pattern, confidence, assumption in RECOVERY_SOURCES:
        if re.search(pattern, label):
            return confidence, assumption
    return "not described", "No row in RECOVERY_SOURCES; add one."
''')

md(r"""
## Settings

### Gear
""")

code(r'''
# measurement types (lower case) whose value is the gear or sampling device
GEAR_MOF_TYPES = {"equipment", "gear", "gear_type", "sampling instrument", "sampling instrument name", "gear name",
                  "samplinginstrument", "samplingdevice", "sample collecting device"}

# PANGAEA methods that do not identify a gear
PANGAEA_NOT_GEAR = {"Multiple investigations", "Sampling gear, diverse", "Bottom water sampler"}

# gear known from the dataset metadata (EML abstract/methods or title); flagged (GEAR_SOURCE_FLAGS)
DATASET_GEAR = {
    "18b7c5c7-9814-4dc4-a8aa-833e91969358": "ROV video",         # Froan-Sularevet: ROV video transects
    "a488ba75-9090-4206-a41c-651b7d2666bc": "ROV video",         # ROV Benthic Observations Grøttøy
    "7120fc8e-f762-11e1-a439-00145eb45e9a": "dredge",            # Valdivia: "Benthos counted on dredged samples"
    "47bfdc62-3b00-448d-989d-548c2ce848bd": "underwater video",  # Megabenthos-Epibenthos Greenland
}

# gear for a whole dataset, checked in its publication or report (not flagged). datasetKey: (gear, reference)
DATASET_GEAR_CHECKED = {
    "f7328e9a-79f6-40e1-8805-530c1e61a181": ("van Veen grab", "Pechora Sea: 0.1 m2 van Veen grab, 5 replicates per station "
                                             "(Dahle et al. 1998, Sarsia 83:183-210)"),
    "92ad30f5-171f-41d3-9436-99fe7d5d4b56": ("van Veen grab", "Franz Josef Land 1992: van Veen grab, checked in Dahle et al. 2009, "
                                             "Polar Biology 32:169-180"),
    "877a23ca-4950-4237-a405-be49217cfc94": ("van Veen grab", "Northern Barents Sea 1992 (Dahle & Cochrane, Akvaplan-niva): van Veen grab, "
                                             "checked in the publication"),
    "c7796179-94ff-4620-98a5-ce066e83f7ef": ("van Veen grab", "Kongsfjorden 2006 (Kedra, IOPAS): van Veen grab, checked in Kedra et al. 2010, "
                                             "Polar Biology doi 10.1007/s00300-009-0679-1"),
}

# gear for a whole dataset, assumed from sampling guidelines (not stated for the dataset itself): flagged = True
OFFSHORE_MONITORING_GRAB = ("gear assumed for the whole dataset: no gear in the data or metadata; Norwegian offshore "
                            "petroleum monitoring prescribes a grab of 0.1 m2 (Day or van Veen type; ICES/OSPAR guidance, "
                            "Rees & Heip; TA-2849 2011: 'an approved grab type sampler must be used', min. 0.1 m2), and "
                            "all records are 0.1 m2")
DATASET_GEAR_ASSUMED = {
    "e456656a-43b1-4bdf-a6dc-64da6a6370ad": ("grab", OFFSHORE_MONITORING_GRAB),   # Offshore reference stations (Finnmark), 1998-2000
    "b92ae968-1714-401e-aff5-f08a7ded369b": ("grab", OFFSHORE_MONITORING_GRAB),   # Offshore reference stations, Norwegian/Barents Sea, 1994-2001
}

# existing gear values (lower case) that are not gears: emptied when the data are loaded
EMPTY_GEAR = {
    "ab202 cruise": "cruise name (UNIS AB-202 course), not a gear",
    "unknown": "no gear information (was emptied in Deduplicate/deduplicate.ipynb)",
    "ukjent metode": "Norwegian 'unknown method': no gear information (a-b-h BENTH-MARC patch)",
}

# recovered strings (lower case) that are not gear
NOT_GEAR = {"ukjent metode", "unknown", "oceanography", "biology", "method01", "multiple investigations",
            "ab202 cruise", "nt", "not applicable", "na", "n/a"}

# record-level explicit > PANGAEA > dataset metadata
GEAR_SOURCE_PRIORITY = [
    "OBIS MoF gear", "GBIF MoF gear",
    "OBIS samplingProtocol", "GBIF samplingProtocol",
    "OBIS occurrenceRemarks geartype", "GBIF occurrenceRemarks geartype",
    "OBIS occurrenceRemarks collectingmethod", "GBIF occurrenceRemarks collectingmethod", "GBIF occurrenceRemarks",
    "PANGAEA event metadata (by coordinates)", "PANGAEA event metadata (dataset)",
    "dataset gear checked in publication", "dataset metadata (EML/title)", "dataset gear assumed (DATASET_GEAR_ASSUMED)",
]

# Gear sources that are assumptions in themselves: records whose gear comes from them get flagged = True and this
# flaggedComment.
GEAR_SOURCE_FLAGS = {
    "dataset metadata (EML/title)": "gear recovered from the dataset metadata and assumed for the whole dataset",
    "PANGAEA event metadata (by coordinates)": "gear recovered from the PANGAEA event at the same position "
                                               "(matched on 0.01 degree; one gear at that position)",
}

# gear strings corrected after checking the source: lower-case string -> corrected string
GEAR_CORRECTIONS = {
    # Young Sound 1996: "04 m2" is 0.04 m2 (Sejr et al. 2000)
    "04 m2 van veen grab 0.5 mm screen": "0.04 m2 van veen grab 0.5 mm screen",
    # ICES Vulnerable Marine Ecosystems: survey-method codes replaced by their meaning in the ICES vocabulary
    "bot": "bottom trawl",
    "nct": "Norwegian Campell Trawl 1800/96",
    "sirov": "Seabed imagery - ROV system",
    "rot": "Rock hopper otter trawl",
    "jdt": "Jackson Trawl, modified otter trawl",
    "sitc": "Seabed imagery – towed camera system (photo/video)",
}
''')

md(r"""
### Counts, biomass, area and other fields

`MOF_TYPES` maps (`measurementType`, `measurementUnit`) (lower case; unit `None` = any unit) to a rule. The list order
is the priority: the first rule that fills a value wins. The old `MoF/mof.ipynb` rules come first, in its order.

- `kind`: `count`, `biomass` or `area`.
- `unit`: the `biomassUnit` or `areaSampledUnit` to set.
- `area`/`area_unit`: reference area of a density.
- `volume`: reference volume (m3) of a density per volume.
- `effort`: True to put the measurement type into an empty `samplingEffort`.

`QUANTITY_TYPES` does the same for `organismQuantityType`. `MOF_FIELDS` maps measurement types to other columns. Types
not listed are left alone and are listed by the "unmapped types" cell, so new ones can be added here.
""")

code(r'''
COUNT = {"kind": "count"}
MOF_TYPES = [
    # ---- old MoF step (MoF/mof.ipynb), in its order
    ("abundnr", None, COUNT),
    ("individualcount", None, COUNT),
    ("count", None, COUNT),
    ("count (in assayed sample) of biological entity specified elsewhere", None, COUNT),
    ("observedindividualcount", None, COUNT),
    ("taxon abundance", None, COUNT),
    ("abundance", "number per 100 square meter", {"kind": "count", "area": 100.0, "area_unit": "m2"}),
    ("abundance", "individuals per 1000 square meter", {"kind": "count", "area": 1000.0, "area_unit": "m2"}),
    ("abundance of biological entity specified elsewhere per unit area of the bed", "#/m^2",
     {"kind": "count", "area": 1.0, "area_unit": "m2"}),
    ("abundance of biological entity specified elsewhere per unit volume of the water body", "number per square metre",
     {"kind": "count", "area": 1.0, "area_unit": "m2"}),
    ("abundance_[#/m3]", None, {"kind": "count", "volume": 1.0}),
    ("count_per_1000m2", None, {"kind": "count", "area": 1000.0, "area_unit": "m2"}),
    ("standardized number of individuals captured for 24 min tow", None, {"kind": "count", "effort": True}),
    ("standardized number of individuals captured for 15 min tow", None, {"kind": "count", "effort": True}),
    # mislabelled in the source: type "biomass" with an abundance unit
    ("biomass", "individuals per 1000 square meter", {"kind": "count", "area": 1000.0, "area_unit": "m2"}),
    ("biomass", "gram biomass per 100 square meter", {"kind": "biomass", "unit": "g/100 m2"}),
    ("biomass", "grams per 1000 square meter", {"kind": "biomass", "unit": "g/1000 m2"}),
    ("mass", "kg", {"kind": "biomass", "unit": "kg"}),
    ("wet weight biomass (in assayed sample) of biological entity specified elsewhere", "kilograms", {"kind": "biomass", "unit": "kg"}),
    ("wet weight biomass of biological entity specified elsewhere per unit area of the bed", "ug/10cm^2",
     {"kind": "biomass", "unit": "µg/10 cm2"}),
    ("weight_whole", "g", {"kind": "biomass", "unit": "g"}),
    ("wet weight", "mg", {"kind": "biomass", "unit": "mg"}),
    ("weight_g_per_1000m2", "g", {"kind": "biomass", "unit": "g/1000 m2"}),
    ("biomass_[mg dw/m3]", None, {"kind": "biomass", "unit": "mg dw/m3"}),
    ("polychaete biomass", "grams", {"kind": "biomass", "unit": "g"}),
    ("standardized weight of total capture for 15 min tow", "kg", {"kind": "biomass", "unit": "kg", "effort": True}),
    ("standardized weight of total capture for 24 min tow", "kg", {"kind": "biomass", "unit": "kg", "effort": True}),
    ("area", "squared metres", {"kind": "area", "unit": "m2"}),
    # ---- added by the a-b-h Recovery step
    # ICES VME data (DATRAS-style): WTMEA = measured weight in kg
    ("wtmea", "kg", {"kind": "biomass", "unit": "kg"}),
    ("aperture area", "m^2", {"kind": "area", "unit": "m2"}),
]
# Not used for counts or biomass (event level, i.e. the whole sample): "total macrofaunal biomass".

# other columns from MoF: (measurementType, measurementUnit or None, column, "text"/"number", factor, extra, label)
MOF_FIELDS = [
    ("gender of biological entity specified elsewhere", None, "sex", "text", None, {}, "sex"),
    ("sex", None, "sex", "text", None, {}, "sex"),
    ("gender", None, "sex", "text", None, {}, "sex"),
    ("lifestage", None, "lifeStage", "text", None, {}, "lifeStage"),
    ("lower.sieve.mesh.size", "mm", "meshSize_mm", "number", 1.0, {}, "mesh size [mm]"),
    ("lowersievemeshsize", "mm", "meshSize_mm", "number", 1.0, {}, "mesh size [mm]"),
    ("mesh size", "millimetres", "meshSize_mm", "number", 1.0, {}, "mesh size [mm]"),
    ("sampling net mesh size", "micrometres", "meshSize_mm", "number", 0.001, {}, "mesh size [um -> mm]"),
    ("sampling.net.mesh.size", "um", "meshSize_mm", "number", 0.001, {}, "mesh size [um -> mm]"),
    ("samplingnetmeshsize", "um", "meshSize_mm", "number", 0.001, {}, "mesh size [um -> mm]"),
    ("size of sample collector (mesh) {mesh size}", "um", "meshSize_mm", "number", 0.001, {}, "mesh size [um -> mm]"),
    ("depth_end", None, "depthB_m", "number", 1.0, {"depthBType": "end"}, "depth depth_end"),
    ("sampling_depth", None, "depthA_m", "number", 1.0, {"depthAType": "unknown"}, "depth sampling_depth"),
    ("sampling_depth_max", None, "depthA_m", "number", 1.0, {"depthAType": "maximum"}, "depth sampling_depth_max"),
    ("sampling_depth_min", None, "depthB_m", "number", 1.0, {"depthBType": "minimum"}, "depth sampling_depth_min"),
    ("depth max", None, "depthA_m", "number", 1.0, {"depthAType": "maximum"}, "depth Depth max"),
    ("depth min", None, "depthB_m", "number", 1.0, {"depthBType": "minimum"}, "depth Depth min"),
    ("endlatitude", None, "decimalLatitudeStop", "number", 1.0, {}, "end latitude"),
    ("endlongitude", None, "decimalLongitudeStop", "number", 1.0, {}, "end longitude"),
    ("trawling_distance", None, "trawlingDistance_m", "number", 1.0, {}, "trawling distance"),
    ("trawling_distance_calculation", None, "trawlingDistance_m", "number", 1.0, {}, "trawling distance"),
    ("length of sampling track", None, "trawlingDistance_m", "number", 1.0, {}, "trawling distance"),
    ("trawling distance", None, "trawlingDistance_m", "number", 1.0, {}, "trawling distance"),
    ("haul length in m", None, "trawlingDistance_m", "number", 1.0, {}, "trawling distance"),
]
# text values that carry no information (not filled)
NO_INFORMATION = {"", "nan", "none", "na", "n/a", "undefined", "unknown", "not applicable", "not specified"}

# organismQuantityType (lower case) -> rule, as MOF_TYPES
QUANTITY_TYPES = {
    # counts per sample
    "individuals": COUNT, "individual": COUNT, "individualcount": COUNT, "count": COUNT,
    "number of individuals": COUNT, "abundance": COUNT, "number": COUNT, "antall": COUNT,
    "individuals per area": COUNT,   # old MoF step: no area given, areaSampled left as it is
    # densities: count per reference area or volume
    "individuals/10cm^2": {"kind": "count", "area": 10.0, "area_unit": "cm2"},
    "individuals per square metre": {"kind": "count", "area": 1.0, "area_unit": "m2"},
    "individuals per square meter": {"kind": "count", "area": 1.0, "area_unit": "m2"},
    "individuals/m2": {"kind": "count", "area": 1.0, "area_unit": "m2"},
    "individuals/m^2": {"kind": "count", "area": 1.0, "area_unit": "m2"},
    "#/m2": {"kind": "count", "area": 1.0, "area_unit": "m2"},
    "#/m^2": {"kind": "count", "area": 1.0, "area_unit": "m2"},
    "abundance individual per square meter": {"kind": "count", "area": 1.0, "area_unit": "m2"},
    "individuals per 1000 square meter": {"kind": "count", "area": 1000.0, "area_unit": "m2"},
    "individuals per 100 square meter": {"kind": "count", "area": 100.0, "area_unit": "m2"},
    "individuals/m^3": {"kind": "count", "volume": 1.0},
    "ind m-3": {"kind": "count", "volume": 1.0},
    "ind/m3": {"kind": "count", "volume": 1.0},
    # biomass
    "biomass kg wet per sq m": {"kind": "biomass", "unit": "kg/m2"},
    "biomass in kilograms (kg)": {"kind": "biomass", "unit": "kg"},
    "biomass in grams (wet_weight)": {"kind": "biomass", "unit": "g"},
    "gram": {"kind": "biomass", "unit": "g"},
    "grams": {"kind": "biomass", "unit": "g"},
    "g": {"kind": "biomass", "unit": "g"},
    "kg": {"kind": "biomass", "unit": "kg"},
    "biomass g/m2": {"kind": "biomass", "unit": "g/m2"},
    "g/m2": {"kind": "biomass", "unit": "g/m2"},
    "wet weight g/m2": {"kind": "biomass", "unit": "g/m2"},
}

# biomass in dynamicProperties of the record: (key, unit or None)
DYNAMIC_BIOMASS = [("observedweight", None), ("SubSampleWeightInGrams", "g"), ("Mass (kg)", "kg")]

# sampleSizeUnit (lower case) -> (areaSampledUnit, factor applied to sampleSizeValue)
SAMPLE_SIZE_AREA_UNITS = {
    "square metre": ("m2", 1.0), "square meter": ("m2", 1.0), "square metres": ("m2", 1.0), "m2": ("m2", 1.0),
    "m²": ("m2", 1.0), "m^2": ("m2", 1.0), "sq m": ("m2", 1.0), "1000 m2": ("m2", 1000.0),
    "square centimetre": ("cm2", 1.0), "square centimeter": ("cm2", 1.0), "cm2": ("cm2", 1.0), "cm²": ("cm2", 1.0),
    "square kilometre": ("km2", 1.0), "km2": ("km2", 1.0), "km²": ("km2", 1.0), "hectare": ("m2", 10000.0),
}

# unit spellings -> standard
AREA_UNITS = {"m2": "m2", "m²": "m2", "m^2": "m2", "squared metres": "m2", "square metre": "m2", "square meter": "m2",
              "square metres": "m2", "cm2": "cm2", "cm²": "cm2", "cm^2": "cm2", "km2": "km2", "km²": "km2"}
BIOMASS_UNITS = {"kilograms": "kg", "kilogram": "kg", "kg": "kg", "grams": "g", "gram": "g", "g": "g", "mg": "mg",
                 "g/m2": "g/m2", "g/m²": "g/m2", "grams per 1000 square meter": "g/1000 m2", "g/1000 m2": "g/1000 m2",
                 "gram biomass per 100 square meter": "g/100 m2", "ug/10cm^2": "µg/10 cm2", "mg dw/m3": "mg dw/m3",
                 "kg/m2": "kg/m2", "g/100 m2": "g/100 m2"}
# density units that ended up in areaSampledUnit: (reference area, unit); None = volume based (volumeSampled_m3 holds it)
DENSITY_AREA_UNITS = {"individuals per 1000 square meter": (1000.0, "m2"), "number per 100 square meter": (100.0, "m2"),
                      "number per square metre": (1.0, "m2"), "#/m^2": (1.0, "m2"), "number per m3": None}

# biomass without a unit, by dataset. Check against the dataset documentation before adding.
BIOMASS_UNIT_BY_DATASET = {}
# OBIS schema 1.x dynamicProperties (ArcOD datasets): ObservedWeight is in grams
OBIS_SCHEMA_WEIGHT_UNIT = "g"
# OBIS schema 1.x SampleSize has no unit. It is read as m2 only where gear and value make that obvious: a grab or corer
# sample between these limits (one grab/core up to a few pooled replicates). Other values keep no unit.
OBIS_SCHEMA_SAMPLE_SIZE_UNIT = "m2"
SAMPLE_SIZE_M2_GEAR_PATTERN = r"grab|corer|\bcore\b|ekman|ponar|petersen|van ?veen"
SAMPLE_SIZE_M2_RANGE = (0.005, 1.0)
''')

md("## Helpers")

code(r'''
def is_missing(series):
    text = series.astype("string").str.strip().str.lower()
    return text.isna() | text.isin(["", "nan", "none", "<na>", "-999", "-999.0"])


def to_number(series):
    text = series.astype("string").str.strip().str.replace(",", ".", regex=False)
    return pd.to_numeric(text, errors="coerce")


def first_number(series):
    """The number at the start of a value, e.g. '360 m' -> 360."""
    text = series.astype("string").str.strip().str.extract(r"^(-?\d+(?:[.,]\d+)?)")[0]
    return to_number(text)


def get(url):
    request = urllib.request.Request(url, headers={"User-Agent": "benthic-data-recovery/1.0"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read().decode("utf-8", "replace")


changes, zeros, steps = [], [], []
zero_candidates = []   # (row index, column, source, unit): zeros found, filled at the end where still empty


def set_values(mask, column, values, source):
    """Set column on the rows in mask and log the change. values: scalar or Series aligned to data."""
    mask = mask.fillna(False).astype(bool)
    if not mask.any():
        return 0
    new = values[mask] if isinstance(values, pd.Series) else pd.Series(values, index=data.index[mask])
    changes.append(pd.DataFrame({
        "row": data.index[mask], "column": column,
        "old": data.loc[mask, column].astype("string").values, "new": new.astype("string").values, "source": source,
    }))
    if pd.api.types.is_bool_dtype(data[column]):
        data.loc[mask, column] = new.astype("boolean").values
    elif pd.api.types.is_numeric_dtype(data[column]):
        data.loc[mask, column] = pd.to_numeric(new, errors="coerce").values
    else:
        data.loc[mask, column] = new.astype("string").values
    return int(mask.sum())


def same_reference(column, reference, unit_column=None, reference_unit=None):
    """True where the column already holds the reference value (and unit)."""
    same = to_number(data[column]).sub(reference).abs().lt(1e-9)
    if unit_column is not None:
        same &= (data[unit_column].astype("string").str.strip()
                 .map(lambda u: AREA_UNITS.get(str(u).lower(), u)).eq(reference_unit))
    return same.fillna(False)


def fill_quantity(values, kind, source, unit=None, area=None, area_unit=None, volume=None, effort=None):
    """Fill individualCount (kind "count") or biomass (kind "biomass") where empty with positive values.

    area/area_unit: reference area of a density (scalar or Series); volume: reference volume in m3;
    effort: samplingEffort text (Series or scalar) for empty samplingEffort."""
    target = "individualCount" if kind == "count" else "biomass"
    values = pd.Series(values, index=data.index) if not isinstance(values, pd.Series) else values.reindex(data.index)
    values = to_number(values)
    usable = values.notna() & is_missing(data[target])
    zero = usable & values.eq(0)
    usable &= values.gt(0)
    skipped = 0
    if area is not None:
        reference = (area.reindex(data.index) if isinstance(area, pd.Series)
                     else pd.Series(area, index=data.index, dtype="float"))
        area_empty = is_missing(data["areaSampled"])
        ok = area_empty | same_reference("areaSampled", reference, "areaSampledUnit", area_unit)
        skipped = int((usable & ~ok).sum())
        usable &= ok
        zero &= ok
    if volume is not None:
        volume_empty = is_missing(data["volumeSampled_m3"])
        ok = volume_empty | same_reference("volumeSampled_m3", volume)
        skipped += int((usable & ~ok).sum())
        usable &= ok
        zero &= ok
    if zero.any():
        zeros.append(data.loc[zero, ["sourceDatabase", "datasetKey"]].assign(column=target, source=source))
        zero_unit = unit[zero] if isinstance(unit, pd.Series) else unit
        zero_candidates.append((data.index[zero], target, source, zero_unit, area, area_unit, volume))
    if area is not None:
        set_values(usable & area_empty, "areaSampled", reference, f"{source} (reference area)")
        set_values(usable & is_missing(data["areaSampledUnit"]), "areaSampledUnit", area_unit, f"{source} (reference area)")
    if volume is not None:
        set_values(usable & volume_empty, "volumeSampled_m3", volume, f"{source} (reference volume)")
    if effort is not None:
        set_values(usable & is_missing(data["samplingEffort"]), "samplingEffort", effort, f"{source} (samplingEffort)")
    filled = set_values(usable, target, values, source)
    if kind == "biomass" and unit is not None:
        set_values(usable, "biomassUnit", unit, source)
    steps.append({"step": source, "column": target, "filled": filled, "zeros_not_filled": int(zero.sum()),
                  "density_skipped_other_reference": skipped})
    return filled


def fill_area(values, unit, source, require_unit=True):
    values = to_number(values.reindex(data.index))
    units = unit.reindex(data.index) if isinstance(unit, pd.Series) else pd.Series(unit, index=data.index, dtype="string")
    usable = values.gt(0) & is_missing(data["areaSampled"])
    if require_unit:
        usable &= units.notna()
    filled = set_values(usable, "areaSampled", values, source)
    set_values(usable & ~is_missing(units) & is_missing(data["areaSampledUnit"]), "areaSampledUnit", units, source)
    steps.append({"step": source, "column": "areaSampled", "filled": filled, "zeros_not_filled": 0,
                  "density_skipped_other_reference": 0})
    return filled


def fill_field(values, column, source, extra=None):
    """Fill another column (text or number) where empty; extra: {column: value} set on the same rows."""
    values = values.reindex(data.index)
    if pd.api.types.is_numeric_dtype(values):
        usable = values.notna()
    else:
        usable = ~values.astype("string").str.strip().str.lower().isin(NO_INFORMATION) & values.notna()
    usable &= is_missing(data[column])
    filled = set_values(usable, column, values, source)
    for other, value in (extra or {}).items():
        set_values(usable, other, value, source)
    steps.append({"step": source, "column": column, "filled": filled, "zeros_not_filled": 0,
                  "density_skipped_other_reference": 0})
    return filled


def lookup(database, table, id_column, value_column):
    """Value of table[value_column] for each row of data from database, matched on sourceID."""
    values = table.dropna(subset=[value_column]).drop_duplicates(id_column).set_index(id_column)[value_column]
    rows = data["sourceDatabase"].eq(database)
    out = pd.Series(pd.NA, index=data.index, dtype="object")
    out[rows] = data.loc[rows, "sourceID"].map(values).values
    return out


def dynamic_value(key):
    """Value of 'key=' in the record's dynamicProperties, else in the source record's (OBIS/GBIF harvest)."""
    pattern = r"(?i)" + re.escape(key) + r"\s*=\s*([^;\"]+)"
    own = data["dynamicProperties"].astype("string").str.extract(pattern)[0].str.strip().str.strip('"')
    return own.fillna(raw_dynamic.str.extract(pattern)[0].str.strip().str.strip('"'))
''')

md("## Load")

code(r'''
data = pd.read_parquet(DATA_PATH).reset_index(drop=True)
data["sourceID"] = data["sourceID"].astype("string").str.strip()
data["datasetKey"] = data["datasetKey"].astype("string").str.strip()

# numeric columns: values that are not numbers would be lost by the conversion, so stop if there are any
NUMERIC = ["individualCount", "biomass", "areaSampled", "volumeSampled_m3", "meshSize_mm", "depthA_m", "depthB_m",
           "decimalLatitudeStop", "decimalLongitudeStop", "trawlingDistance_m"]
for column in NUMERIC:
    converted = to_number(data[column]).astype("float64")
    lost = converted.isna() & ~is_missing(data[column])
    if lost.any():
        raise ValueError(f"{column}: {int(lost.sum())} values are not numbers, e.g. {data.loc[lost, column].unique()[:5]}")
    data[column] = converted
for column in ["biomassUnit", "areaSampledUnit", "gear", "samplingEffort", "sex", "lifeStage", "depthAType",
               "depthBType", "flaggedComment"]:
    data[column] = data[column].astype("string")
data["flagged"] = data["flagged"].astype("boolean")

# dataset titles for the logs (OBIS/GBIF titles are filled later, in Deduplicate/deduplicate.ipynb)
titles = pd.read_excel(DATASET_TITLES, usecols=["datasetKey", "title"]).dropna().drop_duplicates("datasetKey")
titles = titles.set_index(titles["datasetKey"].astype("string").str.strip())["title"].astype("string")
title = data["datasetTitle"].astype("string").replace("", pd.NA).fillna(data["datasetKey"].map(titles))

# existing gear values that are not gears (EMPTY_GEAR)
not_gear = data["gear"].str.strip().str.lower().isin(EMPTY_GEAR).fillna(False)
set_values(not_gear, "gear", pd.NA, "not a gear (EMPTY_GEAR)")
print(f"Emptied gear that is not a gear (EMPTY_GEAR): {data.loc[not_gear].shape[0]:,} records")

COVERAGE = ["gear", "individualCount", "biomass", "biomassUnit", "areaSampled", "areaSampledUnit", "volumeSampled_m3",
            "samplingEffort", "sex", "lifeStage", "meshSize_mm", "depthA_m", "depthB_m", "decimalLatitudeStop",
            "decimalLongitudeStop", "trawlingDistance_m"]
before = pd.DataFrame({column: ~is_missing(data[column]) for column in COVERAGE})
print(f"Records: {len(data):,}")
display(pd.DataFrame({"missing": (~before).sum(), "missing_pct": ((~before).mean() * 100).round(1)}))
''')

md("## Source fields")

code(r'''
obis_ids = set(data.loc[data["sourceDatabase"].eq("OBIS"), "sourceID"])
gbif_ids = set(data.loc[data["sourceDatabase"].eq("GBIF"), "sourceID"])
OCCURRENCE_FIELDS = ["individualCount", "organismQuantity", "organismQuantityType", "sampleSizeValue", "sampleSizeUnit",
                     "samplingEffort", "samplingProtocol", "occurrenceRemarks", "dynamicProperties"]

# OBIS and GBIF harvests (2026-05-05)
obis_occ = pd.read_parquet(OBIS_HARVEST, columns=["id", *OCCURRENCE_FIELDS]).astype("string")
obis_occ = obis_occ[obis_occ["id"].isin(obis_ids)].drop_duplicates("id")
gbif_occ = pd.read_parquet(GBIF_HARVEST, columns=["gbifID", *OCCURRENCE_FIELDS]).astype("string")
gbif_occ = gbif_occ[gbif_occ["gbifID"].isin(gbif_ids)].drop_duplicates("gbifID")

# measurement-or-fact; level: OBIS 0 = occurrence, 1 = event (GBIF has no level: all occurrence)
obis_mof = pd.read_parquet(OBIS_MOF, columns=["id", "measurementType", "measurementValue", "measurementUnit", "level"])
obis_mof = obis_mof.astype("string")
obis_mof = obis_mof[obis_mof["id"].isin(obis_ids)].drop_duplicates()
gbif_mof = pd.concat([pd.read_csv(path, sep="\t", dtype="string", quoting=3, on_bad_lines="skip") for path in GBIF_MOF])
gbif_mof = gbif_mof.rename(columns={"gbifid": "id", "measurementtype": "measurementType",
                                    "measurementvalue": "measurementValue", "measurementunit": "measurementUnit"})
gbif_mof = gbif_mof[["id", "measurementType", "measurementValue", "measurementUnit"]].assign(level="0")
gbif_mof = gbif_mof[gbif_mof["id"].isin(gbif_ids)].drop_duplicates()
obis_mof = obis_mof.reset_index(drop=True)
gbif_mof = gbif_mof.reset_index(drop=True)
for table in (obis_mof, gbif_mof):
    table["event_level"] = table["level"].str.strip().ne("0").fillna(False).astype(bool)
    table["type_"] = table["measurementType"].str.strip().str.lower()
    table["unit_"] = table["measurementUnit"].str.strip().str.lower()

# CRITTERBASE workbook
path = CACHE_DIR / "critterbase_fields.parquet"
if not path.exists():
    sheets = pd.read_excel(CRITTERBASE, sheet_name=["Biota", "Sample", "Device", "Gear"])
    cb = (sheets["Biota"][["BiotaID", "SampleID", "DeviceID", "Count", "Abundance", "SumWet"]]
          .merge(sheets["Sample"][["SampleID", "SampledArea", "ReferenceArea"]].drop_duplicates("SampleID"), on="SampleID", how="left")
          .merge(sheets["Device"][["DeviceID", "Gear"]].drop_duplicates("DeviceID"), on="DeviceID", how="left")
          .merge(sheets["Gear"][["Name", "Area"]].rename(columns={"Name": "Gear", "Area": "gearArea"}).drop_duplicates("Gear"),
                 on="Gear", how="left"))
    cb["BiotaID"] = cb["BiotaID"].astype("string")
    cb.drop(columns=["SampleID", "DeviceID"]).to_parquet(path, index=False)
critterbase = pd.read_parquet(path)

# dynamicProperties of the source record, for records whose own field is empty
raw_dynamic = (lookup("OBIS", obis_occ, "id", "dynamicProperties")
               .fillna(lookup("GBIF", gbif_occ, "gbifID", "dynamicProperties")).astype("string"))

print(f"OBIS occurrences: {len(obis_occ):,}; OBIS MoF rows: {len(obis_mof):,}; GBIF occurrences: {len(gbif_occ):,}; "
      f"GBIF MoF rows: {len(gbif_mof):,}; CRITTERBASE records: {len(critterbase):,}")
''')

md(r"""
## Gear

Collects candidate gear strings per record, keeps one per record by `GEAR_SOURCE_PRIORITY`, corrects them, fills `gear`
and spreads a station's recovered gear to its other records. Gear categories are assigned in the gear step.
""")

code(r'''
no_gear = data[is_missing(data["gear"])]
print(f"Records without gear: {len(no_gear):,}")
found = []


def add_gear(rows, gear, source):
    part = pd.DataFrame({"row": rows, "gear": pd.Series(gear).astype("string").str.strip().values, "source": source})
    part = part[part["gear"].notna() & part["gear"].ne("")]
    found.append(part)


def extract(text, pattern):
    return text.astype("string").str.extract(pattern, flags=re.I)[0]


# measurement-or-fact gear types (event or occurrence level)
for database, table in [("OBIS", obis_mof), ("GBIF", gbif_mof)]:
    part = table[table["type_"].isin(GEAR_MOF_TYPES)]
    part = part[~part["measurementValue"].str.strip().str.lower().isin(NO_INFORMATION).fillna(True)]
    values = lookup(database, part, "id", "measurementValue")
    rows = no_gear.index[no_gear["sourceDatabase"].eq(database)]
    add_gear(rows, values[rows], f"{database} MoF gear")

geartype = r"geartype:\s*([^,;]+)"
collectingmethod = r"collectingmethod\s*[:=]\s*(.+?)(?:\s+fieldstation:|;|$)"
for database, table, id_column in [("OBIS", obis_occ, "id"), ("GBIF", gbif_occ, "gbifID")]:
    fields = table.set_index(id_column)
    rows = no_gear[no_gear["sourceDatabase"].eq(database)]
    joined = fields.reindex(rows["sourceID"].values)
    add_gear(rows.index, joined["samplingProtocol"], f"{database} samplingProtocol")
    add_gear(rows.index, extract(joined["occurrenceRemarks"], geartype), f"{database} occurrenceRemarks geartype")
    add_gear(rows.index, extract(joined["occurrenceRemarks"], collectingmethod), f"{database} occurrenceRemarks collectingmethod")
    if database == "GBIF":
        add_gear(rows.index, extract(joined["occurrenceRemarks"], r"(underwater video)"), "GBIF occurrenceRemarks")
    # no gear is inferred from the sample size: 0.1 m² can be a grab or a corer
''')

md(r"""
PANGAEA: the DOI of each dataset comes from the GBIF (`/v1/dataset/{key}`) or OBIS (`/v3/dataset/{id}`) API; the event
list of `https://doi.pangaea.de/10.1594/PANGAEA.{id}?format=metainfo_xml` gives the method of each event. One usable
method → the whole dataset; several → matched to records by coordinates (0.01°), but only where all events at that
position used the same method (two gears at one position is a conflict and the records are left without gear). Both
lookups are cached in `Recovery/cache/`.
""")

code(r'''
links_cache = CACHE_DIR / "pangaea_links.csv"
events_cache = CACHE_DIR / "pangaea_events.csv"
datasets = no_gear.loc[no_gear["sourceDatabase"].isin(["GBIF", "OBIS"]), ["datasetKey", "sourceDatabase"]].drop_duplicates()
links = pd.read_csv(links_cache) if links_cache.exists() else pd.DataFrame(columns=["datasetKey", "src", "pangaea"])
todo = datasets[~datasets["datasetKey"].isin(links["datasetKey"])]
if len(todo):
    rows = []
    for key, database in todo.itertuples(index=False):
        url = f"https://api.gbif.org/v1/dataset/{key}" if database == "GBIF" else f"https://api.obis.org/v3/dataset/{key}"
        try:
            match = re.search(r"10\.1594/pangaea\.(\d+)", get(url), re.I)
            rows.append({"datasetKey": key, "src": database, "pangaea": match.group(1) if match else None})
        except Exception as error:
            rows.append({"datasetKey": key, "src": database, "pangaea": None, "error": str(error)[:80]})
        time.sleep(0.1)
    links = pd.concat([links, pd.DataFrame(rows)], ignore_index=True)
    links.to_csv(links_cache, index=False)

events = pd.read_csv(events_cache) if events_cache.exists() else pd.DataFrame(columns=["datasetKey", "pangaea", "method"])
todo = links.dropna(subset=["pangaea"])
todo = todo[~todo["datasetKey"].isin(events["datasetKey"])]
if len(todo):
    rows = []
    for key, pangaea in todo[["datasetKey", "pangaea"]].itertuples(index=False):
        pangaea = str(int(float(pangaea)))
        try:
            text = get(f"https://doi.pangaea.de/10.1594/PANGAEA.{pangaea}?format=metainfo_xml")
        except Exception as error:
            rows.append({"datasetKey": key, "pangaea": pangaea, "error": str(error)[:80]})
            continue
        for event in re.findall(r"<md:event[ >].*?</md:event>", text, re.S):
            def field(pattern):
                match = re.search(pattern, event, re.S)
                return match.group(1) if match else None
            rows.append({"datasetKey": key, "pangaea": pangaea, "event": field(r"<md:label>(.*?)</md:label>"),
                         "lat": field(r"<md:latitude>(.*?)</md:latitude>"), "lon": field(r"<md:longitude>(.*?)</md:longitude>"),
                         "method": field(r"<md:method[^>]*>.*?<md:name>(.*?)</md:name>")})
        time.sleep(0.3)
    events = pd.concat([events, pd.DataFrame(rows)], ignore_index=True)
    events.to_csv(events_cache, index=False)
print(f"Datasets with a PANGAEA DOI: {links['pangaea'].notna().sum()} of {len(links)}")

usable_events = events[events["method"].notna() & ~events["method"].isin(PANGAEA_NOT_GEAR)]
pangaea_conflicts = 0
for key, dataset_events in usable_events.groupby("datasetKey"):
    rows = no_gear[no_gear["datasetKey"].eq(key)]
    if rows.empty:
        continue
    methods = dataset_events["method"].unique()
    if len(methods) == 1:
        add_gear(rows.index, pd.Series(methods[0], index=range(len(rows))), "PANGAEA event metadata (dataset)")
        continue
    located = dataset_events.assign(la=pd.to_numeric(dataset_events["lat"], errors="coerce").round(2),
                                    lo=pd.to_numeric(dataset_events["lon"], errors="coerce").round(2))
    # only positions where all events used the same method: two gears at one position is a conflict, left empty
    methods_here = located.groupby(["la", "lo"])["method"].nunique()
    conflict = methods_here[methods_here > 1].index
    located = located.drop_duplicates(["la", "lo"]).set_index(["la", "lo"]).drop(index=conflict).reset_index()
    rows = rows.assign(la=pd.to_numeric(rows["decimalLatitudeStart"], errors="coerce").round(2),
                       lo=pd.to_numeric(rows["decimalLongitudeStart"], errors="coerce").round(2))
    in_conflict = rows.set_index(["la", "lo"]).index.isin(conflict)
    pangaea_conflicts += int(in_conflict.sum())
    matched = rows[~in_conflict].reset_index(names="row").merge(located[["la", "lo", "method"]], on=["la", "lo"])
    add_gear(matched["row"], matched["method"], "PANGAEA event metadata (by coordinates)")

print(f"PANGAEA by coordinates: {pangaea_conflicts:,} records left without gear (several methods at their position)")

for key, (gear, reference) in DATASET_GEAR_CHECKED.items():
    rows = no_gear[no_gear["datasetKey"].eq(key).fillna(False)]
    add_gear(rows.index, pd.Series(gear, index=range(len(rows))), "dataset gear checked in publication")
    print(f"Dataset gear checked in publication: {len(rows):,} records -> {gear} ({reference.split(':')[0]})")

for key, (gear, comment) in DATASET_GEAR_ASSUMED.items():
    rows = no_gear[no_gear["datasetKey"].eq(key).fillna(False)]
    add_gear(rows.index, pd.Series(gear, index=range(len(rows))), "dataset gear assumed (DATASET_GEAR_ASSUMED)")
    print(f"Dataset gear assumed (flagged): {len(rows):,} records -> {gear} ({key})")

for key, gear in DATASET_GEAR.items():
    rows = no_gear[no_gear["datasetKey"].eq(key).fillna(False)]
    add_gear(rows.index, pd.Series(gear, index=range(len(rows))), "dataset metadata (EML/title)")
''')

code(r'''
def normalize_gear(gear):
    lower = gear.strip().lower()
    if lower in NOT_GEAR:
        return None
    if lower in GEAR_CORRECTIONS:
        return GEAR_CORRECTIONS[lower]
    if lower.startswith("nettype=") and "gear=44" in lower:
        return "RACE gear 44 bottom trawl (BOEM 2008)"
    if lower.startswith("s-teine"):
        return "S-teine 140+ (king crab pot)"
    return gear.strip()


recovered = pd.concat(found, ignore_index=True)
recovered["gear"] = recovered["gear"].map(normalize_gear).astype("string")
recovered = recovered.dropna(subset=["gear"])
recovered["priority"] = recovered["source"].map({s: i for i, s in enumerate(GEAR_SOURCE_PRIORITY)})
recovered = recovered.sort_values("priority", kind="stable").drop_duplicates("row").set_index("row")

gear_values = pd.Series(pd.NA, index=data.index, dtype="string")
gear_values[recovered.index] = recovered["gear"]
gear_sources = pd.Series(pd.NA, index=data.index, dtype="string")
gear_sources[recovered.index] = recovered["source"]
for source in recovered["source"].unique():
    set_values(gear_sources.eq(source).fillna(False), "gear", gear_values, source)

# spread a station's recovered gear to the records of the same station that still lack gear
station_columns = [c for c in STATION_COLUMNS if c != "gear"]
station = normalize_station_columns(data)[station_columns].groupby(station_columns, dropna=False, sort=False).ngroup()
was_missing = ~before["gear"] | not_gear
got = was_missing & gear_values.notna()
gear_key = gear_values.str.strip().str.casefold()
per_station = gear_values[got].groupby(station[got]).agg(lambda g: g.iloc[0] if g.str.strip().str.casefold().nunique() == 1 else pd.NA)
spread_values = station.map(per_station).astype("string")
spread = was_missing & gear_values.isna() & spread_values.notna()
set_values(spread, "gear", spread_values, "same station")
gear_sources[spread] = "same station"
conflicting = int((gear_key[got].groupby(station[got]).nunique() > 1).sum())
print(f"Gear filled: {int(got.sum()):,} records; spread within stations: {int(spread.sum()):,}; "
      f"stations with conflicting recovered gear (left as is): {conflicting}")
display(gear_sources[was_missing].fillna("(none)").value_counts().rename("records").to_frame())
''')

code(r'''
# flag records whose recovered gear rests on an assumed source
filled_gear = was_missing & ~is_missing(data["gear"])
comments = pd.Series(pd.NA, index=data.index, dtype="string")
for source, comment in GEAR_SOURCE_FLAGS.items():
    comments[filled_gear & gear_sources.eq(source).fillna(False)] = comment
for key, (gear, comment) in DATASET_GEAR_ASSUMED.items():
    rows = (filled_gear & gear_sources.eq("dataset gear assumed (DATASET_GEAR_ASSUMED)").fillna(False)
            & data["datasetKey"].eq(key).fillna(False))
    comments[rows] = comment
flag_rows = comments.notna()
old_comment = data["flaggedComment"].astype("string").str.strip().replace("", pd.NA)
set_values(flag_rows, "flagged", True, "gear assumption flag")
set_values(flag_rows, "flaggedComment", (old_comment + "; " + comments).fillna(comments), "gear assumption flag")
print(f"Flagged {int(flag_rows.sum()):,} records whose recovered gear comes from an assumed source")

# recovered gear strings, for the gear step (categories)
recovered_strings = (data.loc[filled_gear, ["gear", "datasetKey"]]
                     .assign(source=gear_sources[filled_gear], station=station[filled_gear], title=title[filled_gear])
                     .groupby("gear").agg(records=("station", "size"), stations=("station", "nunique"),
                                          sources=("source", lambda s: "; ".join(s.dropna().unique())),
                                          datasets=("title", lambda t: "; ".join(t.dropna().astype(str).str[:50].unique()[:3])))
                     .reset_index().sort_values("records", ascending=False))
recovered_strings.to_csv(GEAR_STRINGS_PATH, index=False)
print(f"Saved {GEAR_STRINGS_PATH.name}: {len(recovered_strings)} recovered gear strings ({int(recovered_strings['records'].sum()):,} records)")
recovered_strings.head(20)
''')

md(r"""
## Counts and biomass

Order (first fill wins): the record's own `dynamicProperties`, then measurement-or-fact (`MOF_TYPES`, OBIS before GBIF),
then the source records' `individualCount` and `organismQuantity`, then CRITTERBASE, then `observedindividualcount` by
dataset decision.
""")

code(r'''
# biomass in the record's dynamicProperties
for key, unit in DYNAMIC_BIOMASS:
    value = dynamic_value(key)
    for database in ("OBIS", "GBIF", "CRITTERBASE", "OGSL"):
        rows = data["sourceDatabase"].eq(database)
        if (rows & value.notna()).any():
            fill_quantity(first_number(value.where(rows)), "biomass", f"{database} dynamicProperties {key}", unit)

# measurement-or-fact (counts and biomass only from occurrence-level rows)
for database, table in [("OBIS", obis_mof), ("GBIF", gbif_mof)]:
    for name, unit_name, rule in MOF_TYPES:
        part = table[table["type_"].eq(name) & (table["unit_"].eq(unit_name) if unit_name else True)]
        if rule["kind"] != "area":
            excluded = part[part["event_level"]]
            if len(excluded):
                print(f"{database} MoF {name}: {excluded['id'].nunique():,} records with an event-level value not used")
            part = part[~part["event_level"]]
        if part.empty:
            continue
        values = lookup(database, part, "id", "measurementValue")
        label = f"{database} MoF {name}" + (f" [{unit_name}]" if unit_name else "")
        if rule["kind"] == "area":
            fill_area(values, rule["unit"], label)
            continue
        effort = lookup(database, part, "id", "measurementType") if rule.get("effort") else None
        fill_quantity(values, rule["kind"], label, rule.get("unit"), rule.get("area"), rule.get("area_unit"),
                      rule.get("volume"), effort)

# raw individualCount that did not reach the merged data
for database, table, id_column in [("OBIS", obis_occ, "id"), ("GBIF", gbif_occ, "gbifID")]:
    fill_quantity(lookup(database, table, id_column, "individualCount"), "count", f"{database} individualCount")

# organismQuantity by organismQuantityType
for database, table, id_column in [("OBIS", obis_occ, "id"), ("GBIF", gbif_occ, "gbifID")]:
    quantity = lookup(database, table, id_column, "organismQuantity")
    quantity_type = lookup(database, table, id_column, "organismQuantityType").astype("string").str.strip().str.lower()
    for name, rule in QUANTITY_TYPES.items():
        rows = quantity_type.eq(name).fillna(False)
        if rows.any():
            fill_quantity(quantity.where(rows), rule["kind"], f"{database} organismQuantity ({name})", rule.get("unit"),
                          rule.get("area"), rule.get("area_unit"), rule.get("volume"))

# CRITTERBASE: Abundance (per ReferenceArea, m²) where Count is missing, and SumWet
cb_abundance = lookup("CRITTERBASE", critterbase, "BiotaID", "Abundance")
cb_reference = to_number(lookup("CRITTERBASE", critterbase, "BiotaID", "ReferenceArea"))
fill_quantity(cb_abundance.where(cb_reference.notna()), "count", "CRITTERBASE Abundance per ReferenceArea",
              area=cb_reference, area_unit="m2")
fill_quantity(lookup("CRITTERBASE", critterbase, "BiotaID", "SumWet"), "biomass", "CRITTERBASE SumWet", unit="g/m2")
''')

md(r"""
### observedindividualcount, by dataset decision

`observedindividualcount=` in `dynamicProperties` (OBIS schema 1.x) is a number of individuals in some datasets and a
density in others. `Recovery/observedindividualcount_manual.xlsx` holds one decision per dataset:

- `count`: the number of individuals in the sample.
- `density`: with `referenceArea` and `referenceUnit`; the records get `flagged` = True and the `flaggedComment` of the
  row.
- `leave empty`.

Run `Recovery/observedindividualcount_review.py` to add new datasets to the file (with evidence and a suggestion).
""")

code(r'''
observed = to_number(dynamic_value("observedindividualcount"))
needs = observed.notna() & is_missing(data["individualCount"])
manual = pd.read_excel(OBSERVED_COUNT_MANUAL, sheet_name="datasets", dtype={"datasetKey": "string"})
manual["datasetKey"] = manual["datasetKey"].str.strip()
manual["decision"] = manual["decision"].astype("string").str.strip().str.lower()
bad = manual["decision"].notna() & ~manual["decision"].isin(["count", "density", "leave empty"])
if bad.any():
    raise ValueError(f"Unknown decisions in {OBSERVED_COUNT_MANUAL}: {manual.loc[bad, 'decision'].unique()}")
density_rows = manual["decision"].eq("density").fillna(False)
if (density_rows & (manual["referenceArea"].isna() | manual["referenceUnit"].isna())).any():
    raise ValueError("Every 'density' decision needs referenceArea and referenceUnit")
decided = set(manual.loc[manual["decision"].notna(), "datasetKey"])
undecided = sorted(set(data.loc[needs, "datasetKey"]) - decided)
if undecided:
    message = (f"{len(undecided)} datasets have observedindividualcount for records without a count but no decision in "
               f"{OBSERVED_COUNT_MANUAL}: {undecided}. Run Recovery/observedindividualcount_review.py and decide them.")
    if not ALLOW_UNDECIDED:
        raise ValueError(message)
    print("ALLOW_UNDECIDED (scratch test): left empty.", message)

for row in manual[manual["decision"].isin(["count", "density"]).fillna(False)].itertuples(index=False):
    rows = data["datasetKey"].eq(row.datasetKey).fillna(False)
    if not (rows & needs).any():
        continue
    if row.decision == "count":
        fill_quantity(observed.where(rows), "count", f"observedindividualcount: count ({row.datasetKey})")
        continue
    empty = is_missing(data["individualCount"])
    source = f"observedindividualcount: density ({row.datasetKey})"
    fill_quantity(observed.where(rows), "count", source, area=float(row.referenceArea), area_unit=str(row.referenceUnit))
    filled = rows & empty & ~is_missing(data["individualCount"])
    comment = str(row.flaggedComment) if pd.notna(row.flaggedComment) else "individualCount is a density from observedindividualcount"
    old = data["flaggedComment"].astype("string").str.strip().replace("", pd.NA)
    set_values(filled, "flagged", True, source)
    set_values(filled, "flaggedComment", (old + "; " + comment).fillna(comment), source)
display(pd.DataFrame(steps).query("filled > 0 or zeros_not_filled > 0 or density_skipped_other_reference > 0"))
''')

md("## Sampled area")

code(r'''
start = len(steps)
# the record's dynamicProperties "SampleSize=0.25m2" (value with or without unit, as in the old MoF step)
size_text = data["dynamicProperties"].astype("string").str.extract(r'(?i)SampleSize=([^;"]+)')[0].str.strip().str.strip('"')
size_parts = size_text.str.extract(r"^\s*([0-9]+(?:[.,][0-9]+)?)\s*(.*)$")
size_unit = size_parts[1].str.strip().replace("", pd.NA)
size_unit = size_unit.map(lambda u: AREA_UNITS.get(str(u).lower(), u) if pd.notna(u) else u).astype("string")
for database in data["sourceDatabase"].dropna().unique():
    rows = data["sourceDatabase"].eq(database)
    fill_area(size_parts[0].where(rows), size_unit, f"{database} dynamicProperties SampleSize", require_unit=False)

for database, table, id_column in [("OBIS", obis_occ, "id"), ("GBIF", gbif_occ, "gbifID")]:
    # sampleSizeValue with an area unit
    value = to_number(lookup(database, table, id_column, "sampleSizeValue"))
    unit = lookup(database, table, id_column, "sampleSizeUnit").astype("string").str.strip().str.lower()
    standard = unit.map(lambda u: SAMPLE_SIZE_AREA_UNITS.get(u, (None, None))[0] if pd.notna(u) else None)
    factor = unit.map(lambda u: SAMPLE_SIZE_AREA_UNITS.get(u, (None, np.nan))[1] if pd.notna(u) else np.nan)
    fill_area(value * factor.astype(float), standard, f"{database} sampleSizeValue/Unit")
    # trawl: "Distance 1389.0 x width of the trawl opening 16.94" (m x m)
    text = lookup(database, table, id_column, "sampleSizeValue").astype("string")
    parts = text.str.extract(r"Distance\s+([\d.]+)\s+x\s+width of the trawl opening\s+([\d.]+)", flags=re.I).astype(float)
    fill_area(parts[0] * parts[1], "m2", f"{database} sampleSizeValue distance x width")
    # samplingEffort "AreaSweptkm2=0.0203"
    effort = lookup(database, table, id_column, "samplingEffort").astype("string")
    fill_area(effort.str.extract(r"AreaSweptkm2=([\d.]+)", flags=re.I)[0], "km2", f"{database} samplingEffort AreaSweptkm2")
    # source dynamicProperties "SampleSize=0.1 m²", with an area unit
    dynamic = lookup(database, table, id_column, "dynamicProperties").astype("string")
    size = dynamic.str.extract(r"SampleSize=\s*([\d.,]+)\s*([^;\"]*)", flags=re.I)
    unit = size[1].str.strip().str.lower().map(lambda u: AREA_UNITS.get(u) if pd.notna(u) else None)
    fill_area(to_number(size[0]), unit, f"{database} dynamicProperties SampleSize")

# OBIS MoF: sampler aperture diameter (cm) -> circular area (cm2)
part = obis_mof[obis_mof["type_"].eq("sampling device aperture diameter") & obis_mof["unit_"].eq("cm")]
diameter = to_number(lookup("OBIS", part, "id", "measurementValue"))
fill_area(math.pi * (diameter / 2) ** 2, "cm2", "OBIS MoF sampling device aperture diameter")

# CRITTERBASE: sampled area of the sample, else the area of the gear
fill_area(lookup("CRITTERBASE", critterbase, "BiotaID", "SampledArea"), "m2", "CRITTERBASE SampledArea")
fill_area(lookup("CRITTERBASE", critterbase, "BiotaID", "gearArea"), "m2", "CRITTERBASE gear area")

# area written in the gear string, e.g. "van veen grab 0.1m2", "grab, grabb 0,1 m²", "box corer 50cm x 50cm",
# "core: 15cm high x 10cm diameter". Ambiguous strings are skipped: a number with a leading zero and no decimal mark
# ("04 m2 van veen grab", Young Sound 1996: 0.04 or 0.4 m2?) and strings that name more than one area.
gear_text = data["gear"].astype("string").str.lower()
number = r"(?<![\d.,])((?:0|[1-9]\d*)(?:[.,]\d+)?)"
area_pattern = number + r"\s*(?:m2|m²|m\^2)(?![\w])"
square_metres = gear_text.str.extract(area_pattern)[0].where(gear_text.str.count(area_pattern).eq(1))
fill_area(square_metres.str.replace(",", ".", regex=False), "m2", "gear string area (m2)")
sides = gear_text.str.extract(number + r"\s*cm\s*x\s*" + number + r"\s*cm(?!\s*(?:high|deep|long))")
sides = sides.apply(lambda c: to_number(c.str.replace(",", ".", regex=False)))
fill_area(sides[0] * sides[1], "cm2", "gear string area (dimensions)")
diameter = to_number(gear_text.str.extract(number + r"\s*cm\s*(?:in\s*)?diam(?:eter|\.)?")[0].str.replace(",", ".", regex=False))
fill_area(math.pi * (diameter / 2) ** 2, "cm2", "gear string area (dimensions)")
display(pd.DataFrame(steps[start:]).query("filled > 0"))
''')

md(r"""
## Other sampling fields from measurement-or-fact

Sex, life stage, mesh size, depth, end coordinates and trawl distance (`MOF_FIELDS`), at event or occurrence level.
""")

code(r'''
start = len(steps)
for database, table in [("OBIS", obis_mof), ("GBIF", gbif_mof)]:
    for name, unit_name, column, kind, factor, extra, label in MOF_FIELDS:
        part = table[table["type_"].eq(name) & (table["unit_"].eq(unit_name) if unit_name else True)]
        if part.empty:
            continue
        values = lookup(database, part, "id", "measurementValue").astype("string").str.strip()
        if kind == "number":
            values = first_number(values) * factor
        fill_field(values, column, f"{database} MoF {label}", extra)
display(pd.DataFrame(steps[start:]).query("filled > 0"))
''')

md(r"""
## Units

Puts existing unit spellings on the standard, moves density units out of `areaSampledUnit`, moves abundances that were
stored as biomass to `individualCount`, and adds units that are known from the source format or dataset.
""")

code(r'''
# "Not available" is no unit
rows = data["areaSampledUnit"].str.strip().str.lower().eq("not available").fillna(False)
set_values(rows, "areaSampledUnit", pd.NA, "'not available' removed")

# area units
unit = data["areaSampledUnit"].str.strip()
standard = unit.str.lower().map(AREA_UNITS)
set_values(standard.notna() & unit.ne(standard), "areaSampledUnit", standard, "standard unit spelling")

# density units stored as area units
for name, rule in DENSITY_AREA_UNITS.items():
    rows = data["areaSampledUnit"].str.strip().str.lower().eq(name).fillna(False)
    if rule is None:   # volume based: the reference volume is in volumeSampled_m3
        set_values(rows, "areaSampledUnit", pd.NA, f"density unit '{name}' removed (volume in volumeSampled_m3)")
    else:
        set_values(rows & is_missing(data["areaSampled"]), "areaSampled", rule[0], f"density unit '{name}' -> reference area")
        set_values(rows, "areaSampledUnit", rule[1], f"density unit '{name}' -> reference area")

# area without unit: OBIS schema SampleSize (ArcOD datasets), m2 only for grab/corer samples of a plausible size
rows = (~is_missing(data["areaSampled"]) & is_missing(data["areaSampledUnit"])
        & data["dynamicProperties"].astype("string").str.contains(r"samplesize=", case=False, na=False))
grab_or_corer = data["gear"].astype("string").str.lower().str.contains(SAMPLE_SIZE_M2_GEAR_PATTERN, regex=True, na=False)
size = to_number(data["areaSampled"])
plausible = size.between(*SAMPLE_SIZE_M2_RANGE).fillna(False)
set_values(rows & grab_or_corer & plausible, "areaSampledUnit", OBIS_SCHEMA_SAMPLE_SIZE_UNIT, "OBIS schema SampleSize unit")
left_without_unit = rows & ~(grab_or_corer & plausible)
print(f"OBIS schema SampleSize: m2 for {int((rows & grab_or_corer & plausible).sum()):,} records; "
      f"{int(left_without_unit.sum()):,} left without unit (gear not grab/corer or value outside "
      f"{SAMPLE_SIZE_M2_RANGE[0]}-{SAMPLE_SIZE_M2_RANGE[1]})")

# abundance stored as biomass
rows = data["biomassUnit"].str.strip().str.lower().eq("individuals per 1000 square meter").fillna(False)
move = rows & is_missing(data["individualCount"]) & (is_missing(data["areaSampled"]) | to_number(data["areaSampled"]).eq(1000))
set_values(move, "individualCount", data["biomass"], "abundance stored as biomass")
set_values(move & is_missing(data["areaSampled"]), "areaSampled", 1000.0, "abundance stored as biomass")
set_values(move, "areaSampledUnit", "m2", "abundance stored as biomass")
set_values(rows, "biomass", np.nan, "abundance stored as biomass")
set_values(rows, "biomassUnit", pd.NA, "abundance stored as biomass")

# biomass units
unit = data["biomassUnit"].str.strip()
standard = unit.str.lower().map(BIOMASS_UNITS)
set_values(standard.notna() & unit.ne(standard), "biomassUnit", standard, "standard unit spelling")

# biomass without unit
no_unit = ~is_missing(data["biomass"]) & is_missing(data["biomassUnit"])
rows = no_unit & data["dynamicProperties"].astype("string").str.contains(r"observedweight=", case=False, na=False)
set_values(rows, "biomassUnit", OBIS_SCHEMA_WEIGHT_UNIT, "OBIS schema ObservedWeight unit")
for key, unit in BIOMASS_UNIT_BY_DATASET.items():
    rows = ~is_missing(data["biomass"]) & is_missing(data["biomassUnit"]) & data["datasetKey"].eq(key)
    set_values(rows, "biomassUnit", unit, "dataset biomass unit (BIOMASS_UNIT_BY_DATASET)")

left = pd.DataFrame({
    "biomass without unit": (~is_missing(data["biomass"]) & is_missing(data["biomassUnit"])).groupby(title).sum(),
    "area without unit": (~is_missing(data["areaSampled"]) & is_missing(data["areaSampledUnit"])).groupby(title).sum(),
})
display(left[left.sum(axis=1) > 0])
display(data["areaSampledUnit"].value_counts(dropna=False).rename("areaSampledUnit").to_frame())
display(data["biomassUnit"].value_counts(dropna=False).rename("biomassUnit").to_frame())
''')

md(r"""
## Unmapped types

`organismQuantityType` and MoF types of records that still lack a count, biomass or area. Add the useful ones to
`QUANTITY_TYPES` / `MOF_TYPES` / `MOF_FIELDS` above.
""")

code(r'''
still = is_missing(data["individualCount"]) | is_missing(data["biomass"]) | is_missing(data["areaSampled"])
tables = []
for database, table, id_column in [("OBIS", obis_occ, "id"), ("GBIF", gbif_occ, "gbifID")]:
    ids = set(data.loc[still & data["sourceDatabase"].eq(database), "sourceID"])
    part = table[table[id_column].isin(ids) & table["organismQuantity"].notna()]
    tables.append(part.groupby(part["organismQuantityType"].str.strip().str.lower(), dropna=False).size()
                  .rename("records").reset_index().rename(columns={"organismQuantityType": "type"})
                  .assign(source=f"{database} organismQuantityType", unit=pd.NA))
for database, table in [("OBIS", obis_mof), ("GBIF", gbif_mof)]:
    ids = set(data.loc[still & data["sourceDatabase"].eq(database), "sourceID"])
    part = table[table["id"].isin(ids) & to_number(table["measurementValue"]).notna()]
    tables.append(part.groupby(["type_", "unit_"], dropna=False)["id"].nunique().rename("records").reset_index()
                  .rename(columns={"type_": "type", "unit_": "unit"}).assign(source=f"{database} MoF"))
unmapped = pd.concat(tables, ignore_index=True)
mapped = (set(QUANTITY_TYPES) | {name for name, _, _ in MOF_TYPES} | {name for name, *_ in MOF_FIELDS} | GEAR_MOF_TYPES
          | {"total macrofaunal biomass"})
unmapped = unmapped[~unmapped["type"].isin(mapped)].sort_values("records", ascending=False)
unmapped.head(40)
''')

md("## Summary and save")

code(r'''
# zeros found in the sources: filled where no source gave a positive value (absences.ipynb decides what they are)
zero_filled = pd.Series(False, index=data.index)
for rows, target, source, unit, area, area_unit, volume in zero_candidates:
    mask = pd.Series(False, index=data.index)
    mask[rows] = True
    mask &= is_missing(data[target])
    set_values(mask, target, 0.0, f"{source} (zero)")
    if unit is not None and target == "biomass":
        unit_values = unit.reindex(data.index) if isinstance(unit, pd.Series) else unit
        set_values(mask & is_missing(data["biomassUnit"]), "biomassUnit", unit_values, f"{source} (zero)")
    if area is not None:
        reference = area.reindex(data.index) if isinstance(area, pd.Series) else area
        set_values(mask & is_missing(data["areaSampled"]), "areaSampled", reference, f"{source} (zero)")
        set_values(mask & is_missing(data["areaSampledUnit"]), "areaSampledUnit", area_unit, f"{source} (zero)")
    if volume is not None:
        set_values(mask & is_missing(data["volumeSampled_m3"]), "volumeSampled_m3", volume, f"{source} (zero)")
    zero_filled |= mask
print(f"Zeros found in the sources and filled (no positive value from any source): {int(zero_filled.sum()):,} records")

log = pd.concat(changes, ignore_index=True) if changes else pd.DataFrame(columns=["row", "column", "old", "new", "source"])
log = log.join(data[["sourceDatabase", "sourceID", "datasetKey"]], on="row")
log["datasetTitle"] = title.reindex(log["row"]).values
log = log.drop(columns="row")
described = {source: describe_source(source) for source in log["source"].unique()}
log["confidence"] = log["source"].map(lambda s: described[s][0])
log[["sourceDatabase", "sourceID", "datasetKey", "column", "old", "new", "source", "confidence"]].astype("string").to_parquet(
    CHANGES_PATH, index=False)

# sources and assumptions, with what each filled
sources = (log.groupby(["source", "column"])
           .agg(values=("new", "size"), datasets=("datasetKey", "nunique"),
                largest_datasets=("datasetTitle", lambda t: "; ".join(f"{k[:60]} ({n:,})" for k, n in t.value_counts().head(3).items())))
           .reset_index())
sources["confidence"] = sources["source"].map(lambda s: described[s][0])
sources["assumption"] = sources["source"].map(lambda s: described[s][1])
order = {"assumed": 0, "not described": 0, "derived": 1, "direct": 2, "manual": 3}
sources = (sources.sort_values(["confidence", "values"], key=lambda c: c.map(order) if c.name == "confidence" else -c)
           [["confidence", "source", "column", "values", "datasets", "assumption", "largest_datasets"]])
by_dataset = (log.groupby(["source", "column", "sourceDatabase", "datasetKey", "datasetTitle"], dropna=False).size()
              .rename("values").reset_index())
by_dataset.insert(0, "confidence", by_dataset["source"].map(lambda s: described[s][0]))
with pd.ExcelWriter(SOURCES_PATH) as writer:
    sources.to_excel(writer, sheet_name="sources", index=False)
    by_dataset.to_excel(writer, sheet_name="by dataset", index=False)
    pd.DataFrame(RECOVERY_SOURCES, columns=["source pattern", "confidence", "assumption"]).to_excel(
        writer, sheet_name="definitions", index=False)
missing = sorted(s for s, (c, _) in described.items() if c == "not described")
if missing:
    print("Sources without a row in RECOVERY_SOURCES:", missing)
print(f"Saved {SOURCES_PATH.name}. Values by confidence:")
display(log.groupby(["confidence", "column"]).size().unstack(fill_value=0))

after = pd.DataFrame({column: ~is_missing(data[column]) for column in COVERAGE})
coverage = pd.DataFrame({"before": before.sum(), "after": after.sum(), "gained": after.sum() - before.sum(),
                         "missing_after_pct": ((~after).mean() * 100).round(1)})
display(coverage)

gained = (after & ~before)
summary = gained.groupby([data["sourceDatabase"], data["datasetKey"], title.rename("datasetTitle")], dropna=False).sum()
summary = summary[summary.sum(axis=1) > 0].sort_values(["individualCount", "biomass", "areaSampled", "gear"], ascending=False)
summary.to_csv(SUMMARY_PATH)
display(summary.head(25))

if zeros:
    zero_table = pd.concat(zeros)
    zero_table["filled"] = [zero_filled.get(row, False) for row in zero_table.index]
    zero_table["datasetTitle"] = title.reindex(zero_table.index).values
    zero_table = (zero_table.groupby(["sourceDatabase", "datasetKey", "datasetTitle", "column", "source"], dropna=False)
                  .agg(zero_values_found=("filled", "size"), zero_values_filled=("filled", "sum")).reset_index())
    zero_table.to_csv(ZEROS_PATH, index=False)
    print(f"Zeros found in the sources: {int(zero_table['zero_values_found'].sum()):,}; filled: "
          f"{int(zero_table['zero_values_filled'].sum()):,} (see {ZEROS_PATH.name})")
''')

code(r'''
# save with the data types and column order of column_data_types.xlsx (as the old MoF step did)
schema = pd.read_excel(SCHEMA_PATH, sheet_name="types")


def coerce(series, dtype_name):
    dtype_name = str(dtype_name).strip()
    if dtype_name == "string":
        return series.astype("string")
    if dtype_name == "float64":
        return pd.to_numeric(series, errors="coerce")
    if dtype_name == "Int64":
        return pd.to_numeric(series, errors="coerce").round().astype("Int64")
    if dtype_name == "boolean":
        normalized = series.astype("string").str.strip().str.lower()
        return normalized.map({"true": True, "false": False, "1": True, "0": False}).astype("boolean")
    return series


for column, dtype_name in zip(schema["column"], schema["final"]):
    if column in data.columns:
        data[column] = coerce(data[column], dtype_name)
ordered = [column for column in schema["column"] if column in data.columns]
data = data[ordered + [column for column in data.columns if column not in ordered]]
data.to_parquet(OUTPUT_PATH, index=False)
print(f"Logged {len(log):,} changed values; saved {len(data):,} records to {OUTPUT_PATH}")
''')

nb = nbf.v4.new_notebook()
nb.cells = cells
nb.metadata = {"kernelspec": {"display_name": ".conda", "language": "python", "name": "python3"},
               "language_info": {"name": "python"}}
nbf.write(nb, OUT)
print("wrote", OUT, len(cells), "cells")
