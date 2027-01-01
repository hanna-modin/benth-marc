# Reviewer question: false-inclusion and false-exclusion rates of the taxonomic filter

Draft of 2026-12-25 (change log row 74). Reviewer: "What are the estimated false-inclusion and false-exclusion rates after
taxonomic filtering?"

No error rates are given, and the blind audit is dropped (user 2026-12-25): there is no ground truth independent of WoRMS, which the
filter already uses. The reply reports agreement with WoRMS instead.

Numbers: run of 2026-12-31, 22:56 (2,605,162 records), calculated with `comparison()` in `Filters/taxon_filter_audit.py`. `Manuscript/manuscript_numbers.json` (keys `taxfilter_*`,
written by `manuscript_figures.ipynb`) still has those of the morning run (2,604,997 records; 14,688 instead of 14,739). Recount at the release.

**Changed on 2026-12-31, after the source check of the parasite rules** (`Filters/parasite_sources_review.xlsx`; `MIGRATION_ARCHIVE.md`, "Questions 17-20 and the run of 22:56"). The draft said that published sources describe the removed taxa as parasitic. That held for the 85 taxa
reviewed on 2026-12-27, but 26 older rules had no source. 20 of them now have one that fits the definition; 6 did not fit it as worded. Settled by the user the same day: eight taxa are kept (free-living nematodes with an inherited mark, Erebonasteridae, *Iselica*:
50 records in the final file), and the text below says why the others stay removed.

**Changed on 2026-12-27.** The records kept although WoRMS suggests removal (14,739 now) were 63 in the draft of 2026-12-25: since then the column
`parasitic` is filled for all taxa, and the fish leeches and four families were kept by the new definition of parasites. By class: sea spiders
8,223 records (136 taxa), Eulimidae 3,348 (44) and Pyramidellidae 2,315 (71), *Amphitrite cirrata* 427 (an error in WoRMS, WO-7), leeches 145
(19), nematodes 125 (12), copepods 76 (26), others 80 (16).

## Before sending

1. The 85 taxa (522 records) removed as host-associated are counted in the final file of 2026-12-25; none of them is in that of 2026-12-27.
2. "Reviewed" holds for 460 of the 461 disagreements, many of them decided as a group (e.g. all sea spiders), so the text no longer says
   "individually". The last one is *Laminariocolax aecidioides*, a brown alga removed by the phylum rule: confirm it (BENTH-MARC holds
   metazoans only).
3. Put the Methods sentences and the Technical validation paragraph (below) into the manuscript, with the numbers from the JSON.

"The review also corrected 44 taxa": sheet `solved` of `Filters/taxon_filter_manual.xlsx`, problems 3 and 4, rows without decision
remove; confirmed by the user 2026-12-25. Since 2026-12-27 that count gives 72: 28 rows are fish leeches, kept by the new definition of
parasites and not because of an error, so the reply keeps 44.

## Draft reply

> We thank the reviewer for this question. True false-inclusion and false-exclusion rates cannot be estimated, because no independent,
> verified habitat classification exists for the ~11,600 taxa in BENTH-MARC. WoRMS is the most authoritative source available, but it was
> also used in the filtering, so a comparison with it measures agreement and not error. We therefore report this agreement for every
> taxon, and reviewed the disagreements, singly or as a group.
>
> Of the 2,605,162 records in the final database, 96.8 % belong to taxa that WoRMS classifies as marine or brackish and
> benthic, and 2.6 % (68,903 records; 718 taxa) to taxa without habitat information in WoRMS (mainly gammaridean
> amphipods, myodocopid ostracods, nematodes, and coarse names such as Amphipoda or Hydrozoa). The remaining 0.6 %
> (14,739 records; 325 taxa) belong to taxa for which WoRMS suggests exclusion, in nearly all cases because it lists them as parasitic. They
> were retained by our definition of parasites (Methods): mainly sea spiders (8,223 records), which are mobile, and the snail families
> Eulimidae and Pyramidellidae (5,663 records), which include temporary parasites. A few others were retained after review (e.g. a coronate polyp genus whose medusa is
> unknown, interstitial hydrozoans whose medusa stage WoRMS classifies as plankton, and a hydroid with incorrect
> environment flags in WoRMS). Conversely, 2,976 of the 63,615 records removed by the filter (133 taxa; 0.07 % of the
> records of WoRMS-benthic taxa) belong to taxa that WoRMS lists as benthic; on review these were confirmed as outside the
> scope (freshwater taxa with marine flags inherited from higher taxa, holoplanktonic polychaetes and amphipods,
> parasites that WoRMS does not mark as such, e.g. whale lice, and Foraminifera, which are not metazoans; BENTH-MARC includes metazoans only). The review also corrected 44
> taxa that the rules had excluded in error, e.g. benthic cyclopinid copepods and halacarid mites.
>
> Because WoRMS attributes are incomplete and partly inherited from higher taxa, agreement with WoRMS is not proof of correctness. We
> therefore also checked the retained taxa for parasites and other host-associated animals, and removed 85 taxa (522 records) whose adults
> live permanently in or on a living host and which published sources or WoRMS describe as parasitic, or which live on pelagic hosts or floating objects.
> Finally, we checked the exclusion rules for parasites against published sources. Some free-living nematodes, e.g. *Rhabditis*, are listed as
> parasitic in WoRMS only because they inherit this attribute from two former orders of vertebrate parasites (Strongylida and Spirurida); these taxa
> were retained. Groups that are not benthic, but do not meet our definition of parasites, are excluded for that reason instead: facetotectan larvae as plankton, *Acanthobdella* and hairworms as freshwater animals.
>
> A taxon-level filter cannot detect pelagic records of benthic taxa (e.g. larvae or medusae in plankton samples); these are addressed by
> the medusa, low-resolution and gear filters and by the screening of plankton-type datasets (Methods). We have added the comparison and
> its limitations to the Technical validation.

## Draft sentences for Methods (Data filtering)

> Taxa were removed as parasites when the adults live permanently in or on a living host and a published source or WoRMS describes the group as
> parasitic. Tantulocarida and fish lice (*Argulus*), whose adults can leave the host, were also removed, because they feed only as parasites. Taxa that are parasitic only when young, temporary feeders (e.g. fish leeches) and commensals on benthic hosts were kept, as were
> groups that hold temporary as well as permanent parasites or for which the sources do not settle whether the adults stay on their host
> (e.g. the snail families Pyramidellidae and Eulimidae, the latter without the endoparasitic genera *Enteroxenos* and *Entocolax*). Animals living on pelagic hosts or floating objects (e.g. whale barnacles, goose barnacles) were also
> removed. The decision and its source are given per taxon in `Filters/host_associated_taxa_manual.xlsx` and `Filters/taxon_removals_manual.xlsx`.

Most sources in that file were read as abstracts or search summaries only: check the ones you cite.

## Draft paragraph for Technical validation

> *Taxonomic filter.* The outcome of the taxonomic filter was compared for every taxon with the environment, extinction,
> parasitism and functional-group attributes in WoRMS [@wormsen] (`Filters/taxon_filter_check.py`). 96.8 % of the records
> belong to taxa that WoRMS classifies as marine or brackish and benthic, 2.6 % to taxa without habitat information, and 0.6 % to taxa that
> WoRMS lists mainly as parasitic but that do not meet our definition of parasites (e.g. sea spiders);
> the 461 taxa for which the filter and WoRMS disagree were reviewed, singly or as a group. As WoRMS was also used in the filtering and its
> attributes are incomplete and partly inherited, these figures describe agreement and are not error rates; no independent habitat
> classification exists from which error rates could be estimated. Parasitic and other host-associated taxa were
> checked separately (`Filters/host_associated_taxa_manual.xlsx`). Names covering both benthic and pelagic taxa, such as
> Copepoda or Mollusca, were retained only from accepted datasets; whether such a record is benthic depends on the sample, not on the name.

## Suggested change to the sentence that is already in the manuscript

The manuscript (`data_paper_manuscript.ipynb`, text on the WoRMS classifications) says: "We consider a taxon parasitic when the adult lives permanently in or on a living host and when a published source calls the group parasitic." Many
taxa are removed because WoRMS marks them, and no other source was read. Suggested, not changed in the manuscript:

> We consider a taxon parasitic when the adult lives permanently in or on a living host and when WoRMS or another published source describes the group as parasitic. We did not follow WoRMS where a taxon only inherits this attribute from a
> former higher group (e.g. the free-living nematodes *Litoditis marina* and *Rhabditis*).
