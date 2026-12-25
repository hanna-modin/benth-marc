# Reviewer question: false-inclusion and false-exclusion rates of the taxonomic filter

Draft of 2026-12-23 (change log row 74). Reviewer: "What are the estimated false-inclusion and false-exclusion rates after
taxonomic filtering?"

Numbers: run of 2026-12-23. In `Manuscript/manuscript_numbers.json` after running `manuscript_figures.ipynb`: keys
`taxfilter_*` (comparison with WoRMS, every run) and `taxfilter_audit_*` (only once the audit is finished). Recount at the
release. [X] = from the audit, not done yet.

## Before sending

1. Do the audit: `Filters/taxon_filter_audit_manual.xlsx` (471 taxa, random order; readme sheet). Then run
   `manuscript_figures.ipynb`, or `python Filters/taxon_filter_audit.py rates`, and fill in the [X].
2. Fix the filter for every taxon the audit finds on the wrong side. The rates stay those of the audited filter; say
   in the reply that the errors found were corrected.
3. Put the Technical validation paragraph (below) into the manuscript, and the numbers into
   `data_paper_manuscript.ipynb` from the JSON.

Settled (user 2026-12-25): Foraminifera are removed because they are not metazoans, and BENTH-MARC holds metazoans only
(the reason is not in `validated_nomenclature_manual.xlsx`, which has no note column). "The review also corrected 44
taxa" (sheet `solved` of `Filters/taxon_filter_manual.xlsx`, problems 3 and 4, rows without decision remove; 37 of them in
the final file) is confirmed.

## Draft reply

> We thank the reviewer for this question. A true error rate requires a verified habitat for each taxon, which is not
> available for the ~11,700 taxa in BENTH-MARC. We therefore (1) compared the outcome of the taxonomic filter for every
> taxon with the environment, extinction, parasitism and functional-group information in WoRMS, and reviewed every
> disagreement individually, and (2) estimated the error rates from a blind audit: random samples of taxa from each group
> of the comparison were classified from the literature without knowledge of the filter outcome.
>
> Of the 2,801,144 records in the final database, 97.3 % belong to taxa that WoRMS classifies as marine or brackish and
> benthic, and 2.7 % (74,310 records; 737 taxa) to taxa without habitat information in WoRMS (mainly gammaridean
> amphipods, myodocopid ostracods, nematodes, and coarse names such as Amphipoda or Hydrozoa). 63 records (8 taxa) belong
> to taxa for which WoRMS suggests exclusion; they were retained after review (e.g. a coronate polyp genus whose medusa is
> unknown, interstitial hydrozoans whose medusa stage WoRMS classifies as plankton, and a hydroid with incorrect
> environment flags in WoRMS). Conversely, 2,897 of the 73,641 records removed by the filter (127 taxa; 0.07 % of the
> records of WoRMS-benthic taxa) belong to taxa that WoRMS lists as benthic; on review these were confirmed as outside the
> scope (freshwater taxa with marine flags inherited from higher taxa, holoplanktonic polychaetes and amphipods, fish
> leeches, and Foraminifera, which are not metazoans; BENTH-MARC includes metazoans only). The review also corrected 44
> taxa that the rules had excluded in error, e.g. benthic cyclopinid
> copepods and halacarid mites.
>
> The audit covered [X] taxa. The estimated false-inclusion rate is [X] % of records ([X] % of taxa; 95 % interval [X]),
> and the estimated false-exclusion rate is [X] % of benthic records ([X] % of taxa; 95 % interval [X]). [X] taxa were
> found on the wrong side and have been corrected. Taxa excluded at the GBIF harvest cannot be audited at species level,
> as GBIF omits them from the download.
>
> Two limitations remain. Part of the filter used WoRMS attributes, which are incomplete and partly inherited, so
> agreement with WoRMS is not by itself proof of correctness; this is why the rates are estimated from the audit. And a
> taxon-level filter cannot detect pelagic records of benthic taxa (e.g. larvae or medusae in plankton samples); these
> are addressed by the medusa, low-resolution and gear filters and by the screening of plankton-type datasets (Methods).
> We have added the comparison and the audit to the Technical validation, and the audit file with the verdicts and their
> sources to the repository.

## Draft paragraph for Technical validation

> *Taxonomic filter.* The outcome of the taxonomic filter was compared for every taxon with the environment, extinction,
> parasitism and functional-group attributes in WoRMS [@wormsen] (`Filters/taxon_filter_check.py`). 97.3 % of the records
> belong to taxa that WoRMS classifies as marine or brackish and benthic and 2.7 % to taxa without habitat information;
> all 138 taxa for which the filter and WoRMS disagree were reviewed individually. To estimate error rates, random
> samples of taxa and of records were drawn from each group of this comparison and classified from the literature without
> knowledge of the filter outcome ([X] taxa; `Filters/taxon_filter_audit_manual.xlsx`). The estimated false-inclusion
> rate is [X] % of records (95 % interval [X]) and the estimated false-exclusion rate [X] % of benthic records ([X]).
> Names covering both benthic and pelagic taxa, such as Copepoda or Hydrozoa, account for [X] % of the records; whether
> such a record is benthic depends on the sample, not on the name.

## How the estimates are made (for you, and for a follow-up question)

- Groups (strata): kept / removed / left out at the OBIS harvest, against what WoRMS says (benthic / no information / a reason
  to remove). 137 of the 138 disagreements are decided singly by the curator and count as reviewed (no error); the other
  one (*Laminariocolax aecidioides*, a brown alga) is in the audit. Of the other groups:
  random taxa (taxon rate) and records drawn at random with replacement (record rate). Sizes in `GROUPS` of
  `Filters/taxon_filter_audit.py`.
- Records counted where each group's records are: kept in the final file; removed in the merged data (step 9, before the
  filter); left out in the raw OBIS download.
- mixed / unclear count as right for the lower value and as wrong for the upper value; 95 % interval = Jeffreys intervals per
  group, combined by simulation.
- Precision: the group "kept, WoRMS benthic" holds 97 % of the records, so the records drawn from it set the width of the
  false-inclusion interval. 150 records (user 2026-12-25, was 60): with no error among them, false inclusion is below about
  1.7 % of records (60 would give 4.1 %). 60 random taxa: below about 4.1 % of taxa. To enlarge further: raise the
  numbers in `GROUPS`, then `build --redraw`. Every group and kind of draw has its own random stream and the taxa come in a
  fixed random order, so a larger size keeps all earlier draws and only adds taxa at the bottom. Decide on a size before
  looking at the rates, not by the errors found.
