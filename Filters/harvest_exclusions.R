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
