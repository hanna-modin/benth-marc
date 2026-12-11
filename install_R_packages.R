# R packages for the BENTH-MARC pipeline: the harvests (GBIF/GBIFharvest.R, OBIS/OBISharvest.R), GBIF/gbifID_to_aphiaID.R
# and the WoRMS look-ups (Validate_nomenclature/validate_nomenclature.r, Functional_groups/functional_groups.r).
# Run once: Rscript install_R_packages.R
# Versions that built BENTH-MARC v2 (R 4.5.2, 2026-12-11): rgbif 3.8.5.1, robis 2.11.3, worrms 0.4.3, arrow 23.0.0,
# data.table 1.18.2.1, dplyr 1.1.4, tidyverse 2.0.0, lubridate 1.9.4, jsonlite 2.0.0, xml2 1.5.2, readr 2.1.6,
# readxl 1.4.5, writexl 1.5.4, bit64 4.6.0.1.
packages <- c("rgbif", "robis", "worrms", "arrow", "data.table", "dplyr", "tidyverse", "lubridate", "jsonlite",
              "xml2", "readr", "readxl", "writexl", "bit64")
missing <- setdiff(packages, rownames(installed.packages()))
if (length(missing)) install.packages(missing, repos = "https://cloud.r-project.org")
for (p in packages) cat(sprintf("%-11s %s\n", p, as.character(packageVersion(p))))
