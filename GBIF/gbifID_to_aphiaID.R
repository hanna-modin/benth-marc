library(rgbif)
library(worrms)
library(arrow)
library(stats)

`%||%` <- function(x, y) {
	if (is.null(x) || length(x) == 0) y else x
}

resolve_aphiaid_from_taxonkey <- function(taxon_key) {
	if (is.na(taxon_key) || !nzchar(as.character(taxon_key))) {
		return(data.frame(
			taxonKey = taxon_key,
			taxon_name = NA_character_,
			AphiaID = NA_integer_,
			stringsAsFactors = FALSE
		))
	}

	taxon <- try(rgbif::name_usage(key = as.integer(taxon_key)), silent = TRUE)
	if (inherits(taxon, "try-error")) {
		return(data.frame(
			taxonKey = taxon_key,
			taxon_name = NA_character_,
			AphiaID = NA_integer_,
			stringsAsFactors = FALSE
		))
	}

	taxon_name <- taxon$data$canonicalName[1] %||% NA_character_
	if (is.na(taxon_name) || !nzchar(taxon_name)) {
		taxon_name <- taxon$data$scientificName[1] %||% NA_character_
	}

	if (is.na(taxon_name) || !nzchar(taxon_name)) {
		return(data.frame(
			taxonKey = taxon_key,
			taxon_name = NA_character_,
			AphiaID = NA_integer_,
			stringsAsFactors = FALSE
		))
	}

	# Exact name search only (fuzzy = FALSE). WoRMS often lists an unaccepted HOMONYM first (e.g. Spio Brady &
	# Robertson 1876 = Delavalia, a copepod, before Spio Fabricius 1785, a polychaete; Alcyonium = Botryllus before
	# Alcyonium Linnaeus): taking the first record gave unrelated taxa (fixed 2026-12-12). Choose, in this order:
	# 1) accepted record in the same phylum as GBIF's classification, 2) any record in that phylum (its valid
	# AphiaID), 3) an accepted record, 4) the first record.
	worms_match <- try(worrms::wm_records_name(taxon_name, fuzzy = FALSE, marine_only = FALSE), silent = TRUE)
	if (inherits(worms_match, "try-error") || nrow(worms_match) == 0) {
		return(data.frame(
			taxonKey = taxon_key,
			taxon_name = taxon_name,
			AphiaID = NA_integer_,
			stringsAsFactors = FALSE
		))
	}
	gbif_phylum <- tolower(taxon$data$phylum[1] %||% NA_character_)
	same_phylum <- !is.na(gbif_phylum) & tolower(worms_match$phylum %||% NA_character_) %in% gbif_phylum
	same_phylum[is.na(same_phylum)] <- FALSE
	accepted <- worms_match$status %in% "accepted"
	pick <- c(which(accepted & same_phylum), which(same_phylum), which(accepted), 1L)[1]
	aphia_id <- worms_match$valid_AphiaID[pick]
	if (is.na(aphia_id) || !nzchar(as.character(aphia_id))) {
		aphia_id <- worms_match$AphiaID[pick]
	}

	if (is.na(aphia_id) || !nzchar(as.character(aphia_id))) {
		aphia_id <- NA_integer_
	}

	data.frame(
		taxonKey = taxon_key,
		taxon_name = taxon_name,
		AphiaID = as.integer(aphia_id),
		stringsAsFactors = FALSE
	)
}

resolve_aphiaid_column <- function(input_csv, taxon_key_column = "taxonKey", output_csv = NULL) {
	df <- read.csv(input_csv, stringsAsFactors = FALSE)
	if (!taxon_key_column %in% names(df)) {
		stop(paste0("Column not found: ", taxon_key_column))
	}

	results <- do.call(rbind, lapply(df[[taxon_key_column]], resolve_aphiaid_from_taxonkey))
	df$taxon_name <- results$taxon_name
	df$AphiaID <- results$AphiaID

	if (is.null(output_csv)) {
		output_csv <- sub("\\.csv$", "_aphia.csv", input_csv, ignore.case = TRUE)
	}

	write.csv(df, output_csv, row.names = FALSE)
	message("Wrote: ", output_csv)
	return(df)
}

# Example:
# resolve_aphiaid_column("your_file.csv", taxon_key_column = "taxonKey")

resolve_aphiaid_parquet <- function(parquet_path = "GBIF/gbif_final.parquet",
								taxon_key_col = "acceptedTaxonKey",
																		aphia_col = "aphiaID",
																		output_path = NULL) {
	if (!file.exists(parquet_path)) {
		stop(paste0("Parquet file not found: ", parquet_path))
	}

	df <- arrow::read_parquet(parquet_path)
	if (!taxon_key_col %in% names(df)) {
		stop(paste0("Column not found: ", taxon_key_col))
	}

	unique_keys <- unique(df[[taxon_key_col]])
	unique_keys <- unique_keys[!is.na(unique_keys)]
	if (length(unique_keys) == 0) {
		message("No non-missing taxon keys found in column: ", taxon_key_col)
		if (is.null(output_path)) output_path <- parquet_path
		arrow::write_parquet(df, output_path)
		return(list(df = df, empty_count = sum(is.na(df[[aphia_col]]))))
	}

	# Cache of earlier successful look-ups (taxonKey -> AphiaID, in git; added 2026-12-11 so that a rerun with new data
	# only looks up new keys; keys without an AphiaID are not cached, so they are tried again, e.g. after a network
	# error). Delete the file to look everything up again (e.g. after a GBIF backbone or WoRMS update).
	cache_path <- "GBIF/gbif_aphiaid_cache.csv"
	cache <- if (file.exists(cache_path)) utils::read.csv(cache_path, stringsAsFactors = FALSE) else
		data.frame(taxonKey = character(0), AphiaID = integer(0), retrieved = character(0))
	cache$taxonKey <- as.character(cache$taxonKey)
	todo <- setdiff(as.character(unique_keys), cache$taxonKey)
	message(length(unique_keys) - length(todo), " taxon keys from ", cache_path, "; ", length(todo), " to look up")

	# Resolve AphiaIDs for the new taxon keys (with simple progress logging)
	n_keys <- length(todo)
	results_list <- vector("list", n_keys)
	start_time <- Sys.time()
	for (i in seq_along(todo)) {
		k <- todo[[i]]
		if (i == 1 || i %% 50 == 0 || i == n_keys) {
			message(sprintf("Resolving %d/%d (taxonKey=%s)", i, n_keys, k))
		}
		res <- resolve_aphiaid_from_taxonkey(k)
		results_list[[i]] <- data.frame(taxonKey = k, AphiaID = res$AphiaID, retrieved = as.character(Sys.Date()),
		                                stringsAsFactors = FALSE)
		if (i %% 200 == 0 || i == n_keys) {  # save progress (successful look-ups only)
			done <- do.call(rbind, results_list[seq_len(i)])
			utils::write.csv(rbind(cache, done[!is.na(done$AphiaID), ]), cache_path, row.names = FALSE)
		}
	}
	elapsed <- as.numeric(difftime(Sys.time(), start_time, units = "secs"))
	message(sprintf("Resolved %d new keys in %.1f seconds", n_keys, elapsed))
	looked_up <- if (n_keys > 0) do.call(rbind, results_list) else cache[0, ]
	mapping <- rbind(cache, looked_up)
	mapping <- mapping[mapping$taxonKey %in% as.character(unique_keys), c("taxonKey", "AphiaID")]
	# Ensure unique mapping
	mapping <- mapping[!duplicated(mapping$taxonKey), , drop = FALSE]

	# Create a named vector for fast lookup
	map_vec <- setNames(mapping$AphiaID, as.character(mapping$taxonKey))

	# Assign aphia column (preserve existing columns and order)
	df[[aphia_col]] <- as.integer(map_vec[as.character(df[[taxon_key_col]])])

	if (is.null(output_path)) output_path <- parquet_path
	arrow::write_parquet(df, output_path)

	empty_count <- sum(is.na(df[[aphia_col]]))
	message("Wrote: ", output_path)
	message("Empty/NA rows in ", aphia_col, ": ", empty_count)

	invisible(list(df = df, empty_count = empty_count))
}

if (sys.nframe() == 0) {
	args <- commandArgs(trailingOnly = TRUE)
	parquet_path <- if (length(args) >= 1 && nzchar(args[1])) args[1] else "GBIF/gbif_final.parquet"
	message("Running AphiaID update for: ", parquet_path)
	result <- resolve_aphiaid_parquet(parquet_path)
	cat("EMPTY_COUNT:", result$empty_count, "\n")
}


