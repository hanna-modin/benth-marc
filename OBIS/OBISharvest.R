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
aphia_ids <- c(882, 51, 1065, 1806, 1267, 558, 146142, 1821, 1803, 799, 152391, 1276, 793, 1818, 101060, 101063, 101061, 1789, 1271, 2078) # Sipuncula is not recognized as phylum according to WoRMS; 2078 = Gastrotricha (added 2026-12-12, user) # nolint

# Define a WKT string for the geographic area (example: a bounding box)
west_wkt <- "POLYGON ((0 61.994641, 0 90, -2 90, -4 90, -6 90, -8 90, -10 90, -12 90, -14 90, -16 90, -18 90, -20 90, -22 90, -24 90, -26 90, -28 90,
-30 90, -32 90, -34 90, -36 90, -38 90, -40 90, -42 90, -44 90, -46 90, -48 90, -50 90, -52 90, -54 90, -56 90, -58 90, -60 90, -62 90, -64 90, -66 90,
-68 90, -70 90, -72 90, -74 90, -76 90, -78 90, -80 90, -82 90, -84 90, -86 90, -88 90, -90 90, -92 90, -94 90, -96 90, -98 90, -100 90, -102 90,
-104 90, -106 90, -108 90, -110 90, -112 90, -114 90, -116 90, -118 90, -120 90, -122 90, -124 90, -126 90, -128 90, -130 90, -132 90, -134 90, -136 90,
-138 90, -140 90, -142 90, -144 90, -146 90, -148 90, -150 90, -152 90, -154 90, -156 90, -158 90, -160 90, -162 90, -164 90, -166 90, -168 90, -170 90,
-172 90, -174 90, -176 90, -178 90, -180 90, -180 88, -180 86, -180 84, -180 82, -180 80, -180 78, -180 76, -180 75.982481, -180 74, -180 72, -180 70,
-180 68, -180 66, -180 64, -180 62, -180 61.512214, -180 60, -180 58, -180 56, -180 54, -180 52.347289, -180 52, -180 50.67979, -179.96105 50.674588,
-169.952014 51.802685, -168.838924 52.087643, -168.029445 52.268591, -164.959166 53.1774, -164.898843 54.593373, -163.568016 54.829976, -163.24978 54.935708,
-163.143642 55.150609, -162.770067 55.12774, -162.600778 55.307255, -162.1794 55.296739, -161.678102 55.788453, -160.921312 55.658582, -160.148974 55.756746,
-159.407112 56.240077, -157.202273 57.276168, -155.888522 58.964131, -157.474944 59.770135, -161.68552 61.272819, -165.400542 61.557595, -164.977644 61.683236,
-164.638645 61.781014, -164.287733 61.882576, -163.913226 61.991054, -163.492447 62.113382, -163.081751 62.232798, -162.738815 62.332847, -162.395042 62.433219,
-162.004633 62.547541, -161.543909 62.682558, -161.185821 62.787616, -160.861743 62.882928, -160.502054 62.988788, -160.153129 63.091613, -159.791692 63.198256,
-159.080496 67.026126, -159.376786 67.266077, -159.65091 67.47865, -159.908614 67.670624, -160.201454 67.880379, -160.476276 68.06975, -160.759715 68.257766,
-161.002267 68.413456, -161.220959 68.549608, -161.495748 68.715676, -161.688437 68.853733, -161.491138 68.994087, -161.179869 69.151354, -160.898207 69.290348,
-160.593558 69.437141, -160.228164 69.608702, -159.930253 69.745024, -159.550649 69.914212, -159.084642 70.115485, -158.667203 70.28995, -158.240542 70.462827,
-157.846514 70.617855, -157.423254 70.779541, -157.034965 70.923769, -156.730786 71.068211, -156.352375 70.253136, -152.369081 69.875417, -134.69721 67.925924,
-120.101744 67.863385, -108.175521 65.962914, -95.039794 66.423809, -93.03769 67.64804, -92.534247 69.231898, -91.395099 68.008415, -88.380083 66.870769,
-91.473991 66.573067, -95.641992 64.056734, -96.800298 60.70246, -95.730458 57.493299, -93.327994 55.690458, -89.446864 55.006042, -83.836114 54.30698,
-82.851963 51.813568, -81.200646 49.999249, -79.197428 49.939233, -76.973455 51.822458, -77.359952 54.366693, -74.77362 56.732856, -75.284243 59.224872,
-75.072234 60.610768, -73.553609 61.045604, -71.550018 59.921136, -70.854167 57.9677, -69.547398 56.984598, -67.228199 57.301603, -64.90562 58.190482,
-62.021602 54.284094, -60.221983 52.702486, -58.213377 52.792035, -56.7054 52.014577, -56.485763 50.963429, -56.73811 50.586289, -57.163053 49.998122,
-56.86223 49.992144, -56.553984 49.989113, -56.137873 49.985735, -55.814247 49.983556, -55.547132 49.982201, -55.228656 49.981075, -54.889638 49.980326,
-54.612261 49.980119, -54.211606 49.980633, -53.831492 49.981602, -53.53356 49.982892, -53.173978 49.985136, -52.783558 49.988097, -52.454768 49.991209,
-52.023208 49.996169, -51.632714 50.001234, -51.344961 50.005467, -51.067469 50.009976, -50.738564 50.015784, -50.409626 50.022066, -50.111498 50.02821,
-49.844187 50.034068, -49.504876 50.042099, -49.134662 50.051319, -49.080201 50.821326, -52.418312 54.754985, -58.276474 57.062763, -60.094424 59.997135,
-59.209242 62.976142, -55.451575 63.014324, -46.926847 59.035062, -46.477605 59.024007, -46.123921 59.016964, -45.6842 59.009963, -45.22536 59.004663,
-44.747393 59.001504, -44.335037 59.000441, -42.003248 59.003398, -40.003339 61.980587, -32.140874 64.99706, -30.076513 64.776802, -28.311778 64.553528,
-24.718372 63.106064, -18.565419 62.917752, -13.599474 63.887805, -10.442916 62.02619, -12.782258 60.006604, -12.238717 59.99869, -11.845003 59.99698,
-11.451289 59.995728, -11.057573 59.994935, -10.590034 59.994659, -10.122495 59.994889, -9.728779 59.995643, -9.335064 59.996856, -8.941351 59.998527,
-8.54764 60.000657, -8.153931 60.003245, -7.760226 60.006292, -7.366525 60.009797, -3.75564 62.006725, -3.110429 62.003576, -2.460795 62.000845,
-1.81116 61.998566, -1.161523 61.99674, -0.511885 61.995367, 0 61.994641))"

east_wkt <- "POLYGON ((0 61.994641, 0.137754 61.994446, 0.787393 61.993977, 1.315226 61.993826, 1.843057 61.99418, 2.492697 61.994899, 3.142335 61.996071,
3.791972 61.997694, 4.441609 61.999771, 5.091243 62.0023, 5.731005 62.005209, 7.405854 62.081979, 8.273698 62.200394, 11.057224 63.169396, 12.112365 63.754348,
13.506069 65.507623, 15.246571 66.519988, 14.648717 67.118063, 15.551459 67.048202, 16.55603 67.167799, 18.175375 67.649737, 20.536666 68.753852,
25.288968 69.074687, 28.660871 68.936223, 31.054727 67.007113, 32.316293 65.758155, 34.770418 64.028925, 37.568076 63.213859, 39.681152 63.727947,
42.580482 65.018233, 47.472999 66.542494, 48.698876 67.098502, 51.609338 68.148663, 55.322244 67.906166, 58.833481 67.885074, 60.41716 68.134069,
61.890697 68.81782, 61.01232 69.580582, 69.775921 65.744677, 73.13084 65.646135, 78.839157 67.232023, 84.944616 69.470737, 84.184315 72.740616,
88.185841 73.531249, 90.147705 74.583191, 96.849124 75.483119, 101.702217 76.079777, 106.626389 76.081725, 110.116876 76.100797, 111.12325 75.598432,
103.510197 72.39661, 104.398459 72.119954, 109.678983 72.84639, 119.515071 72.419953, 125.822842 72.553281, 126.988556 71.180798, 131.022777 70.229729,
133.325039 70.745943, 138.688407 70.904763, 142.034138 71.839735, 145.326817 71.395, 147.808947 71.968781, 147.700587 71.493552, 150.758596 70.171393,
155.719068 70.151475, 158.323452 69.20735, 162.819486 68.802602, 169.792552 68.380908, 173.529123 68.958453, 174.863202 69.586359, 174.873564 69.397824,
174.867726 69.240087, 174.861868 69.082347, 174.854791 68.893055, 174.846504 68.67221, 174.838158 68.45136, 174.829775 68.230505, 174.821337 68.009644,
174.736931 67.736862, 174.565234 67.486779, 174.410405 67.264079, 174.291955 67.095602, 174.157995 66.907167, 174.027981 66.725675, 173.906456 66.557868,
173.784232 66.390248, 173.665944 66.22955, 173.552004 66.075714, 173.432192 65.915408, 173.291631 65.728618, 173.129619 65.515505, 172.961482 65.296082,
172.853839 65.156648, 172.762647 65.024664, 172.998173 64.897215, 173.447693 64.779395, 173.871985 64.664861, 174.231825 64.565034, 174.647203 64.446706,
175.077223 64.320622, 175.521138 64.186509, 175.902491 64.068039, 176.335546 63.929614, 176.781378 63.782864, 177.128052 63.670087, 177.431157 63.568482,
177.731312 63.456803, 177.992977 63.350076, 178.246933 63.235932, 178.509264 63.106894, 178.782144 62.957059, 179.011509 62.779359, 177.012759 63.050907,
174.167599 62.513234, 170.781957 61.301201, 165.189673 60.947967, 162.795927 60.074878, 161.013955 58.719416, 161.192747 57.689218, 161.479761 57.160793,
160.608904 56.057755, 158.715741 54.170332, 157.577673 52.528928, 156.905193 51.213675, 159.020524 50.258921, 163.985956 54.92459, 171.394709 52.161094,
172.420861 51.692091, 180 50.67979, 180 52, 180 52.347289, 180 54, 180 56, 180 58, 180 60, 180 61.512214, 180 62, 180 64, 180 66, 180 68, 180 70, 180 72,
180 74, 180 75.982481, 180 76, 180 78, 180 80, 180 82, 180 84, 180 86, 180 88, 180 90, 178 90, 176 90, 174 90, 172 90, 170 90, 168 90, 166 90, 164 90,
162 90, 160 90, 158 90, 156 90, 154 90, 152 90, 150 90, 148 90, 146 90, 144 90, 142 90, 140 90, 138 90, 136 90, 134 90, 132 90, 130 90, 128 90, 126 90,
124 90, 122 90, 120 90, 118 90, 116 90, 114 90, 112 90, 110 90, 108 90, 106 90, 104 90, 102 90, 100 90, 98 90, 96 90, 94 90, 92 90, 90 90, 88 90, 86 90,
84 90, 82 90, 80 90, 78 90, 76 90, 74 90, 72 90, 70 90, 68 90, 66 90, 64 90, 62 90, 60 90, 58 90, 56 90, 54 90, 52 90, 50 90, 48 90, 46 90, 44 90, 42 90,
40 90, 38 90, 36 90, 34 90, 32 90, 30 90, 28 90, 26 90, 24 90, 22 90, 20 90, 18 90, 16 90, 14 90, 12 90, 10 90, 8 90, 6 90, 4 90, 2 90, 0 90, 0 61.994641))"


# ---------------------- Download west ---------------------

# Download datasets for west wkt
dataset_west <- dataset(
  taxonid = aphia_ids,
  geometry = west_wkt,
)

# Save the west dataset as JSON so nested metadata is preserved.
write_json(dataset_west, "dataset_west.json", pretty = TRUE, auto_unbox = TRUE)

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
write_json(dataset_east, "dataset_east.json", pretty = TRUE, auto_unbox = TRUE)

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

# ------------------- Filter west based on taxa ------------------------------

# Step 1: Load the OBIS dataset
obis_data_west <- read_parquet("occurrences_west.parquet")
# Step 2: Count the number of records before filtering
records_before_west <- nrow(obis_data_west)
cat("Number of records before filtering:", records_before_west, "\n")
# Step 3: Apply filters to exclude the specified taxa
filtered_obis_data_west <- obis_data_west[!obis_excluded(obis_data_west, harvest_rules, harvest_exceptions), ]
# Step 4: Count the number of records after filtering
records_after_west <- nrow(filtered_obis_data_west)
cat("Number of records after filtering:", records_after_west, "\n")
# Step 5: Save the filtered dataset
write_parquet(filtered_obis_data_west, "filtered_occurrences_west.parquet")

# ------------------- Filter east based on taxa ------------------------------ 

# Step 1: Load the OBIS dataset
obis_data_east <- read_parquet("occurrences_east.parquet")
# Step 2: Count the number of records before filtering
records_before_east <- nrow(obis_data_east)
cat("Number of records before filtering:", records_before_east, "\n")
# Step 3: Apply filters to exclude the specified taxa
filtered_obis_data_east <- obis_data_east[!obis_excluded(obis_data_east, harvest_rules, harvest_exceptions), ]
# Step 4: Count the number of records after filtering
records_after_east <- nrow(filtered_obis_data_east)
cat("Number of records after filtering:", records_after_east, "\n")
# Step 5: Save the filtered dataset
write_parquet(filtered_obis_data_east, "filtered_occurrences_east.parquet")


# ---------------- Check columns and merge to one parquet file ------------------------------

# Load the datasets
occurrences_west <- read_parquet("filtered_occurrences_west.parquet")
occurrences_east <- read_parquet("filtered_occurrences_east.parquet")
# Check the columns in each dataset
cat("Columns in filtered_occurrences_west:\n")
print(colnames(occurrences_west))
cat("\nColumns in filtered_occurrences_east:\n")
print(colnames(occurrences_east))
# Get all unique column names from both datasets
all_columns <- union(colnames(occurrences_west), colnames(occurrences_east))
# Add missing columns to each dataset
occurrences_west[setdiff(all_columns, colnames(occurrences_west))] <- NA
occurrences_east[setdiff(all_columns, colnames(occurrences_east))] <- NA
# Merge the datasets
merged_data <- rbind(occurrences_west, occurrences_east)
# Remove duplicates based on the 'id' column
merged_data <- merged_data %>%
  distinct(id, .keep_all = TRUE)
# Save the merged dataset to a Parquet file
write_parquet(blank_to_na(merged_data), "merged_OBIS.parquet")
cat("Merged dataset saved to 'merged_OBIS.parquet' with unique entries in the 'id' column.\n")

# -------------------- Data quality filters -------------------------

# Apply filtering steps using dplyr
filtered_merged <- merged_data %>%
  filter(
    (!basisOfRecord %in% c("FOSSIL_SPECIMEN") | is.na(basisOfRecord)) &
      (!preparations %in% c("FOSSIL") | is.na(preparations)) &
      (coordinatePrecision < 0.01 | is.na(coordinatePrecision)) &
      (coordinateUncertaintyInMeters < 10000 | is.na(coordinateUncertaintyInMeters)) &
      (!coordinateUncertaintyInMeters %in% c(301, 3036, 999, 9999) | is.na(coordinateUncertaintyInMeters))
  )
# Save the filtered data with UTF-8 encoding
write_parquet(blank_to_na(filtered_merged), "merged_OBIS.parquet")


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
