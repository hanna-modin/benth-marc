#https://github.com/tomjwebb/WoRMS-functional-groups

# Paths are relative to the repository root, which is found from the working directory (run e.g.
# `Rscript Functional_groups/functional_groups.r` from the root, or open the script with the working directory anywhere inside the repo).
root <- normalizePath(getwd(), winslash = "/")
while (!file.exists(file.path(root, "run_pipeline.py")) && dirname(root) != root) root <- dirname(root)
if (!file.exists(file.path(root, "run_pipeline.py"))) stop("Run this script from inside the arctic-benthic-biodiversity repository")
setwd(file.path(root, "Functional_groups"))

library(worrms)
library(readxl)
library(readr)
library(writexl)
library(tidyverse)

# Parasitism (added 2026-12-13, user): WoRMS attribute "Ecological interactions" with a value containing "parasitic"
# (e.g. "symbiotic > parasitic > ectoparasitic"), from the same wm_attr_data_ call (no extra query). One text per taxon:
# kind (last part of the value) + where it is stated ("this taxon" or "inherited from <AphiaID>"), "; "-joined; hosts
# are not listed (user). NA = WoRMS states no parasitism (attributes are incomplete: NA does not mean free-living).
parasitic_summary <- function(attr_dat, AphiaID) {
	if (is.null(attr_dat) || nrow(attr_dat) == 0 || !all(c("measurementType", "measurementValue") %in% names(attr_dat))) {
		return(NA_character_)
	}
	ei <- attr_dat %>%
		filter(measurementType == "Ecological interactions", grepl("parasit", measurementValue, ignore.case = TRUE))
	if (nrow(ei) == 0) return(NA_character_)
	from <- if ("AphiaID_Inherited" %in% names(ei)) suppressWarnings(as.numeric(ei$AphiaID_Inherited)) else rep(NA_real_, nrow(ei))
	where <- ifelse(is.na(from) | from == as.numeric(AphiaID), "this taxon", paste("inherited from", from))
	kind <- trimws(sub(".*>", "", ei$measurementValue))
	paste(sort(unique(paste0(kind, " (", where, ")"))), collapse = "; ")
}

get_worms_fgrp <- function(AphiaID, max_retries = 3, base_wait = 0.5) {
	for (attempt in 1:max_retries) {
		tryCatch(
			{
				attr_dat <- worrms::wm_attr_data_(id = AphiaID, include_inherited = TRUE)
				parasitic <- parasitic_summary(attr_dat, AphiaID)
				
				if (nrow(attr_dat) == 0) {
					return(tibble(
						AphiaID = AphiaID,
						stage = NA_character_,
						functional_group_raw = NA_character_,
						functional_group_normalized = NA_character_,
						inherited = NA,
						inherited_from_AphiaID = NA_character_,
						note = "No attribute data found",
						parasitic = NA_character_
					))
				}

				fg_dat <- attr_dat %>%
					filter(measurementType == "Functional group")

				if (nrow(fg_dat) == 0) {
					return(tibble(
						AphiaID = AphiaID,
						stage = NA_character_,
						functional_group_raw = NA_character_,
						functional_group_normalized = NA_character_,
						inherited = NA,
						inherited_from_AphiaID = NA_character_,
						note = "No functional group found",
						parasitic = parasitic
					))
				}

				stage_vals <- purrr::map_chr(fg_dat$children, function(ch) {
					if (is.null(ch) || nrow(ch) == 0 || !"measurementType" %in% names(ch)) {
						return("adult")
					}

					life_stage <- ch %>%
						filter(measurementType == "Life stage") %>%
						pull(measurementValue)

					if (length(life_stage) == 0 || is.na(life_stage[[1]])) "adult" else life_stage[[1]]
				})

				out <- tibble(
					AphiaID = as.numeric(fg_dat$AphiaID),
					AphiaID_Inherited = as.numeric(fg_dat$AphiaID_Inherited),
					stage = stage_vals,
					fun_grp = fg_dat$measurementValue
				) %>%
					distinct()

				out <- out %>%
					mutate(
						functional_group_raw = fun_grp,
						functional_group_normalized = case_when(
						str_detect(fun_grp, ">") ~ tolower(word(fun_grp, -1)),
						fun_grp == "Pisces" ~ "fish",
						fun_grp == "Algae > Macroalgae" ~ "macroalgae",
						TRUE ~ tolower(fun_grp)
					)
					) %>%
						select(AphiaID, AphiaID_Inherited, stage, functional_group_raw, functional_group_normalized)

					return(out %>%
						group_by(AphiaID, stage) %>%
						summarise(
							functional_group_raw = paste(sort(unique(functional_group_raw)), collapse = "; "),
							functional_group_normalized = paste(sort(unique(functional_group_normalized)), collapse = "; "),
							inherited = any(AphiaID_Inherited != AphiaID, na.rm = TRUE),
							inherited_from_AphiaID = paste(sort(unique(AphiaID_Inherited[!is.na(AphiaID_Inherited)])), collapse = "; "),
							note = case_when(
								inherited ~ "At least one functional group for this life stage is inherited from a higher taxon",
								TRUE ~ "Functional group for this life stage is directly associated with the queried AphiaID"
							),
							.groups = "drop"
						) %>%
						mutate(parasitic = parasitic))
			},
			error = function(e) {
				err_msg <- as.character(e)
				if (grepl("429|Too Many Requests", err_msg)) {
					wait_time <- base_wait * (2 ^ (attempt - 1))
					message("Rate limited (429) on AphiaID ", AphiaID, ". Retry ", attempt, " after ", round(wait_time, 1), "s")
					Sys.sleep(wait_time)
					if (attempt < max_retries) {
						return(get_worms_fgrp(AphiaID = AphiaID, max_retries = 1, base_wait = wait_time * 2))
					}
				}
				# Return empty result on error
				return(tibble(
					AphiaID = AphiaID,
					stage = NA_character_,
					functional_group_raw = NA_character_,
					functional_group_normalized = NA_character_,
					inherited = NA,
					inherited_from_AphiaID = NA_character_,
					note = paste("Error:", err_msg),
					parasitic = NA_character_
				))
			}
		)
	}
	# Fallback if all retries exhausted
	tibble(
		AphiaID = AphiaID,
		stage = NA_character_,
		functional_group_raw = NA_character_,
		functional_group_normalized = NA_character_,
		inherited = NA,
		inherited_from_AphiaID = NA_character_,
		note = "Query failed after max retries",
		parasitic = NA_character_
	)
}

worms_fgrp_col_types <- readr::cols(
	AphiaID = readr::col_double(),
	stage = readr::col_character(),
	functional_group_raw = readr::col_character(),
	functional_group_normalized = readr::col_character(),
	inherited = readr::col_logical(),
	inherited_from_AphiaID = readr::col_character(),
	note = readr::col_character(),
	parasitic = readr::col_character()
)

coerce_worms_fgrp_schema <- function(df) {
	if (!"parasitic" %in% names(df)) df$parasitic <- NA_character_   # files written before 2026-12-13
	df %>%
		mutate(
			AphiaID = as.numeric(AphiaID),
			stage = as.character(stage),
			functional_group_raw = as.character(functional_group_raw),
			functional_group_normalized = as.character(functional_group_normalized),
			inherited = as.logical(inherited),
			inherited_from_AphiaID = as.character(inherited_from_AphiaID),
			note = as.character(note),
			parasitic = as.character(parasitic)
		) %>%
		select(
			AphiaID,
			stage,
			functional_group_raw,
			functional_group_normalized,
			inherited,
			inherited_from_AphiaID,
			note,
			parasitic
		)
}

normalize_aphia_id <- function(x) {
	parsed <- gsub("[^0-9]", "", as.character(x))
	parsed[parsed == ""] <- NA_character_
	as.integer(parsed)
}

run_worms_fgrp_ids <- function(
	aphia_ids,
	chunk_size = 250,
	pause_sec = 0.02,
	checkpoint_path = NULL,
	reset_checkpoint = TRUE,
	resume_from_checkpoint = TRUE
) {
	ids_tbl <- tibble(AphiaID = normalize_aphia_id(aphia_ids)) %>%
		filter(!is.na(AphiaID)) %>%
		distinct()

	if (nrow(ids_tbl) == 0) {
		return(tibble(
			AphiaID = numeric(),
			stage = character(),
			functional_group_raw = character(),
			functional_group_normalized = character(),
			inherited = logical(),
			inherited_from_AphiaID = character(),
			note = character()
		))
	}

	idx <- split(seq_len(nrow(ids_tbl)), ceiling(seq_len(nrow(ids_tbl)) / chunk_size))
	out_list <- vector("list", length(idx))
	existing_checkpoint <- NULL

	if (!is.null(checkpoint_path) && isTRUE(reset_checkpoint) && file.exists(checkpoint_path)) {
		file.remove(checkpoint_path)
	}

	if (!is.null(checkpoint_path) && isTRUE(resume_from_checkpoint) && file.exists(checkpoint_path)) {
		existing_checkpoint <- readr::read_csv(
			checkpoint_path,
			col_types = worms_fgrp_col_types,
			show_col_types = FALSE
		) %>%
			coerce_worms_fgrp_schema()
		completed_ids <- existing_checkpoint %>%
		filter(!is.na(AphiaID)) %>%
		distinct(AphiaID)

		ids_tbl <- ids_tbl %>%
		anti_join(completed_ids, by = "AphiaID")

		message("Resume mode: ", nrow(completed_ids), " AphiaID(s) already in checkpoint, ", nrow(ids_tbl), " remaining")
	}

	if (nrow(ids_tbl) == 0) {
		if (!is.null(existing_checkpoint)) {
			return(existing_checkpoint)
		}
		return(tibble(
			AphiaID = numeric(),
			stage = character(),
			functional_group_raw = character(),
			functional_group_normalized = character(),
			inherited = logical(),
			inherited_from_AphiaID = character(),
			note = character()
		))
	}

	idx <- split(seq_len(nrow(ids_tbl)), ceiling(seq_len(nrow(ids_tbl)) / chunk_size))
	out_list <- vector("list", length(idx))

	for (i in seq_along(idx)) {
		chunk_ids <- ids_tbl$AphiaID[idx[[i]]]
		chunk_out <- purrr::map_dfr(chunk_ids, function(x) {
			if (pause_sec > 0) Sys.sleep(pause_sec)
			get_worms_fgrp(AphiaID = x)
		}) %>%
			coerce_worms_fgrp_schema()

		if (!is.null(checkpoint_path)) {
			readr::write_csv(chunk_out, checkpoint_path, append = file.exists(checkpoint_path))
		}

		out_list[[i]] <- chunk_out
		message("Completed chunk ", i, " of ", length(idx), " (", length(chunk_ids), " IDs)")
	}

	new_rows <- bind_rows(out_list) %>%
		coerce_worms_fgrp_schema()

	if (!is.null(existing_checkpoint)) {
		bind_rows(existing_checkpoint, new_rows) %>%
			coerce_worms_fgrp_schema()
	} else {
		new_rows
	}
}

read_aphia_ids_excel <- function(path, id_col = "AphiaID") {
	in_dat <- readxl::read_excel(path)
	if (!id_col %in% names(in_dat)) {
		stop("Column '", id_col, "' not found in ", path)
	}
	normalize_aphia_id(in_dat[[id_col]])
}

read_unique_aphia_ids_input <- function(path) {
	in_dat <- readr::read_csv(path, show_col_types = FALSE)
	id_col <- intersect(c("aphiaID", "AphiaID"), names(in_dat))[1]
	if (is.na(id_col) || length(id_col) == 0) {
		stop("Column 'aphiaID' not found in ", path)
	}

	in_dat <- in_dat %>%
		mutate(
			AphiaID = normalize_aphia_id(.data[[id_col]]),
			scientificname = NA_character_
		) %>%
		select(AphiaID, scientificname, everything())

	in_dat
}

# REFRESH MODE (added 2026-12-12): `Rscript Functional_groups/functional_groups.r --refresh` looks up the functional
# groups of EVERY accepted AphiaID (valid_AphiaID) of Validate_nomenclature/validated_nomenclature_refresh.csv (written
# by validate_nomenclature.r --refresh, i.e. today's accepted ids of all taxa in the data) and writes
# functional_groups_refresh.csv (same columns as the manual file + retrieved). Nothing else changes; the comparison
# with functional_groups_manual.xlsx is made by Validate_nomenclature/worms_refresh_review.py. Resumes from its own
# checkpoint (functional_groups_refresh_checkpoint.csv); delete it to start afresh. ~1 s per id. Environment variable
# for tests: WORMS_REFRESH_DIR (folder of the refresh csv files, input and output).
if ("--refresh" %in% commandArgs(trailingOnly = TRUE)) {
	refresh_dir <- if (nzchar(Sys.getenv("WORMS_REFRESH_DIR"))) Sys.getenv("WORMS_REFRESH_DIR") else "."
	nomen_refresh_path <- if (nzchar(Sys.getenv("WORMS_REFRESH_DIR"))) file.path(refresh_dir, "validated_nomenclature_refresh.csv") else
		file.path(root, "Validate_nomenclature", "validated_nomenclature_refresh.csv")
	if (!file.exists(nomen_refresh_path)) stop("Run Validate_nomenclature/validate_nomenclature.r --refresh first: ", nomen_refresh_path, " not found")
	nomen_refresh <- readr::read_csv(nomen_refresh_path, col_types = readr::cols(.default = "c"))
	refresh_taxa <- nomen_refresh %>%
		transmute(AphiaID = normalize_aphia_id(valid_AphiaID), scientificname = valid_name) %>%
		filter(!is.na(AphiaID)) %>%
		distinct(AphiaID, .keep_all = TRUE)
	message("REFRESH: functional groups of ", nrow(refresh_taxa), " accepted AphiaIDs")
	refresh_checkpoint <- file.path(refresh_dir, "functional_groups_refresh_checkpoint.csv")
	refresh_results <- run_worms_fgrp_ids(
		aphia_ids = refresh_taxa$AphiaID,
		chunk_size = 250,
		pause_sec = 0.3,
		checkpoint_path = refresh_checkpoint,
		reset_checkpoint = FALSE,
		resume_from_checkpoint = TRUE
	)
	# ids whose query failed (rate limit, network) are retried once
	failed <- refresh_results %>% filter(grepl("^Error|Query failed", note)) %>% distinct(AphiaID)
	if (nrow(failed) > 0) {
		message("Retrying ", nrow(failed), " failed ids")
		retried <- purrr::map_dfr(failed$AphiaID, function(x) { Sys.sleep(1); get_worms_fgrp(AphiaID = x) }) %>%
			coerce_worms_fgrp_schema()
		refresh_results <- bind_rows(refresh_results %>% filter(!AphiaID %in% failed$AphiaID), retried)
	}
	refresh_out <- refresh_results %>%
		left_join(refresh_taxa %>% mutate(AphiaID = as.numeric(AphiaID)), by = "AphiaID") %>%
		mutate(aphiaID = AphiaID, retrieved = as.character(Sys.Date())) %>%
		select(AphiaID, scientificname, aphiaID, stage, functional_group_raw, functional_group_normalized,
			inherited, inherited_from_AphiaID, note, parasitic, retrieved)
	refresh_csv <- file.path(refresh_dir, "functional_groups_refresh.csv")
	readr::write_csv(refresh_out, refresh_csv)
	message("REFRESH: wrote ", nrow(refresh_out), " rows to ", refresh_csv, " (", sum(grepl("^Error|Query failed", refresh_out$note)),
		" still failed). Next: python Validate_nomenclature/worms_refresh_review.py")
	quit(save = "no")
}

# Input (since 2026-12-11): the accepted AphiaIDs (valid_AphiaID) of Validate_nomenclature/validated_nomenclature_manual.xlsx
# whose rows are not marked decision = remove, minus those already in functional_groups_manual.xlsx (read by
# Filters/filters.ipynb). Results go to functional_groups_new.xlsx; Validate_nomenclature/taxa_decisions.py add-groups (run
# by run_pipeline.py right after this script, since 2026-12-17) appends them to functional_groups_manual.xlsx and stops while
# a taxon has no decision in the nomenclature file. (Before: a hand-made valid_aphiaIDs.csv.)
nomenclature <- readxl::read_excel(file.path(root, "Validate_nomenclature", "validated_nomenclature_manual.xlsx"))
kept <- nomenclature[is.na(nomenclature$decision) | tolower(trimws(as.character(nomenclature$decision))) != "remove", ]
new_ids <- unique(normalize_aphia_id(kept$valid_AphiaID))
new_ids <- new_ids[!is.na(new_ids)]
manual_file <- "functional_groups_manual.xlsx"
if (file.exists(manual_file)) {
	new_ids <- setdiff(new_ids, read_aphia_ids_excel(manual_file))
}
message(length(new_ids), " accepted AphiaIDs are not yet in ", manual_file)
# the file of an earlier run goes first: taxa_decisions.py add-groups reads functional_groups_new.xlsx whenever it exists,
# so an old one would look like this run's result (2026-12-21)
if (file.exists("functional_groups_new.xlsx")) invisible(file.remove("functional_groups_new.xlsx"))
if (length(new_ids) == 0) {
	message("Nothing to look up; functional_groups_new.xlsx not written")
	quit(save = "no")
}
# scientificname = the accepted name (valid_name) the nomenclature file gives for the id (WoRMS data); ids without one
# are looked up in WoRMS (wm_id2name). Before 2026-12-11 the column was always left empty.
accepted_names <- nomenclature %>%
	transmute(AphiaID = normalize_aphia_id(valid_AphiaID),
		scientificname = trimws(as.character(valid_name), whitespace = "[\\h\\v]")) %>%  # also non-breaking spaces
	filter(!is.na(AphiaID), !is.na(scientificname), scientificname != "") %>%
	distinct(AphiaID, .keep_all = TRUE)
input_taxa <- tibble(AphiaID = new_ids) %>%
	left_join(accepted_names, by = "AphiaID")
for (i in which(is.na(input_taxa$scientificname))) {
	name <- tryCatch(worrms::wm_id2name(id = input_taxa$AphiaID[i]), error = function(e) NA_character_)
	if (length(name) == 1) input_taxa$scientificname[i] <- name
}
message(sum(is.na(input_taxa$scientificname)), " accepted AphiaIDs without a scientific name")

# Reuse of a recent --refresh run (added 2026-12-13): ids whose functional groups the refresh already fetched (its
# output functional_groups_refresh.csv, else its checkpoint while it is still running), at most REUSE_MAX_AGE_DAYS
# old, are taken from there instead of asking WoRMS again; failed queries are not reused. Only the rest is looked up.
REUSE_MAX_AGE_DAYS <- 30
reuse_file <- c("functional_groups_refresh.csv", "functional_groups_refresh_checkpoint.csv")
reuse_file <- reuse_file[file.exists(reuse_file)][1]
reused <- tibble()
# Files written before the parasitic column existed (2026-12-13) are not reused, so every new taxon gets it.
if (!is.na(reuse_file) && !"parasitic" %in% names(readr::read_csv(reuse_file, n_max = 0, show_col_types = FALSE))) {
	message("Not reused (no parasitic column, written before 2026-12-13): ", reuse_file)
	reuse_file <- NA
}
if (!is.na(reuse_file) && difftime(Sys.time(), file.mtime(reuse_file), units = "days") < REUSE_MAX_AGE_DAYS) {
	reused <- readr::read_csv(reuse_file, col_types = readr::cols(.default = "c")) %>%
		mutate(AphiaID = normalize_aphia_id(AphiaID)) %>%
		filter(AphiaID %in% input_taxa$AphiaID, !grepl("^Error|Query failed", note)) %>%
		coerce_worms_fgrp_schema()
	message("Reused from ", reuse_file, " (", format(file.mtime(reuse_file)), "): ", n_distinct(reused$AphiaID),
		" of ", nrow(input_taxa), " accepted AphiaIDs")
}
aphia_ids <- setdiff(input_taxa$AphiaID, reused$AphiaID)
message(length(aphia_ids), " accepted AphiaIDs to look up in WoRMS")

## Wrapper with retry logic for rate-limit handling
get_worms_attr_data_safe <- function(id, max_retries = 3, base_wait = 0.5) {
	for (attempt in 1:max_retries) {
		tryCatch(
			{
				Sys.sleep(base_wait)
				return(suppressWarnings(wm_attr_data_(id = id)))
			},
			error = function(e) {
				if (grepl("429|Too Many Requests", as.character(e))) {
					wait_time <- base_wait * (2 ^ (attempt - 1))
					message("Rate limited (429). Retry ", attempt, " after ", round(wait_time, 1), "s wait")
					Sys.sleep(wait_time)
					if (attempt < max_retries) {
						# Recursive retry
						get_worms_attr_data_safe(id = id, max_retries = 1, base_wait = wait_time * 2)
					} else {
						NULL
					}
				} else {
					# Other errors are silently ignored (e.g., 204 No Content)
					NULL
				}
			}
		)
	}
	NULL
}

traits_data <- purrr::map_dfr(aphia_ids, function(id) {
	result <- tryCatch(get_worms_attr_data_safe(id = id, max_retries = 3, base_wait = 0.5),
		error = function(e) NULL)
	if (is.null(result)) tibble() else result
}, .progress = TRUE)
write_csv(traits_data, "traits_data.csv")

## Safe wrapper for attr def queries
get_worms_attr_def_safe <- function(id, max_retries = 3, base_wait = 0.5) {
	for (attempt in 1:max_retries) {
		tryCatch(
			{
				Sys.sleep(base_wait)
				return(suppressWarnings(wm_attr_def_(id = id)))
			},
			error = function(e) {
				if (grepl("429|Too Many Requests", as.character(e))) {
					wait_time <- base_wait * (2 ^ (attempt - 1))
					message("Rate limited (429). Retry ", attempt, " after ", round(wait_time, 1), "s wait")
					Sys.sleep(wait_time)
					if (attempt < max_retries) {
						get_worms_attr_def_safe(id = id, max_retries = 1, base_wait = wait_time * 2)
					} else {
						NULL
					}
				} else {
					NULL
				}
			}
		)
	}
	NULL
}

traits_definitions <- purrr::map_dfr(aphia_ids, function(id) {
	result <- tryCatch(get_worms_attr_def_safe(id = id, max_retries = 3, base_wait = 0.5),
		error = function(e) NULL)
	if (is.null(result)) tibble() else result
}, .progress = TRUE)
write_csv(traits_definitions, "traits_definitions.csv")

all_stage_fg_results <- run_worms_fgrp_ids(
	aphia_ids = aphia_ids,
	chunk_size = 250,
	pause_sec = 0.5,  # Increased from 0.02 to reduce rate-limit hits
	checkpoint_path = "functional_groups_checkpoint.csv",
	reset_checkpoint = TRUE,
	resume_from_checkpoint = TRUE
)
all_stage_fg_results <- bind_rows(all_stage_fg_results, reused) %>%
	coerce_worms_fgrp_schema()

all_stage_fg_results <- all_stage_fg_results %>%
	left_join(
		input_taxa %>%
			distinct(AphiaID, .keep_all = TRUE) %>%
			select(AphiaID, scientificname) %>%
			distinct(),
		by = "AphiaID"
	)

taxonomic_filter_xlsx <- file.path("functional_groups_new.xlsx")
taxonomic_filter_sheet <- if (file.exists(taxonomic_filter_xlsx)) readxl::excel_sheets(taxonomic_filter_xlsx)[1] else "Sheet1"

stage_cols <- c(
	"AphiaID",
	"stage",
	"functional_group_raw",
	"functional_group_normalized",
	"inherited",
	"inherited_from_AphiaID",
	"note",
	"parasitic"
)

taxonomic_filter_out <- input_taxa %>%
	left_join(
		all_stage_fg_results %>%
			select(any_of(stage_cols)),
		by = "AphiaID",
		relationship = "many-to-many"
	)

taxonomic_filter_out$remove <- NA_character_
# Same columns in the same order as the manual file, so the rows can be pasted into it as they are. Columns of the
# manual file missing here are added empty; columns not in the manual file go to the end (with a message).
if (file.exists(manual_file)) {
	manual_cols <- names(readxl::read_excel(manual_file, n_max = 0))
	for (col in setdiff(manual_cols, names(taxonomic_filter_out))) taxonomic_filter_out[[col]] <- NA
	extra_cols <- setdiff(names(taxonomic_filter_out), manual_cols)
	if (length(extra_cols) > 0) message("Columns not in ", manual_file, " (put at the end): ", paste(extra_cols, collapse = ", "))
	taxonomic_filter_out <- taxonomic_filter_out[, c(manual_cols, extra_cols), drop = FALSE]
}
taxonomic_filter_workbook <- list()
taxonomic_filter_workbook[[taxonomic_filter_sheet]] <- taxonomic_filter_out
write_xlsx(taxonomic_filter_workbook, taxonomic_filter_xlsx)
message("Wrote results to: ", taxonomic_filter_xlsx, ". Next: python Validate_nomenclature/taxa_decisions.py add-groups (appends the rows to ", manual_file, ")")


# Change reset_checkpoint = TRUE to reset_checkpoint = FALSE to resume from where it stopped if interrupted.