# nolint start
# Paths are relative to the repository root, which is found from the working directory (run e.g.
# `Rscript OBIS/OBISharvest.R` from the root, or open the script with the working directory anywhere inside the repo).
root <- normalizePath(getwd(), winslash = "/")
while (!file.exists(file.path(root, "run_pipeline.py")) && dirname(root) != root) root <- dirname(root)
if (!file.exists(file.path(root, "run_pipeline.py"))) stop("Run this script from inside the arctic-benthic-biodiversity repository")
setwd(file.path(root, "OBIS"))
#install.packages("lubridate")
#install.packages("arrow")
#install.packages("dplyr")
#install.packages("robis")

# Load required libraries
library(robis) # For downloading data from OBIS
library(arrow) # For saving and reading Parquet files
library(dplyr) # For data manipulation
library(data.table) # flatten_mof() (rbindlist, :=); loaded before lubridate so year() etc. stay lubridate's
library(lubridate) # For date parsing and extracting years
library(jsonlite) # For saving nested objects as JSON

# Blank text ("" or only whitespace) -> NA in every text column before a parquet is written (2026-12-14, user: fix the
# "" problem): later steps and the dataset table then see "no value" as missing, not as a value.
blank_to_na <- function(df) {
  dplyr::mutate(df, dplyr::across(dplyr::where(is.character), ~ replace(.x, !is.na(.x) & trimws(.x) == "", NA_character_)))
}


# E-mail addresses out of the dataset metadata before it is saved: the JSON files are in git and nothing reads the
# addresses (2026-12-17). Same pattern as strip_emails() in Final/dataset_metadata.py.
strip_emails <- function(x) {
  if (is.character(x)) {
    x[] <- gsub("[A-Za-z0-9._%+-]+@ ?[A-Za-z0-9-]+(\\.[A-Za-z0-9-]+)+", "[e-mail removed]", x, perl = TRUE)
  } else if (is.list(x) && length(x) > 0) {
    x[] <- lapply(x, strip_emails)
  }
  x
}


# Records of the previous harvest after the filters: the script stops when the new one has less than 80 % of them
# (check_harvest_size() in Filters/harvest_exclusions.R). Update after each accepted harvest.
PREVIOUS_FILTERED_RECORDS <- 1783577 # harvest of 2027-01-02 (2026-12-18: 1,780,249; 2026-12-17: 1,732,618)


# ---- Download + MoF helpers (2026-12-12) ----
# robis 2.11.3 unnest_extension() stops with "Element `level` doesn't exist" when a record's MoF table has no level
# value (its clean_extension_table() drops all-NA columns, adds back the extension columns but not `level`). This
# stopped the harvest of 2026-12-12 after the west download (1 h 45 min lost). flatten_mof() does the same flattening
# without dropping columns: one row per MoF row with the occurrence's id and eventID, all fields as text, level integer
# (NA where the source has none), the same columns as before (mof_OBIS.parquet of May 2026).
MOF_COLS <- c("id", "eventID", "measurementID", "occurrenceID", "measurementType", "measurementTypeID", "measurementValue",
              "measurementValueID", "measurementAccuracy", "measurementUnit", "measurementUnitID",
              "measurementDeterminedDate", "measurementDeterminedBy", "measurementMethod", "measurementRemarks", "level")
flatten_mof <- function(occ) {
  if (!"mof" %in% names(occ)) return(tibble())
  has <- vapply(occ$mof, function(t) is.data.frame(t) && nrow(t) > 0, logical(1))
  tabs <- lapply(occ$mof[has], function(t) {
    t <- as.data.frame(t)
    t[] <- lapply(names(t), function(col) if (col == "level") as.integer(t[[col]]) else as.character(t[[col]]))
    t
  })
  n <- vapply(tabs, nrow, integer(1))
  mof <- data.table::rbindlist(tabs, fill = TRUE, use.names = TRUE)
  mof[, id := rep(as.character(occ$id[has]), n)]
  mof[, eventID := rep(as.character(occ$eventID[has]), n)]
  for (col in setdiff(MOF_COLS, names(mof))) mof[, (col) := if (col == "level") NA_integer_ else NA_character_]
  extra <- setdiff(names(mof), MOF_COLS)
  if (length(extra) > 0) message("MoF columns kept in addition: ", paste(extra, collapse = ", "))
  cat("MoF:", nrow(mof), "rows from", sum(has), "occurrences;", sum(is.na(mof$level)), "rows without level\n")
  as_tibble(mof[, c(MOF_COLS, extra), with = FALSE])
}
# The raw download (with nested MoF) is saved to occurrences_<side>_raw.rds right away, so a failure later in the
# script does not lose it; a raw file younger than RAW_MAX_AGE_DAYS is reused instead of downloading again (delete it
# to force a new download). The rds files are deleted when the harvest has finished.
RAW_MAX_AGE_DAYS <- 2
download_occurrences <- function(side, wkt) {
  raw_file <- paste0("occurrences_", side, "_raw.rds")
  if (file.exists(raw_file) && difftime(Sys.time(), file.mtime(raw_file), units = "days") < RAW_MAX_AGE_DAYS) {
    message("Reusing ", raw_file, " (", format(file.mtime(raw_file)), ")")
    return(readRDS(raw_file))
  }
  occ <- occurrence(taxonid = aphia_ids, geometry = wkt, mof = TRUE)
  saveRDS(occ, raw_file, compress = FALSE)
  occ
}

# Define the AphiaIDs for the phyla you want to download
aphia_ids <- c(882, 51, 1065, 1806, 1267, 558, 146142, 1821, 1803, 799, 152391, 1276, 793, 1818, 101060, 101063, 101061, 1789, 1271, 2078, 592916) # Sipuncula is not recognized as phylum according to WoRMS; 2078 = Gastrotricha (added 2026-12-12, user); 592916 = Xenacoelomorpha (added 2027-01-02, user) # nolint

# Define a WKT string for the geographic area (example: a bounding box)
# Study area west and east of the 0 degree meridian: west.wkt and east.wkt in the repository root (both harvests read them)
read_wkt <- function(side) paste(readLines(file.path(root, paste0(side, ".wkt")), warn = FALSE), collapse = " ")
west_wkt <- read_wkt("west")
east_wkt <- read_wkt("east")


# ---------------------- Download west ---------------------

# Download datasets for west wkt
dataset_west <- dataset(
  taxonid = aphia_ids,
  geometry = west_wkt,
)

# Save the west dataset as JSON so nested metadata is preserved.
write_json(strip_emails(dataset_west), "dataset_west.json", pretty = TRUE, auto_unbox = TRUE)

# Download occurrences for west wkt
occurrences_west <- download_occurrences("west", west_wkt)

cat("west Occurrence data downloaded:", nrow(occurrences_west), "records\n")
str(occurrences_west)

# Flatten the MoF data
mof_west <- flatten_mof(occurrences_west)

# Save the mof data
write_parquet(mof_west, "mof_west.parquet")

# Remove nested mof column from occurrences to be able to save as parquet
occurrences_west_nomof <- occurrences_west %>%
  select(-mof) # Remove the 'mof' column

# Double check structure
str(occurrences_west_nomof)

# Save the occurrences data
write_parquet(occurrences_west_nomof, "occurrences_west.parquet")

records_before_west <- nrow(occurrences_west_nomof)
cat("Number of records before filtering:", records_before_west, "\n")

# ------------------- Download east -------------------

# Download datasets for east wkt
dataset_east <- dataset(
  taxonid = aphia_ids,
  geometry = east_wkt,
)

# Save the east dataset as JSON so nested metadata is preserved.
write_json(strip_emails(dataset_east), "dataset_east.json", pretty = TRUE, auto_unbox = TRUE)

# Download occurrences for east wkt
occurrences_east <- download_occurrences("east", east_wkt)

cat("east occurrence data downloaded:", nrow(occurrences_east), "records\n")
str(occurrences_east)

# Flatten the MoF data
mof_east <- flatten_mof(occurrences_east)

# Save the mof data
write_parquet(mof_east, "mof_east.parquet")

# Remove nested mof column from occurrences to be able to save as parquet
occurrences_east_nomof <- occurrences_east %>%
  select(-mof) # Remove the 'mof' column

# Double check structure
str(occurrences_east_nomof)

# Save the occurrences data
write_parquet(occurrences_east_nomof, "occurrences_east.parquet")

records_before_east <- nrow(occurrences_east_nomof)
cat("Number of records before filtering:", records_before_east, "\n")

# //////////////////////////////// OCCURRENCE WORKFLOW /////////////////////////////////

# ------------------------- Taxa left out: rules with harvest = x ------------------------------
# From Filters/taxon_removals_manual.xlsx (sheet remove), matched by name. Until 2026-12-16 hard-coded AphiaID lists (471 ids).

source(file.path(root, "Filters", "harvest_exclusions.R"))
harvest_rules <- read_harvest_exclusions(root)
harvest_exceptions <- read_harvest_exceptions(root, harvest_rules)
cat(nrow(harvest_rules), "taxa are left out (harvest = x):", paste(harvest_rules$name, collapse = ", "), "\n")

# ------------------- Filters: taxa left out, fossils, coordinate quality ------------------------------
# harvest_filter() (Filters/harvest_exclusions.R, the same for GBIF) says per record which filter removes it. One side at a
# time, to save memory; records exactly on the 0 degree meridian are in both downloads and are taken from the west.
rm(list = intersect(c("occurrences_west", "occurrences_east", "occurrences_west_nomof", "occurrences_east_nomof", "mof_west",
                      "mof_east"), ls()))
invisible(gc())
kept <- list()
filter_counts <- list()
dataset_titles <- unique(do.call(rbind, lapply(c("dataset_west.json", "dataset_east.json"), function(f) fromJSON(f)[c("id", "title")])))
ids_west <- character()
for (side in c("west", "east")) {
  occurrences <- read_parquet(paste0("occurrences_", side, ".parquet"))
  occurrences <- occurrences[!duplicated(occurrences$id) & !occurrences$id %in% ids_west, ]
  if (side == "west") ids_west <- occurrences$id
  removed_by <- harvest_filter(occurrences, excluded = obis_excluded(occurrences, harvest_rules, harvest_exceptions))
  filter_counts[[side]] <- count_filters(occurrences$dataset_id, removed_by,
                                         dataset_titles$title[match(occurrences$dataset_id, dataset_titles$id)])
  kept[[side]] <- occurrences[is.na(removed_by), ]
  cat(side, "records:", nrow(occurrences), "downloaded,", nrow(kept[[side]]), "kept\n")
}
write_filter_counts(filter_counts, "harvest_filter_counts.csv")
filtered_merged <- bind_rows(kept)
rm(occurrences, kept)
check_harvest_size(nrow(filtered_merged), PREVIOUS_FILTERED_RECORDS, "the download (OBIS API, AphiaIDs, polygons)")
write_parquet(blank_to_na(filtered_merged), "merged_OBIS.parquet")
cat("Saved merged_OBIS.parquet:", nrow(filtered_merged), "records\n")


# /////////////////////// MOF WORKFLOW /////////////////////////////

# ---------------------- Merge datasets ---------------------------

# Read the MoF Parquet files
mof_west <- read_parquet("mof_west.parquet")
mof_east <- read_parquet("mof_east.parquet")
# Merge the MoF data
mof_combined <- bind_rows(mof_west, mof_east)
# Remove potential duplicates
mof_combined <- mof_combined %>%
  distinct()
# Save the combined MoF data
write_parquet(blank_to_na(mof_combined), "mof_OBIS.parquet")
cat("Combined MoF data saved to 'mof_OBIS.parquet'\n")

# ----------- Filter based on merged occurrence file --------------

# mof_combined and filtered_merged are still in memory: re-reading mof_OBIS.parquet and then writing over it failed
# on Windows (2026-12-13, arrow 23: "user-mapped section open", the file was still memory-mapped by the read)
# Filter the MoF data to keep only matching `id` values
filtered_mof <- mof_combined %>%
  filter(id %in% filtered_merged$id)
# Save the filtered MoF data
write_parquet(blank_to_na(filtered_mof), "mof_OBIS.parquet")
cat("Filtered MoF data saved to 'mof_OBIS.parquet'\n")


# /////////////////////// DATASET WORKFLOW /////////////////////////////

# ---------------------- Merge datasets ---------------------------

# Extract the organization name for publisher contacts from each dataset row.
extract_publisher <- function(contacts) {
  if (!is.data.frame(contacts) || !all(c("role", "organization") %in% names(contacts))) {
    return(NA_character_)
  }

  publisher_roles <- contacts[["role"]]
  publisher_organizations <- contacts[["organization"]]

  publisher_orgs <- unique(publisher_organizations[
    !is.na(publisher_roles) &
      publisher_roles == "publisher" &
      !is.na(publisher_organizations) &
      publisher_organizations != ""
  ])

  if (length(publisher_orgs) == 0) {
    NA_character_
  } else {
    paste(publisher_orgs, collapse = "; ")
  }
}

# Read and extract selected fields from both dataset JSON files
dataset_east_json <- jsonlite::fromJSON("dataset_east.json")
dataset_west_json <- jsonlite::fromJSON("dataset_west.json")

dataset_east_json <- dataset_east_json %>%
  dplyr::mutate(publisher = vapply(contacts, extract_publisher, character(1)))
dataset_west_json <- dataset_west_json %>%
  dplyr::mutate(publisher = vapply(contacts, extract_publisher, character(1)))

selected_fields <- c("id", "url", "published", "title", "abstract", "intellectualrights", "citation", "publisher")

dataset_east_selected <- dplyr::select(dataset_east_json, dplyr::any_of(selected_fields))
dataset_west_selected <- dplyr::select(dataset_west_json, dplyr::any_of(selected_fields))

# Merge east and west datasets, then remove duplicate dataset IDs
datasets_merged <- dplyr::bind_rows(dataset_east_selected, dataset_west_selected) %>%
  dplyr::distinct(id, .keep_all = TRUE)

# Keep only entries where id exists in merged_OBIS.parquet
merged_obis_dataset_ids <- read_parquet("merged_OBIS.parquet") %>%
  dplyr::select(dataset_id) %>%
  dplyr::distinct() %>%
  dplyr::mutate(dataset_id = as.character(dataset_id)) %>%
  dplyr::rename(id = dataset_id)

datasets_merged <- datasets_merged %>%
  dplyr::mutate(id = as.character(id)) %>%
  dplyr::semi_join(merged_obis_dataset_ids, by = "id")

# Write merged dataset metadata to a Parquet file
arrow::write_parquet(datasets_merged, "datasets_OBIS.parquet")
cat("Merged dataset metadata filtered by merged_OBIS.parquet ids and saved to 'datasets_OBIS.parquet'.\n")



# nolint end
# Record the harvest date (robis has no download DOI; cite OBIS with the date)
writeLines(paste("OBIS harvest date:", Sys.Date()), "harvest_date.txt")
unlink(c("occurrences_west_raw.rds", "occurrences_east_raw.rds"))
