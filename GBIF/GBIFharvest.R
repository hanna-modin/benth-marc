# nolint start
#install.packages("bit64")
#install.packages("pak")
#install.packages("rgbif")  # Comment this out to avoid overwriting the dev version
# pak::pkg_install("ropensci/rgbif") # dev version - uncomment to install/update

#install.packages("devtools")
#devtools::install_github("ropensci/rgbif")  # Alternative: use this instead of pak if needed

 

# Paths are relative to the repository root, which is found from the working directory (run e.g.
# `Rscript GBIF/GBIFharvest.R` from the root, or open the script with the working directory anywhere inside the repo).
root <- normalizePath(getwd(), winslash = "/")
while (!file.exists(file.path(root, "run_pipeline.py")) && dirname(root) != root) root <- dirname(root)
if (!file.exists(file.path(root, "run_pipeline.py"))) stop("Run this script from inside the arctic-benthic-biodiversity repository")
setwd(file.path(root, "GBIF"))

library(rgbif)
packageVersion("rgbif")  # 3.8.5.1 or newer (3.9.0 changed the default taxonomy; the checklist is set explicitly below)
library(dplyr)
library(data.table)
library(arrow)

# Blank text ("" or only whitespace) -> NA in every text column before a parquet is written (2026-12-14, user: fix the
# "" problem): later steps and the dataset table then see "no value" as missing, not as a value.
blank_to_na <- function(df) {
  dplyr::mutate(df, dplyr::across(dplyr::where(is.character), ~ replace(.x, !is.na(.x) & trimws(.x) == "", NA_character_)))
}

# GBIF credentials: set GBIF_USER, GBIF_PWD and GBIF_EMAIL in ~/.Renviron (never in this file; see below).

# Taxonomy (checklist) of the download. Since June 2026 GBIF classifies every occurrence against two taxonomies: the
# legacy GBIF Backbone (numeric keys, frozen since 2023) and the Catalogue of Life eXtended Release (COL XR,
# alphanumeric keys such as "Q2M4"). The checklistKey of a download decides which one the taxonomic filter AND the
# output columns (taxonKey, acceptedTaxonKey, phylumKey ... speciesKey, scientificName) use. rgbif <= 3.8.5 sends no
# checklistKey (API default = legacy Backbone); rgbif >= 3.9.0 sends COL XR by default. The checklist is set
# explicitly. Since 2026-12-12 (user decision) the harvest uses COL XR: the Backbone keys listed below are translated
# to COL XR keys by GBIF/gbif_taxon_keys.py, reviewed in GBIF/gbif_taxon_keys_manual.xlsx (curator `decision`), and
# read from that file; AphiaIDs come from GBIF/gbif_aphiaid.py (publisher's WoRMS id, else the name in WoRMS), which
# does not depend on GBIF's taxonomy. Sources: GBIF techdocs "API downloads" (https://techdocs.gbif.org/en/data-use/api-downloads),
# GBIF data blog 2026-06-23 (https://data-blog.gbif.org/post/catalogue-of-life-taxonomic-backbone/), rgbif 3.9.0 NEWS.
# Checked 2026-12-12 on public downloads: no checklistKey -> numeric keys; COL XR -> alphanumeric keys.
LEGACY_BACKBONE <- "d7dddbf4-2cf0-4f39-9b2a-bb099caae36c"
COL_XR <- "7ddf754f-d193-4cc9-b351-99906754a03b"
GBIF_CHECKLIST <- COL_XR

# Benthic phyla as LEGACY Backbone keys: the source list of the translation (GBIF/gbif_taxon_keys.py reads these
# vectors from this file). The download uses their COL XR keys (read_colxr_keys below). Gastrotricha (22) added 2026-12-12 (user; WoRMS AphiaID 2078).
taxon_keys <- c(
  42,       # Annelida
  52,       # Mollusca
  54,       # Arthropoda
  50,       # Echinodermata
  43,       # Cnidaria
  105,      # Porifera
  74,       # Sipuncula (in WoRMS a subclass of Annelida)
  53,       # Bryozoa
  44,       # Chordata
  110,      # Brachiopoda
  5967481,  # Nematoda
  63,       # Nemertea
  14,       # Tardigrada
  108,      # Platyhelminthes
  75,       # Hemichordata
  5959089,  # Kinorhyncha
  5963150,  # Priapulida
  5967457,  # Loricifera
  19,       # Phoronida
  8173593,  # Entoprocta
  22,       # Gastrotricha
  7190138   # Xenacoelomorpha (added 2027-01-02, user; WoRMS AphiaID 592916)
)

# occurrenceStatus values. GBIF changed the interpreted values in 2026: downloads checked on 2026-12-12 (made with and
# without COL XR) give "DETECTED" where the May 2026 harvest had "PRESENT"; absences are "NOT_DETECTED" (was "ABSENT").
# Both spellings are accepted; any other value stops the script (a new vocabulary must be looked at, not dropped).
STATUS_KEEP <- c("PRESENT", "DETECTED")
STATUS_DROP <- c("ABSENT", "NOT_DETECTED")

# Filtered records of the previous harvest (east + west, after the filters below), to catch a download that went
# wrong (e.g. a taxonomic filter that matched other taxa). Update after each harvest. 2026-05-05 harvest: 2,746,900.
PREVIOUS_FILTERED_RECORDS <- 3218330 # harvest of 2027-01-02 (105,177 of them without a phylum; 2026-12-18: 3,103,567, COL XR; 2026-12-17: 3,094,174; 2026-12-12: 3,049,743; May 2026: 2,746,900)

check_status <- function(status, where) {
  status <- toupper(trimws(as.character(status)))
  unknown <- setdiff(unique(status), c(STATUS_KEEP, STATUS_DROP))
  if (length(unknown) > 0) stop("Unknown occurrenceStatus value(s) in ", where, ": ", paste(unknown, collapse = ", "),
                                ". Add them to STATUS_KEEP or STATUS_DROP after checking what they mean.")
  status %in% STATUS_KEEP
}

# COL XR keys of a list, from the reviewed translation file. Per row: decision empty = suggested_colxr_key,
# "skip" = the key is not used (taxon not left out at GBIF; "drop" until 2026-12-22), "key" = colxr_key_curator. Stops if a Backbone key of the list has no row (rerun
# GBIF/gbif_taxon_keys.py and review the new rows) or a kept row has no COL XR key.
KEYS_FILE <- "gbif_taxon_keys_manual.xlsx"
read_colxr_keys <- function(list_name, backbone_keys) {
  keys <- readxl::read_excel(KEYS_FILE, sheet = "keys", col_types = "text")
  keys <- keys[keys$list == list_name, ]
  missing <- setdiff(as.character(backbone_keys), keys$backbone_key)
  if (length(missing) > 0) stop(list_name, ": Backbone keys without a row in ", KEYS_FILE, ": ",
                                paste(missing, collapse = ", "), ". Run GBIF/gbif_taxon_keys.py and review them.")
  keys <- keys[keys$backbone_key %in% as.character(backbone_keys), ]
  decision <- tolower(trimws(ifelse(is.na(keys$decision), "", keys$decision)))
  if (any(decision == "drop")) stop(KEYS_FILE, ": the decision drop was renamed skip on 2026-12-22: replace it")
  bad <- setdiff(unique(decision), c("", "ok", "skip", "key"))
  if (length(bad) > 0) stop(KEYS_FILE, ": unknown decision value(s) ", paste(bad, collapse = ", "))
  colxr <- ifelse(decision == "key", keys$colxr_key_curator, keys$suggested_colxr_key)
  colxr[decision == "skip"] <- NA
  empty <- decision != "skip" & (is.na(colxr) | trimws(colxr) == "")
  if (any(empty)) stop(list_name, ": no COL XR key for ", paste(keys$name[empty], collapse = ", "),
                       " in ", KEYS_FILE, " (decide skip or a key)")
  cat(list_name, ":", sum(decision != "skip"), "COL XR keys,", sum(decision == "skip"), "skipped\n")
  unique(trimws(colxr[decision != "skip"]))
}

check_download <- function(download, side) {
  meta <- occ_download_meta(download)
  checklist <- meta$request$checklistKey
  if (is.null(checklist)) checklist <- LEGACY_BACKBONE  # no checklistKey in the request = API default (Backbone)
  if (!identical(checklist, GBIF_CHECKLIST)) stop("Download ", side, " used checklist ", checklist, ", not ", GBIF_CHECKLIST)
  cat("Download", side, ":", download, "DOI", meta$doi, "records", meta$totalRecords, "checklist", checklist, "\n")
  meta
}

# Stops unless every record's phylumKey is one of the requested COL XR phyla. Checks that occurrence.txt uses the
# taxonomy of the request (COL XR keys can be purely numeric too, e.g. Sipuncula "63", so a numeric test would not do).
check_phylum_keys <- function(data, where) {
  values <- as.character(data[["phylumKey"]])
  other <- setdiff(unique(values[!is.na(values) & values != ""]), colxr_taxon_keys)
  if (length(other) > 0) stop("phylumKey in ", where, " holds keys outside the requested phyla: ",
                              paste(head(other, 10), collapse = ", "), " (not COL XR? see GBIF_CHECKLIST)")
}

# Study area west and east of the 0 degree meridian: west.wkt and east.wkt in the repository root (both harvests read them)
read_wkt <- function(side) paste(readLines(file.path(root, paste0(side, ".wkt")), warn = FALSE), collapse = " ")
west_wkt <- read_wkt("west")
east_wkt <- read_wkt("east")

# ------------------- PREPARE FILTERS ------------------------------------
# Non-benthic taxa inside the phyla above (e.g. Aves, Hexapoda, Mammalia): the rules with harvest = x in
# Filters/taxon_removals_manual.xlsx (until 2026-12-16: Backbone keys listed here). GBIF/gbif_taxon_keys.py finds their COL XR
# keys (run_pipeline.py runs it before this script). They are excluded IN THE DOWNLOAD REQUEST (pred_not; a taxonKey
# predicate matches every record below the taxon, as the key-column test below does) and again after the download (safety net).
# North of 62 N they are most of the present records of our phyla (Aves 33.9 M, Insecta 8.5 M, Mammalia 1.2 M; GBIF search
# API 2026-12-12). A rule without a COL XR key is not left out here; Filters/filters.ipynb removes it.
source(file.path(root, "Filters", "harvest_exclusions.R"))
read_exclusion_keys <- function(rules, list_name = "exclude") {
  keys <- readxl::read_excel(KEYS_FILE, sheet = "keys", col_types = "text")
  keys <- keys[keys$list == list_name, ]
  wanted <- paste(rules$rank, rules$name)
  keys <- keys[match(wanted, paste(keys$rank, keys$name)), ]
  if (any(is.na(keys$list))) stop("Taxa of the rules with harvest = x without a row in ", KEYS_FILE, ": ",
                                  paste(wanted[is.na(keys$list)], collapse = ", "), ". Run python GBIF/gbif_taxon_keys.py first.")
  decision <- tolower(trimws(ifelse(is.na(keys$decision), "", keys$decision)))
  if (any(decision == "drop")) stop(KEYS_FILE, ": the decision drop was renamed skip on 2026-12-22: replace it")
  if (any(!decision %in% c("", "ok", "skip", "key"))) stop(KEYS_FILE, ": decision must be ok, skip, key or empty")
  open <- decision == "" & keys$status %in% "needs decision"
  if (any(open)) stop(KEYS_FILE, ": no decision for ", paste(keys$name[open], collapse = ", "))
  colxr <- trimws(ifelse(decision == "key", keys$colxr_key_curator, keys$suggested_colxr_key))
  colxr[decision == "skip" | colxr %in% ""] <- NA
  cat(if (list_name == "exclude") "Left out of the download:" else "Kept by an exception:", sum(!is.na(colxr)), "taxa; without a COL XR key (removed later by the filter):",
      paste(c(keys$name[is.na(colxr)], if (!anyNA(colxr)) "none"), collapse = ", "), "\n")
  unique(colxr[!is.na(colxr)])
}

# COL XR keys used in the download request and in the filter after it
colxr_taxon_keys <- read_colxr_keys("taxon_keys", taxon_keys)
harvest_rules <- read_harvest_exclusions(root)
exclude_keys <- read_exclusion_keys(harvest_rules)
# Exceptions (e.g. Arachnida except Halacaridae): downloaded although their group is left out
harvest_exceptions <- unique(read_harvest_exceptions(root, harvest_rules)[c("rank", "name")])
except_keys <- if (nrow(harvest_exceptions) > 0) read_exclusion_keys(harvest_exceptions, "except") else character(0)
if (length(colxr_taxon_keys) != length(taxon_keys)) stop("Every phylum needs a COL XR key (", KEYS_FILE, ")")

# Safety net after the download: drops records whose key at any rank is an excluded COL XR key. (COL XR groups that
# are not at a standard rank, e.g. superorder Gymnoplea = Calanoida, are only excluded by the request.)
KEY_COLUMNS <- c("classKey", "orderKey", "familyKey", "genusKey", "speciesKey", "taxonKey", "acceptedTaxonKey")
not_excluded <- function(data) {
  keep <- rep(TRUE, nrow(data))
  for (column in intersect(KEY_COLUMNS, names(data))) keep <- keep & !(as.character(data[[column]]) %in% exclude_keys)
  for (column in intersect(KEY_COLUMNS, names(data))) keep <- keep | (as.character(data[[column]]) %in% except_keys)
  keep
}

# Download one wkt at a time. occ_download() needs a GBIF account: set the environment variables GBIF_USER, GBIF_PWD
# and GBIF_EMAIL (e.g. in ~/.Renviron), see https://docs.ropensci.org/rgbif/articles/gbif_credentials.html.
# Each download gets a DOI (occ_download_meta); cite both in the README / data paper.
for (credential in c("GBIF_USER", "GBIF_PWD", "GBIF_EMAIL")) {
  if (!nzchar(Sys.getenv(credential))) stop("Set the environment variable ", credential, " (GBIF account) before running")
}

# Both downloads are requested first and then waited for (GBIF runs them in parallel). occurrenceStatus PRESENT in the
# request (added 2026-12-12): north of 62 N, 25.7 M of 38.4 M invertebrate records are NOT_DETECTED (34.6 M of them in
# "Visuelle undersokelser - petroleumsvirksomhet", b6b4502f, mostly absences), which the filter below dropped anyway.
#
# checklistKey ON EACH TAXONOMIC PREDICATE: with COL XR the request-level checklistKey only sets the taxonomy of the
# output columns; a TAXON_KEY predicate without its own checklistKey matched almost nothing (tested 2026-12-12 with
# rgbif 3.8.5.1, which sends no predicate checklistKey: Calanus finmarchicus PFM4 + country SJ gave 0 records,
# 11,881 with the predicate's checklistKey; the search API gave 11,245 present records). So rgbif builds the request
# (occ_download_prep) and colxr_download() adds the checklistKey to every taxonomic predicate before sending it.
TAXON_PREDICATE_KEYS <- c("TAXON_KEY", "ACCEPTED_TAXON_KEY", "KINGDOM_KEY", "PHYLUM_KEY", "CLASS_KEY", "ORDER_KEY",
                          "FAMILY_KEY", "GENUS_KEY", "SUBGENUS_KEY", "SPECIES_KEY")
add_predicate_checklist <- function(p) {
  if (!is.list(p)) return(p)
  # rgbif 3.8.5.1 turns groups (pred_or, pred_and, pred_not) inside groups inside groups not into the form of the request
  group <- attr(p, "type")
  class(p) <- NULL
  if (!is.null(group)) {
    attr(p, "type") <- NULL
    p <- if (group == "not") list(type = group, predicate = p[[1]]) else list(type = group, predicates = p)
  }
  # isNull has `parameter` instead of `key`; without the checklistKey it asks for records without a phylum in the legacy
  # Backbone (tested 2027-01-02 on Vannmiljo, Animalia north of 62 N: 31,155 records, 20,325 with the checklistKey)
  if (!is.null(p$parameter) && as.character(p$parameter) %in% TAXON_PREDICATE_KEYS) p$checklistKey <- jsonlite::unbox(GBIF_CHECKLIST)
  if (!is.null(p$key) && toupper(gsub("([a-z])([A-Z])", "\\1_\\2", p$key)) %in% TAXON_PREDICATE_KEYS)
    p$checklistKey <- jsonlite::unbox(GBIF_CHECKLIST)
  for (i in seq_along(p)) if (is.list(p[[i]])) p[[i]] <- add_predicate_checklist(p[[i]])
  p
}
# predicates: a list of rgbif predicates that must all be true. rgbif 3.8.5.1 stops on groups inside groups inside groups
# (asJSON error, 2027-01-02), so it only makes the frame of the request and the predicates are converted here.
colxr_request <- function(predicates, format, verbatim_extensions) {
  prep <- occ_download_prep(pred("hasCoordinate", TRUE), format = format, verbatim_extensions = verbatim_extensions,
                            checklistKey = GBIF_CHECKLIST, user = Sys.getenv("GBIF_USER"),
                            pwd = Sys.getenv("GBIF_PWD"), email = Sys.getenv("GBIF_EMAIL"))
  body <- prep$request
  body$predicate <- list(type = jsonlite::unbox("and"), predicates = lapply(unname(predicates), add_predicate_checklist))
  json <- jsonlite::toJSON(body, auto_unbox = FALSE)
  n_tax <- lengths(regmatches(json, gregexpr('"checklistKey"', json))) - 1
  if (n_tax < 1) stop("No taxonomic predicate got a checklistKey")
  list(url = prep$url, json = json, n_tax = n_tax)
}
colxr_download <- function(...) {
  request <- colxr_request(...)
  res <- crul::HttpClient$new(request$url, auth = crul::auth(Sys.getenv("GBIF_USER"), Sys.getenv("GBIF_PWD")),
                              headers = list(`Content-Type` = "application/json"))$post(body = request$json)
  if (res$status_code >= 300) stop("GBIF download request failed: ", res$status_code, " ", res$parse("UTF-8"))
  key <- res$parse("UTF-8")
  cat("Requested download", key, "(", request$n_tax, "taxonomic predicates with checklistKey)\n")
  key
}

# Records WITHOUT a phylum (added 2027-01-02): GBIF gives a name that it cannot place no phylum ("Animalia" only), or no taxon at
# all (issue TAXON_MATCH_NONE), so a request by phylum never reaches them. In Vannmiljo, which publishes names without author or
# higher group, these are about 65,000 records in the study area, among them Oligochaeta, Chone, Owenia, Hermania, Pholoe and
# Terebellidae from grabs (SOURCE_ERRORS OG-116). Most such records elsewhere are bacteria, so they are requested only in the
# datasets decided `keep` in Datasets/datasets_GBIF_OBIS_manual.xlsx; a new dataset gets them at the harvest after its decision.
# GBIF/gbif_aphiaid.py (step 8) finds their taxon from the publisher's name and drops the names that are not ours.
kept_datasets <- local({
  decided <- readxl::read_excel(file.path(root, "Datasets", "datasets_GBIF_OBIS_manual.xlsx"), col_types = "text")
  keys <- decided$datasetKey[tolower(trimws(decided$decision)) %in% "keep" & grepl("GBIF", decided$source)]
  sort(unique(trimws(keys[!is.na(keys)])))
})
if (length(kept_datasets) == 0) stop("No dataset with decision keep in Datasets/datasets_GBIF_OBIS_manual.xlsx")

taxon_predicate <- function() pred_or(
  pred_and(
    pred_in("taxonKey", colxr_taxon_keys), # COL XR keys of the phyla
    if (length(except_keys) > 0) pred_or(pred_not(pred_in("taxonKey", exclude_keys)), pred_in("taxonKey", except_keys)) else
      pred_not(pred_in("taxonKey", exclude_keys)) # non-benthic taxa left out by GBIF (see PREPARE FILTERS)
  ),
  pred_and(pred_in("datasetKey", kept_datasets), pred_isnull("phylumKey")) # names that GBIF cannot place
)
download_predicates <- function(wkt) list(
  pred_within(wkt),
  pred("hasCoordinate", TRUE), # Filter for records with coordinates
  pred("occurrenceStatus", "PRESENT"), # absences left out by GBIF (API: PRESENT = DETECTED); ~2/3 of the records
  taxon_predicate()
)
# Measurements as published, in both tables that publishers use (the second one, of OBIS, since 2027-01-02)
MEASUREMENT_TABLES <- c("http://rs.tdwg.org/dwc/terms/MeasurementOrFact", "http://rs.iobis.org/obis/terms/ExtendedMeasurementOrFact")
request_harvest <- function(wkt) colxr_download(download_predicates(wkt), format = "DWCA", verbatim_extensions = MEASUREMENT_TABLES)

gbif_west <- request_harvest(west_wkt)
gbif_east <- request_harvest(east_wkt)

# Fetch each zipped Darwin Core Archive and unzip it into GBIF/west_data and GBIF/east_data
for (side in c("west", "east")) {
  download <- if (side == "west") gbif_west else gbif_east
  occ_download_wait(download)
  meta <- check_download(download, side)
  zip_file <- occ_download_get(download, path = ".", overwrite = TRUE)
  unlink(paste0(side, "_data"), recursive = TRUE)
  unzip(zip_file, exdir = paste0(side, "_data"))
  writeLines(c(paste("GBIF download", side, ":", download), paste("DOI:", meta$doi),
               paste("Records in the download:", meta$totalRecords), paste("Checklist:", GBIF_CHECKLIST),
               paste("rgbif:", packageVersion("rgbif")), paste("Date:", Sys.Date())), paste0("harvest_", side, ".txt"))
}

# -------------------- WEST DATA FILTERS AND SAVE -------------------------

# Read the data using fread with the source UTF-8 encoding
data_west <- fread("west_data/occurrence.txt", quote = "", encoding = "UTF-8")

check_phylum_keys(data_west, "west_data/occurrence.txt")
print(table(data_west$occurrenceStatus, useNA = "ifany"))

# Apply filtering steps
status_ok <- check_status(data_west$occurrenceStatus, "west_data/occurrence.txt")
removed_by <- harvest_filter(data_west, excluded = !not_excluded(data_west), present = status_ok)
filter_counts <- list(count_filters(data_west$datasetKey, removed_by, data_west$datasetName))
filtered_data_west <- data_west[is.na(removed_by)]
# Save the filtered data with UTF-8 encoding
fwrite(filtered_data_west, "filtered_data_west.txt", sep = "\t", bom = TRUE)

# -------------------- EAST DATA FILTERS AND SAVE -------------------------

# Define the file paths
input_file <- "east_data/occurrence.txt"
output_file <- "filtered_data_east.txt"
# Remove the output file if it exists to avoid appending to old data
if (file.exists(output_file)) {
  file.remove(output_file)
}
# Define chunk size
chunk_size <- 1e6 # 1 million rows per chunk
# Read the header (column names) separately with the source UTF-8 encoding
header <- fread(input_file, nrows = 0, encoding = "UTF-8")
column_names <- names(header) # Store column names
# Initialize variables
skip <- 1 # Number of lines to skip (line 1 is the header, read above; it was read as a data row before 2026-12-12)
chunk_number <- 1
append <- FALSE # Append mode for fwrite
# Loop through the file in chunks
repeat {
  # Read a chunk of data with the source UTF-8 encoding
  chunk <- fread(input_file, nrows = chunk_size, skip = skip, header = FALSE, quote = "", encoding = "UTF-8")

  # Break the loop if the chunk is empty (end of file)
  if (nrow(chunk) == 0) break

  # Assign column names to the chunk
  setnames(chunk, column_names)

  check_phylum_keys(chunk, paste("east_data/occurrence.txt chunk", chunk_number))
  keep_status <- check_status(chunk$occurrenceStatus, paste("east_data/occurrence.txt chunk", chunk_number))
  status_counts <- table(chunk$occurrenceStatus, useNA = "ifany")
  print(status_counts)

  # Apply filtering steps
  removed_by <- harvest_filter(chunk, excluded = !not_excluded(chunk), present = keep_status)
  filter_counts[[length(filter_counts) + 1]] <- count_filters(chunk$datasetKey, removed_by, chunk$datasetName)
  filtered_chunk <- chunk[is.na(removed_by)]

  # Write the filtered chunk to the output file with the correct encoding
  fwrite(filtered_chunk, output_file, sep = "\t", append = append, bom = TRUE)

  # Update variables for the next iteration
  skip <- skip + chunk_size
  append <- TRUE # Append mode for subsequent chunks
  chunk_number <- chunk_number + 1

  # Print progress
  cat("Processed chunk", chunk_number, "\n")

  # A chunk shorter than chunk_size is the last one (fread stops with an error when skip passes the end of the file)
  if (nrow(chunk) < chunk_size) break
}

cat("Processing complete. Filtered data saved to", output_file, "\n")
write_filter_counts(filter_counts, "harvest_filter_counts.csv")

#//////////////////////////// MERGE FILTERED GBIF DATA INTO PARQUET ////////////////////////////

# Install/load arrow package for parquet
if (!requireNamespace("arrow", quietly = TRUE)) {
  install.packages("arrow")
}
library(arrow)

# Read both filtered data files
cat("Merging filtered GBIF data into parquet...\n")
merged_gbif <- rbind(
  fread("filtered_data_east.txt", encoding = "UTF-8"),
  fread("filtered_data_west.txt", encoding = "UTF-8")
)

cat("Total rows after merging:", nrow(merged_gbif), "\n")
unplaced <- is.na(merged_gbif$phylumKey) | trimws(as.character(merged_gbif$phylumKey)) == ""
cat("Records without a phylum at GBIF:", sum(unplaced), "in", length(unique(merged_gbif$datasetKey[unplaced])), "datasets\n")
if (!any(unplaced)) stop("No record without a phylum: the request for names that GBIF cannot place did not work (see taxon_predicate)")
check_harvest_size(nrow(merged_gbif), PREVIOUS_FILTERED_RECORDS, "the downloads (checklist, predicates, occurrenceStatus)")

# Save as parquet file
merged_parquet_path <- "merged_GBIF.parquet"
write_parquet(blank_to_na(merged_gbif), merged_parquet_path)
cat("Saved merged GBIF data to:", merged_parquet_path, "\n")

#//////////////////////////// DATASET METADATA FROM THE EML FILES ////////////////////////////

# Moved to GBIF/gbif_dataset_metadata.R on 2026-12-14 (the old code here joined every <title>/<citation>/<url> of the
# EML, e.g. project titles onto dataset titles): writes east_data_metadata.parquet, west_data_metadata.parquet and
# datasets_GBIF.parquet. It finds the repository root itself and works in GBIF/.
source(file.path(root, "GBIF", "gbif_dataset_metadata.R"))

# nolint end
