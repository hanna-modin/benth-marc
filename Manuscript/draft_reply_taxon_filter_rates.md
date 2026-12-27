# Reviewer question: false-inclusion and false-exclusion rates of the taxonomic filter

Draft of 2026-12-25 (change log row 74). Reviewer: "What are the estimated false-inclusion and false-exclusion rates after
taxonomic filtering?"

No error rates are given, and the blind audit is dropped (user 2026-12-25): there is no ground truth independent of WoRMS, which the
filter already uses. The reply reports agreement with WoRMS instead.

Numbers: run of 2026-12-25, `Manuscript/manuscript_numbers.json`, keys `taxfilter_*`. Recount at the release. [X] = open.

**The agreement numbers below are not final.** They were made while `parasitic` in `Functional_groups/functional_groups_manual.xlsx` was
empty for most taxa (filled 2026-12-25). Test of step 12 with the filled column on the run of 2026-12-25, before any new removals:
97.0 % of records WoRMS-benthic, 2.7 % (74,303 records, 735 taxa) without information, 9,694 records (191 taxa) kept although WoRMS gives a
reason to remove them (mostly sea spiders, kept by decision), 2,450 removed records (90 taxa; 0.06 %) that WoRMS calls benthic, 284
disagreements. Rerun from step 9, then take the numbers from the JSON and rewrite the paragraph.

## Before sending

1. The host-associated taxa are decided and in the rules (2026-12-27); rerun from step 9, then fill in the [X] (expected: 85 taxa, 522
   records, counted in the run of 2026-12-25).
2. "Reviewed individually" holds for 137 of the 138 disagreements. The last one is *Laminariocolax aecidioides*, a brown alga removed
   by the phylum rule: confirm it (BENTH-MARC holds metazoans only).
3. Put the Methods sentences and the Technical validation paragraph (below) into the manuscript, with the numbers from the JSON.

"The review also corrected 44 taxa": sheet `solved` of `Filters/taxon_filter_manual.xlsx`, problems 3 and 4, rows without decision
remove; confirmed by the user 2026-12-25. Since 2026-12-27 that count gives 72: 28 rows are fish leeches, kept by the new definition of
parasites and not because of an error, so the reply keeps 44.

## Draft reply

> We thank the reviewer for this question. True false-inclusion and false-exclusion rates cannot be estimated, because no independent,
> verified habitat classification exists for the ~11,700 taxa in BENTH-MARC. WoRMS is the most authoritative source available, but it was
> also used in the filtering, so a comparison with it measures agreement and not error. We therefore report this agreement for every
> taxon, and reviewed the disagreements individually.
>
> Of the 2,801,154 records in the final database, 97.3 % belong to taxa that WoRMS classifies as marine or brackish and
> benthic, and 2.7 % (74,310 records; 737 taxa) to taxa without habitat information in WoRMS (mainly gammaridean
> amphipods, myodocopid ostracods, nematodes, and coarse names such as Amphipoda or Hydrozoa). 63 records (8 taxa) belong
> to taxa for which WoRMS suggests exclusion; they were retained after review (e.g. a coronate polyp genus whose medusa is
> unknown, interstitial hydrozoans whose medusa stage WoRMS classifies as plankton, and a hydroid with incorrect
> environment flags in WoRMS). Conversely, 2,897 of the 73,631 records removed by the filter (127 taxa; 0.07 % of the
> records of WoRMS-benthic taxa) belong to taxa that WoRMS lists as benthic; on review these were confirmed as outside the
> scope (freshwater taxa with marine flags inherited from higher taxa, holoplanktonic polychaetes and amphipods,
> parasites that WoRMS does not mark as such, e.g. whale lice, and Foraminifera, which are not metazoans; BENTH-MARC includes metazoans only). The review also corrected 44
> taxa that the rules had excluded in error, e.g. benthic cyclopinid copepods and halacarid mites.
>
> Because WoRMS attributes are incomplete and partly inherited from higher taxa, agreement with WoRMS is not proof of correctness. We
> therefore also checked the retained taxa for parasites and other host-associated animals, and removed [X] taxa ([X] records) whose adults
> live permanently in or on a living host and which published sources describe as parasitic, or which live on pelagic hosts or floating objects.
>
> A taxon-level filter cannot detect pelagic records of benthic taxa (e.g. larvae or medusae in plankton samples); these are addressed by
> the medusa, low-resolution and gear filters and by the screening of plankton-type datasets (Methods). We have added the comparison and
> its limitations to the Technical validation.

## Draft sentences for Methods (Data filtering)

> Taxa were removed as parasites when the adults live permanently in or on a living host and published sources describe the group as
> parasitic. Taxa that are parasitic only when young, temporary feeders (e.g. fish leeches) and commensals on benthic hosts were kept, as were
> groups that hold temporary as well as permanent parasites or for which the sources do not settle whether the adults stay on their host
> (e.g. the snail families Pyramidellidae and Eulimidae, the latter without the endoparasitic genera *Enteroxenos* and *Entocolax*). Animals living on pelagic hosts or floating objects (e.g. whale barnacles, goose barnacles) were also
> removed. The decision and its source are given per taxon in `Filters/host_associated_taxa_manual.xlsx`.

Most sources in that file were read as abstracts or search summaries only: check the ones you cite.

## Draft paragraph for Technical validation

> *Taxonomic filter.* The outcome of the taxonomic filter was compared for every taxon with the environment, extinction,
> parasitism and functional-group attributes in WoRMS [@wormsen] (`Filters/taxon_filter_check.py`). 97.3 % of the records
> belong to taxa that WoRMS classifies as marine or brackish and benthic and 2.7 % to taxa without habitat information;
> all 138 taxa for which the filter and WoRMS disagree were reviewed individually. As WoRMS was also used in the filtering and its
> attributes are incomplete and partly inherited, these figures describe agreement and are not error rates; no independent habitat
> classification exists from which error rates could be estimated. Parasitic and other host-associated taxa were
> checked separately (`Filters/host_associated_taxa_manual.xlsx`). Names covering both benthic and pelagic taxa, such as
> Copepoda or Mollusca, were retained only from accepted datasets; whether such a record is benthic depends on the sample, not on the name.
