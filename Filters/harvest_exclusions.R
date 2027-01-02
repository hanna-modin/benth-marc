# The taxa that both harvests leave out (since 2026-12-16; used by OBIS/OBISharvest.R and GBIF/GBIFharvest.R): the rules with
# harvest = x in Filters/taxon_removals_manual.xlsx, sheet `remove`. That sheet is the only list to edit: every rule in it
# is applied by Filters/filters.ipynb, and the marked ones are also left out at the harvest. Mark only LARGE groups: a taxon
# left out at the harvest comes back only with a new harvest.
read_harvest_exclusions <- function(root) {
  path <- file.path(root, "Filters", "taxon_removals_manual.xlsx")
  rules <- as.data.frame(readxl::read_excel(path, sheet = "remove", col_types = "text"))
  if (!"harvest" %in% names(rules)) stop(path, ": column `harvest` is missing in sheet remove")
  mark <- tolower(trimws(ifelse(is.na(rules$harvest), "", rules$harvest)))
  if (any(!mark %in% c("", "x"))) stop(path, ": column `harvest` may only hold x or nothing")
  rules <- data.frame(rank = trimws(rules$rank), name = trimws(rules$name))[mark == "x", ]
  if (nrow(rules) == 0) stop(path, ": no rule has harvest = x (birds, fish and insects would all be downloaded)")
  rules
}

# Sheet `exceptions`: taxa that a marked rule leaves alone (rule_rank, rule_name, rank, name), e.g. Arachnida except Halacaridae.
read_harvest_exceptions <- function(root, rules) {
  path <- file.path(root, "Filters", "taxon_removals_manual.xlsx")
  ex <- as.data.frame(readxl::read_excel(path, sheet = "exceptions", col_types = "text"))
  ex <- data.frame(lapply(ex[c("rule_rank", "rule_name", "rank", "name")], trimws))
  ex <- ex[rowSums(!is.na(ex)) > 0, ]
  if (anyNA(ex)) stop(path, ", sheet exceptions: rule_rank, rule_name, rank and name must all be filled")
  ex[paste(ex$rule_rank, ex$rule_name) %in% paste(rules$rank, rules$name), ]
}

# TRUE for the OBIS records of these taxa. OBIS uses the WoRMS classification, so the names are the names of the rules.
obis_excluded <- function(data, rules, exceptions) {
  columns <- c(class = "class", order = "order", family = "family", genus = "genus",
               acceptedScientificName = "scientificName", acceptedAphiaID = "aphiaID")
  unknown <- setdiff(c(rules$rank, exceptions$rank), names(columns))
  if (length(unknown) > 0) stop("Unknown rank in the rules: ", paste(unknown, collapse = ", "))
  out <- rep(FALSE, nrow(data))
  matches <- function(rank, name) {
    if (!columns[[rank]] %in% names(data)) stop("OBIS column missing: ", columns[[rank]])
    as.character(data[[columns[[rank]]]]) %in% name
  }
  for (i in seq_len(nrow(rules))) {
    hit <- matches(rules$rank[i], rules$name[i])
    for (j in which(exceptions$rule_rank == rules$rank[i] & exceptions$rule_name == rules$name[i]))
      hit <- hit & !matches(exceptions$rank[j], exceptions$name[j])
    out <- out | hit
  }
  out
}

# Coordinate precision (used by both harvests, 2026-12-17). coordinatePrecision is in degrees (Darwin Core): the limit is the
# same distance as the limit for coordinateUncertaintyInMeters (10 km; 1 degree = 111.32 km), i.e. 0.0898 degrees. Positions
# given to the nearest minute (0.01667) are kept; 0.1 degree and coarser are not. Before: 0.01 degrees, which was not intended
# (user), and in the OBIS harvest compared as TEXT ("1e-06" < "0.01" is FALSE), which dropped the most precise positions.
# Missing, or not a number (e.g. the text "NA"): kept, like a missing uncertainty.
MAX_UNCERTAINTY_M <- 10000
precise_enough <- function(precision) {
  degrees <- suppressWarnings(as.numeric(as.character(precision)))
  is.na(degrees) | degrees * 111320 < MAX_UNCERTAINTY_M
}

# Fossils (used by both harvests): basisOfRecord in GBIF's or Darwin Core's spelling (FOSSIL_SPECIMEN, FossilSpecimen), or the
# word "fossil" anywhere in preparations ("dry; fossil", "Fossil - 10", "trace fossil"). Whole word only: "microfossil slide"
# is a way of storing small specimens. Before 2026-12-27 only the exact texts FOSSIL_SPECIMEN and FOSSIL were found (user
# decision; SOURCE_ERRORS OG-87).
is_fossil <- function(basis, preparations) {
  grepl("^\\s*fossil[ _]?specimen\\s*$", as.character(basis), ignore.case = TRUE, perl = TRUE, useBytes = TRUE) |
    grepl("\\bfossils?\\b", as.character(preparations), ignore.case = TRUE, perl = TRUE, useBytes = TRUE)
}

# The filters of both harvests (one copy since 2026-12-17). Per record: the first filter that removes it, NA = kept.
# excluded: TRUE for the taxa left out; present: FALSE for absences (GBIF only).
harvest_filter <- function(data, excluded, present = TRUE) {
  uncertainty <- suppressWarnings(as.numeric(as.character(data$coordinateUncertaintyInMeters)))
  out <- rep(NA_character_, nrow(data))
  mark <- function(out, hit, why) replace(out, is.na(out) & hit, why)
  out <- mark(out, !present, "absence")
  out <- mark(out, excluded, "taxon left out")
  out <- mark(out, is_fossil(data$basisOfRecord, data$preparations), "fossil")
  out <- mark(out, !precise_enough(data$coordinatePrecision), "coordinatePrecision")
  # 301, 3036, 999 and 9999 m: placeholder values, not real uncertainties (GBIF's list of default values, https://data-blog.gbif.org/post/gbif-filtering-guide/)
  mark(out, uncertainty %in% c(301, 3036, 999, 9999) | (!is.na(uncertainty) & uncertainty >= MAX_UNCERTAINTY_M), "coordinateUncertainty")
}

# Records per dataset and filter; write_filter_counts() adds the parts up: one row per dataset. First the datasets that lost
# most records to the quality filters (not to the taxa left out or absences, which are expected). Look at it after every harvest.
count_filters <- function(dataset, removed_by, name) {
  data.table::data.table(datasetKey = as.character(dataset), datasetName = as.character(name),
                         result = ifelse(is.na(removed_by), "kept", removed_by))[
    , .(records = .N, datasetName = datasetName[!is.na(datasetName) & datasetName != ""][1]), by = .(datasetKey, result)]
}
write_filter_counts <- function(parts, path) {
  counts <- data.table::rbindlist(parts)
  names <- counts[!is.na(datasetName), .(datasetName = datasetName[1]), by = datasetKey]
  table <- data.table::dcast(counts, datasetKey ~ result, value.var = "records", fun.aggregate = sum)
  if (!"kept" %in% names(table)) table[, kept := 0L]
  filters <- setdiff(names(table), c("datasetKey", "kept"))
  table[, downloaded := rowSums(.SD), .SDcols = c("kept", filters)]
  table[, kept_percent := round(100 * kept / downloaded, 1)]
  table <- merge(names, table, by = "datasetKey", all.y = TRUE)
  data.table::setcolorder(table, c("datasetKey", "datasetName", "downloaded", "kept", "kept_percent"))
  quality <- setdiff(filters, c("taxon left out", "absence"))
  table[, lost_to_quality_filters := rowSums(.SD), .SDcols = quality]
  table <- table[order(-lost_to_quality_filters, kept - downloaded)]
  data.table::fwrite(table, path)
  cat("Records per dataset before and after the filters:", path, "\n")
  cat("Removed per filter:", paste(filters, vapply(filters, function(f) format(sum(table[[f]]), big.mark = ","), ""), collapse = "; "), "\n")
  gone <- table[kept == 0 & lost_to_quality_filters > 0, .(datasetKey, datasetName = substr(datasetName, 1, 60), downloaded, lost_to_quality_filters)]
  cat("Datasets with no record left, at least some lost to the quality filters:", nrow(gone), "\n")
  if (nrow(gone) > 0) print(utils::head(as.data.frame(gone), 15), row.names = FALSE)
  invisible(table)
}

# Stops when a harvest is much smaller than the previous one (a download that went wrong)
MIN_SHARE_OF_PREVIOUS <- 0.8
check_harvest_size <- function(records, previous, check) {
  cat("Previous harvest:", previous, "filtered records; now", records, "(update PREVIOUS_FILTERED_RECORDS once this harvest is accepted)\n")
  if (records < MIN_SHARE_OF_PREVIOUS * previous)
    stop("Only ", records, " filtered records, fewer than ", MIN_SHARE_OF_PREVIOUS, " x the previous harvest (", previous,
         "). Check ", check, " before going on. If the number is right, update PREVIOUS_FILTERED_RECORDS.")
}
