library(worrms)
library(readr)
library(writexl)
library(readxl)

# Paths are relative to the repository root, which is found from the working directory (run e.g.
# `Rscript Validate_nomenclature/validate_nomenclature.r` from the root, or open the script with the working directory anywhere inside the repo).
root <- normalizePath(getwd(), winslash = "/")
while (!file.exists(file.path(root, "run_pipeline.py")) && dirname(root) != root) root <- dirname(root)
if (!file.exists(file.path(root, "run_pipeline.py"))) stop("Run this script from inside the arctic-benthic-biodiversity repository")
setwd(file.path(root, "Validate_nomenclature"))

# Input: the AphiaIDs of the merged data (All_data/unique_aphiaIDs.csv, written by All_data/merge_all.ipynb). Only IDs
# that are not yet in validated_nomenclature_manual.xlsx (the curator's file, read by Filters/filters.ipynb) are looked
# up in WoRMS and written to validated_nomenclature_new.xlsx. taxa_decisions.py add-taxa (run by run_pipeline.py right after
# this script, since 2026-12-17) appends them to validated_nomenclature_manual.xlsx, where the curator decides them (column
# decision = keep / remove; flagged / flaggedComment). (Until 2026-12-11 the input was a hand-made update_aphiaID.csv.)
#
# REFRESH MODE (added 2026-12-12, user: standardize all names against WoRMS at the same time after a new harvest):
# `Rscript Validate_nomenclature/validate_nomenclature.r --refresh` looks up EVERY AphiaID of the input again (not only
# the new ones) and writes validated_nomenclature_refresh.csv (one row per id, column `retrieved`). It changes nothing
# else: the manual file stays as it is, and validated_nomenclature_new.xlsx is not written. Then
# Functional_groups/functional_groups.r --refresh and Validate_nomenclature/worms_refresh_review.py build the review
# file (worms_refresh_review.xlsx). The refresh has its own cache (validated_nomenclature_refresh_cache.rds), so an
# interrupted run resumes; it is started afresh when older than REFRESH_MAX_AGE_DAYS. Environment variables for
# tests: WORMS_REFRESH_IDS (input csv with column aphiaID), WORMS_REFRESH_DIR (output folder).
refresh <- "--refresh" %in% commandArgs(trailingOnly = TRUE)
REFRESH_MAX_AGE_DAYS <- 7
input_csv <- if (refresh && nzchar(Sys.getenv("WORMS_REFRESH_IDS"))) Sys.getenv("WORMS_REFRESH_IDS") else
	file.path(root, "All_data", "unique_aphiaIDs.csv")
out_dir <- if (refresh && nzchar(Sys.getenv("WORMS_REFRESH_DIR"))) Sys.getenv("WORMS_REFRESH_DIR") else "."
df <- read_csv(input_csv, show_col_types = FALSE)

ids <- unique(df$aphiaID)
ids <- as.integer(ids)
ids <- ids[!is.na(ids)]
manual_file <- "validated_nomenclature_manual.xlsx"
if (!refresh) {
	if (file.exists(manual_file)) {
		known <- suppressWarnings(as.integer(read_excel(manual_file)$AphiaID))
		ids <- setdiff(ids, known)
	}
	message(length(ids), " AphiaIDs are not yet in ", manual_file)
	# the files of an earlier run go first: taxa_decisions.py add-taxa reads validated_nomenclature_new.xlsx whenever it
	# exists, so an old one would look like this run's result (2026-12-21)
	old_new <- c("validated_nomenclature_new.xlsx", "validated_nomenclature_new.csv")
	invisible(file.remove(old_new[file.exists(old_new)]))
	if (length(ids) == 0) {
		message("Nothing to look up; validated_nomenclature_new.xlsx not written")
		quit(save = "no")
	}
} else {
	message("REFRESH: looking up all ", length(ids), " AphiaIDs of ", input_csv, " in WoRMS")
}

# batching + caching parameters
chunk_size <- 50L
cache_file <- if (refresh) file.path(out_dir, "validated_nomenclature_refresh_cache.rds") else "validated_nomenclature_cache.rds"
output_csv <- if (refresh) file.path(out_dir, "validated_nomenclature_refresh.csv") else "validated_nomenclature_new.csv"
if (refresh) {
	started_file <- sub("\\.rds$", "_started.txt", cache_file)
	if (file.exists(started_file) && Sys.Date() - as.Date(readLines(started_file, n = 1)) > REFRESH_MAX_AGE_DAYS) {
		message("Refresh cache older than ", REFRESH_MAX_AGE_DAYS, " days: starting afresh")
		file.remove(cache_file, started_file)
	}
	if (!file.exists(started_file)) {
		if (file.exists(cache_file)) file.remove(cache_file)
		writeLines(as.character(Sys.Date()), started_file)
	}
}

# load existing cache (a named list saved as RDS) into an environment
# (ids without an answer are not kept in the cache, so they are asked again)
cache_env <- list2env(if (file.exists(cache_file)) Filter(Negate(is.null), readRDS(cache_file)) else list(), parent = emptyenv())

ids_to_process <- ids[!vapply(as.character(ids), exists, logical(1), envir = cache_env)]
if (length(ids_to_process) == 0) {
	message("All IDs already cached; writing output from cache")
} else {
	chunks <- split(ids_to_process, ceiling(seq_along(ids_to_process) / chunk_size))
	for (ch in chunks) {
		# call the batch endpoint (max 50 IDs)
		res <- tryCatch(wm_record(id = as.integer(ch)), error = function(e) { message("Batch request failed: ", e$message); NULL })
		if (!is.null(res) && nrow(res) > 0) {
			# wm_record returns a data.frame-like object; assign each row into cache
			for (i in seq_len(nrow(res))) {
				row <- res[i, , drop = FALSE]
				key <- as.character(row$AphiaID)
				# convert row to a list for storage
				assign(key, as.list(row), envir = cache_env)
			}
			# persist cache after each successful chunk
			tryCatch(saveRDS(as.list(cache_env), cache_file), error = function(e) message("Failed saving cache: ", e$message))
		} else {
			# fallback: try per-id to maximize chance of partial success
			for (id in ch) {
				if (!exists(as.character(id), envir = cache_env, inherits = FALSE)) {
					rec <- tryCatch(wm_record(id = as.integer(id)), error = function(e) NULL)
					if (!is.null(rec) && nrow(rec) > 0) {
						assign(as.character(id), as.list(rec[1, , drop = FALSE]), envir = cache_env)
						tryCatch(saveRDS(as.list(cache_env), cache_file), error = function(e) message("Failed saving cache: ", e$message))
					} else {
						message("No WoRMS record for AphiaID ", id)
					}
				}
			}
		}
		Sys.sleep(0.1)
	}
}

## build output data.frame from cache in the original ID order
# determine union of all fields returned by cached records
all_keys <- ls(envir = cache_env)
field_names <- unique(unlist(lapply(all_keys, function(k) {
	rec <- get(k, envir = cache_env)
	if (is.null(rec)) return(NULL)
	names(rec)
})))
field_names <- unique(c("AphiaID", field_names))

out_rows <- vector("list", length(ids))
for (i in seq_along(ids)) {
	key <- as.character(ids[[i]])
	# prepare NA-filled named vector
	row_vals <- setNames(rep(NA_character_, length(field_names)), field_names)
	row_vals["AphiaID"] <- key
	if (exists(key, envir = cache_env, inherits = FALSE)) {
		rec <- get(key, envir = cache_env, inherits = FALSE)
		if (!is.null(rec)) {
			for (fn in names(rec)) {
				val <- rec[[fn]]
				if (is.atomic(val) && length(val) > 0) {
					row_vals[fn] <- as.character(val[1])
				} else {
					row_vals[fn] <- NA_character_
				}
			}
		}
	}
	out_rows[[i]] <- as.data.frame(as.list(row_vals), stringsAsFactors = FALSE, check.names = FALSE)
}

results <- do.call(rbind, out_rows)
results$AphiaID <- suppressWarnings(as.integer(as.character(results$AphiaID)))
if (refresh) {
	results$retrieved <- readLines(started_file, n = 1)
	write.csv(results, output_csv, row.names = FALSE, fileEncoding = "UTF-8")
	message("REFRESH: wrote ", nrow(results), " rows to ", output_csv, " (", sum(is.na(results$status)),
		" ids without a WoRMS record). Next: Rscript Functional_groups/functional_groups.r --refresh")
	quit(save = "no")
}
write.csv(results, output_csv, row.names = FALSE)
message("Wrote ", nrow(results), " rows to ", output_csv)
results$flagged <- NA
results$flaggedComment <- NA_character_
# Same columns in the same order as the manual file, so the rows can be pasted into it as they are. Columns of the
# manual file missing here are added empty; columns not in the manual file go to the end (with a message).
if (file.exists(manual_file)) {
	manual_cols <- names(read_excel(manual_file, n_max = 0))
	for (col in setdiff(manual_cols, names(results))) results[[col]] <- NA
	extra_cols <- setdiff(names(results), manual_cols)
	if (length(extra_cols) > 0) message("Columns not in ", manual_file, " (put at the end): ", paste(extra_cols, collapse = ", "))
	results <- results[, c(manual_cols, extra_cols), drop = FALSE]
}
write_xlsx(results, "validated_nomenclature_new.xlsx")
message("Next: python Validate_nomenclature/taxa_decisions.py add-taxa (appends the rows to ", manual_file, ")")

# Extract the vali