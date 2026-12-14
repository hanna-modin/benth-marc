# nolint start
# Dataset metadata of the GBIF harvest from the EML files of the two downloads (GBIF/east_data/dataset/*.xml,
# GBIF/west_data/dataset/*.xml) -> GBIF/east_data_metadata.parquet, GBIF/west_data_metadata.parquet and, for the
# datasets with records in GBIF/merged_GBIF.parquet, GBIF/datasets_GBIF.parquet (read by Datasets/datasets.ipynb).
#
# Called at the end of GBIF/GBIFharvest.R; can also be run on its own (`Rscript GBIF/gbif_dataset_metadata.R` from the
# repository root) to rebuild the metadata of the current harvest without a new download.
#
# Fixed 2026-12-14 (user: "fix it"): the old code in GBIFharvest.R searched the whole EML (".//title", ".//citation",
# ...) and joined every match with "; ", so titles got the project/collection titles appended (386 of 988 datasets,
# e.g. "Invertebrate collections, UiB; Invertebrate collections, UiB"), citations the whole bibliography (109) and url
# every distribution url (609). Now every field comes from the EML's own <dataset> element only (citation: the
# dataset citation in additionalMetadata/metadata/gbif/citation), first value where one value is expected.
#
# Optional: environment variable GBIF_METADATA_OUT = folder for the three parquet files (default GBIF/; for tests).

root <- normalizePath(getwd(), winslash = "/")
while (!file.exists(file.path(root, "run_pipeline.py")) && dirname(root) != root) root <- dirname(root)
if (!file.exists(file.path(root, "run_pipeline.py"))) stop("Run this script from inside the arctic-benthic-biodiversity repository")
setwd(file.path(root, "GBIF"))
out_dir <- Sys.getenv("GBIF_METADATA_OUT", ".")

suppressPackageStartupMessages({
  library(xml2)
  library(dplyr)
  library(arrow)
})

# namespace-free XPath: the EML root is eml:eml, its children have no namespace (IPT, GBIF), but be safe
ln <- function(path) paste(sprintf("*[local-name()='%s']", strsplit(path, "/")[[1]]), collapse = "/")

first_text <- function(node, path) {
  if (inherits(node, "xml_missing")) return(NA_character_)
  x <- xml_find_first(node, ln(path))
  if (inherits(x, "xml_missing")) return(NA_character_)
  v <- trimws(gsub("\\s+", " ", xml_text(x)))
  if (nzchar(v)) v else NA_character_
}

paras <- function(node, path) {
  # all paragraphs of one element (abstract, intellectualRights), joined with a space
  if (inherits(node, "xml_missing")) return(NA_character_)
  el <- xml_find_first(node, ln(path))
  if (inherits(el, "xml_missing")) return(NA_character_)
  p <- xml_find_all(el, ".//*[local-name()='para']")
  v <- if (length(p)) xml_text(p) else xml_text(el)
  v <- trimws(gsub("\\s+", " ", paste(v, collapse = " ")))
  if (nzchar(v)) v else NA_character_
}

alt_ids <- function(ds) {
  if (inherits(ds, "xml_missing")) return(character(0))
  trimws(xml_text(xml_find_all(ds, ln("alternateIdentifier"))))
}

read_eml <- function(file) {
  doc <- read_xml(file)
  ds <- xml_find_first(doc, paste0("/*/", ln("dataset")))
  ids <- alt_ids(ds)
  uuid <- ids[grepl("^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", ids, ignore.case = TRUE)]
  doi <- ids[grepl("^10\\.", ids)]
  data.frame(
    datasetKey = tools::file_path_sans_ext(basename(file)),
    title = first_text(ds, "title"),
    abstract = paras(ds, "abstract"),
    intellectualRights = paras(ds, "intellectualRights"),
    url = first_text(ds, "distribution/online/url"),
    citation = first_text(doc, "additionalMetadata/metadata/gbif/citation"),
    alternateIdentifier = if (length(uuid)) uuid[1] else NA_character_,
    doi = if (length(doi)) doi[1] else NA_character_,
    pubDate = first_text(ds, "pubDate"),
    licenseName = first_text(ds, "licensed/licenseName"),
    stringsAsFactors = FALSE
  )
}

extract_metadata <- function(xml_dir, output_path) {
  files <- list.files(xml_dir, pattern = "\\.xml$", full.names = TRUE)
  cat("Found", length(files), "XML files in", xml_dir, "\n")
  rows <- lapply(files, function(f) tryCatch(read_eml(f), error = function(e) {
    cat("Error processing file:", f, "Error:", conditionMessage(e), "\n")
    NULL
  }))
  df <- bind_rows(rows) %>% filter(!if_all(-datasetKey, is.na))
  write_parquet(df, output_path)
  cat("Extracted metadata from", nrow(df), "datasets -> ", output_path, "\n")
  df
}

east_metadata <- extract_metadata("east_data/dataset", file.path(out_dir, "east_data_metadata.parquet"))
west_metadata <- extract_metadata("west_data/dataset", file.path(out_dir, "west_data_metadata.parquet"))

# keep the datasets with records in the harvest; first occurrence of a key (east before west)
keys <- unique(read_parquet("merged_GBIF.parquet", col_select = "datasetKey")$datasetKey)
merged_metadata <- bind_rows(east_metadata, west_metadata) %>%
  filter(datasetKey %in% keys) %>%
  distinct(datasetKey, .keep_all = TRUE)
write_parquet(merged_metadata, file.path(out_dir, "datasets_GBIF.parquet"))
cat("Saved", nrow(merged_metadata), "datasets with records to", file.path(out_dir, "datasets_GBIF.parquet"), "\n")
# nolint end
