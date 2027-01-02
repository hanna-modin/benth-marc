# Errors found in the source databases (to report)

An account of every error found in the data that BENTH-MARC takes from CRITTERBASE, PANGAEA, OBIS, GBIF, OGSL and
others, and in publications, so they can be reported to the data holders. Add a new entry whenever an error is
found, in the same session. Fill in `Status` when an error is reported, and when it is corrected at the source.

Each entry: where the error is, which records, what is wrong, the evidence (with DOI), what BENTH-MARC does about it,
and the status. "Records" counts are BENTH-MARC records at the Recovery stage (scratch runs, 2026-12) unless noted.
Status values: `not reported`, `reported <date> to <whom>`, `corrected at source <date>`, `to check` (suspected, not
confirmed), `same error as <entry>`, `not a source error`.

The manuscript gives the number of entries (`Manuscript/source_errors.py`, which reads this file): one entry = one error,
however many records or datasets it covers. Only CRITTERBASE, PANGAEA, OBIS / GBIF and OGSL count as source data. An entry
is suspected when its title has "(to check)" or its status begins with `to check`; remove both when it is confirmed. Every
entry needs a `Status:`; the last two status values are not counted.

"From the next run on" in older entries: done. All decisions up to 2027-01-01 are in the data since the run of 2027-01-01, 22:02; only what is said to work "from the next harvest" is not.

## CRITTERBASE (AWI; contact: Jennifer Dannheim / Dieter Piepenburg, PANABIO doi 10.1594/PANGAEA.963640)

CB-1. **Polychaeta ArcOD Beaufort Sea Carey (PANGAEA.964261): depth of station websec_71 19.**
- Records: event 11940 (29 Aug 1971, 71.13 N 148.00 W), 34.
- Error: CB/original.xlsx sheet Station gives DepthStart 3010 m. It is Bilyard & Carey 1979 (Mar. Biol. 54:329-339,
  doi 10.1007/BF00395439) Table 1 station 15 (U.S.C.G. St. 29, 29 Aug 1971, 71°08.5'N 148°00.0'W): 355 m. Four
  OBIS/GBIF datasets at this station that day give 324-439 m.
- BENTH-MARC: corrected to 355 m (`Corrections/record_corrections_manual.xlsx`, flagged).
- Status: not reported.

CB-2. **Same dataset: latitude of station websec_71 102.**
- Records: event 11968 (21 Aug 1971), 33.
- Error: 70.00 N 145.58 W (on land; GEBCO +14 m), depth 464 m. Paper Table 1 station 20 (U.S.C.G. St. 7, 21 Aug 1971):
  71°00.5'N 145°35.0'W, 463 m: same date, longitude and depth. Latitude typo (70.00 for 71.01).
- BENTH-MARC: corrected to 71.0083 N (corrections file, flagged).
- Status: not reported.

CB-3. **Same dataset: Count is 10 x the number of animals.**
- Records: all 1971/1972/1976 Count values (1,525 changed).
- Error: values = station count / 0.1 m2 instead of / 0.5 m2 (5 pooled 0.1 m2 grabs): values / 10 sum to 27,441 at 29
  events vs 22,399 at 24 stations in Bilyard & Carey 1979; Minuspio cirrifera "> 1,400 m-2" = value / 5. One value (25)
  is not a multiple of 10.
- BENTH-MARC: individualCount = value / 10 (`CB_COUNT_TIMES_10`), flagged where the area is unknown; the 25 emptied.
- Status: not reported.

CB-4. **Same dataset: other station depths that do not fit the bathymetry.** (to check)
- 14 of the 56 websec_71 stations have a depth outside 0.5-1.5 x the local GEBCO range (positions given to 0.01 deg),
  e.g. 1972 station 17 (event 11939: 71.19 N 147.53 W, 29 m, GEBCO ~1,800 m), stations 105 (464 m vs ~100 m), 107, 21,
  27. Smaller depth differences from the paper's Table 1: 1,618 vs 1,870 m, 887 vs 1,120 m (GEBCO 1,096 m), 991 vs
  800 m. List: scratchpad 531427635312 `carey_table1_vs_cb.csv` (may be gone; rerun the comparison).
- BENTH-MARC: not changed (no source for 1972).
- Status: to check.

CB-5. **NOT A CRITTERBASE ERROR (corrected 2026-12-11 night): duplicate BiotaIDs and one SubsetID for 46 stations were
made by our own `CB/CB.ipynb`.**
- 249 BiotaIDs occur twice in `CB/original.xlsx` (one record of "Benthos ArcOD Sirenko (a)", cruise ARK-VIII/3, 1991,
  plus a record of another dataset, e.g. TD1 BiotaIDs 84122-84177); the 253 ARK-VIII/3 records of Sirenko (a) share
  SubsetID 7827 and SubSampleID 7562 across 46 stations (StationIDs 1-46), so they share one `eventID`.
- Cause, from the git history of `CB/original.xlsx`: the first committed export (74837c7 / ace6585, 2026-01) has NO empty
  and NO duplicate IDs. Commit ffdec61 (2026-01-31, "started with kroncke changes") added 249 rows by hand without IDs
  (the Kröncke ARK-VIII/3 records); commit add5cb9 (2026-02-14, "added all id numbers to kroencke") filled them with
  `fill_ids` in `CB/CB.ipynb` cell 2, which (a) numbers new StationIDs from 1 and (b) gives a row without SubsetID /
  SubSampleID / BiotaID the ID of the first OTHER row with the same local number (Subset "1", Biota 1430, ...), even
  from another cruise. CB.ipynb also writes the result back into `original.xlsx` (the export is changed in place).
- Earlier entries here (and the extension written earlier on 2026-12-11) wrongly called this a CRITTERBASE error: that
  check used the already modified file. Do NOT report it.
- Worse than first thought: CB.ipynb takes Project (dataset) from the Subset sheet by SubsetID, so the 249 Kröncke rows
  (Project "Benthos European Arctic ArcOD Kröncke (1994)" 102 rows / "(1998)" 147 rows) were filed under SubsetID 7827's
  dataset "Benthos ArcOD Sirenko (a)": in the 2026-12-11 final file 246 records of Sirenko (a), year 1991, are Kröncke's.
- FIXED 2026-12-12: the 249 rows (all six sheets) got unique IDs from 9,000,001 up in `CB/original.xlsx` and a note in the
  new column `BENTHMARC_note` ("added by hand ... IDs given by BENTH-MARC"); CB.ipynb no longer fills IDs or writes to
  the export, it stops on empty IDs, duplicate BiotaIDs or IDs missing from a parent sheet. Scratch test: the 246 records
  move to the two Kröncke datasets with identical values; all other 243,363 CB records unchanged.
- Status: not a source error (pipeline); fixed.

CB-6. **Abundance / SumWet basis differs from the stated unit.**
- The glossary gives Abundance as "#/m**2" and CRITTERBASE's PANGAEA exports define SumWet as "per taxon in the sample
  per sampled area", but in many datasets both are per ReferenceArea (or per sample), not per m2: MAREANO Grab and
  Beamtrawl (per 100 m2), AMBON 2017, Feder 1976, ANIMIDA III trawls, TUNU, HLY1601 TRAWL, Bluhm & Iken (per 1000 m2),
  Vedenin 2020 seeps (per 0.1 m2 grab), Jivaluk & Vinckx (per 10 cm2). SumWet's mass unit is not always g (Bodur 2024
  mg per sample; Jivaluk ug). Evidence per dataset: MIGRATION_ARCHIVE.md (biomass work 2026-12-09).
- BENTH-MARC: decided per dataset (`Recovery/count_density_manual.xlsx`, Recovery settings).
- Status: not reported.

CB-7. **Silberberg 2025: ReferenceArea and units.**
- ReferenceArea 0.062832 m2 fits nothing. Abundance = ind per 10 cm2 (source: Mendeley Data doi 10.17632/6t5ks9rm4j.1,
  65/65 equal); SumWet = mg wet weight per sample (32/32), not g/m2.
- BENTH-MARC: read per 0.001 m2, SumWet mg per sample.
- Status: not reported.

CB-8. **Blanchard beam trawls (Benthos Chukchi Sea Blanchard): Abundance per 1000 m2 with ReferenceArea = swept area.**
- ~1,780 records. ReferenceArea is the haul's swept area (117-974 m2), but Abundance and SumWet are per 1000 m2
  (Blanchard & Knowlton 2013, CSESP 2008-2011 final report, p. 88, Table 3-5; data PANGAEA.964363).
- Also: Blanchard 2008-2010 grabs repeat identical values for grabs 1-3 of a station (station means copied: 3 x
  duplicates). Counted 2026-12-28 in the final file: 33,647 grab records of 2008-2010, 11,084 of the 11,099 combinations of station and taxon
  that occur in several grabs have the same density and biomass in all of them; 22,518 records are surplus. 2011-2014: 148, as expected from chance.
  Checked again 2026-12-29: a taxon found at a station in 2008-2010 is in ALL its grabs in 99.9 % of the cases (2011-2014: 22-28 %). 179 of the 195 stations have fully identical grabs,
  in the other 16 one or two rows differ between the grabs (e.g. *Lyonsia arenosa* 10, 7 and 3 ind/m2 at 71.13395 N 162.64565 W). With one grab per station 11,099 records stay and
  22,548 are surplus. PANGAEA.964363 has the same copies (15 of 11,099 combinations differ). Four stations of 2008 have five grabs, their values are also whole numbers / 0.3 m2.
  Publication (2026-12-29): Blanchard et al. 2013, Cont. Shelf Res. 67: 52-66 (https://doi.org/10.1016/j.csr.2013.04.021), section 3.1: three replicate 0.1 m2 van Veen grabs per
  station (also CSESP 2008-2011 final report, p. 37 of the pdf). It does not say that the published data are station means, but its Table 3 (10 combinations of study area and year)
  gives 33-63 taxa per sample; the grabs in PANGAEA.964363 have 13-39 % MORE, although taxa above genus are missing there: each grab has the taxon list of the whole station.
- Unit of the van Veen grabs (57,007 densities, ReferenceArea 0.1 m2; 2026-12-28): the values are individuals per m2, not per 0.1 m2 as the PANGAEA
  parameter text says ("per reference area", PANGAEA.964363). 2008-2010: 99.1-99.7 % are a whole number / 0.3 m2, rounded (3, 7, 10, 13, 17, 20 ...:
  the mean of three 0.1 m2 grabs; random whole numbers would fit in 29 %). 2011-2014: 99.6-100 % are multiples of 10 (one 0.1 m2 grab). 1 and 2 never occur.
  Confirmed 2026-12-29 with Table 3 of Blanchard et al. 2013 (individuals per m2, g per m2): summed per station and averaged per study area and year, the densities are 71-87 % of the
  published ones and the biomass 87-113 %; read per 0.1 m2 they would be ten times too high. The lower densities fit the taxa above genus that are missing (e.g. Ostracoda, Cirratulidae).
- BENTH-MARC: stored as ind/m2, but still flagged "density uncertain". From the next run on one grab per station of 2008-2010 is kept, flagged as station mean (step 20,
  `Deduplicate/repeated_events_manual.xlsx`, user 2026-12-29).
- Status: not reported.

CB-9. **Syomin multicorer: SampledArea 1.0 m2.**
- 437 records. SampledArea 1.0 m2 (also in PANGAEA.964127, "actually sampled area") is impossible for a multicorer
  tube; tube area not found in any publication.
- BENTH-MARC: areaSampled emptied, flagged.
- Status: not reported. (User: ask Syomin / Dannheim / Piepenburg for the tube area.)

CB-10. **ANIMIDA III grabs: biomass.**
- 239 records: the same biomass value in all 3 grabs of a station; matches BOEM OCS Study 2017-032 Table 23 neither as
  g/m2 nor per grab. Flagged.
- Status: not reported.

CB-11. **Macrobenthos Degen: 1997 Count is per m2; 2012 event names and gear.**
- 1997 (ARK-XIII/2): Count = #/m2 of PANGAEA.828341 (102/106), with 'Area' 1.00 as the reference.
- 2012 (ARK-XXVII/2): CRITTERBASE event PS80/176-8 is PS80/176-10 in PANGAEA.828342; PANGAEA gives PS80/165-9 as box
  corer (BC), the others as giant box corer (GKG). CRITTERBASE gives GKG for all 11 (CB/original.xlsx sheet Device:
  PS80/0165-9 = event 10507 in BENTH-MARC, 9 records): CRITTERBASE and PANGAEA disagree. BENTH-MARC: gear corrected in
  `Corrections/record_corrections_manual.xlsx` (GKG -> Box corer), applied (user decision 2026-12-10: follow PANGAEA), flagged.
- Status: not reported (2012 part: to check).

CB-12. **Vedenin et al 2018: SumWet zeros.**
- 180 records with SumWet 0 g/m2 at densities of up to 696 ind/m2, while values go down to 0.0001 g/m2. BENTH-MARC: emptied.
- Checked 2026-12-27 against the authors' tables (abundance https://doi.org/10.1594/PANGAEA.890149, biomass https://doi.org/10.1594/PANGAEA.890150), all
  180 matched by event, name and abundance: 158 have NO value in the biomass table (CRITTERBASE has 0 instead); 20 are 0 or 0.0000 there too (PS27/035,
  047, 053, 070; 2-8 ind/m2: probably below precision); 2 have a weight there: Terebellides gracilis at PS27/064 (sourceID 601011, 5.2768 g/m2) and
  PS27/068 (601109, 0.2739 g/m2).
- Why the 158 have no value is not stated: the paper (https://doi.org/10.1371/journal.pone.0200121) says that all specimens were weighed. So "no biomass
  given", not "not weighed". From the next run on the 20 zeros are kept and flagged (`BIOMASS_ZERO_KEPT` in Recovery), and the 2 weights are
  filled in (corrections file, flagged; user 2026-12-27).
- Status: not reported.

CB-13. **Vedenin et al 2018: start longitude of PS27/017** (also in PANGAEA: see PG-1).
- Records: event 22927, 6. 31.715 E should be ~37.7 E. BENTH-MARC: corrected to 37.74 E (corrections file, flagged).
- Status: same error as PG-1; not reported.

CB-14. **BOEM 2008: SumWet is a sub-subsample weight.**
- 859 records. SumWet = the OBIS copy's SubSampleWeightInGrams (821) or CalculatedWeightInGrams (31), i.e. the weight of
  the weighed sub-subsample (in kg, see OG-2), while Count is the whole haul.
- BENTH-MARC: replaced by the haul weight of the OBIS/GBIF copy (`CB_BIOMASS_FROM_COPY`).
- Status: not reported.

CB-15. **Dataset metadata in CRITTERBASE (sheet Dataset of the export), found 2026-12-11 (`Final/dataset_metadata.py`).**
- Megabenthos Canadian Arctic Archipelago Archambault Cusson: title says "between 1953 and 1958"; its records run
  1953-1977 (2,314 in the final file) and CRITTERBASE's own PANGAEA export (10.1594/PANGAEA.964258) says "between 1953
  and 1977". Macrobenthos Canadian Arctic Archipelago Archambault Cusson: title spelling "Occurence" (PANGAEA.964260:
  "Occurrence").
- Found 2026-12-22: Charrier et al. 2023 Institution "College of Fisheris and Ocean Science" (Fisheries); Macrobenthos Degen keyword
  "Beaufort Sea" (Fram Strait data); Epibenthos North Greenland Piepenburg OwnerCountry "Canada" (Institute for Polar Ecology, Kiel);
  Chirikov Basin Bluhm keyword "Beaufort Sea" (see PG-9).
- The DOI column holds the DOI of a journal article for 27 of 51 datasets (8 times Piepenburg et al. 2011, doi
  10.1007/s12526-010-0059-7), GBIF DOIs for 3, a URL for HLY1601_macro, nothing for 2, while 23 of these datasets have
  a CRITTERBASE export on PANGAEA (PANABIO, 10.1594/PANGAEA.963640) or Zenodo with its own DOI.
- No licence for any dataset (only AccessLevelData "free"); the CRITTERBASE portal could not be reached from here.
- BENTH-MARC: dataset DOIs found by title on DataCite (identical titles; the two above as suggestions in
  `Final/datasets_metadata_suggestions.csv`); article DOIs moved to relatedPublicationDOI; licences from the dataset DOIs.
- Status: to check (title years); not reported (DOI/licence metadata).

CB-16. **Nansen Legacy NW Barents Sea macrofauna (CB "Nansen Legacy (AeN) Q1 Q2 Q3 Q4"): area 0.25 m2 for core
subsamples?** Found 2026-12-12.
- The CRITTERBASE copy gives 0.25 m2 for all 2,514 records (in BENTH-MARC areaSampled after Recovery). The GBIF copy
  of the same dataset (d08d1487-0429-4912-89b8-75ffe764ffd9, same 126 events, same counts: 6,618 vs 6,615 animals) gives
  sampleSizeValue 107.51 cm^2 per record, samplingProtocol "Boxcoring and subsampling with plastic cores (AeN sampling
  protocol v8)" and materialSampleID per core (e.g. "AeN Q3_P5_BC#1_core#5"): each record is one plastic core taken
  from a box core. Plausibility: 52.5 animals per event = ~4,900 ind/m2 per 107.51 cm2 core, but only 210 ind/m2 per
  0.25 m2 (implausibly low for Barents Sea shelf macrofauna). So 0.25 m2 is probably the box corer, not the sampled area.
- Also: CRITTERBASE gives one (station) position per station, the GBIF copy one position per box-core deployment (19 vs
  49 positions, ~200 m apart), and no depth (GBIF: per deployment).
- BENTH-MARC: Recovery now reads the GBIF copy's 107.51 cm2 ("cm^2" spelling added 2026-12-12). The CB copy's 0.25 m2
  is unchanged until the curator decides (deduplicate title choice: CB or GBIF copy; or CB_SAMPLED_AREA 0.010751 m2).
- Status: to check (unconfirmed: method text of the AeN protocol / the publication in eventRemarks, Jordà-Molina et
  al. 2023, not read here).

CB-17. **MAREANO Grab: 16 grab samples have the position, date and depth of a beam trawl station (found 2026-12-16).**
- Records: 733, all records of events 21868, 21871, 21873, 21877, 21883, 21884, 21888, 21889, 21894 (2006), 22002, 22007,
  22011 (2008), 22029, 22034, 22042, 22044 (2009).
- Error: each of the 16 events has exactly the position, date and depth of an event of CRITTERBASE's own MAREANO Beamtrawl.
  The same fauna lists (same taxa and biomass) are in IMR's own dataset imr_mareano_grab (GBIF
  d30a617e-cac3-470c-a070-601376f45d6b) at other positions, up to 65 km away. Example: event 22002 (MAREANO Reference
  Station 297) is at 69.4657 N 15.2703 E, 790 m, 27 Oct 2008; GBIF has cruise 58GS-2008114 grab sample 346 at 68.6528 N
  11.9078 E, 807 m, 14 Oct 2008, where CRITTERBASE has the other grab of Reference Station 297 (event 22003). Beam trawl
  sample 346 of that cruise is at 69.4657 N 15.2703 E. So probably joined on cruise + sample number without the gear.
- BENTH-MARC: the CRITTERBASE copy is removed as a copy of the GBIF dataset, which is kept with its own positions.
- Status: not reported.

CB-18. **MAREANO Grab and Beamtrawl: AphiaID of the neighbouring name in an alphabetical list (found 2026-12-16).**
- Records (ScientificName (User) -> AphiaId): Eulima bilineata -> 102403 Ericthonius difformis (31 grab, 1 beam trawl);
  Ericthonius difformis -> 506600 Ennucula convexa (3 grab); Eunice -> 139800 Eulima bilineata (2 grab, 2 beam trawl);
  Galathea -> 129278 Eunice (3 grab).
- Error: every name has the AphiaID of the name before it in alphabetical order (Ennucula, Ericthonius, Eulima, Eunice,
  Galathea), so a snail became an amphipod. Probably a row shift in a name list. IMR's dataset (GBIF d30a617e) uses the names
  as entered by the user.
- BENTH-MARC: not in the final file (both CRITTERBASE copies are removed as copies of the GBIF datasets).
- Status: not reported.

CB-19. **MAREANO Grab: stations that the IMR datasets in OBIS and GBIF do not have (found 2026-12-18).** (to check)
- Records: 12 stations, 584 records, have no station with the same position, date and depth in the OBIS copy (d556b9d4-7625-4aa2-894d-441eabae47f7);
  315 records have no counterpart in the GBIF copy either. Four checked stations have no similar station in OBIS or GBIF (taxon lists overlap
  49-78 % at best, other depth, 65-150 km away).
- Error (suspected): either CRITTERBASE has samples that IMR did not publish, or their positions or dates are wrong (like the 16 grab samples of
  CB-17).
- Evidence: deduplication review (step 19, run of 2026-12-18). Not checked with IMR.
- BENTH-MARC: the whole CRITTERBASE copy is removed as a copy of the GBIF dataset, these records too.
- Status: not reported.

CB-20. **AphiaIDs of a name that another author gave to another animal (homonyms) (found 2026-12-20).** (to check)
- Records (final file of 2026-12-18): "Leucon" as *Progyrator* (155617, flatworm): 35 (Barents/Kara van Veen grabs 1992-2003 29, Laptev Sea
  Transdrift I 5, Laptev Sea multicorer 2013-2014 1); "Nucula tenuis" as *Pronucula tenuis* Powell, 1927 (607414): 10 (Feder Chukchi 1976 4,
  Kröncke central Arctic 1991 5, Piepenburg Fram Strait 1985 1).
- Error (suspected): *Leucon* Krøyer, 1846 (110414) is a common Arctic cumacean; *Leucon* Uljanin, 1870 is a junior homonym of it.
  *Nucula tenuis* (Montagu, 1808) is *Ennucula tenuis* (140584); Powell's species has its type locality in New Zealand.
- Evidence: the WoRMS records and distributions (REST API, 2026-12-20). Not confirmed by the data holders.
- Also "Musculus" as *Tellina* (138533) in Laptev Sea Transdrift II (Syomin), 3; see OG-61.
- BENTH-MARC: from the next run on corrected to 110414 and 140584 (`Corrections/record_corrections_manual.xlsx`, 2026-12-20; 41 and 10 records at
  the merge), *Musculus* to 138225 (user 2026-12-20: apply).
- Status: not reported.

CB-21. **Mesh sizes of the 83-112 Eastern otter trawl 100 times too large (found 2026-12-28).**
- Records: sheet Gear of the export, "lined 83-112 Eastern otter trawl net" MeshSize 3800 and "unlined ..." 8890; all other gears are in mm (0.3 to 40).
  In the final file `meshSize_mm` is 3,800 in 480 and 8,890 in 372 records (BOEM Beaufort Sea 2008, OBIS f9ad999f-6460-404f-a594-189bafe3b52d, 823,
  filled from the CRITTERBASE copy; global ophiuroid dataset, OBIS c80e637a-8cf3-484a-b6b0-587b1a7893e9, 29).
- Error: 3800 stands for 38 mm (3.8 cm) and 8890 for 88.9 mm (8.89 cm, 3.5 inch).
- Evidence: CRITTERBASE's own description of both nets (sheet Gear): "10.16 cm mesh in wings and body and 8.89 cm mesh in intermediate and codend". Rand & Logerwell 2011, the paper on this survey: "The mesh
  liner was 3.8 cm" for trawls 1-13, unlined nets in trawls 14-26 (doi 10.1007/s00300-010-0900-2, `Recovery/Evidence/`).
- BENTH-MARC: corrected to 38 and 88.9 mm in step 6 (`CB/CB.ipynb`, user 2026-12-30), from the next run on.
- Status: not reported.

CB-22. **Macrobenthos Canadian Arctic Archipelago Archambault Cusson (PANGAEA.964260): numbers per sample and "present" among the densities per m2, and one wrong area (found 2026-12-29).**
- Records: 19 of 6,718 abundances. Printed with * ("sample values used") in the reports: Ctenodiscus 74-557 (1), Urasterias 75-572 (7), Psolus 68-5-4 and 68-5a4 (2 each), Heliometra 69-5c (1), Saduria 70-5b2 (10), Buccinum 73-5b2 (1), Rossia 70-5b2 (1, not in BENTH-MARC).
  Printed as X (present, not counted), given as 1: Halecium and Phakellia 74-555, Galathealinum 75-569. Report 661: Strongylocentrotus 74-742 and 74-745 (1* each), Halichondria 74-748 (X). Station 59-8: a list of specimens without an area (Bylgides,
  Clymenura, Nephtys, Scoloplos 1 each, Cistenides 4); Mytilus "(2)" = empty shells only, no living animal (also a normal record in OBIS 8dbd0669 and GBIF c6ba3acf, without a number). ReferenceArea 1.0 for the sample of 10 Dec 1967 (136 records).
- Error: these are the numbers in the sample (or presences), all other values are per m2. The area of 10 Dec 1967 is 0.39 m2. The PANGAEA page calls all abundances "Total number of individuals per taxon per
  reference area". Copies with the same * values as densities, without a note: OBIS ad96e7c9 / GBIF f2fefe8b (Ctenodiscus, Urasterias, Holothuroidea 75-568) and GBIF 31c8db7d (Psolus twice, Heliometra); for
  these animals the biomass is per sample too.
- Evidence: Wacasey et al. 1977, Fish. Mar. Serv. Data Rep. 41 (https://waves-vagues.dfo-mpo.gc.ca/library-bibliotheque/14239.pdf), p. 98, 101, 109, 112, 115; Wacasey et al. 1979, Can. Data Rep. Fish. Aquat. Sci.
  164 (https://waves-vagues.dfo-mpo.gc.ca/Library/24767.pdf), p. 3-4, 26, 44, 65 and Table 3. Method: values that are no multiple of the sample's factor (1 / area, rounded to 0.5).
- Report 661: Wacasey et al. 1976, Fish. Mar. Serv. Res. Dev. Tech. Rep. 661 (`Recovery/Evidence/wacasey.pdf`), p. 3, 27, 43-44, 47, 50; 241 of 243 values of 1974 equal; typing error: Aricidea suecica 74-743 1358, printed 1384 (p. 45;
  the printed total fits 1384).
- Typing errors against report 205 (Wacasey et al. 1980, Can. Data Rep. Fish. Aquat. Sci. 205, https://publications.gc.ca/collections/collection_2013/mpo-dfo/Fs97-13-205-eng.pdf; all 915 values compared, 911 equal): Aceroides latipes 73-5b1 24, printed 4 (p. 17);
  Priapulus caudatus 73-26 186, printed 168 (p. 33); Eteone barbata one date too early: 12.5 is of 3 Sep 1969, not 29 Jul; 4 is of 9 Jan 1970, not 3 Sep (p. 15).
- BENTH-MARC: numbers per sample moved to `individualCount` (biomass of the copies: g), densities of X and of the shells emptied, shells flagged (user 2026-12-30; `Corrections/record_corrections_manual.xlsx`, step gear, and
  `record_removals_manual.xlsx`), from the next run on. The typing errors and Eteone barbata are left as they are.
- Status: not reported.

CB-23. **Benthos Barents and Pechora Seas Renaud: one area, two dates and one event differ from the source table; taxa above family level are missing (found 2026-12-30).** (to check)
- Records: event 7544 (72.7 N 80.2 E, 1994-09-11, 8 records): sampled area 0.5 m2, the source table has one grab of 0.1 m2 (Arctic_sta159; the neighbouring stations have five). The counts are equal, so either the area and
  the density or the number of grabs is wrong. Event 7517: 1992-07-21, source 1992-07-22; event 7589: 1993-09-15, source 1993-09-16. Event 7628 (73.7 N 54.3 E, 2003-08-01, 71 records) is not in the source table.
- Also: about 212 station x taxon pairs of the source table, mostly "indeterminata" at family level or above (198 of them at the 15 Pechora Sea stations), are not in CRITTERBASE; the OBIS/GBIF copies (OG-97, OG-98) have them.
- Evidence: Andrade et al. 2017, https://doi.org/10.1594/PANGAEA.877932 (136 of 137 events linked by position and counts; density x area equals the source count in 10,714 of 10,715 records).
- BENTH-MARC: values kept as in CRITTERBASE.
- Status: not reported (to CRITTERBASE / AWI and Akvaplan-niva).

CB-24. **Occurrences of megabenthic organisms ... 1800 to 2004 (Benthos ArcOD Sirenko (c), PANGAEA.964113): gear "trawl" also for grab and dredge samples** (found 2026-12-31).
- Records: 10,993 of the 11,091 in BENTH-MARC have a trawl as gear (10,911 "trawl", 80 "Agassiz trawl", 2 "bottom trawl"), 98 a giant box corer.
- Evidence: records matched one to one (taxon, position, day, depth) with the collection catalogue of the same institute (GBIF 98333cb6-6c15-4add-aa0e-b322bf1500ba, doi 10.15468/ej3i4f): the gear group is the same in 1,394 of
  1,876 (74 %); 212 are dredge ("драга") and 112 grab ("дночерпатель") in the catalogue. The sister dataset Sirenko (a) (PANGAEA.964361) has several gears and agrees with the catalogue in 1,180 of 1,237 (95 %); (c) against (a): 1,532 of 1,950.
- BENTH-MARC (user 2026-12-31): the gear stays, but records with "trawl" from this dataset are flagged as uncertain (step 17, `UNCERTAIN_GEAR_BY_DATASET`); where the catalogue or Sirenko (a) has the same record, theirs is kept (step 20).
- Status: not reported (to CRITTERBASE / AWI and the Zoological Institute, St Petersburg).

CB-25. **Abundance and biomass of macrobenthic organisms ... five expeditions to Eurasian-Arctic seas between 1993 and 1995 (Benthos ArcOD Sirenko (b), PANGAEA.964105): positions in degrees and minutes given as decimal degrees** (found 2026-12-31).
- Records: 3,048 in the final file of 2026-12-31, at 135 positions (3,230 and 148 events before the filters). Example: event 7766 is at 78.41 N 134.39 E instead of 78 deg 41' N 134 deg 39' E (78.683, 134.650). The positions are up to 45 km off (median 22 km).
- Evidence 1, the ships' positions: the header of PANGAEA.964105 lists the position of each station. For Transdrift I, II, III and ARK-XI/1 (PS36) 115 stations can be compared (3 more are at whole degrees): the position read as degrees and minutes is the nearer
  one for 113, the position as given is within 2 km for none.
- Exceptions: IK9361-7 (1993-08-10, given 74.59 N 114.32 E, PANGAEA 74.596 N 114.543 E): only the longitude is in minutes. IK9373A-5 and IK9382-4 (both 1993-09-02) have each other's position in PANGAEA, but position and depth of the CRITTERBASE events agree (25 and 46 m, GEBCO 22 and 40 m): only the labels differ, nothing to correct.
- Evidence 2, the fifth cruise (MERA-95, Yakov Smirnitsky, 28 stations, 577 records in PANGAEA): PANGAEA repeats the CRITTERBASE numbers for 19 stations and has unexplained other values for the rest, so it proves nothing. But none of the 56 coordinates has a fraction of
  .60 or more, 10 stations are on land as given (2 when read as minutes), the difference between recorded depth and GEBCO falls from 13 to 3 m (median), and the three stations that another dataset has too (same day, same depth within 1 m) are 0.05 to 1.6 km away
  instead of 4 to 13 km.
- Evidence 3, all cruises: 55 events have the same day and depth as a station in another dataset; read as minutes 54 of them are within 2 km of it, as given 2.
- Consequence: records shared with other datasets could not be found. With the rules of step 20 the corrected positions give 16 to 138 matching records in each of seven datasets (as given: 0 to 9, all at two stations at whole degrees): museum collections and
  compilations that may hold the same samples, and other samples from the same stations. `Deduplicate/shared_records_manual.xlsx`, pairs 355-361.
- BENTH-MARC: corrected and flagged since the evening run of 2026-12-31 (user 2026-12-31; `Corrections/record_corrections_manual.xlsx`, sheet `position_rules`, rule "minutes read as decimals"; IK9361-7 with rows of its own).
- Status: not reported (to CRITTERBASE / AWI and PANGAEA).

CB-26. **Occurrences of megabenthic organisms ... around Svalbard in 1991 (CRITTERBASE "Benthos Svalbard 1991 Piepenburg", PANGAEA.963873): one swept area for all hauls, species names that differ from the publication, taxa left out** (found 2027-01-01).
- Compared with the paper (Piepenburg et al. 1996, Polar Biol. 16:431-446, doi 10.1007/BF02390425; `Recovery/Evidence/BF02390425.pdf`) and the authors' own table of the same 25 hauls (PANGAEA.815750 = GBIF 2397e566-062d-4dd9-96cb-f65d9d5ad757); both PANGAEA files carry the same haul labels (PS19/040-2 ...).
- Error 1, area: 2,085 m2 for every haul (993 records in the final file of 2026-12-31). Table 1 of the paper gives an estimated swept area per haul: 1,300 to 15,900 m2 for the 20 Agassiz trawl hauls and 63,100 to 83,200 m2 for four bottom trawl hauls; no value for station 125. None is 2,085.
- Error 2, names (to check: a mistake or a later re-identification? no explanation found in the PANGAEA description). Six species of the paper (Table 2) and of PANGAEA.815750 have another name in exactly the same hauls: *Anonyx nugax* -> *A. sarsi* (8 hauls), *Korethraster hispidus* -> *Leilaster radians* (4),
  *Lophaster furcifer* -> *L. verrilli* (4), *Eudendrium ramosum* -> *E. armstrongi* (3), *Pista maculata* -> *P. elongata* (1), *Dacrydium vitreum* -> *D. viviparum* (1). The CRITTERBASE names are not in the paper.
- Left out: most taxa named only as "sp.", "spp." or a family, e.g. *Molpadia* sp. (16 hauls), *Henricia* spp. (13), Ascidiacea (10), *Gorgonocephalus* spp. (10).
- BENTH-MARC (user 2027-01-01; since the run of 2027-01-01, 22:02): area replaced by that of the haul, empty and flagged for station 125 (step 16, `CB_AREA_PER_HAUL`); the 21 names corrected to the published ones, flagged (`Corrections/record_corrections_manual.xlsx`);
  GBIF 2397e566 is a copy of this dataset (pair 55): 838 of its records removed, 140 that CRITTERBASE leaves out kept.
- Status: not reported (to CRITTERBASE / AWI and PANGAEA).

CB-27. **Occurrences of megabenthic organisms ... western Fram Strait in 1985 (CRITTERBASE "Benthos Northeast Greenland 1985 Piepenburg", PANGAEA.963877): one swept area, 2,085 m2, for all hauls** (found 2027-01-01).
- Evidence: Piepenburg 1988 (doi 10.2312/BzP_0052_1988; https://epic.awi.de/26229), Tab. 3.1, pp. 16-17, gives the swept area of each of the 17 Agassiz trawl hauls: 2,500 to 10,200 m2, none 2,085 (PS07/525 6,000; 526 5,600; 528 4,550; 531 2,500; 532 2,500; 533 3,200; 534 3,500; 535 4,500; 536 5,400;
  537 4,700; 539 3,800; 540 3,200; 541 2,700; 542 3,000; 544 4,100; 545 5,700; 546 10,200). The report calls them rough estimates. The same 2,085 m2 is in CB-26.
- Records: 859, in the final file of 2026-12-31 under three datasets, because the deduplication copied the area: 229 in this dataset, 611 in Arctic Ocean Diversity (GBIF 84b72ee4-f762-11e1-a439-00145eb45e9a), 19 in OBIS c80e637a. 680 of them have a count (the raw catch of the haul, OG-8):
  count / 2,085 m2 gives a density 1.2 to 4.9 times too high.
- Names (the same change as in CB-26): *Pista elongata* (8 hauls), *Anonyx sarsi* (4), *Leilaster radians* (2), *Lophaster verrilli* (1) where GBIF 84b72ee4 (Arctic Ocean Diversity) has *Pista maculata*, *Anonyx nugax*, *Korethraster hispidus* and
  *Lophaster furcifer* in exactly the same hauls (GBIF 8e6636ad too, in the hauls that it has). The species list of Piepenburg 1988 (pp. 41-44) has the same four
  names, and none of the CRITTERBASE names was found in the report. Also *Dacrydium viviparum* (1 haul, no counterpart in the other copies): the species list has *D. vitreum* (printed "Dacridium").
- BENTH-MARC: area replaced by that of the haul (step 16, `CB_AREA_PER_HAUL`, user 2027-01-01; since the run of 2027-01-01, 22:02); the 16 names corrected to those of the report, flagged (`Corrections/record_corrections_manual.xlsx`).
- Status: not reported (to CRITTERBASE / AWI and PANGAEA).

CB-28. **Occurrences of megabenthic organisms ... Canadian Arctic seas in 2007 and 2008 (CRITTERBASE "Megabenthos Canadian Arctic Archambault", PANGAEA.964256): an average given as the area of every haul** (found 2027-01-01). (to check)
- Records: 657 in the final file of 2026-12-31, all with 370 m2 (30 hauls), none with a count, density or biomass.
- Evidence: Roy et al. 2014 (doi 10.1371/journal.pone.0100900, section 2.3) calculated the towed area per station; the average of their 78 stations of 2007 to 2011 is 372 (standard deviation 161) m2. So 370 is probably that average, and the real areas differ per haul.
- BENTH-MARC: nothing changed.
- Status: not reported.

## PANGAEA

PG-1. **PANGAEA.890149 / 890150 (Vedenin et al. 2018, macrobenthos, three expeditions to the Central Arctic):
start longitude of event PS27/017 (PS2444).**
- Start 82.4833 N 31.715 E, end 82.4867 N 37.758 E 3.5 h later (6 deg of longitude = 87 km: impossible on station).
  Paper (doi 10.1371/journal.pone.0200121) Table 1: 82.487 N 37.740 E. GEBCO: 3,353 m at 31.7 E, 2,404 m at 37.74 E;
  recorded depth 2,562-2,566 m. Start longitude typo (31 for 37).
- Status: not reported.

PG-2. **PANGAEA.964127 (Syomin, CRITTERBASE export): SampledArea 1.0 m2 for multicorer tubes.** See CB-9.
- Status: same error as CB-9; not reported.

PG-3. **PANGAEA.964261 (Carey polychaetes, CRITTERBASE export): Count 10 x too high.** See CB-3. (This export has no
depth column; the depth error CB-1 is in CRITTERBASE only.)
- Status: same error as CB-3; not reported.

PG-4. **Licence of older PANGAEA datasets: PANGAEA (DataCite) CC-BY-3.0, GBIF CC-BY-4.0.**
- 108 PANGAEA datasets in BENTH-MARC (published 1994-2012, one 2025) have rightsList CC-BY-3.0 in their DataCite
  metadata, while GBIF lists CC-BY-4.0; 107 of the 108 GBIF records carry the comment "Import script set license to
  CC_BY_4_0" (GBIF's licence import, 2016-08-18). Which licence applies is for PANGAEA/GBIF to settle.
- BENTH-MARC: GBIF's value kept (`PANGAEA_LICENSE_FROM` = "gbif" in `Final/dataset_metadata.py`, user decision 2026-12-23); the
  sources sheet of `Final/datasets.xlsx` names the other value.
- Status: to check.

PG-5. **PANGAEA datasets in GBIF and OBIS: the depth in the sediment is given as the water depth (found 2026-12-17).**
- Records: 6,951 of the 7,254 PANGAEA records with a depth, where GEBCO is deeper than 20 m, have a depth below 10 % of GEBCO (final file, run of
  2026-12-15). Datasets: GBIF 56973e1f-6948-41d5-ac31-92f217c27216 (2,327; doi 10.15468/knstxd), 3c7acb16-6ea4-400c-8d3d-21c952abef4b (922;
  doi 10.15468/fum6wz), cf9db3d8-f307-4b3e-a5d8-632450237fe8 (41; doi 10.15468/hrbazu); OBIS 64f3e2d5-9e2c-4e18-ad50-3847d62152db (1,424),
  1bcef367-cb04-4cf6-ab1e-eab1c2b0172a (1,144), b922024c-ae33-45dd-88fc-70c82d65b365 (1,073), e830dc46-156e-4646-ba4c-6d305580f167 (19). The
  GBIF copies of these four (7afab8e4, d57e9bb1, 6cb8c26e, a9832425) also have 0 m; the OBIS copies of the first two GBIF datasets have no depth.
- Error: PANGAEA's column "DEPTH, sediment/rock" is exported as `minimumDepthInMeters` / `maximumDepthInMeters`, e.g. 0-6 m for cores taken in
  270-1,067 m of water.
- Evidence: parameter list of PANGAEA.735534, .735538 and .726551 (all "DEPTH, sediment/rock"); the OBIS field `bathymetry` is 38-2,579 m for the
  same records. The other PANGAEA tables were not opened one by one.
- BENTH-MARC: the three GBIF datasets and their OBIS copies are removed from the next run on (see PG-6). In the other PANGAEA datasets the
  depth is kept and the record flagged from the next run on (user 2026-12-17; end of `GEBCO/GEBCO.ipynb`) where the depth is less than 20 % of
  `gebcoDepth` and GEBCO is deeper than 20 m: 3,662 records, the 3,660 of the four OBIS datasets (all 0 m) and 2 of "Ocean margin exchange project
  (OMEX I)" (33402693-a77d-443e-87a7-f9597315f76c; 10 and 30 m where GEBCO has 115 and 200 m; for these 2 the cause is not confirmed).
- Status: not reported.

PG-6. **Fossil ostracods from sediment cores published as occurrences without a sign that they are fossils (found 2026-12-17).**
- Records: 3,432 in the final file of 2026-12-15, from sediment cores and drill holes in GBIF 56973e1f (2,522), 3c7acb16 (719) and cf9db3d8 (191), the
  datasets of PG-5. 2,626 of them lie more than 10 cm below the seabed; 66 have no depth, and their titles say Pleistocene to Miocene. The other 740
  are from the top 10 cm and may be recent.
- Error: `basisOfRecord` is OCCURRENCE, not FOSSIL_SPECIMEN, and the fields for geological age are empty. The date is that of the coring.
- Evidence: titles of the source tables and papers: "Ostracod palaeoecology and environmental change in the Laptev and Kara seas (Siberian Arctic) during
  the last 18 000 years" (PANGAEA.735534-735538), "Reconstructing late Quaternary deep-water masses in the eastern Arctic Ocean using benthonic
  ostracoda" (PANGAEA.726550-726552), "Pleistocene to Miocene ostracodes from ODP Hole 104-642B" (PANGAEA.742572).
- Possible doubles: core PS51/154-11 is in two tables, PANGAEA.735537 (697 records) and PANGAEA.745832 (478); 94 combinations of name and depth are the same.
- BENTH-MARC: the three datasets and their OBIS copies (cdcddae2-a8e0-4c86-9e8d-f85134876937, c35394b6-edde-4c01-8341-db735bac11c7,
  b58d5ca0-1af8-48b3-993d-6c89742bb0d2) are removed from the next run on (user 2026-12-17; decision = remove in `Datasets/datasets_GBIF_OBIS_manual.xlsx`).
  With them go 325 records that are not from cores: 237 ostracods from surface sediments of the Laptev Sea (PANGAEA.745670, .745729, .745768, .745769),
  82 of meiofauna in Kongsfjorden (PANGAEA.552218) and 6 of macrozoobenthos in the Lena River mouth (PANGAEA.422570).
- Status: not reported.

PG-7. **Isotope tracer experiment (Guilini et al. 2011): numbers that are probably not counts of a whole sample (found 2026-12-17).** (to check)
- Records: PANGAEA.772855 (GBIF e3e7d484-ce24-4836-b4a2-c2d92d5bf193), 95 nematode records, 79 of them exactly 100; PANGAEA.772793 (GBIF
  2821b001-4609-4eac-ba6a-85ecc39731b3), 63 records, all multiples of 4.
- Suspected: the first number is the nematodes picked for the isotope measurement (the table's only other variable is their delta 13C); the second is a
  subsample multiplied by 4. Both columns only say "[#]".
- Evidence: the two tables. The paper (Guilini et al. 2010, doi 10.4319/lo.2010.55.5.1977) was not read.
- BENTH-MARC: kept as counts, flagged from the next run on (user 2026-12-17; `COUNT_DATASET_DOUBTS` in Recovery).
- Status: not reported.
PG-8. **Meiobenthic assemblages colonizing artificial soft sediments at 20 m depth in Arctic glacial Kongsfjorden (doi 10.1594/PANGAEA.552218; GBIF 6f82b994-f762-11e1-a439-00145eb45e9a): event elevation -99 m, title 20 m (found 2026-12-21).** (to check)
- Records: 114 (final file of 2026-12-18), one event at 78.9728 N, 11.4892 E, without any depth field; the event's elevation is -99 m.
- Error (suspected): the title says the sediments were placed at 20 m depth; GEBCO 2026 gives 2 m at the position. Either the elevation or the position is wrong.
- Evidence: the GBIF records (harvest of 2026-12-18); the PANGAEA page and the paper were not read.
- BENTH-MARC: no depth (user 2026-12-21): `ELEVATION_NOT_DEPTH` in `GBIF/GBIF.ipynb` keeps the negative elevation of this dataset from being used as depth.
- Status: not reported.

PG-9. **PANGAEA.964254 (Bluhm, CRITTERBASE export "Benthos Chirikov Basin ArcOD Bluhm"): title and abstract say "Beaufort Sea" (found 2026-12-22).**
- Records: all 1,321 (final file of 2026-12-21), 29 stations at 64.08-64.97 N, 168.0-169.87 W: the Chirikov Basin, northern Bering Sea
  (as the CRITTERBASE dataset name says), not the Beaufort Sea.
- Error: title "... van Veen grab samples taken in the Beaufort Sea in 1986 and 2002" and abstract "29 stations located in the Beaufort Sea at
  water depths of 32-49 m" (DataCite record of 10.1594/PANGAEA.964254, read 2026-12-22). The CRITTERBASE export (`CB/original.xlsx`, sheet
  Dataset) has the same title and the keyword "Beaufort Sea".
- BENTH-MARC: datasetTitle and citation keep the source's wording (Final/datasets.xlsx).
- Status: not reported.

PG-10. **Abundance of megabenthic species in trawl catches ... ARK-VIII/2 (PANGAEA.815750; GBIF 2397e566-062d-4dd9-96cb-f65d9d5ad757): the GBIF copy is incomplete** (found 2027-01-01).
- The PANGAEA table has 336 taxa in 25 hauls, the GBIF copy 236 names. 99 names of the table, with 382 finds, are not in GBIF, among them all fish but also *Nephtys caeca* (15 hauls), *Harmothoe* (14) and *Astarte crenata crenata* (13).
- GBIF publishes the zeros of the table (= absent) as occurrences, and its "organismQuantity" is empty: the abundance classes of the table (+ rare, ++ common, +++ abundant) are lost.
- BENTH-MARC: the absences are removed (step 18); the rest is not changed.
- Status: not reported.

PG-11. **OBIS compilations "PANGAEA - Data from ..." (64f3e2d5-9e2c-4e18-ad50-3847d62152db marine animal ecology @ AWI, 1bcef367-cb04-4cf6-ab1e-eab1c2b0172a
Northern North Atlantic, b922024c-ae33-45dd-88fc-70c82d65b365 HERMES, e830dc46-156e-4646-ba4c-6d305580f167 ZISH): every record has ONE date for its whole table** (found 2027-01-01).
- Records: 3,106 of the 3,675 records of these compilations (and OMEX, 33402693-a77d-443e-87a7-f9597315f76c) are also in GBIF datasets made of one PANGAEA table each (same table in
  `collectionCode`, same `catalogNumber`, all densities equal). 1,824 of them have another date there, 1,122 another year. In the final file of 2026-12-31: 1,248 records with another date
  (1,122 another year), and 693 records that are there twice, because the dates do not match.
- Evidence: PANGAEA.96688 (doi 10.1594/PANGAEA.96688) covers 1984-09-01 to 1986-07-11, with a date per station (e.g. GIK23004-3, 1985-07-23); OBIS gives 1984-09-01 for all records.
  PANGAEA.351152 starts 2002-07-02: OBIS gives that day for the samples of 2003 too. PANGAEA.734952 covers 1995-07-24 to 1998-07-21 (its page, read 2027-01-01): OBIS gives 1996-08-02 (not the first date, but that of station OD-008-05) also for stations of 1995 (77.51 N 139.995 E: 1995-07-30 in the
  single table, in Arctic Ocean Diversity 2009B2 and in the Ophiuroidea collection of ZIN). The single GBIF tables have the dates of the stations.
- BENTH-MARC (user 2027-01-01; since the run of 2027-01-01, 22:02; `Datasets/pangaea_tables.py`): date of the same record or station from the single table, flagged; other dates kept and flagged; records that are also in the single table are removed. 569 records are only in the compilations; for 509 the date of the station is known from the single table (318 differ, 205 in the year).
- Also in these compilations: `samplingEffort` holds the unit of the value ("#/m**2", "%", "#", "#/l"), not an effort (all 2,975 records in the file of 2026-12-31).
- Status: not reported. See also PG-5 (the same compilations give the depth in the sediment as water depth) and OG-85 (the same error, found earlier, with more evidence).

PG-12. **Meiofauna and nematode tables of Van Gaever et al. (PANGAEA.777191 to 777196): the "counts" are densities per 10 cm2; and the nematode table PANGAEA.803129 is ten times too high** (found 2027-01-01).
- Tables (GBIF dataset, records in the harvest of 2026-12-18): 777191 30cbd2cc-136f-48f7-b8c7-6bd6474ff58a (163); 777192 74557d01-7001-4862-860c-bd188f20ab15 (56); 777193 f4d54717-969b-43b4-954f-323be1956fae (194); 777194 851602bd-a9eb-48c0-9f3b-1fa13babbd85 (37); 777195 a65616ac-83a5-491a-9c14-9db8a26c0e91 (124); 777196 4f546e51-1449-4f5a-a927-3c6fdc505b9b (19). GBIF gives `organismQuantityType` "individuals" and no area;
  all six pages say "Numbers are total abundances per 10 cm**2" in their comment (read 2027-01-01).
- PANGAEA.803129 (GBIF 3e72d7ea-09bf-4f0c-91c0-8ef306a5b9a1, 339 records, unit #/m2, "original unit = # / 10 cm**2"): the same samples, 10,000 times the numbers of 777191, 777193 and 777195. From 10 cm2 to 1 m2 is 1,000 times.
- Evidence: Van Gaever et al. 2009 (Deep-Sea Research I 56:772-785, doi 10.1016/j.dsr.2008.12.015; open copy archimer.ifremer.fr/doc/00000/7484), table of densities, nematodes per 10 cm2, mean (SD): Nyegga reduced sediment 288 (27),
  PANGAEA.777193 gives 306 and 258; PANGAEA.803129 gives 3,043,987 and 2,567,300 per m2, i.e. 3,044 and 2,567 per 10 cm2. Storegga Siboglinidae 39 (21): PANGAEA.803129 537 and 160 per 10 cm2. So 777191 to 777196 are right and 803129
  is ten times too high. The other 93 PANGAEA tables with densities in the harvest state no "original unit" on their pages.
- BENTH-MARC: in the file of 2026-12-31 470 records of these six tables have the density in `individualCount`, and 163 records have a density ten times too high, which also filled records of 777191 and 777193. Since the run of 2027-01-01, 22:02 (user 2027-01-01): the six tables are densities per 10 cm2 (`Recovery/count_density_manual.xlsx`), 803129 is divided by 10 and flagged (`DENSITY_TOO_HIGH`), and the records that 803129 shares with
  777191, 777193 and 777195 (327 at the same stations; equal within the rounding of 500 ind/m2) are kept once, from 803129. Nine more have a wrong station there (PG-13).
- Status: not reported.

PG-13. **Nematode abundance in cold seep sediments of the Nordic Margins (PANGAEA.803129, GBIF 3e72d7ea-09bf-4f0c-91c0-8ef306a5b9a1): a core of the Håkon Mosby Mud Volcano under a station of the Storegga Slide** (found 2027-01-01).
- Records: 9 (gbifID 872021241, 872185284, 872384474, 872403418, 872644676, 872692181, 873003872, 873016923, 1849426932), event VKGD275/PC-5, 64.754475 N 4.981208 E, 2006-05-31T22:56, 746 m.
- Evidence: the table has two rows with this event. The second gives the habitat "mud volcano; highly reduced; centre bacterial mat sediment" (the first and VKGD275/PC-6: "bioturbated"), and its nine densities, divided by 10 (PG-12), equal the nine
  of a core in PANGAEA.777191 at 72.0052 N 14.723 E, 2006-06-06T00:01 (Halomonhystera 539.4 and 539 per 10 cm2, Prochromadorella 45.6 and 46, Sabatieria 24.4 and 24, Monhystera 16.4 and 16, Draconematidae 13.3 and 13). PANGAEA.777195, the table of the
  Storegga Slide, has one core for VKGD275/PC-5 (56 nematodes per 10 cm2, not 646), and Van Gaever et al. 2009 (doi 10.1016/j.dsr.2008.12.015) give 41 (SD 22) meiofauna animals per 10 cm2 for this site, the mean of the two cores.
- BENTH-MARC: in the file of 2026-12-31 with the wrong position; the same core is there a second time, at the right position, from PANGAEA.777191. The nine records are removed (`Corrections/record_removals_manual.xlsx`, user 2027-01-01; since the run of 2027-01-01, 22:02).
- Status: not reported.

PG-14. **Abundance of macrobenthos in the Arctic Ocean (Deubel 2010, PANGAEA.734952; GBIF 7c425360-f762-11e1-a439-00145eb45e9a): the numbers of 89 of the 284 taxa stand under the name of their neighbour in the alphabetical list** (found 2027-01-01).
- Records: 609 of the 1,671 values of the table (79 box cores, 1995-1998). The same table is in the bundles "PANGAEA - Data from marine animal ecology @ AWI" (OBIS 64f3e2d5-9e2c-4e18-ad50-3847d62152db, GBIF 7afab8e4-93ad-49fb-b0f8-ed6665a35ad4), with the same error.
- Error: names and numbers look sorted in two ways. Where the numbers belong to "Genus sp., species a, species b", the names read "species a, species b, Genus sp.". So *Yoldiella* sp. became *Y. annenkovae*, *Y. annenkovae* became *Y. frami*, and the last species became "sp.";
  the same in Bathyarca, Chone, Cuspidaria, Desmosoma, Gnathia, Ilyarachna, Leptognathia, Lumbrineris, Munna, Myriochele, Nicomache, Ophelina, Praxillella and others. Also Spionidae (23 values) as *Spiophanes kroyeri*.
- Evidence: the printed tables A-2.1 to A-2.7 in Deubel 2000 (Ber. Polarforsch. 370, doi 10.2312/BzP_0370_2000, p. 132-139), from which the PANGAEA table was made. Example, core St049a: thesis *Yoldiella annenkovae* 40, *Y. frami* 660, *Bathyarca frielei* 28, *Bathyarca* sp. 112;
  PANGAEA *Y. frami* 40, *Y. fraterna* 660, *B. glacialis* 28, *B. frielei* 112. The text of the thesis (p. 39) also names *Y. frami* as the dominant species there. Of 242 values compared by eye (tables A-2.2 and A-2.3, 38 taxa) 70 agree with PANGAEA and 217 with the ArcOD version of the same data
  (GBIF 4aeef7f2-a35b-405e-bcc6-7024a251ddab). Over all 79 cores, 74 of the 89 names have exactly the numbers of another name in ArcOD; the others were judged by the thesis and the order of the list. The GBIF copy equals the table at PANGAEA (1,454 of 1,454 values): the error is at PANGAEA, not in GBIF.
- BENTH-MARC: in the file of 2026-12-31 (about 500 such records of the GBIF copy, at least 191 of them next to the right record of ArcOD; more from the OBIS bundle). Since the run of 2027-01-01, 22:02 the wrong rows are removed in all copies (`Corrections/misplaced_rows.py`, user 2027-01-01); the right ones come from ArcOD. Five values of
  *Artacama proboscidea* (here as *Astarte acuticostata*) are lost: ArcOD does not have them.
- Status: not reported.

## OBIS / GBIF datasets (report to the publisher via the dataset contact; OBIS node / GBIF)

OG-1. **AMBON 2015 benthic epifauna (OBIS ab06f0c6-3de3-447a-b339-a8517f2c95ed; GBIF a983a1df-ed19-4fe8-9d1e-47fa9c29dd56;
IPT https://ipt-obis.gbif.us/resource?r=ambon_benthicepifauna_2015).**
- MoF types 'Abundance_[#/m3]' and 'Biomass_[mg dw/m3]' with unit 'Number per m3' (NERC P06 UPMM) come from the AMBON
  zooplankton template; measurementRemarks give the real units: count per 1000 m2, g wet weight per 1000 m2.
- Each taxon x haul is published as two occurrences (one with the abundance, one with the biomass).
- The GBIF copy has no values.
- BENTH-MARC: units from the remarks (`MOF_RULES_BY_REMARKS`).
- Status: not reported.

OG-2. **BOEM Beaufort Sea 2008 (OBIS f9ad999f-6460-404f-a594-189bafe3b52d; GBIF 2b87bd63-7431-4ba1-a728-4821d20e282e).**
- dynamicProperties weights 'SubSampleWeightInGrams', 'CalculatedWeightInGrams', 'AverageWeightInGrams' are in kg, not g:
  individualCount x AverageWeightInGrams / swept area reproduces Rand & Logerwell 2011 (Polar Biol. 34:475-488,
  doi 10.1007/s00300-010-0900-2) Table 4 kg/ha exactly (snow crab 86.54, Ctenodiscus 34.73, ...).
- The only weight given per record is the sub-subsample's, while individualCount is the whole haul; there is no haul
  weight. Taxa not counted (69 records per copy) have no factor to the haul in the record.
- BENTH-MARC: haul weight in kg derived (`RACE_HAUL_BIOMASS`; uncounted taxa via the haul factor, flagged).
- Status: not reported.

OG-3. **Sizing Ocean Giants (OBIS 4a058eda): MoF 'Mass' lost decimal points.**
- 623 records: MoF value 115 kg where dynamicProperties 'Mass (kg)' gives 11.5 kg. BENTH-MARC: dynamicProperties first.
- Status: not reported.

OG-4. **Red king crab survey data from Finnmark (OBIS fc916b68-c0ac-4bdc-ad5d-05bd4499b1f7, GBIF b130cc5e-c16d-4eff-a7e8-37834ec7b8e6): biomass 0 kg.**
- 5,375 records with 0 kg and counts of 1-3,146 crabs (289 camera observations; 2,914 with ten crabs or more): not a weight. The publisher does not say
  why. The same in the GBIF copy (5,382, of which 7 have a count of 0).
  BENTH-MARC: emptied, in both copies.
- Found 2026-12-27: IMR2020612-65041-233889 (GBIF 6392861693, traps, 2020) has 5,076 kg for 2 crabs, probably 5.076 kg (the median is about 1.3 kg per
  crab). And 7 records with 0 crabs and 0 kg are published as occurrences (GBIF issue INDIVIDUAL_COUNT_CONFLICTS_WITH_OCCURRENCE_STATUS; GBIF 6392861865,
  6392864324, 6392865778, 6392867398, 6392866964, 6392868308, 6392869307); the metadata says that king crab cruises also record absence stations.
  BENTH-MARC, from the next run on (user 2026-12-27): 5.076 kg, flagged (corrections file, both copies); the 7 records removed (removals file; the
  OBIS copy does not have them).
- Status: not reported.

OG-5. **CAISN: benthic invertebrates in four ports of the Canadian Arctic, "Steensby Inlet" (OBIS 37406772; GBIF
ac6fd346).**
- individualCount holds only decimals 0.00001-9.69 (possibly wet weight g), not counts; not in Goldsmit et al. 2014
  (doi 10.3391/ai.2014.9.3.08), whose 3 ports have whole counts. 398 values. BENTH-MARC: emptied, flagged.
- Status: not reported.

OG-6. **Deep-sea Meiobenthos (OBIS 58e9b3ef): counts are percentages.**
- Genera add up to 82-95 per station: percentages, not counts (136 values). BENTH-MARC: emptied, flagged.
- Status: not reported.

OG-7. **PANGAEA - Data from Global environmental change: the Northern North Atlantic (OBIS 1bcef367; SFB313).**
- 419 records with SampleSize = % : individualCount holds percentages. BENTH-MARC: emptied, flagged.
- Status: not reported.

OG-8. **On the composition of the benthic fauna of the western Fram Strait (OBIS 1d7b68ff; GBIF 8e6636ad).**
- SampleSize label "ind per 1000m2" is wrong: values are raw catches per 3 m Agassiz trawl haul (station sums match
  Piepenburg 1988, Ber. Polarforsch. 52, Table 4.1 "Indiv", not the per-1000 m2 "EFI").
- basisOfRecord is PreservedSpecimen in both copies (found 2027-01-01), but the counts are trawl catches, not specimens in a collection. BENTH-MARC: value kept,
  the counts treated as catches (`CATCH_COUNTS` in `specimen_counts.py`).
- Two stations (78.49 N 4.92 W 530 m; 78.72 N 4.81 W 780 m; 113 records) hold only multiples of 10 and match no haul.
- Found 2026-12-21 by the per-sample divisor test in Recovery: four more hauls have one common divisor: 80.00 N 5.78 W 370 m (all values
  multiples of 5, mostly 25-100), and 79.34 N 11.00 W, 79.65 N 10.95 W, 79.71 N 13.65 W, 160-230 m (all even, 16-17 different values each).
  Explained by the paper (doi 10.2312/BzP_0052_1988; https://epic.awi.de/26229), p. 21: from catches of mostly soft sediment a subsample of 20-50 %
  was sieved (5-10 % where there were many small animals); p. 24: numbers and weights of subsamples were scaled up to the whole catch. Multiples of
  5 = a 20 % subsample, even = 50 %. So not an error of the publisher, but the values are not the animals counted, and the dataset does not say so.
- BENTH-MARC: read as counts; the 2 stations flagged, and since 2026-12-21 (user) the four hauls too ("count extrapolated: ..."; `COUNT_VALUE_DOUBTS`).
  301 records over both copies (OBIS and GBIF).
- Status: not reported.

OG-9. **BenthosBarentsSeaPolarstern1991 (OBIS ddb391eb; GBIF 9af2981b).**
- ObservedWeight has no unit (it is g AFDM/m2, Bluhm et al. 1998); Table 1 values 0.63 and 7.76 contradict the
  paper's text. BENTH-MARC: unit set, those values flagged.
- Status: not reported.

OG-10. **ObservedWeight / observedindividualcount without unit (dynamicProperties).**
- 'observedindividualcount' is a count in some datasets and a density in others, with no unit (22 datasets, e.g.
  Svalbard-Makarov 739c0486/9bfd4499, Young Sound 2f6e3dbd/78fb84f9, Chukchi 1986 3dbbeff2/bffa8458, Lomonossov
  51078b37/4aeef7f2). 'ObservedWeight' has no unit in 5 datasets (mg/m2, g dw/m2, g AFDM/m2, g/m2 by publication).
  The ArcOD bundle "Alaska Ocean Observing System" (OBIS 708b76e0) repeats Kroncke 1994 and Bluhm 1998 records without
  units. Decisions with evidence: `Recovery/observedindividualcount_manual.xlsx`, Recovery `BIOMASS_UNIT_BY_DATASET`.
- Status: not reported.

OG-11. **IPOE_Schnack_Polychaeta (GBIF 771ca2ae; OBIS 53172248): gear of 2 events.**
- Events IPOE-4220_37-16 and IPOE-4233_37-20 are 0.0078 m2 multicorer tubes (Schnack 1998) but labelled "Box core".
- BENTH-MARC: gear corrected to "Multicorer" in both copies (24 records each; matched by position, the records have no
  eventID; `Corrections/record_corrections_manual.xlsx`, step gear, flagged).
- Status: not reported.

OG-12. **Greenland macrobenthos 2006 (OBIS 34370444; GBIF ddf006f2): taxa missing.**
- Some taxa of Sejr et al. 2010 (doi 10.1007/s00300-009-0717-z) are missing, e.g. Polydora at station 5. (to check)
- Status: to check.

OG-13. **Equinor cold-water coral surveys on the Norwegian continental shelf (GBIF a494949a-1df7-4983-b422-451ff5905052).**
- Records: 1,017 = 3 per surveyed location (339). Desmophyllum pertusum is published twice per location, as % living
  coverage (occurrenceID ..._CR_C) and as living area in m2 (..._CR_LA); the third record is Alcyonacea per 25 m2
  (..._CG), a different taxon and not a duplicate.
- Error 1: two occurrences for one coral observation. Error 2 (to check): location ST15906_006 has 30-50 % coverage but
  0 m2; at all other locations the two values are both zero or both above zero. The 0 m2 is probably the wrong value: its
  organismRemarks say "Lophelia, Paragonia and other marine growth".
- Not an error, but a loss: most quantities are ranges as text (e.g. "40-60", ">100"); GBIF's interpreted
  organismQuantity is empty for them, only verbatim.txt has them.
- Evidence: GBIF download of 2026-12-12 (occurrence.txt, verbatim.txt); dataset doi 10.15468/xq8pcy, its description
  names both measures for coral reefs. Checked 2026-12-15.
- BENTH-MARC: handled in GBIF/GBIF.ipynb since 2026-12-15 (`PAIRED_MEASUREMENTS`; tested on copies, in the data from the next
  run): the % record is kept with both values in occurrenceRemarks, the m2 record is dropped (339; 281 of them were in the
  final of 2026-12-15); ST15906_006 is kept as a presence and flagged.
- Status: not reported.

OG-14. **Arctic Ocean Diversity (GBIF 84b72ee4-f762-11e1-a439-00145eb45e9a): possible longitude sign error.** (to check)
- Records on 13 Sep 1993 at 79.18 N -119.9 (W) with depths 12.5-1,000 m; Polarstern ARK-IX/4 station 54 was at
  79.19 N 119.94 E that day. Not checked further.
- Status: to check.

OG-15. **Gear field (samplingProtocol / gear) holds text that is not a gear.**
- Records (Recovery scratch run_factor2, 2026-12-10): 424, in 11 datasets. Royal BC Museum - Invertebrates
  Collection (GBIF 34fbcf59-d9bb-47e7-9672-99e13ea8c736): vessel names and collector notes ("Vessel Name: Ocean
  Harvester", "Note: B Knoth of NOAA; ...", 24); Nansen Legacy JC2-2 isotopes (GBIF 81044171, 9dc3268c), JC2-2
  macrobenthos (GBIF 7476db25), JC3 macrobenthos (GBIF 1a8e24f2): sampling-protocol versions (278); Vannmiljø -
  artsforekomster (GBIF 46293000-ddd1-4c32-a1e7-b5e793223ecd): a reference "Hassel et al. (2013)" (74) and "PAH i
  biologisk materiale (marint)" (14); HHUMTL22 cruise (GBIF dc1bb3e9): a DOI (28); ICES VME (GBIF 5a6d2961): "NT"
  (2); Loxton et al. Schizoporella (GBIF a533720f): "Method01" (2); New Brunswick Museum - Mollusca (GBIF 84a6d076):
  a cruise name (1); ANSP Malacology (OBIS 8ea620e9): "Ribbed" in samplingProtocol (1). Added 2026-12-11 (user):
  "Nansen Legacy sampling protocol v10. 10.3.5 Metazoan meiofauna analysis" (2,266: "Meiofauna collected during the
  Nansen Legacy Project in the Barents Sea" 1,169, "Meiobenthos Barents Sea Nansen Legacy" 1,097) and "Legacy, T. N.
  (2020). Sampling Protocols: Version 1. ..." (doi 10.7557/nlrs.5715; 80, benthic macro- and megafauna of the
  Barents Sea): a protocol section or citation instead of the gear.
- Error: these values name a vessel, collector, protocol version, reference or cruise, not the sampling gear. Two
  Royal BC Museum notes contain a gear code ("OTB" = otter trawl, bottom; "ote").
- BENTH-MARC: strings marked `not a gear` in `Gear/gear_categories_manual.xlsx` (user, 2026-12-10) are emptied in
  Recovery, which then fills a gear from other sources where it can; the two notes with a code are categorised trawl,
  flagged uncertain.
- Status: not reported (minor; metadata quality).

OG-16. **Licence conflicts between a dataset's own statements (found 2026-12-11, `Final/dataset_metadata.py`).**
- Amphipod distribution data from the North Atlantic and Arctic waters (OBIS 88bb5351-cbed-4448-abf8-fdeae8b1abaf):
  OBIS rights statement CC-BY-4.0, its GBIF registration 330d48ce-ed5c-42cb-8a26-5ed90f954324 CC0-1.0.
- CAISN four ports (OBIS 37406772-0bd9-4647-a699-cabc74a23741): licence field CC0-1.0, rights statement and GBIF
  registration ac6fd346-e2fe-486b-913b-00fbe63264d8 CC-BY-4.0.
- Colección de la clase Polyplacophora, Universidad de Concepción (OBIS 971187c0-27de-47a2-a8c1-4d284d3f077d): licence
  field CC-BY-NC-4.0, rights statement CC-BY-4.0.
- Global benthic biogeographical regions ... ophiuroids (OBIS c80e637a-8cf3-484a-b6b0-587b1a7893e9, doi
  10.5281/zenodo.7656699): rights statement CC-BY-NC-4.0, DataCite/Zenodo CC-BY-4.0. The Zenodo record (2023-02-20) holds the same table ("Lissette records.csv", 95,559 records; 9,336 of the 9,344 harvested ones found in it, 2026-12-31).
  User decision 2026-12-31: CC-BY-4.0.
- Fraser hydroid names (GBIF 939f52d6-d58b-4a22-8aec-dd5c6a591067, doi 10.15468/nbllq7) and Oswaldella (GBIF
  1de8cca0-cd2f-4a31-aaf5-fac570f8cee5, doi 10.15468/kjxws5): GBIF CC0-1.0, DataCite CC-BY-4.0.
- TUNU 2015 & 2017 (Zenodo 10.5281/zenodo.10716116, CRITTERBASE): DataCite lists CC-BY-4.0 and CC-BY-SA-4.0, the
  Zenodo record CC-BY-4.0. User decision 2026-12-15: CC-BY-4.0.
- Malacology Collection at the Academy of Natural Sciences of Philadelphia (found 2026-12-30, cause found 2026-12-31): OBIS 8ea620e9-37d5-4ff6-9a02-0bc94356c2d5
  and GBIF 86b50d88-f762-11e1-a439-00145eb45e9a (doi 10.15468/xp1dhx) are both CC-BY-NC-4.0. Error in OBIS: the rights text ends at "has waived all rights to
  these data and has dedicated them to the", without the licence link. In the archive OBIS reads (https://invertebase.org/portal/content/dwca/ANSP-MAL_DwC-A.zip, 2026-12-02)
  the link is https://creativecommons.org/licenses/by-nc/4.0/, and `rights` has the same link in all 510,958 records. The sentence is a fixed text of the InvertEBase portal: the
  Delaware Museum's archive (OBIS 0c7b3f51-33c8-494c-ab8a-c5bd28f40f87) has it with a link to CC0, and OBIS cuts it off in the same way.
  Also: OBIS drops 349,322 records of the Philadelphia collection. Of 94 lots that BENTH-MARC has from GBIF only, OBIS dropped 91 for NO_MATCH (names misspelled in the archive, e.g.
  "Buccinum totteni", "Clinocardium nuttalli", "Boreotrophon clathratum") and one for NOT_MARINE; two are not in OBIS.
  BENTH-MARC: corrected (user 2026-12-31): the GBIF copy is kept again, 674 records, CC-BY-NC-4.0 (final file of 2026-12-31, evening). Until then the cut-off text was read as CC0 and the OBIS copy kept (599 records). To report to InvertEBase and OBIS.
- Licence in the records differs from the licence of the dataset (found 2026-12-15, records in the final file; left =
  records, right = `Final/datasets.xlsx`): Natural History Museum Rotterdam - Specimens (GBIF
  a307e4d7-1de2-4adc-95d5-a0a8d5f57236, 1,572 records) CC-BY-4.0 / CC-BY-NC-4.0; CAISN four ports (GBIF ac6fd346, 713)
  CC0-1.0 / CC-BY-4.0; Pan-Atlantic comparison of deep-water macrobenthos (OBIS 8206e021-cdb3-4741-9f2f-a49af8e6f78e,
  336) Open Government Licence v3.0 / CC-BY-4.0; Natural history museum data on Canadian Arctic marine benthos (GBIF
  eaf9401e-a5e3-4a27-89ad-2d6ac6559167, 192 of 5,730) CC0-1.0 / CC-BY-4.0; Museums Victoria provider for OZCAM (GBIF
  39905320-6c8a-11de-8226-b8a03c50a862, 54) CC0-1.0 / CC-BY-4.0; Oswaldella (above, 1) CC0-1.0 / CC-BY-4.0.
- BENTH-MARC: first source kept (order in `Final/dataset_metadata.py`), all listed in
  `Final/datasets_metadata_manual.xlsx` for the curator.
- Status: to check.

OG-17. **maximumDepthInMeters smaller than minimumDepthInMeters (OBIS; found 2026-12-12).**
- 3,759 OBIS records in the 2026-12-11 final file (depthA_m = maximum < depthB_m = minimum): Morphotaxa Occurrence Data
  on Schulz Bank 2017-2018 (OBIS 4b667f4a-2c2c-401e-8fbb-9be0bdf41421) 3,174; Greenland macrobenthos 2006 (34370444-
  238d-4908-9ffb-73d98e2057b0) 555; NMNH Invertebrate Zoology (89e23fc8-...) 13; AOOS (708b76e0-...) 12; NOAA Deep-Sea
  Coral (f5a4799e-...) 3; Lophelia reefs Norway (37e512e6-...) 2. Probably the two fields swapped by the publisher (or
  ROV/transect start-end depths put in min/max).
- BENTH-MARC: until 2026-12-12 kept as given (depthA_m maximum, depthB_m minimum, OBIS.ipynb). Since the Darwin Core
  depth columns (2026-12-12, not yet run for real): minimumDepthInMeters and maximumDepthInMeters are swapped and the
  record flagged ("minimum and maximum depth swapped ...", All_data/merge_all.ipynb). The GBIF download has the same
  problem in 1,446 records' verbatim min/max, but GBIF's processed depth/depthAccuracy (which BENTH-MARC uses) is
  already ordered.
- Checked 2026-12-27: 4,858 records in the OBIS harvest of 2026-12-18; 4,264 in the final file of 2026-12-27, all swapped and flagged. For 3,729 of
  them the cause is another one, and swapping was not the right correction: Schulz Bank (OG-88) and Greenland macrobenthos 2006 (OG-89), corrected
  by a rule of their own from the next run on. The other
  535 are probably start and end depths in the wrong order: Hydrozoa of Iceland, BIOICE (OBIS f70b8e4e-ea3b-4e41-9a4b-f5e68fac25a1) 412, median
  difference 3 m; ZIN collection (a145f369-b272-46f7-86bc-08412b1ee927) 47; DFO Newfoundland and Labrador trawl surveys
  (f1a11336-64b8-46f4-ba10-5095d150039f) 37; eight smaller ones (39). For these the swap is enough.
- Status: not reported.

OG-18. **Depths about 10 times too large: Arctic benthic invertebrate collection of the Zoological Institute RAS (found
2026-12-12).**
- Records: GBIF 5a0e9dc9-d2b0-489e-91b6-c1e2aca0d62c and its OBIS copy a145f369-b272-46f7-86bc-08412b1ee927 (same
  values), all decades (1870s-2000s). In the 2026-12-11 final file 11,672 records with a depth and a GEBCO depth:
  recorded depth / GEBCO bottom depth median 10.3; 81% between 5 and 20, 65% between 8 and 12, only 52 between 0.8 and
  1.25. Examples: 8,200 m where GEBCO gives 880 m (Barents Sea), 10,730 m at 418 m (Laptev Sea), 6,980 m at 572 m
  (Kara Sea); 172 records are deeper than any point in the Arctic LMEs (> 6,000 m).
- Evidence: comparison with GEBCO 2025 (scratch analysis, Claude, 2026-12-12); not checked against the collection
  catalogue. Probably depths published in decimetres, or a decimal point lost in the GBIF/OBIS export.
- BENTH-MARC: depths of both copies divided by 10 and flagged (user decision 2026-12-12; `DEPTH_FACTOR_BY_DATASET` in
  All_data/merge_all.ipynb; not yet run for real).
- Status: to check (ask ZIN / the GBIF publisher which unit the depth field uses), not reported.

OG-19. **Depths 10 times too large: Zoobenthos data from the Southern Beaufort Sea, 1971-1975 (found 2026-12-12).**
- Records: OBIS ad96e7c9-c136-4fa6-ac1c-5c15b328c1b5 (2,168 records, 94 positions, maximumDepthInMeters only) and its
  GBIF copy f2fefe8b-58fa-4b2e-9ddd-756664b5ddd3 (2,126 records with depth, same values 18-4,410 m). Every value is a
  multiple of 10 (or 18, 26, 28).
- Evidence: the source report, Wacasey, Atkinson, Derick & Weinstein 1977, Zoobenthos data from the southern Beaufort
  Sea, 1971-1975, Fish. Mar. Serv. Data Rep. 41, Table 2 "Depth (m)" (open access,
  https://waves-vagues.dfo-mpo.gc.ca/library-bibliotheque/14239.pdf; no DOI found), gives one tenth of every data value:
  1974 stations 74-553 215 m (data 2,150), 74-554 106 (1,060), 74-557 125 (1,250), 74-544 41 (410), 74-547 56 (560);
  1975 stations 75-568 408 m (data 4,080), 75-569 441 (4,410), 75-566 318 (3,180), 75-572 65 (650), 75-573 70 (700);
  shallow 1975 stations 1.8, 2.6, 2.8, 13.0 m (data 18, 26, 28, 130); 1971 71-505 17 m (data 170 at 70.22 N 131.10 W).
  GEBCO agrees (median data/GEBCO ratio 10.2). Depths were probably published in decimetres.
- Also in this dataset (same report): (a) the longitudes of stations 75-572 and 75-573 (7 Aug 1975) are swapped:
  Table 1 gives 75-572 70°56'N 132°33'W (65 m) and 75-573 71°22'N 130°24'W (70 m); the data have 70.93 N 130.40 W
  (59 records; GEBCO 43 m) and 71.37 N 132.55 W (82 records; GEBCO 509 m); at the report's positions GEBCO gives 63 and
  67 m. One 75-572 record has the right position. (b) The three 1975 dredge hauls (gear "dredge", 134 records) hold
  the number and dry weight per haul (Tables 109-111, "No.", "Dry Wt. (g)"), while the grab records hold values per m2
  (Tables 8-108), in the same observedindividualcount / ObservedWeight fields without saying so.
  (c) Found 2026-12-30: the depths of stations 74-548 to 74-552 are shifted by one row, each has the depth of the station before it in Table 2 (data 56, 44, 24, 58, 42 m; printed 44, 24, 58, 42, 40 m; 170 records in OBIS,
  168 in GBIF). (d) Station 74-550 is 3 degrees too far west: 139.61 W, printed 136 deg 36.3' W (Table 1; 47 records in each copy). The other 34 stations of 1971-1974 have the printed position and depth. A few single records of
  July 1975 (4 stations, 5 records) are 3 to 5 m shallower than in OBIS 8dbd0669: to check.
- BENTH-MARC: depths of both copies divided by 10 and flagged (user decision 2026-12-12; `DEPTH_FACTOR_BY_DATASET` in
  All_data/merge_all.ipynb). Dredge records: count per haul, biomass g dry weight per haul and the area dredged (803 /
  988 m2, Table 3) set in Recovery (`PER_HAUL_RECORDS`, user decision 2026-12-12). Swapped longitudes (a):
  corrected to the report's values (130.40 W -> 132.55 W for 75-572, 132.55 W -> 130.40 W for 75-573; 141 OBIS + 140 GBIF
  records, flagged; four rows in Corrections/record_corrections_manual.xlsx, user decision 2026-12-12).
  (c) and (d): corrected to the report's values in both copies (user 2026-12-30; seventeen rows in the same file, step merge: the GBIF copy has minimum and maximum depth; 170 + 168 records). 142 more records are found to be duplicates of CRITTERBASE Archambault Cusson.
  Three records of Ophiocten sericeum in the global ophiuroid dataset (OBIS c80e637a-8cf3-484a-b6b0-587b1a7893e9; stations 74-548, 74-550, 74-551) have taken over the same wrong depths and longitude: corrected too (user 2026-12-30; seven rows).
  Three more have the swapped longitudes of stations 75-572 (Ophiocten sericeum 59) and 75-573 (Ophiocten sericeum 88, Ophiura robusta 60): corrected since the runs of 2026-12-31 (user 2026-12-31).
- Status: to report to the OBIS/GBIF publisher, not reported.

OG-20. **Longitude sign wrong: Morris Jesup Rise station 41, Comparative study of the meiobenthos in the Arctic region
in 1991 (found 2026-12-12).**
- Records: OBIS feb3d6a4-39b2-4d91-85eb-e7e98782c80a (256 records) and its GBIF copy
  23a554c4-a5ba-4600-aa2c-fb44035b7f65 (251 records), eventIDs "Morris Jesup Rise_Station 41_...", 16 Sep 1991, depth
  1,072 m: 85.33 N **14.009167 E**. The CRITTERBASE copy (Jivaluk & Vinckx 2016, 243 records) gives 85.3277 N
  **14.022 W**, depth 1,073 m. The other five stations (Lomonosov Ridge 24-30) agree between all three copies.
- Evidence: GEBCO 2025 gives 1,079 m at 14.02 W and 4,627 m at 14.01 E (Nansen Basin); the Morris Jesup Rise lies north
  of Greenland, west of Greenwich. Not checked against the publication (Jivaluk & Vinckx 2016) or the cruise report
  (Polarstern ARK-VIII/3 1991).
- BENTH-MARC: longitude (decimalLongitudeStart and footprintWKT) of both copies corrected to 14.009167 W and flagged
  (user decision 2026-12-12; 4 rows in Corrections/record_corrections_manual.xlsx, step merge; not yet run for real).
- Status: to check (publication), not reported.

OG-21. **Datasets without occurrenceID, and catalogNumbers that differ between the OBIS and GBIF copies (found
2026-12-12).**
- Records: in the 2026-05-05 harvests, 55 OBIS datasets (76,536 of 1,533,558 records) and 70 GBIF datasets (74,267 of
  2,746,900) have no occurrenceID in ANY record (always the whole dataset). Largest: OBIS US-CAN-Transboundary BOEM
  Beaufort Sea Epibenthos 2012-2014 837dff49 (19,360), NMNH Invertebrate Zoology 89e23fc8 (8,851), ZINRAS_Arctic_Benthos
  544ffde0 (6,843), Arctic Ostracoda database 2010 f3748c6c (4,650), Tuktoyaktuk Harbor NOGAP acb3f792 (4,512), Greenlandic
  shelf Amphipoda fd1d4384 (4,228), Chirnov Basin 598902d8 (3,297), Chukchi Sea 1986 3dbbeff2 (2,269), S. Beaufort
  1971-1975 ad96e7c9 (2,168), BOLD d4605821 (1,802); GBIF Arctic Ocean Diversity 84b72ee4 (40,356), ZINRAS 6fddae5d
  (6,982), Greenlandic shelf Amphipoda 0491f582 (4,284), Chirnov e2cde7e3 (3,077), Chukchi 1986 bffa8458 (2,225), S.
  Beaufort f2fefe8b (2,126), Falk 1976 40ee219d (1,598), Lomonossov Ridge 4aeef7f2 (1,597). Full list: datasets
  (dataset_id / datasetKey) whose occurrenceID is empty in OBIS/merged_OBIS.parquet / GBIF/merged_GBIF.parquet.
- Evidence: occurrenceID empty in OBIS/merged_OBIS.parquet and GBIF/merged_GBIF.parquet (i.e. already in the
  downloads, not lost in BENTH-MARC). OBIS requires occurrenceID (OBIS manual, Darwin Core required terms); GBIF
  strongly recommends it. In these copy pairs the catalogNumber is filled in both copies and mostly shared (ZIN 6,645,
  Chirnov 3,012, Chukchi 1986 2,135, S. Beaufort 2,116, Falk 1,480 values), but joined on catalogNumber the
  scientificName agrees in only 0% (ZIN), 6% (S. Beaufort), 7% (Falk), 23% (Chukchi 1986), 61% (Chirnov) of rows: the
  catalogNumber is a running row number that each copy assigned separately, not a stable record ID.
- BENTH-MARC: nothing changed. Consequence: OBIS and GBIF copies of these datasets can only be matched on content
  (taxon, date, position, depth, values) in deduplication; record-level links back to the source are weak.
- Checked 2026-12-27 (harvest of 2026-12-18): 59 OBIS datasets (130,432 records) and 75 GBIF datasets (95,812), again always the whole dataset. Final
  file of 2026-12-27: 63,158 records, 20 OBIS datasets (45,342) and 33 GBIF datasets (17,816). They do have a `benthmarcID`, made from the
  database's own record id. That id is less stable: of these records in the final file whose OBIS dataset was also in the May harvest (21,688),
  15,323 have the same OBIS id; in five datasets every id is new (Arctic Ostracoda database 4,473, Calanus Series 1,402, NMNH 345, CephBase 59, apostome
  ciliates 5). GBIF: 99 % of the ids of May are found again.
- Only the publisher can correct it. A copy with occurrenceIDs in the other database exists for four small collections only (GBIF: Porifera SMF,
  Cnidaria SMF, Tunicata SMF, Crustacea ZMK; 167 records, compared by title).
- Status: not reported.

OG-22. **Dates one day apart between copies: AMBON 2017 benthic epifauna (found 2026-12-12; suspected time-zone issue).**
- Records: "Benthic Epifauna Biomass and Abundance Data, Arctic Marine Biodiversity Observing Network (AMBON) research
  cruise, August 2017": OBIS c606c47a-3892-4645-9521-630c9085e59f, GBIF 9f9cf852-babb-4c52-b17f-f81dbe96c527 and
  CRITTERBASE "AMBON 2017". At 31 of 81 stations (about 930 records per copy) CRITTERBASE gives the day BEFORE the
  OBIS/GBIF date, e.g. DBO3.8 at 67.67 N 168.95 W: OBIS/GBIF eventDate 2017-08-07T04:16 (no time zone), CRITTERBASE
  2017-08-06; DBO3.2 2017-08-08T00:01 vs 2017-08-07. All 31 have OBIS/GBIF times between 00:00 and 07:39; the other 50
  stations agree.
- Evidence: comparison of the three copies (scratch deduplication report, Claude). Times between 00:00 and ~08:00 UTC
  are the previous evening in Alaska (AKDT = UTC-8), so OBIS/GBIF probably give UTC without saying so and CRITTERBASE
  the local date (or the reverse); not checked against the AMBON cruise report / NCEI metadata.
- BENTH-MARC: nothing changed. Deduplication matches these records without the day.
- Status: to check (which date convention each copy uses), not reported.

OG-23. **Coordinates of non-Arctic records that fall in the Arctic study area (found 2026-12-13, GBIF harvest of
2026-12-12; suspected errors).**
- Records (GBIF; single records of collections from elsewhere whose locality text contradicts the position):
  - "Overlooked brachiopods from the Karubenthos & Madibenthos expeditions (French Caribbean)": 2 records of
    Terebratulina cailleti at 61.416668 N 61.383335 W, country GP, locality "W of Marie Galante" (Guadeloupe, about
    15.9 N 61.4 W): latitude probably copied from the longitude. The position is in the Labrador Sea (water), so the
    land check does not catch it, and the taxon is a benthic brachiopod: it would stay in BENTH-MARC.
  - Colección Ictiológica Museo de Ciencias Naturales de Guanare (Venezuela): 2 freshwater fish at 69.5444 N 7.5667 W,
    state Apure (about 7.57 N 69.54 W): latitude and longitude swapped.
  - Coleção de Ictiologia do MZUSP: Draconetta acanthopoma at 81.70 N 24.22 W, locality "Florida, Station C-436": swapped
    (24.22 N 81.70 W).
  - LSUMZ Fishes Collection: Benthodesmus tenuis at 88.254833 N 88.048833 W (Gulf of Mexico, about 28 N 88 W?).
  - Illinois Natural History Survey Fish Collection: 2 records at 57.75222 N 89.34833 W, "Big Muddy River ...
    Murphysboro, Illinois" (about 37.75 N 89.35 W): latitude wrong by 20 degrees.
  - Bryozoa collection of the Royal Museum for Central Africa (GBIF 9ecc6179-3270-4dfb-9958-e36885e3cf03): 4 records
    (Hippoporina americana, Membranipora annae x3; 1964) at 84.666667 N 2.416667 E, country BJ, locality "Dahomey,
    Cotonou" (about 6.4 N 2.4 E): latitude wrong; GBIF flags COUNTRY_COORDINATE_MISMATCH. The Porifera collection of
    the same museum has the same kind of error (TG at 84.87 N 1.23 E, CD at 88.5 N 27.6 E).
  - GENERAL (2026-12-13): 168 records in 35 GBIF datasets carry GBIF's issue COUNTRY_COORDINATE_MISMATCH with a
    countryCode outside the Arctic/North Atlantic (JP 25 NMNH at 67 N 2.3 E, TR 24 Paleobiology Database, PA 18 Coiba
    reef fishes at 81.9 N, HT, CO, CR, BR, GY, LK, BS, VE, GP, BJ, TG, CD, ...). All checked examples are coordinate
    errors. (Most COUNTRY_COORDINATE_MISMATCH records are ZZ = high seas: 16,228, not errors.)
  Also name problems in the same list (GBIF classification, not coordinates): Canadian Museum of Nature HERBARIUM
  record placed in the fish genus Argentina (a plant genus, Potentilla relatives); "Algae species checklist from
  coastal Svalbard" and "Galls, mines and feeding tracks (Luomus)" records classified only as Arthropoda.
- Evidence: GBIF/merged_GBIF.parquet of the 2026-12-12 harvest (decimalLatitude/Longitude, countryCode, stateProvince,
  locality); scratch table of the 142 new datasets with their records inside the Arctic LMEs (scratchpad 670221734528
  `new_datasets_in_lme.csv`: 11 datasets have 1 record inside, 22 have 2-5).
- BENTH-MARC: nothing changed yet. The fish are removed by the taxon filters (class Teleostei); the Karubenthos
  brachiopods are NOT removed by any filter: remove the dataset (Keep = R in Datasets/datasets_GBIF_OBIS_manual.xlsx)
  or correct/remove the records. Curator's decision.
  User 2026-12-13: for this run, handled in the dataset sorting (Keep = R). Later: a record-level review list (not an
  automatic rule: ~15-20 of the 168 are true Arctic records with only a wrong country), see HARVEST_ARCHIVE.md, "State and to-do" item 8.
  BUILT 2026-12-23 (user decision): `Spatial_checks/country_mismatch.py` (step 19; until 2026-12-27 in step 13); curator decides per record in
  `Spatial_checks/country_mismatch_manual.xlsx` (remove = the record and its OBIS copies at the same position go). Harvest of 2026-12-18:
  85 records in 20 datasets after the taxon rules (6 with an OBIS copy at the same wrong position: ANSP Grand Bahama and Sri Lanka,
  CAS IZ 52663 and 108765), Claude's suggestion: 72 remove, 11 keep (Commander Islands as AS, Aleutians/Chukchi as JP, Davis Strait
  as AF, Trondelag as AS, Kiska as TC), 2 check (NHM London: Arctic-boreal Ophiopholis aculeata and Escharopsis sarsii at Barents Sea
  positions with localities in Western Australia and Kenya). New evidence: NHM London Monactis vestita (gbifID 1057000289), locality
  text "74°30'N 67°15'W, 5055-5060m, Venezuela": 5,055 m is impossible in Baffin Bay (< 2,400 m), the Venezuela Basin at 14.5 N is
  that deep, so the latitude is wrong in the locality text too.
- Status: to check, not reported. The records listed in `Spatial_checks/country_mismatch_manual.xlsx` (decision remove) are the list to report.

OG-24. **OBIS copy of "Biological samples from the french oceanographic fleet's deep-sea cruises" has positions
truncated to whole degrees (found 2026-12-13).**
- Records: OBIS dataset b0a7add2-dd9e-4020-9ca4-5df048c8f6a2 (datasetName "Bigood", occurrenceIDs Ifremer_bio_dba_*,
  1,153 records in the study area); the GBIF copy 96309e26-f762-11e1-a439-00145eb45e9a (occurrenceIDs occ_*, eventIDs
  BIGOOD_NORBI_NRB-..., 1,678 records) gives the same stations to ~0.0001 deg.
- Error: every OBIS decimalLatitude/decimalLongitude is a whole number (e.g. 66.0, -2.0); 99.4 % of the GBIF positions
  TRUNCATED to whole degrees are OBIS positions (rounded: 25 %), so the OBIS positions are up to ~1 deg (~110 km) off.
  Same stations and taxa otherwise: NORBI 1975 beam trawls "CP / CPH-5" = GBIF "NRB-CP/CPH5", Sanders sledges
  "DS/E-18" = "DS18", 1969 Marinovitch trawl; 142 of the 143 OBIS taxa of 1975 are in the GBIF copy; with truncated
  positions 77 % of the OBIS records have a GBIF record with the same taxon, date and position. The OBIS copy also has
  ~250 records of a 2006 cruise (64 N 4-5 E, 72 N 14 E, days 142-159) that are not in the GBIF copy, and depths for all
  records (GBIF 4 %). The OBIS map and the GBIF map look alike at small scale (user, 2026-12-13).
- Evidence: Filters/merged_all_no_absences.parquet of the 2026-12-13 run (decimalLatitudeStart/LongitudeStart, eventID,
  acceptedAphiaID, year, startDayOfYear); Deduplicate/duplicate_pairs_manual.xlsx pair GBIF 96309e26 / OBIS b0a7add2
  (0 % matched: the matching uses positions to 0.01 deg).
- BENTH-MARC: curator's decision in Deduplicate/duplicate_pairs_manual.xlsx ("duplicate" keeps the GBIF copy and drops all OBIS
  records, also the 2006 ones; "not a duplicate" keeps both, i.e. duplicates with truncated positions).
- Status: not reported (report to the OBIS node / Ifremer BIGOOD: positions truncated in the OBIS export).

OG-25. **Reversed date interval: Lophelia pertusa reefs in Norwegian seawaters (found 2026-12-14, while building
eventDate).**
- Records: OBIS dataset 37e512e6-732f-49fb-a4bd-544522b42b25, occurrenceIDs IMR-Coral-393 and IMR-Coral-394
  (Desmophyllum pertusum, 70.93 N 22.19 E and 70.45 N 21.18 E), 2 records.
- Error: eventDate "2006-08-06/2006-06-16" ends before it starts; probably start and end swapped (2006-06-16/2006-08-06).
- Evidence: verbatimDate of the two records in Final/merged_all_final.parquet (run 2026-12-14); every other date of the
  dataset is a single date or year.
- BENTH-MARC: eventDate = the interval with start and end swapped, flagged ("start and end swapped (assumed)";
  Final/event_date.py).
- Status: to check, not reported (report to IMR via the OBIS dataset contact).

OG-26. **Nansen Legacy datasets registered twice in GBIF, from two IPTs (found 2026-12-14).**
- Records: publisher "The Nansen Legacy Project" (GBIF organization 028abbad-5db9-48a3-98dd-9ee456b60f0d; 53 datasets: 43
  from the GBIF Norway IPT ipt.gbif.no, 10 from the IMR IPT gbif.imr.no since 2024-2025). Three datasets exist on both:
  (1) "Marine invertebrates registered on the Nansen Legacy JC3 Winter Gaps cruise 19th February - 11th March 2022":
  6bae1725-5a4d-4e69-8ac2-968a7f091124 (ipt.gbif.no r=aen_jc3, registered 2022-09-19, version 1.8, 3 originators) and
  131ffe09-2aa2-4323-b467-7774ef0be0eb (gbif.imr.no r=aen_uit_marine_invertebrates_jc3, registered 2025-04-03, 1
  originator); same DOI 10.21335/nmdc-821760066, 41 occurrences each, all 41 occurrenceIDs identical, same events,
  dates, positions; differences: basisOfRecord HUMAN_OBSERVATION vs MACHINE_OBSERVATION, the 44 images only in 6bae1725.
  (2) "Carbon and nitrogen stable isotope values ... JC2-2 cruise (2021)": 9dc3268c-cfba-4215-9a87-be934bda8324
  (ipt.gbif.no, DOI 10.15468/x8yqy7) and 81044171-0e8c-4f51-9189-e78ce612b06b (gbif.imr.no, DOI 10.21335/nmdc-1888717245).
  (3) "Quantitative Invertebrate megabenthic data ... 2018 cruise JC2-1 with bottom Campelen trawl ...":
  dcfa7cc5-7f7d-40e6-af72-d92791aee08a (DOI 10.15468/jupfkf) and 72d6f103-d48d-43e2-9742-10f293513c98 (DOI
  10.15468/4ybgsr), both registered 2024-10-17.
- Error: the datasets were apparently moved to the IMR IPT and registered as new GBIF datasets instead of migrating
  the existing registrations (GBIF lets a publisher change a dataset's installation/endpoint, keeping key and DOI);
  the old registrations were not deleted, so GBIF counts every occurrence twice; pair (3) even has two DOIs.
- Evidence: GBIF API /v1/dataset/<key> and /v1/occurrence/search?datasetKey=<key> (2026-12-14); GBIF API
  /v1/organization/028abbad-.../publishedDataset.
- BENTH-MARC: (1) and (2) are harvested (36 + 33 and 50 + 50 records); Deduplicate/deduplicate.ipynb finds them by their
  identical title and keeps one copy each (JC3: 6bae1725 with 36 records, 131ffe09 removed; isotopes: 81044171 with 47
  records). (3) is not in the harvest.
- Status: not reported (report to the Nansen Legacy data managers / GBIF Norway helpdesk: delete or mark the old
  registrations as duplicates, e.g. GBIF's duplicateOfDatasetKey).

OG-27. **Canadian Museum of Nature Mollusc Collection: records give another DOI than the dataset (found 2026-12-15).**
- GBIF 0b94e07b-898e-47fc-b95f-31a5538f326b, 13,628 records in the final file: record field `datasetID` =
  https://doi.org/10.15468/zzn9bs, while GBIF's DOI and citation of the dataset are 10.15468/esfi97.
- Not checked yet: what 10.15468/zzn9bs points to (another or an older registration of the collection?).
- BENTH-MARC: the dataset's own DOI (10.15468/esfi97) is used; the records' `datasetID` is not read.
- Status: to check.

OG-28. **Biodiversitätsdatenbank Salzburg: creator organization is "n/a" (found 2026-12-15).**
- GBIF c1492854-5d15-40e9-9ee7-24a18ac05112 (doi 10.15468/3pf855), 34 records in the final file: the contact of type
  ORIGINATOR in the GBIF registration has organization "n/a"; the records name no rights holder.
- BENTH-MARC: "n/a" and similar texts are no longer taken as a name (`NO_NAME` in `Final/dataset_metadata.py`);
  rightsHolder = the next source, Haus der Natur Salzburg, Museum für Natur und Technik.
- Status: not reported (minor).

OG-29. **Scale worm diversity in abyssal and hadal environments: space inside the DOI (found 2026-12-15).**
- OBIS 93c7700f-5edd-43b2-a35f-9ad335659a82 (CSIRO IPT, resource scale_worm_diversity), 27 records in the final file:
  citation and citation identifier give "https://doi.org/10.1016/ j.dsr.2025.104490". Correct:
  https://doi.org/10.1016/j.dsr.2025.104490 (Crossref: same title).
- Effect: the DOI does not resolve. In the public code of OBIS's subset DOIs (github.com/iobis/obis-dois, `set_related`)
  it is cut to "10.1016/" and raises "Invalid identifier", which stops the whole request. The other 147 OBIS datasets of
  the final file pass the same checks.
- BENTH-MARC: `bibliographicCitation` carries the space as published.
- Status: not reported (report to the CSIRO IPT / OBIS helpdesk).

OG-30. **Vannmiljø - artsforekomster (GBIF 46293000-ddd1-4c32-a1e7-b5e793223ecd, doi 10.15468/u35j52): every individualCount is 1.**
- Records: all 822,554 (final file, run of 2027-01-02, 14:41).
- Error: individualCount = 1 (and organismQuantity = 1) in every record, in the publisher's own text (`verbatim.txt`) too: a placeholder for "present". The real counts may be in Vannmiljø itself (the data sheet links in `dynamicProperties`). Not confirmed with the publisher.
- Evidence: `organismQuantityType` is a number of individuals per unit area in 814,671 of the records ("Individantall ... per arealenhet"), so the publisher probably has real numbers, but `organismQuantity` is 1 there too; also 1 in 4,165 records whose type is cover ("Dekningsgrad ...") and in 761 whose type is neither a number, an occurrence nor a cover, mostly the concentration of
  a pollutant (e.g. arsenic, 205). Four fjord samples of 2016 are also in GBIF dc780d9c: 386 of 395 records match, there with counts up to 683 (2027-01-01). Same taxon, day and place (2 decimals) in both datasets:
  255 observations, in 153 of them dc780d9c has a count above 1 (up to 747); of the 83 with one record in each, 22 have a count above 1 (2027-01-02).
- BENTH-MARC: from the run on the harvest of 2027-01-02 on, the counts are emptied after the deduplication and not flagged (user 2027-01-02; `PRESENCE_COUNTS` in `Deduplicate/dedup_records.py`, step 20). Before: kept and flagged (user 2026-12-16). The deduplication does not compare these counts with real ones, nor copy them (user 2027-01-01).
- Status: not reported.

OG-31. **MAREANO grab, beam trawl and RP-sledge (GBIF d30a617e, 99006141, e7f1c38e; IMR): density 0.01 ind/m2 as placeholder.**
- Records: 2,506 grab, 1,585 beam trawl, 422 RP-sledge (Recovery stage, 2026-12-16), mostly colonial taxa or high ranks.
- Suspected error: 0.01 ind/m2 probably means "present, not counted". Evidence: the older OBIS copies (d556b9d4, 14fa3c3e,
  152259dc) have no density for any of the 4,108 of these records that they share; in a grab of 0.1-0.25 m2 one animal is
  already 4-10 ind/m2. Not confirmed with the publisher. (In the OBIS copies 0.01 is a real density, rounded.)
- BENTH-MARC: value kept, flagged from the next run on (user 2026-12-16; `DENSITY_PLACEHOLDER_DOUBTS` in Recovery).
- Status: to check.

OG-32. **Marine ostracods named Cyprididae, a freshwater family (found 2026-12-16).** (to check)
- Records: Environmental Monitoring database (MOD) DNV (OBIS e2c4a839-89b5-484f-a63c-df89c2f9f974, GBIF
  bed78790-cbec-44af-82af-fe78e9692287), 28 records in each copy; CRITTERBASE Rijpfjorden macrobenthos, 2; Vannmiljø (GBIF
  46293000-ddd1-4c32-a1e7-b5e793223ecd), 3 from marine grabs. Depths 184-380 m where given.
- Error (suspected): Cyprididae typed or matched instead of the marine family Cypridinidae.
- Evidence: Cyprididae are a non-marine family (Martens et al. 2008, doi 10.1007/s10750-007-9245-4); the same DNV dataset has 2,542
  records of Vargula norvegica (Cypridinidae) in the GBIF copy alone. No specimen or original list checked.
- BENTH-MARC: removed by the taxon rule family Cyprididae; name not corrected.
- Status: not reported.

OG-33. **ARMS-MBON COI data: species that cannot live at the site (found 2026-12-16).** (to check)
- Records: OBIS 066f002f-58d5-4687-bdb8-b39cdaef0c2b, GBIF b9afe2d0-b264-4422-bf8c-096b2a53c18f; event
  `ARMS_Bodo_GStraB_20190621_20201207` (Bodø, Norway, 2 m), ASV_1657, Gascoignella jabae (accepted: Swennenia jabae).
- Error (suspected): wrong match of the sequence to a reference.
- Evidence: the species is known from mangroves near Pattani, Gulf of Thailand (Buatip & Tan 2020, doi 10.26107/RBZ-2020-0078).
  The sequence itself was not checked. Other names in this dataset may have the same problem.
- BENTH-MARC: removed (`remove` = x in validated_nomenclature_manual.xlsx).
- Status: not reported.

OG-34. **Phyllopoda in marine sledge samples (OBIS 152259dc-9c20-4c1a-9644-8e4b509d4f73; found 2026-12-16).** (to check)
- Records: 2, RP-sledge, 73.4 N 26.5 E (Barents Sea).
- Error (suspected): Phyllopoda are branchiopods, mainly freshwater; perhaps the marine Phyllocarida (Nebalia) was meant (a guess).
- BENTH-MARC: left out at the harvest (class Branchiopoda).
- Status: not reported.

OG-35. **DFO Arctic Metabarcoding (COI) 2015-2019 (OBIS e596c238-1aa1-4d56-a26c-aac622c0c246): most measurements gone (found 2026-12-17).** (to check)
- Records: 9,466 in the harvest of 2026-12-17 (11,962 on 2026-12-12); 422 of them have measurement rows (before: all 11,962).
- Error (suspected): the dataset was published again between the two harvests (all record ids are new) and the MeasurementOrFact rows (sampling
  and sequencing details, e.g. assay_name, seq_kit, samp_category) are now attached to 422 records only.
- Evidence: `OBIS/mof_OBIS.parquet` 11,816 rows, `OBIS/harvest_2026-12-12/mof_OBIS.parquet` 334,936. The source archive was not checked.
- BENTH-MARC: no counts, weights or areas seen in the lost rows (the measurement types listed were laboratory details).
- Status: not reported.

OG-36. **Box jellies (Cubozoa) from the Canadian Arctic (GBIF b50dfef4-3f34-4829-9d6e-edd5fcdb2b29, Canadian Museum of Nature General Invertebrate Collection; found 2026-12-17).** (to check)
- Records: 112, named only "Cubozoa", 62-64 N (Frobisher Bay, Sugluk Inlet), 1978-1990, several identifiers.
- Error (suspected): other medusae entered as Cubozoa. Box jellies live mainly in warm and temperate water (general knowledge, no source checked).
- Evidence: one station was sampled at 1, 15 and 30 m for about a day each (sample numbers PS..., 48 records), which points to free-swimming
  animals in the water column, not polyps on the seabed. The specimens and the sampling method were not checked.
- BENTH-MARC: removed (user decision 2026-12-17, class rule in `Filters/taxon_removals_manual.xlsx`), like Scyphozoa; kept for a short time the same day, before any finished run.
- Status: not reported.

OG-37. **GBIF matches two names to hydrozoans that are other animals (found 2026-12-17).**
- Records: 3. "Gemellaria loricata", 2 records (GBIF f49dd893-1e91-4ce6-9aa7-e1047ffee557, White Sea Branch of ZMMU), matched to Zanclea;
  "Leptognathia%20sp.", 1 record (GBIF 84b72ee4-f762-11e1-a439-00145eb45e9a, Arctic Ocean Diversity, doi 10.15468/xrzanm), matched to Leuckartiara.
- Error: Gemellaria loricata is the bryozoan Eucratea loricata; Leptognathia is a tanaid crustacean. In the second name the "%20" (a coded space) may have spoiled the match.
- Evidence: GBIF itself gives Eucratea loricata for the same name in 6 other datasets; WoRMS AphiaID 136229 = Leptognathia Sars, 1882, Tanaidacea.
- BENTH-MARC: the 2 Gemellaria records get AphiaID 111361 (`Corrections/record_corrections_manual.xlsx`, flagged; from the next run). The Leptognathia record is not corrected and is removed by the medusa filter.
- Status: not reported.

OG-38. **"Hexacorallians of the world" (GBIF adb92d68-aaff-47ba-b197-d3d26f72f728): depths in fathoms given as metres (found 2026-12-17).** (to check)
- Records: 8 found (GBIF 2520717143, 2520720335, 2520727394, 2520715315, 2520714119, 2520709345, 2520704902, 2520703814); others are likely.
- Error (suspected): the depth is the number of fathoms, without conversion to metres (1 fathom = 1.8288 m).
- Evidence: the same species at the same position in "Type locality distributions from the World Register of Marine Species"
  (GBIF 2f7c33b3-ea7a-40ac-a3b7-bace96f978f7) has the same depth x 1.8288: Halcampa arctica 18 / 32.92 m, Epiactis incerta 12 / 21.95 m,
  Edwardsia vegae 9-10 / 16.46-18.29 m, Actinostola abyssorum 100 / 182.88 m. The original descriptions were not checked.
- BENTH-MARC: not corrected; both records are kept where the station has no decision (`Deduplicate/station_duplicates_manual.xlsx`).
- Status: not reported.

OG-39. **"Alaska Ocean Observing System" (OBIS 708b76e0-8e52-4387-834c-4f0d863cce0e): densities without decimals (found 2026-12-17).**
- Records: 6 of Strongylocentrotus pallidus, Barents Sea 1991 (RV Polarstern); probably more, since none of its 670 densities has decimals.
- Error: the decimals are cut off (not rounded) and the depth is missing.
- Evidence: the same stations in BenthosBarentsSeaPolarstern1991 (OBIS ddb391eb-e918-4eb9-8a4b-65bddba563a4) have 6.9, 14.7, 1.3, 2.2, 8.4 and 4.6 ind/m2,
  here 6, 14, 1, 2, 8 and 4.
- BENTH-MARC: not corrected; both records are kept until the stations are decided (`Deduplicate/station_duplicates_manual.xlsx`).
- Status: not reported.

OG-40. **"MacroBenthos collected at Issungnak Artificial Island in Southern Beaufort Sea, 1981-1982" (OBIS 4b3c7211-bb96-4373-9ddf-73424e92c882, also in GBIF): `coordinatePrecision` probably wrong (found 2026-12-17).** (to check)
- Records: all, 632 in OBIS and 636 in GBIF (downloads of 2026-12-17).
- Error (suspected): `coordinatePrecision` = 0.16 degrees (up to 18 km), but the position (70.01 N, 134.31 W) is given to 0.01 degrees and
  belongs to one artificial island.
- Evidence: the records themselves; no publication was checked.
- BENTH-MARC: the whole dataset is left out at the harvest by the 10 km limit (no exception for now, user 2026-12-17).
- Status: not reported.

OG-41. **RSMP Baseline Dataset (OBIS a9a3bdc6-209f-4c66-aafd-ce5271cb63b3, GBIF 480c1dc1-b1bb-4759-96b6-9dc376db1e7d, doi 10.14466/cefasdatahub.34): counts that look multiplied, and depth 0 m (found 2026-12-17).** (to check)
- Records: 684 in OBIS, 694 in GBIF (11 positions, 62 N).
- Error (suspected): the counts are not the animals found. 99 % are multiples of 3 and 91 % of 6; each sample has its own common divisor (6, 12, 15 or 24), and
  the smallest value is 6. They may be numbers per m2 or a multiplied subsample. The gear is "Box Core, unknown dimensions" and the area 0 m2.
- Second error: depth 0 m in 490 records (GBIF copy), where GEBCO gives a median of 917 m. Both copies are the same: the three stations AMB9801-9803
  have 500, 440 and 377 m (GEBCO 521, 455, 392 m), the eight stations AMM9801-9808 have minimum and maximum depth 0 and no verbatimDepth, where GEBCO
  gives 641-1,735 m. Not surface samples: the gear is a box core and the animals are infauna (polychaetes, Ampelisca, Harpinia, Thyasira, scaphopods,
  cumaceans); 0 stands for a missing depth.
- Evidence: the values themselves. The report (Cooper & Barry 2017) was not checked.
- BENTH-MARC: kept as counts, flagged from the next run on (user 2026-12-17; `COUNT_DATASET_DOUBTS` in Recovery). Depth 0 m of AMM9801-9808:
  emptied and flagged at the merge (user 2026-12-22; 32 rows in `Corrections/record_corrections_manual.xlsx`, 490 records per copy); not filled from
  GEBCO (no depth in the OBIS MoF either).
- Status: not reported.

OG-42. **Macrobenthos and Meiobenthos Tuktoyaktuk Harbor and Mason Bay 1985-1988 NOGAP (OBIS acb3f792-0f33-42e1-a2a8-28eb681e8cdb): densities published as `observedindividualcount` (found 2026-12-17).**
- Records: 4,580 at the Recovery stage.
- Error: the values are individuals per m2, not the animals in the sample (maximum 4,756,510).
- Evidence: MarineInfo's description of the dataset (https://marineinfo.org/id/dataset/3832, doi 10.15468/9wnx7f) says that the data report gives abundance as
  number per m2 and wet biomass as g per m2 (the exponents are garbled in the text). The report: Hopky GE, Lawrence MJ, Chiperzak DB (1994) NOGAP B2; Data on
  the meio- and macrobenthos, and related bottom sediment from Tuktoyaktuk Harbour and Mason Bay, N.W.T., March, 1985 to 1988. Can. Data Rep. Fish. Aquat. Sci.
  939 (its tables were not read: the PDF link returns a web page). The values fit the sampling described there: van Veen grabs of 0.1 m2 from which two
  cores of 0.0017 m2 were taken, four grabs per station in 1986-1988. Van Veen values below 200 are multiples of 2.59 = 1 / (4 x 0.0966 m2) (99.6-100 %;
  1985, one grab: 1 / 0.0966 m2, 96 %); core values are multiples of 147.06 = 1 / (4 x 0.0017 m2) (83-93 % for sieves 212 and 500, 64-75 % for
  sieve 64; 1985: 588.2 = 1 / 0.0017 m2, half cores 1,176.5).
- The biomass of the report is not in the OBIS dataset. The remarks of every record have "density=as2", meaning unknown.
- BENTH-MARC: read as density (ind/m2) from the next run on (user 2026-12-17; `Recovery/observedindividualcount_manual.xlsx`).
- Status: not reported.

OG-43. **ICES Vulnerable Marine Ecosystems (OBIS e5389590-6d7e-4752-b84b-faa2a411db87): weights with the unit "nr" (found 2026-12-17).** (to check)
- Records: 1,236 with measurement type WT (0.0001-998, median 0.05) and 1,107 with CT; both have the unit "nr" (number).
- Error (suspected): WT is a weight, probably in kg like WTMEA ("KG") in the same dataset. 78 of the CT values have decimals (e.g. 5.018 and 7.63) and are not
  counts; for some of them WT is exactly CT / 1000, as if CT were the weight in g.
- Evidence: the values. The ICES documentation was not checked.
- BENTH-MARC: neither CT nor WT is read.
- Status: not reported.

OG-44. **Svalbard Tidal Zone data (OBIS 857a8ddb-d144-416e-bc61-5f58280a0a01, GBIF 6ff714b9-7f7b-41e1-8383-ebbc5d824714, doi 10.15468/t38vub): counts and densities mixed in one field (found 2026-12-17).** (to check)
- Records: 160 in OBIS.
- Error (suspected): most values of 1988, 1994 and 1996 are individuals per m2 (97-100 % are multiples of 25 = one animal in 0.04 m2; maximum 25,000); those
  of 1993 and most of 1997 look like real counts (1-27, and 9 % multiples of 25). The sample size says "1 m2" for all.
- Evidence: the values per year; no publication was checked.
- BENTH-MARC: kept as counts, flagged from the next run on (user 2026-12-17; `COUNT_DATASET_DOUBTS` in Recovery).
- Status: not reported.

OG-45. **DFO Zoobenthos data from upper Frobisher Bay, 1967 to 1973 (GBIF 31c8db7d-098d-4339-a77b-901865139f1c, doi 10.15468/svr5r8): density given as `individualCount`, and missing in half of the grab records (found 2026-12-17).**
- Records: 2,333 from the grab; 1,019 have an `individualCount`, 2,321 a biomass (in `dynamicProperties`).
- Error: `individualCount` is the number per m2 ("SampleSize=Numbers per square metre"), not the animals in the sample. 1,306 records have a biomass but no
  number, although the description says that the grab samples have both. Corrected 2026-12-21: the publisher did deliver these numbers (in
  `verbatim.txt` of the GBIF download, 1,314 records in the final file, values 2.5, 7.5, 12.5, ...); GBIF drops them as INDIVIDUAL_COUNT_INVALID
  because a count must be a whole number (see OG-67). So only the first part (density as `individualCount`) is the publisher's error.
- Evidence: the description of the dataset and the records. The data report (Wacasey, Atkinson & Glasspoole 1979, Can. Data Rep. Fish. Aquat. Sci. 164,
  https://waves-vagues.dfo-mpo.gc.ca/Library/24767.pdf, scanned) was read 2026-12-29.
- Positions (found 2026-12-29): every longitude is 0.04 degrees (2 km) too far east: all six positions compared with Table 2 of the report (p. 19), e.g. station 5a -68.405, printed 68 deg 26.7' W = -68.445. Typing errors in the numbers: Harmothoe extenuata
  (R164_397) 3.5, in Table 5 35.0; Pholoe minuta (R164_301) 375.5, in Table 5 357.5. The same report confirms "Data are
  presented on a m2 basis" (p. 3; now read). Its grab records are also in CRITTERBASE (Archambault Cusson: 2,123 with the same taxon, date and density); the positions kept the pair from being found.
- BENTH-MARC: read as density (ind/m2) and biomass (g dry weight per m2) (`SAMPLE_SIZE_DENSITY` in Recovery); longitudes corrected in step 9 and the pair with CRITTERBASE joined in step 20 (user 2026-12-30), from the next run on.
- Status: not reported.

OG-46. **MAREANO grab, beam trawl and RP-sledge (OBIS d556b9d4-7625-4aa2-894d-441eabae47f7, 14fa3c3e-259c-4af9-9314-eee1dc3a119b, 152259dc-9c20-4c1a-9644-8e4b509d4f73; IMR): wet weight with the code for dry weight (found 2026-12-17).** (sledge: to check)
- Records: every biomass: 55,924 grab, 28,446 beam trawl, 18,236 sledge (Recovery stage).
- Error: `measurementTypeID` is NERC P01 ODRYBM01, "Dry weight biomass (in assayed sample)"; `measurementType` says only "Biomass". The harvested GBIF copies have no code.
- Evidence: the description of the grab dataset says "wet-weight for each taxa" (doi 10.15468/dlaxsw), and the CRITTERBASE copies of grab and beam trawl
  have the same values as wet mass. The description of the sledge dataset (doi 10.15468/gecvl4) states no weight type, so for the sledge wet is
  only suspected, from the values: in 83 species with 10 or more weights in both, an animal weighs 0.86 times one of the grab (median). Dry weight would be about 0.2
  times (Crustacea 17-25 %; Ricciardi & Bourget 1998, doi 10.3354/meps163245, Table 1). Not confirmed with the publisher.
- BENTH-MARC: `biomassType` = wet for grab and beam trawl (from the CRITTERBASE copies); empty for the sledge until the publisher has confirmed it (user 2026-12-17).
- Status: not reported; the user asks the publisher whether the sledge biomass is wet weight.

OG-47. **Okeanos Explorer EX2304, Aleutians (OBIS 76870ffd-cad1-4940-beba-347c0fcbfa75, GBIF 9c3dc69b-1e8a-42ea-ad51-1f686f8f3e43, doi 10.15468/34x3ay): `organismQuantity` without `organismQuantityType` (found 2026-12-17).** (to check)
- Records: 9,416 in OBIS (7,361 exact numbers, 2,055 classes: "21-50", "51-100", ">100"); GBIF has only the 7,361 exact numbers.
- Error: the type is empty, so the source does not say what is counted. Probably the number of animals or colonies seen in one ROV video annotation.
- Evidence: the values (1 in 4,391 records). The expedition report (https://repository.library.noaa.gov/view/noaa/70924) does not define them; the annotation
  guide of NOAA Ocean Exploration could not be opened.
- BENTH-MARC: the exact numbers are read as `individualCount` and flagged from the next run on (user 2026-12-17; `QUANTITY_WITHOUT_TYPE` in Recovery);
  the classes are not used.
- Status: not reported.

OG-48. **RBINS collections (OBIS, e.g. 1503ae13-246a-4e1a-9255-30331c8f6a2c, Cnidaria): water depth given as `sampling_elevation` (found 2026-12-17).** (to check)
- Records: 135 in seven collections; 122 of them have no depth.
- Error (suspected): the values are positive (1-1,535 m), so as an elevation they would lie above sea level. In 12 of the 13 records that also have a depth, the two are equal.
- Evidence: the values. Against GEBCO they are less exact than in other datasets (middle 90 %: 0.34-1.38 times the GEBCO depth).
- BENTH-MARC: read as depth where there is none, and flagged, from the next run on (user 2026-12-17; `MOF_DEPTH_ASSUMED` in Recovery).
- Status: not reported.

OG-49. **Natural History Museum Rotterdam - Specimens (GBIF a307e4d7-1de2-4adc-95d5-a0a8d5f57236, doi 10.15468/kwqaay): warm-water snails at Arctic positions (found 2026-12-18).** (to check)
- Records: NMR993000031804 *Haliotis rufescens* (red abalone), 64.15 N -21.92 E (off Reykjavik), 1999-07; NMR993000094014 *Tegula pulligo*,
  77.17 N -95.39 E, "Table Island" (Canadian Arctic), no date.
- Error (suspected): *H. rufescens* lives on the Pacific coast of North America and *Tegula pulligo* in the North Pacific (Claude's general
  knowledge, no source checked). Probably the place where the shell was bought or found (a souvenir), or wrong positions or names.
- Evidence: the records themselves (gbifID 2570105555, 2570167390).
- BENTH-MARC: the names are new with the harvest of 2026-12-18 and wait for a decision in `Validate_nomenclature/validated_nomenclature_manual.xlsx` (step 11).
- Status: not reported.

OG-50. **Atlantic Reference Centre Museum of Canadian Atlantic Organisms (GBIF 83a517aa-f762-11e1-a439-00145eb45e9a, doi 10.15468/wsxvo6; OBIS ce1d93f3-8b0f-4ee7-9a4d-0393a6ec7fea): *Octopus vulgaris* in Ungava Bay (found 2026-12-18).** (to check)
- Records: catalogue number 63010 (gbifID 1675607811), 59.5 N -67.5 E, "Ungava Bay", 549 m, 1969-09-06; the OBIS copy has the same record.
- Error (suspected): *Octopus vulgaris* is a warm-water species that is not known from the Labrador Sea or Hudson Strait (Claude's general
  knowledge, no source checked): probably a misidentification (e.g. *Bathypolypus*). The dataset also has *Spisula solidissima* off Labrador.
- Evidence: the record.
- BENTH-MARC: name new with the harvest of 2026-12-18; decision open in step 11.
- Status: not reported.

OG-51. **Mapping of vulnerable marine species and habitats, Moldefjorden in Molde (GBIF 9ec624fa-78b9-406b-8248-8f4e99b03b40, doi 10.15468/9zrf44) and Brønnøyfjorden in Nærøysund (GBIF 24682f5d-dacf-4a93-869c-d308b1127f1c, doi 10.15468/5raanc): year 2025 instead of 2024 (found 2026-12-18).**
- Records: 1,413 (Moldefjorden) and 73 (Brønnøyfjorden), harvest of 2026-12-18.
- Error: the records are dated 2025 (e.g. 2025-05-14, 2025-12-17). The same records (same occurrenceIDs) in the combined dataset of the same publisher,
  "Mapping of vulnerable marine species and habitats in Brønnøyfjorden, ... Moldefjorden and Sklinna" (GBIF 8ff2fc9c-bd30-45ec-8b90-179b523cf6b0,
  doi 10.15468/27cj72), are dated 2024, and so is the temporal coverage of both datasets' own metadata (2024-05-14/15 and 2024-12-11/12).
  Brønnøyfjorden was published on 2025-12-18, one day after its supposed last sampling day.
- Evidence: GBIF metadata of the three datasets (API, 2026-12-18); deduplication review (step 19), occurrenceID links.
- BENTH-MARC: the combined dataset (2024) is the copy kept; the 2025 records are removed as its duplicates. Nothing wrong in the data.
- Status: not reported.

OG-52. **GBIF "presumed negated" coordinates: GBIF's sign change is wrong for part of the records (found 2026-12-18).** (partly to check)
- Records: GBIF flags 532 records of the input of step 19 with `PRESUMED_NEGATED_LONGITUDE` and 50 with `PRESUMED_NEGATED_LATITUDE`; 461 and 47
  are in the final file of 2026-12-18.
- Error: GBIF changes the sign of a coordinate when the record's country does not fit the position and the changed position does. Checked
  against GEBCO 2026 (record depth vs GEBCO depth at both positions; position on land):
  - Antarctic records moved into the Arctic (latitude AND longitude negated; 16 records, all in the final file): "The Mysidae of the ANDEEP I-III
    expeditions" (GBIF a75a07e9-c949-4f7b-8f54-ee05ab7d5ac5, 12; ANDEEP III 2005, original 71.16 S 13.98 W = eastern Weddell Sea, now 71.16 N
    13.98 E off Lofoten, *Pseudomma antarcticum*), *Oswaldella tottoni* (1de8cca0-cd2f-4a31-aaf5-fac570f8cee5, 1), *Hemijassa goniamera*
    (6f7c2191-a210-4685-98f6-7a90241131df, 1) and *Chitinactis marmara* (f0ab84e8-4ff4-46a8-a567-a9acd016305c, 2), all 1998, about 71 S
    10-13 W. Probably the country Norway (Dronning Maud Land claim) made GBIF move them to Norway (assumption, not checked).
  - Marine invertebrate collection NTNU University Museum (GBIF ead6339f-39f8-46be-b059-d1c48d88ab29, OBIS a5f015fd-b53f-43f6-a8b6-f725775e4845):
    of 87 flagged records, 84 have a depth within 0.8-1.25 x GEBCO at the publisher's (western) position and none at GBIF's (correlation of
    record depth with GEBCO 0.99 vs 0.65); in 60 the depth is deeper than the deepest GEBCO cell within 5 km of GBIF's position, so deep
    fjords do not explain it. E.g. 63.02 N 7.02 W (958 m, north of the Faroes) became 7.02 E (Norwegian coast); 67.05 N 13.42 W: 930 m,
    GEBCO -946 m there, -66 m at GBIF's 13.42 E (deepest within 5 km -223 m).
    The OBIS copy has the publisher's position, but the GBIF copy is the one kept, so 72 records in the final file are at the wrong position.
  - Invertebrates Collection of the Swedish Museum of Natural History (GBIF 56aa0680-0c60-11dd-84cd-b8a03c50a862): mixed, 33 on land at GBIF's
    position and 19 fit the original depth, against 8 + 16 the other way, 80 undecided. NMNH Extant Specimen Records (GBIF
    821cc27a-e3bb-4bc5-ac34-89ada245069d): 48 on land at GBIF's position (5 of them in the final file).
  - GBIF is right (the publisher's sign is wrong, see OG-53) for IO PAN Polychaeta and Sipuncula, CAS Invertebrate Zoology, the RBINS 1907
    records, the Swedish Museum's 1898 station 76.6 N 12.17 E (1,750 m, *Diastylis stygia*) and NMNH 1887 *Crago septemspinosus* off
    Newfoundland.
  - GBIF is also right for 82 records the check below had moved back in the run of 2026-12-18 17:15 (places on land, shallow depths): OG-59.
- Evidence: the records' `issue` column, GEBCO 2026 (`GEBCO/gebco_merged.tif`), the taxa (Antarctic species), the deduplication review.
- BENTH-MARC (since 2026-12-18, user: "fix this and flag"): Recovery (step 16, `GBIF/negated_coordinates.py`; after the dataset
  and taxon filters) checks every flagged GBIF record against GEBCO 2026 (run of 2026-12-18: 564 records in 39 datasets; at the
  harvest 784, the rest removed by the filters: parasites, fossils, terrestrial and plankton datasets). The publisher's position is
  GBIF's with the sign changed back. Rule: the record's depth (min./max. depth, else a `verbatimDepth` in metres) fits GEBCO (0.8-1.25 x,
  or within 20 m) at only one of the two positions -> that one (112 publisher, 134 GBIF; wrong in about 3 % of such decisions, test in
  `troubleshoot.md`); else the publisher's position on land (GEBCO > 0) -> GBIF's (32); GBIF's position on land is no reason for the
  publisher's (removed after the run of 17:15, OG-59); else unclear (286): GBIF's position, unless the dataset has a decision in
  `GBIF/negated_coordinates_manual.xlsx` (lists only datasets that need one); the step stops on unclear records whose publisher's latitude
  is south of 49 N. Decisions proposed by Claude and agreed by the user: original (publisher's position in the Southern Ocean; the
  records then leave the data at the LME step like every record outside the Arctic LMEs) for ANDEEP 12, *Hemijassa* 1, sea anemones 2,
  *Oswaldella* 1, Queensland Museum 2, FBIP Iziko-UCT 1 = 19 records; gbif for NMNH 1887 *Crangon septemspinosa* (waterBody North
  Atlantic). A curator's decision for a single record (sheet `records`) wins over the rule: gbif for 6 shallow Swedish Museum records, original for
  NMNH *Ophiura sarsii* 2004 (OG-59). Every flagged record that is kept is flagged (`flaggedComment` names the issue, the rule and the depths). NTNU: 83 of
  87 at the publisher's position by depth, 4 unclear. Records GBIF moved OUT of the harvest area are not harvested and cannot be
  recovered.
- Status: not reported (GBIF data processing: the country/coordinate check; and the publishers' country fields).

OG-53. **Longitude with the wrong sign in OBIS copies (corrected by GBIF) (found 2026-12-18).**
- Records: IO PAN Polychaeta (OBIS 4fafd77c-5b33-489f-9657-c152ae890575, 73) and IO PAN Sipuncula (OBIS ecd6cc58-7b09-47d3-8283-a37638b933dd, 4),
  2017, 163-166 E instead of W (the GBIF copies b33ca13f-fbd6-415e-9e29-72e227610a45, 657ee1c6-7f30-4569-a201-06fa51154941 have W: depth 45 m,
  GEBCO -44 m at W, -18 m at E); CAS Invertebrate Zoology (OBIS aa16d305-d413-4c4a-90be-b1ec3298d58d, 2): 166.3 E (GEBCO -5,990 m) instead of
  166.3 W (Unalaska, -90 m; depth 92 m); RBINS Cnidaria, Crustacea and Mollusc collections (OBIS 1503ae13-246a-4e1a-9255-30331c8f6a2c,
  bc07ccb9-337e-44cb-8412-3c3ccb27db47, 7e2053af-4cbc-4dca-ab94-6733ca52e4ad; 8 records, 1907): 56.6 W (West Greenland) instead of 56.6 E
  (Novaya Zemlya; the Belgica expedition of the Duke of Orléans, 1907, worked there: assumption from the date, not checked in the collection).
- Error: the publishers' longitude sign. GBIF changed it (`PRESUMED_NEGATED_LONGITUDE`); OBIS publishes the original.
- Evidence: occurrenceID-linked OBIS/GBIF copies, depth vs GEBCO 2026.
- BENTH-MARC: the GBIF copies are kept by the deduplication, so the final file has the right positions.
- Status: not reported.

OG-54. **Collection Tunicata SMF (OBIS d251cb06-8be1-4463-a97e-574b5eca43b0) and Collection Porifera SMF (OBIS 602bfc11-b931-4cdd-92a4-983205839adb): date 1970-01-01 as a placeholder (found 2026-12-18).**
- Records: 4 (Tunicata) and 2 (Porifera) with eventDate "1970-01-01/1970-01-01" (in the input of step 19).
- Error: 1970-01-01 is the start of Unix time, a typical placeholder for "no date". The Tunicata records are the same specimens as GBIF records of
  the Senckenberg collection (same taxa, names and positions, 74.6 N 18.23 E and 77.39 N 24.12 E) dated 1898.
- Evidence: the records; deduplication review.
- BENTH-MARC: the Porifera records are removed with their OBIS copy, which is a copy of the GBIF dataset. The Tunicata pair was
  decided "not a duplicate" in `Deduplicate/duplicate_pairs_manual.xlsx` until 2026-12-18, so 5 records were there twice, 4 of them with the
  false year; now "duplicate" (user): the 5 OBIS records are removed as records without a counterpart in the GBIF copy (sheet unmatched).
- Status: not reported.

OG-55. **Comparative study of the meiobenthos in the Arctic region in 1991 (OBIS feb3d6a4-39b2-4d91-85eb-e7e98782c80a, GBIF 23a554c4-a5ba-4600-aa2c-fb44035b7f65): densities cut to whole animals per 10 cm2 (found 2026-12-18).** (to check)
- Records: 222 records with both a count and a density; 194 with a density but no count, at all 7 stations (416 densities in all, all
  multiples of 1,000).
- Error (suspected): the density is the count per 10 cm2 cut down to a whole number, x 1,000: 3 or 5 animals in the 28.27 cm2 core (the area
  given in the same records) give 1,000 ind/m2, 6 or 8 animals 2,000 ind/m2, instead of 1,061-2,830 ind/m2 (density / count = 333, 250, 200,
  286, ... instead of 353.7). Small counts are underestimated by up to about half.
- Evidence: the values (input of step 19). The source publication was not checked.
- BENTH-MARC (since 2026-12-18, user decision): Recovery (`DENSITY_TRUNCATED` in `Recovery/recovery.ipynb`, OBIS and GBIF key) empties the
  density where the record has a count and `areaSampled` (222; the count and the area give the exact density); the other 194 densities are
  kept and flagged "density doubtful". The counts are exact.
- Status: not reported.

OG-56. **MAREANO grab, beam trawl and RP-sledge in OBIS (d556b9d4-7625-4aa2-894d-441eabae47f7, 14fa3c3e-259c-4af9-9314-eee1dc3a119b, 152259dc-9c20-4c1a-9644-8e4b509d4f73; IMR): eventDate without the day (found 2026-12-18).**
- Records: 474 grab, 66 beam trawl, 213 sledge (OBIS harvest of 2026-12-18).
- Error: the eventDate has year, month and time but no day, e.g. "2014-06T23:57:00+00:00/2014-06T00:03:00+00:00" (cruise 58GS-2014208, sample
  273): not valid ISO 8601. The GBIF copies of the same records (same occurrenceIDs; d30a617e-cac3-470c-a070-601376f45d6b,
  99006141-bf02-4821-8e6e-5818a1cbf70a, e7f1c38e-2a85-4c6e-80aa-d052766a916f) have the full dates, e.g. "2009-09-21T23:11Z/2009-09-22T00:00Z".
  The OBIS API gives no day either.
- Evidence: the OBIS and GBIF records (harvests of 2026-12-18).
- BENTH-MARC: until 2026-12-18 OBIS's `date_start` gave these records the 1st of the month (step 5); now their day stays empty. The
  deduplication keeps the GBIF copies, with the days (sample run of 2026-12-18: all 751).
- Status: not reported.

OG-57. **Alaska Ocean Observing System (OBIS 708b76e0-8e52-4387-834c-4f0d863cce0e; records of IPOE_Schnack_Polychaeta): verbatimDepth "0" next to the real depth (found 2026-12-18).** (to check)
- Records: 557 (input of step 19, harvest of 2026-12-18); also 3 in GBIF a8035a1d-e674-4d2a-bb59-b476af6a3d6d.
- Error (suspected): `verbatimDepth` is "0" while minimum and maximum depth hold the real depth (e.g. 802 m at 75.00 N, 1,950 m at 79.56 N;
  1994-1995). Probably an empty field exported as 0.
- Evidence: the records. The GBIF copy IPOE_Schnack_Polychaeta (771ca2ae-f336-495f-8a11-b700c0118454) was not compared field by field.
- BENTH-MARC: kept as published (`verbatimDepth` is the publisher's own text; the numeric depth is used). Found because the station stage
  of the deduplication copied the "0" into records of another dataset; since 2026-12-18 that stage fills no verbatim columns.
- Status: not reported.

OG-58. **SCAR Biogeographic Atlas of the Southern Ocean - Tanaidacea (OBIS bc004aa7-fb6f-433f-a783-5c05b4e2cd15, GBIF 62df6800-27f8-4f7a-bd8f-5ff82893b841): Antarctic expedition names on Arctic records (found 2026-12-18).** (to check)
- Records: 5 in each copy: "RV Ingolf | expedition= ANT XXII/3" (2, no date, 64.1-67.3 N), "expedition= ANT XXII/3" (1, 61.0 N 7.5 W), "RV
  Polarstern | expedition= ANT XXII/2" (2, 1993-1994, 74.9 and 80.6 N).
- Error (suspected): ANT XXII/2 (ISPOL, 2004-2005) and ANT XXII/3 (ANDEEP III, 2005) are Polarstern expeditions to the Antarctic; the
  records lie in the North Atlantic and the Arctic, and the Danish Ingolf expedition sailed in 1895-1896. The expedition field seems to come
  from other records (assumption; the source publications were not checked).
- Evidence: the records (input of step 19).
- BENTH-MARC: kept as published, in `eventRemarks`. Since 2026-12-18 the station stage of the deduplication fills empty `eventRemarks` of a
  kept record from its removed duplicate, so 1 record of "A revision of the genus Paraleptognathia ..." (83833785-9beb-4d2f-8448-5657c8400fca)
  carries the remark too (sample run).
- Status: not reported.

OG-59. **Museum coordinates without their west/east sign, corrected by GBIF ("presumed negated", see OG-52) (found 2026-12-18).** (partly to check)
- Records: 82 GBIF records whose sign BENTH-MARC's check had wrongly changed back (run of 2026-12-18 17:15; 64 of them in that final file):
  Invertebrates Collection of the Swedish Museum of Natural History (GBIF 56aa0680-0c60-11dd-84cd-b8a03c50a862, 32), NMNH Extant Specimen
  Records (GBIF 821cc27a-e3bb-4bc5-ac34-89ada245069d, 47), Santa Barbara Museum of Natural History - Invertebrate Zoology (GBIF
  a004778c-d113-479e-a77f-990041283a51, 1), Auburn University Museum of Natural History Invertebrates (GBIF
  4655f1f3-60a5-4346-a343-84f5836a4585, 1), Crustacea collection (Cru) at UiO NHM, Oslo (GBIF 70bf8d53-be76-4390-920a-300eee146141, 1).
- Error: the publisher's longitude lacks its sign; GBIF's position (sign changed to fit the record's country) is the place itself, often a
  town, station or island centre, on land in GEBCO. Publisher -> GBIF position:
  - Swedish Museum: 64.13333 N 21.91666 E (Gulf of Bothnia) -> 21.91666 W = Reykjavik (64°08' N 21°55' W), *Scoletoma fragilis*, waterBody
    "North Atlantic Ocean"; 69.21666 N 51.0 and 51.08333 E (Pechora Sea) -> W = Ilulissat/Jakobshavn, 3 records, 1870; 69.75433 N 51.20233 E
    -> W (Disko Bay), 22 records, 1870; 69.28333 N 52.83333 E -> W (south of Disko Island), 1871, *Pontoporeia femorata*; 79.36666 N 15.66666
    W (NE Greenland coast) -> E (northern Spitsbergen), 3 records, 1861; 65.08383 N 23.28183 E (Bothnian Bay) -> W (west Iceland), *Spio*
    1991, waterBody "North Atlantic Ocean". The years fit Swedish expeditions: Torell to Spitsbergen 1861, Nordenskiöld to Disko Bay 1870 and
    the Disko expedition of 1871 (assumption from the dates, not checked in the collection's station lists).
  - NMNH: 66.10 N 33.67 W (Denmark Strait) -> E (Karelian coast of the White Sea), 25 *Urasterias lincki*, 1999, waterBody "North Pacific
    Ocean, White Sea" (the White Sea is not in the North Pacific: a second error); 55.00 N 166.25 W -> E = Bering Island (Commander Islands), 5
    Nemertea; 52.0 N 158.0 W (4,741 m) -> E (Avacha Bay, Kamchatka), 9 *Asterias amurensis* (1906), a shallow-water sea star; 53.05 N 158.72 W
    (4,731 m) -> E = Petropavlovsk-Kamchatsky, 7 *Atylus collingi* (1883).
  - Santa Barbara: 54.707 N 167.736 W (930 m) -> E = Medny Island (Commander Islands), *Hiatella arctica*, 1968.
  - Auburn: 66.5532 N 33.103 W (Denmark Strait) -> E = White Sea Biological Station of Moscow State University (66°33' N 33°06' E),
    *Terebellides stroemii*, 2011.
  - UiO: 69.75 N 53.5 E (Pechora Sea) -> W = Disko Island (GEBCO +1,113 m there, so a centre point), *Calliopius laeviusculus*, 1898.
- Evidence: the places at GBIF's positions; the waterBody fields; the taxa (*A. amurensis* is not a deep-sea species); GEBCO 2026. For the
  shallow records of the Swedish Museum (18-90 m) GEBCO happened to fit the depth at the wrong position, which is what misled the depth rule.
  Not errors of the publisher's sign, probably: NMNH *Ophiura sarsii* 69.0064 N 168.886 W, 2004 (waterBody "Arctic Ocean, Chukchi Sea" fits
  the publisher's position; the RUSALCA 2004 cruise worked there: assumption) and Swedish Museum Clitellata 74.67 N 18.47 E, 1899 (unclear).
- BENTH-MARC: in the run of 2026-12-18 17:15 the check of OG-52 put these records at the publisher's position (land rule: 76; depth rule
  on records shallower than 100 m: 6). Since 2026-12-18 (user: "make the changes"): GBIF's position on land is no longer a reason for the
  publisher's; the 6 shallow records get GBIF's position by a per-record decision (sheet `records`; the depth rule itself stays, see
  `troubleshoot.md`, test of the depth rule); *Ophiura sarsii* keeps the publisher's position by a per-record decision. So 81 records get
  GBIF's position (those on land leave at the land check, now step 19). Run of 2026-12-18 18:48: 37 of them in the final file at GBIF's
  position, 2 back in it (Reykjavik, west Iceland), 26 gone (positions on land: White Sea coast, Disko Island centre).
- Status: not reported (to the five publishers).

OG-60. **Benthos of the White Sea - A database (GBIF 7e4c7911-9c46-46cf-8904-566fc45c07d1, doi 10.15468/kf5kwr; OBIS 843d3c1f-d82a-4ebd-b5f9-299706f04789): wrong WoRMS id for *Portlandia arctica* and *Dacrydium vitreum* (found 2026-12-20).** (to check)
- Records: all 105 *Portlandia arctica* and all 45 *Dacrydium vitreum* of the dataset (GBIF harvest of 2026-12-18); the OBIS copy has the same
  id for its 105 *P. arctica*, and its 45 *D. vitreum* are not in our OBIS harvest (reason not checked). Also 1 *D. vitreum* with the same id
  in "Bivalvia distribution data from: Deep-sea fauna of European seas ..." (GBIF 0044f3b8-8305-47c6-b96d-a351a94ace74, doi 10.14284/256).
- Error (suspected): `scientificNameID` does not belong to the name in the same record.
  - *Portlandia arctica* has 543108 = *Portlandia lenticula* var. *arctica* (unaccepted, valid name *Yoldiella lenticula*, 142001).
    *Portlandia arctica* (J. E. Gray, 1824) is 141987 (accepted). GBIF and OBIS both show these records as *Yoldiella lenticula*.
  - *Dacrydium vitreum* has 539405, a deleted WoRMS record that points to *Dacrydium viviparum* (140450). *Dacrydium vitreum* (Møller, 1842)
    is 140449 (accepted).
- Evidence: the records; WoRMS (REST API, 2026-12-12 and 2026-12-20). GBIF marks the first with SCIENTIFIC_NAME_AND_ID_INCONSISTENT, the
  second with SCIENTIFIC_NAME_ID_NOT_FOUND. Not confirmed by the publishers: the variety *arctica* could be meant.
- BENTH-MARC: the final file of 2026-12-18 has the 105 as *Yoldiella lenticula* and the 46 as *Dacrydium viviparum*. From the next run on corrected
  to 141987 and 140449, also in the OBIS copy (`Corrections/record_corrections_manual.xlsx`, 2026-12-20). Since 2026-12-25
  GBIF/gbif_aphiaid.py no longer uses deleted WoRMS ids (OG-76), so *D. vitreum* gets 140449 from the publisher's name already at step 8;
  the two *Dacrydium* rows of the corrections file then find nothing to correct and stay apply as a guard (user 2026-12-25). The 46
  records are no longer flagged (no value is changed; step 8's log shows id 539405, status deleted).
- Status: not reported.

OG-61. **WoRMS ids or names of a homonym in OBIS and GBIF datasets (found 2026-12-20).** (to check)
- Records (final file of 2026-12-18) and error (suspected):
  - "Leucon" as *Progyrator* (155617, flatworm) instead of the cumacean *Leucon* Krøyer, 1846 (110414): OBIS Alaska Ocean Observing System
    (708b76e0-8e52-4387-834c-4f0d863cce0e) 70, OBIS Kongsfjorden monitoring data - grid - 2006 (c7796179-94ff-4620-98a5-ce066e83f7ef) 9;
    GBIF Arctic soft-sediment macrobenthos (fb6f8fd5-65a5-4eb4-b85a-985fb84991e1, doi 10.15468/zn9qqg) 4, written "Leucon [Platyhelminthes]".
  - "Axinella rugosa" as *Ceratopsion rugosum* (Schmidt, 1870) (168164) instead of *Phakellia rugosa* (Bowerbank, 1866) (132510): OBIS
    Vulnerable Marine Ecosystems (e5389590-6d7e-4752-b84b-faa2a411db87) 6; GBIF Lund University Biological Museum
    (427a6290-0c65-11dd-84d2-b8a03c50a862, doi 10.15468/mw39rb) 1, where the name itself says Bowerbank, 1866.
  - "Halecium robustum" from the Aleutians as *Halecium lankesterii* (117592, Pieper's name) instead of *H. harrimani* (284734, Nutting's
    name): OBIS NMNH Invertebrate Zoology Collections 1. GBIF has *H. harrimani* for this name in the NMNH dataset.
- Evidence: WoRMS (REST API, 2026-12-20); the GBIF dataset in the first point has 18 records of three *Leucon* species that are all Cumacea.
  - To check: "Musculus" as *Tellina* (138533) instead of the mussel genus *Musculus* (138225): NaGISA Project (OBIS
    0c59dc30-4b06-4572-addc-155042f81fd0, GBIF 6d28a527-bf84-4e58-b133-0e60987b5e7c) 93 each. The publisher's id 876764 is a homonym that WoRMS places in *Tellina*.
    That the mussel is meant is an assumption (the usual meaning of the name): the least certain of the corrections of 2026-12-20.
- BENTH-MARC: the first three are corrected from the next run on (`Corrections/record_corrections_manual.xlsx`, 2026-12-20; all copies at the merge, so more
  records than above). The 4 GBIF records with "Leucon [Platyhelminthes]" are in `GBIF/publisher_names_manual.xlsx`. *Musculus*: corrected too (user 2026-12-20: apply).
- Status: not reported.

OG-62. **Museum records placed in the Arctic by a wrong sign or swapped coordinates (found 2026-12-20).**
- Records and error:
  - Collection Porifera SMF (965a9618-f762-11e1-a439-00145eb45e9a, doi 10.15468/kvr2go), gbifID 1675573089, "Cinachyra babarta Sollas 1886":
    72.0, 172.0, but the locality is Ross Sea: the latitude lacks its minus sign.
  - Yale Peabody Museum (854e35e6-f762-11e1-a439-00145eb45e9a, doi 10.15468/0lkr3w), gbifID 1571709583, *Clathria prolifera*: 75.9042, -41.2475,
    but the locality is Long Island Sound, Connecticut: latitude and longitude are swapped.
  - Santa Barbara Museum (a004778c-d113-479e-a77f-990041283a51, doi 10.15468/e8txdn), gbifID 4103857746, "Apoma gracilis": 77.85, -18.3833, but
    the locality is Saint James Parish, Jamaica: latitude and longitude are swapped.
  - Taxonomic Information System for the Belgian coastal area (2d880bf8-b3e1-4bc5-b46e-c961180ff869, doi 10.15468/zx9xxx), gbifID 5794571199,
    *Holothuria minuta*: 78.75, -16.0, but the locality is Spitsbergen: the longitude should be east.
  - To check: Collection Crustacea - ZMB (7b84c0a2-f762-11e1-a439-00145eb45e9a, doi 10.15468/fwghff), gbifID 251640648, "Orchestia chiliensis":
    63.5, -64.833333 (Baffin Island), a species of Chile; perhaps 63.5 S. The record has no locality.
- Evidence: the locality text of the records (GBIF harvest of 2026-12-18); WoRMS distributions.
- BENTH-MARC: the *Cinachyra* record is removed from the next run on (user decision 2026-12-20: rule *Cinachyra barbata* in
  `Filters/taxon_removals_manual.xlsx`). The *Orchestia* record is removed in step 9 from the next run on (user decision 2026-12-20). The other three are
  not in the final file.
- Status: not reported.

OG-63. **Antarctic museum records placed in the Arctic: the minus sign of the latitude is missing (found 2026-12-20).**
- Records: 64 in 8 GBIF datasets, all in the final file of 2026-12-18 (gbifID):
  - Collection Porifera SMF (965a9618-f762-11e1-a439-00145eb45e9a, doi 10.15468/kvr2go), 33:
    - locality Ross Sea, at 71-74 N 167-172 E, 10: 1675559250, 1675559251, 1675572502, 1675573089 (OG-62), 1675573093, 1675573096, 1675578228,
      1675578229, 1675578702, 1675578710.
    - locality "Weddell Meer" or "Wedell Meer", at 69.4-71.3 N 8.3 W-14 E, 20: 472909250, 684327164-684327171, 684327236-684327240,
      684327242-684327244, 1233027915, 1270609332, 1270609333.
    - no locality, but the same longitude (8.3167 W) and date (2008-01-12) as the Weddell Sea records, 3: 472908657, 472908999, 911928287.
  - Santa Barbara Museum of Natural History - Invertebrate Zoology (a004778c-d113-479e-a77f-990041283a51, doi 10.15468/e8txdn), locality
    Antarctica, 19: at 77.845, -166.642 (15; McMurdo Sound is at 77.8 S 166.6 E, so both signs are wrong) 4103795154, 4103806348, 4103862338,
    4103907067, 4103913601, 4103918302, 4103937545, 4103941319, 4103943740, 4103958285, 4103967794, 4103979552, 4103982022, 4104018591,
    4104029422; at 64.8, -64.1 (2) 4103809849, 4104027584; at 63.917, -82.333 (2) 4103896848, 4104007316.
  - Type locality distributions from the World Register of Marine Species (2f7c33b3-ea7a-40ac-a3b7-bace96f978f7, doi 10.15468/nmcdsv), 4:
    4055769875 (McMurdo Sound), 4055759368 (Ross Sea), 4055769097 (Weddell Sea), 4055763931 (Antarctic Peninsula).
  - Museum of Comparative Zoology, Harvard (4bfac3ea-8763-4f4b-a71a-76a6f5f243d3, doi 10.15468/p5rupv), Larsen Ice Shelf, 3: 1827789612,
    1827789615, 1827789710.
  - Collection Cnidaria SMF (966092f2-f762-11e1-a439-00145eb45e9a, doi 10.15468/e2vb1g), Polarstern, Weddell Sea, 2: 362520972, 362520973.
  - Auburn University Museum (4655f1f3-60a5-4346-a343-84f5836a4585, doi 10.15468/kpb05k), Bellingshausen I, 1: 3771933010.
  - Natural History Museum, London (7e380070-f762-11e1-a439-00145eb45e9a, doi 10.5519/qd.91gz53ab), Terra Nova station 339, British
    Antarctic Expedition, 1: 1056611878.
  - Shirshov Brachiopoda collection (d62e2c55-68e7-41d1-9dc0-c7f1bb1d45b6, doi 10.15468/k9x9ph), Prydz Bay at 69.348, -76.395 (both signs
    wrong), 1: 5186607938.
- Error: the locality is Antarctic, the latitude is positive. For some records the sign of the longitude is wrong too.
- Evidence: the locality text of the records (GBIF harvest of 2026-12-18); many taxa are Antarctic (*Rossella antarctica*, *Cinachyra antarctica*,
  *Cornulum antarcticum*, *Nacella polaris*). None of the 64 has GBIF's issue PRESUMED_NEGATED_LATITUDE, so the check of OG-52 does not see them. The
  original labels were not checked.
- To check: Malacology Collection, Academy of Natural Sciences of Philadelphia (86b50d88-f762-11e1-a439-00145eb45e9a, doi 10.15468/xp1dhx),
  4422551318, *Chlamys islandica* at 63.348, -52.666 (West Greenland) with locality Ross Sea: an Arctic species, so probably the locality is wrong. Copy in OBIS: e5fac3c9-8aa4-4b3c-9f2f-648bd781a0d0. Kept and flagged from the next run on (user decision 2026-12-20).
- Not an error: "Antarctic Hamn", "Antarctichamna" and "Antarctic Sund" are places in East Greenland.
- Found with a search for Antarctic place names in `locality`. A later search in the other text fields, also in OBIS: OG-64.
- Copies in OBIS: the four type localities are also in OBIS b74b429a-4052-4f5b-bff3-fe0b5a2e8669.
- BENTH-MARC: 1675573089 is removed by a taxon rule (OG-62). The other 63 and the 4 OBIS copies are removed in step 9 from the next run on
  (`Corrections/record_removals_manual.xlsx`, user decision 2026-12-20).
- Status: not reported.

OG-64. **More records from the Southern Ocean placed in the Arctic, found in other text fields than `locality` (found 2026-12-20).**
- Records: 12, all in the final file of 2026-12-18, and 5 copies of them in the other database:
  - Canadian Museum of Nature Crustacea Collection (GBIF 87f42a91-8dfd-44f1-aabb-8b6ef14aba82, doi 10.15468/thiry8), Pycnogonida, 2: 1947410729,
    1947410901; `locationID` "Conlan 1998 McMurdo Outfall South A-20m", `county` "Ross I. (W. Antarctica)", at 77.8485, -166.655: both signs wrong.
  - RBINS Crustacea collection (GBIF db2cd6fc-a7d5-43ad-b944-8a663d57ae73, doi 10.15468/xtppux), *Epimeria*, "Antarctica, East Weddell Sea", 3:
    4161725091, 4161725104, 4161725296; copies in OBIS (bc07ccb9-337e-44cb-8412-3c3ccb27db47), 3: b33b329d-f763-408d-9da4-076459631434,
    448f3a32-8e3a-4c18-b5de-cc46943f3e0a, 7f78ac40-1b5f-460e-923f-d27b459893a6. Latitude without minus sign.
  - Auburn University Museum (GBIF 4655f1f3-60a5-4346-a343-84f5836a4585, doi 10.15468/kpb05k), *Sterechinus neumayeri*, Burdwood Bank, `continent`
    ANTARCTICA, 1: 3771933022. Latitude without minus sign.
  - San Diego Natural History Museum (GBIF 2a6e6cbf-3ac8-47b7-aba1-99a776fc5f18, doi 10.15468/zmtv9t), *Pallenopsis patagonica*, vessel Hero, cruise 691,
    United States Antarctic Program, 1: 5889192311. Latitude without minus sign.
  - Western Australian Museum (GBIF 7c93d290-6c8b-11de-8226-b8a03c50a862, doi 10.15468/5qt0dm), Polychaeta, "RV Investigator Kerguelen Plateau 2020", 1:
    3901879984, at 82.8667, -55.2267: latitude and longitude swapped.
  - NMNH Invertebrate Zoology (OBIS 89e23fc8-3f61-4480-9de3-358fe6eefe0b), `country` Antarctica, 2: 37fa3129-efd5-4327-b31b-84178a89f56f (Paradise
    Harbor), a6cd5396-1bfb-401f-aeed-a0543a1acf95 (Victoria Land). Latitude without minus sign.
  - Ant'Phipoda Database (OBIS fc1a0412-ed81-420b-a9f3-dd2121faec62), *Stilipes macquariensis*, "Region: Macquarie Island" (54.6 S 158.9 E), at
    54.835, -54.686, 2: 2aecbda1-90ba-481f-92ba-03daf2967e59, dc71c06b-b877-464c-8874-a586e59dfc96; copies in GBIF
    (891e34fa-f762-11e1-a439-00145eb45e9a), 2: 144775215, 144775216. Both coordinates wrong.
- Evidence: the place names in the records themselves (harvests of 2026-12-18). The original labels were not checked.
- To check: RBINS stations 6 and 11 of WED96 have the dates 1996-12-07 and 1996-02-13; one of them may be wrong.
- To check: *Gondogeneia antarctica* (an Antarctic amphipod by its name), 5 records at 67.240, 14.712 (Norway) in ARMS-MBON data on long-term monitoring of hard-bottom communities: COI results from 2018-2020 (OBIS
  066f002f-58d5-4687-bdb8-b39cdaef0c2b): the position is probably right, the identification may not be.
- Found with a search for Antarctic place names in the text fields of the OBIS and GBIF harvests. Records without any place name are not found this
  way. CRITTERBASE and OGSL were not searched.
- BENTH-MARC: the 12 records and their 5 copies are removed in step 9 from the next run on (`Corrections/record_removals_manual.xlsx`, user
  decision 2026-12-20).
- Status: not reported.

OG-65. **WoRMS ids that belong to another animal than the name in the same record (found 2026-12-20).** (to check)
The letters a-i are the numbers in column `source` of `Corrections/record_corrections_manual.xlsx` and in `flaggedComment` of the corrected records.
- Where the ids come from: the publisher delivers name and WoRMS id (`scientificNameID`) as two fields; in the OBIS and GBIF records the wrong id is already in
  the publisher's field. OBIS and GBIF mostly follow the id ("Cumacea" is shown as Monstrilloida); GBIF flags most of them
  SCIENTIFIC_NAME_AND_ID_INCONSISTENT. For the CRITTERBASE records it is not known who entered the id.
- Why the name is taken as right (assumption, except in b): a wrong number is easily overlooked, a wrong name is not. Evidence per dataset below.
- Records at the merge, name: id in the source (its taxon) -> right id:
  - **OG-65a** Macrofauna associated with submarine groundwater discharge ... (GBIF df5a517f-e1b6-4a3a-b2a6-c6c9da38e7f1, 25 records; OBIS
    0f233b7c-9247-40a8-a35f-3ea375f0942c, 21). 11 names in one dataset, so probably something went wrong when the id column was filled in:
    Ophiuroidea: 123081 (Crinoidea) -> 123084. Ophiuridae: 123257 (*Tethyaster*) -> 123200. Thyasiridae: 138549 (*Thracia*) -> 219.
    Phyllodocidae sp.: 941 (Pholoinae) -> 931. Polynoidae: 948 (Syllidae) -> 939. Orbiniidae: 129419 (*Naineris*) -> 902.
    *Aricidea quadrilobata*: 130141 (*Goniada norvegica*) -> 734529. *Axinopsida orbiculata*: 138551 (*Axinus*) -> 141652. Cumacea: 1106 (Monstrilloida) -> 1137.
    *Leucon nasica*: 110232 (*Protoperidinium mediterraneum*, a dinoflagellate; only in the GBIF copy) -> 110618.
    *Lumbrineris mixochaeta*: 130256 (*Cenogenus brevipes*, accepted id 333182) -> 130250.
  - **OG-65b** Marine soft-bottom polychaete assemblages from the east coast ... (GBIF 99bf8c29-6963-43e9-91b3-e3dacf254e22, OBIS
    ed2e3dcf-1aa0-445a-926e-2043a437c8d2), 9 each. "Pectinidae" (scallops, 213): 980 (Pectinariidae, polychaetes). Here the NAME is probably wrong and the id
    right: all 497 records in the GBIF copy are annelids by their id, the title says polychaetes, and other family names are misspelled ("Eucinidae", "Nereidae").
  - **OG-65c** IceAGE Isopoda (CRITTERBASE Brix et al 2019 Isopoda, GBIF d9d10838-a90f-4622-8ab0-9fdea67b9ba6, OBIS cd1f299a-929a-4a51-b59e-bd5417d65d9c), 5 each.
    Paramunnidae: 387313 (*Paramunida*, a squat lobster) -> 118266. A dataset of isopods, and Paramunnidae are isopods.
  - **OG-65d** NMNH Invertebrate Zoology (OBIS 89e23fc8-3f61-4480-9de3-358fe6eefe0b), 6. Terebellidae: 532214 (Seraphsidae, snails, accepted id 411720) -> 982.
  - **OG-65e** AMBON epifauna 2023 (GBIF f2d6ce68-d708-43f4-b6d7-4bc5db7f335e, OBIS 2007796b-776d-4892-aaea-eebb21ab8b05), 3 each. *Distaplia alaskensis*: 181923
    (*Diastylis alaskensis*, also in the dataset with this id) -> 250424. The publisher's class is Ascidiacea, which fits the name.
  - **OG-65f** DFO Arctic epifauna trawl (GBIF c4d84327-4073-4b12-8657-a20673e6f05b, OBIS da68703a-f136-4f93-8f4d-435464ea94ed), 1 each. *Stephanasterias albula*:
    103105 (*Stegocephalus inflatus*, an amphipod, also in the dataset with this id) -> 123808. The publisher's class is Asteroidea, which fits the name.
  - **OG-65g** COMARGIS (OBIS f3d7798e-7bf2-4b85-8ed4-18f2c1849d7d), 2. *Owenia* sp.: 129247 (*Kirkegaardia*, accepted id 884676) -> 129427: two digits swapped.
  - **OG-65h** UNIS AB-202 (GBIF 3e16489a-aec3-47bd-b296-93c6ee3e9985), 2. *Beroe cucumis*: 150457 (*Onchidoris bilamellata*, a sea slug, also in the dataset with
    this id) -> 106358. In one of the two records the publisher's phylum is Ctenophora, which fits the name.
  - **OG-65i** Natural history museum data on Canadian Arctic marine benthos (GBIF eaf9401e-a5e3-4a27-89ad-2d6ac6559167), 1. *Heterocyprideis sorbyana*: 141317
    (*Onoba mighelsii*, a snail) -> 127991.
- Evidence: the records (harvest of 2026-12-18); WoRMS (REST API, 2026-12-20). Not confirmed by the publishers.
- BENTH-MARC: 32 of the 34 rows have decision `apply` (user 2026-12-20), so the ids are corrected in step 9 from the next run on. The two rows of OG-65b have decision
  `keep`: the records stay Pectinariidae.
- Status: not reported.

OG-66. **GBIF matched plant names to animal genera of the same name (homonyms) (found 2026-12-21).**
- Records (harvest of 2026-12-18): Jordal (GBIF 09c38deb-8674-446e-8be8-3347f6c094ef, doi 10.15468/wqsad9; a botanist's survey of streams and
  woodland in Møre og Romsdal, Norway): "Metzgeria furcata" (a liverwort) as the snail genus *Metzgeria* A. M. Norman, 1879 (14 records, 9 in the final file of
  2026-12-18), "Phyllodoce caerulea" (blue heath) as the polychaete genus *Phyllodoce* Lamarck, 1818 (22, 4 in the final file), "Porella platyphylla" (a
  liverwort) as the bryozoan genus *Porella* Gray, 1848 (4, none in the final file).
- Error: GBIF's taxonomy (COL XR) does not know the species, raises the name to the genus (TAXON_MATCH_HIGHERRANK) and picks the animal homonym.
  The publisher's data are right.
- Evidence: the GBIF Backbone matches the three names to Plantae (API species/match, 2026-12-21); `habitat` of the dataset is streams and woodland.
  Search of all 365 names in the final file that GBIF raised to a genus of the same name: these are the only plant homonyms.
- BENTH-MARC: all 40 records of the three names are removed in step 9 from the next run on (`Corrections/record_removals_manual.xlsx`, user 2026-12-21).
  The dataset's two shore animals (*Patella vulgata*, *Semibalanus balanoides*) are real and stay.
- Status: not reported (to GBIF: COL XR matching).

OG-67. **Values that GBIF cannot read because of their format, so the interpreted field is empty (found 2026-12-21).**
- `individualCount` written with decimals ("3.0") or as a density (2.5): GBIF drops it (INDIVIDUAL_COUNT_INVALID). Records in the final file of 2026-12-18:
  Mapping of vulnerable marine species and habitats, Norway (GBIF 328eee7e-4ba7-48ed-b10c-819522541a53) 1,796 whole numbers written "1.0", "2.0", ...;
  Offshore reference stations (Finnmark) (e456656a-43b1-4bdf-a6dc-64da6a6370ad) 9,654 and Norwegian/Barents Sea (b92ae968-1714-401e-aff5-f08a7ded369b)
  8,228, Benthic fauna around Franz Josef Land (92ad30f5-171f-41d3-9436-99fe7d5d4b56) 1,708: the same (BENTH-MARC fills most from the OBIS copies);
  DFO upper Frobisher Bay 1,314 densities (OG-45); Nematodes of the central Arctic Ocean (b448c33d-6374-471a-a8b6-cbf96c6ca89b) 494 densities.
- `individualCount` = -999 for "unknown": NOAA Deep-Sea Coral Research and Technology Program, 35,748 records in the final file (GBIF drops it; right).
- `minimumDepthInMeters` = "0E-10" (zero in scientific notation): CAS Invertebrate Zoology, 300 records in the final file. GBIF drops the minimum
  (DEPTH_NON_NUMERIC), so BENTH-MARC gives these records the maximum as minimum too (e.g. 20-20 m instead of 0-20 m).
- Evidence: `verbatim.txt` of the GBIF downloads of 2026-12-18 (doi 10.15468/dl.956jpu, 10.15468/dl.8ruzrq) against the interpreted `occurrence.txt`.
- BENTH-MARC: from the next run on, `GBIF/GBIF.ipynb` takes the publisher's value from `verbatim.txt` where GBIF dropped it (counts: a number >= 0, so -999
  stays empty; depths: a plain number, so "0E-10" = 0) (user 2026-12-21).
- Status: not reported (minor; to the publishers when other errors are reported).

OG-68. **Arctic Ocean Diversity (GBIF 84b72ee4-f762-11e1-a439-00145eb45e9a, doi 10.15468/xrzanm): plankton and sea-ice samples mixed with
benthos, without gear or life stage (found 2026-12-21).** (to check)
- Records: the dataset has 33 collections (`collectionCode` such as 2006B1, 2008P1, 2007I2). In the final file of 2026-12-21, B collections
  13,409 records, P collections 13,572, I collections 535. No collection has `samplingProtocol`, `lifeStage` or gear, and the dataset's EML does not
  explain the codes.
- Evidence (content only, so a reading, not a fact): ArcOD studied three realms, sea ice, water column and seafloor. The P collections hold pelagic
  taxa (*Oithona similis*, Calanoida, *Conchoecia*/*Boroecia*, *Dimophyes arctica*, hydromedusae such as *Eirene indicans*, *Aeginopsis laurentii*); 2008P1
  (Bering and Chukchi Seas 1985-1989, 9,156 records in the final file) holds mainly Paguridae, *Chionoecetes*, *Hyas*, Pandalidae, Osteichthyes and 420
  Balanomorpha, which looks like a meroplankton survey of larvae. The I collections hold ice amphipods (*Gammarus wilkitzkii*, *Apherusa glacialis*,
  *Onisimus nanseni*/*glacialis*) and ice meiofauna. Probably P = pelagic, I = sea ice, B = benthic.
- Confirmed by the titles: 30 P and I collections are also published as datasets of their own; 27 titles name zooplankton or sea-ice fauna
  (e.g. 2006P2 "Zooplankton Bering Strait Tiglax 1991", 2007P5 "WhiteSeaPlankton", 2008I1 "Ice Amphipods Svalbard, 2000"), 3 are project
  names, none benthos; all were already decision = remove. The OBIS bundle "Alaska Ocean Observing System" (708b76e0-8e52-4387-834c-4f0d863cce0e)
  carries 2007P5 and 2008I1 too (1,960 records; 1,039 of them were kept in the final file as copies of Arctic Ocean Diversity records).
- BENTH-MARC: the P and I records of every ArcOD dataset are removed at the merge, step 9 (`Datasets/arcod_collections.py`, user decision
  2026-12-21): 34,377 of Arctic Ocean Diversity and 1,960 of Alaska Ocean Observing System at harvest. The dataset-level plankton screen
  (`Filters/plankton_manual.xlsx`, kept 2026-12-14) did not see this because no record has a life stage.
- Status: to check; ask the publisher (OBIS/ArcOD, Bodil Bluhm) to document the B/P/I codes and the gear in the bundles.

OG-69. **Megabenthos-Epibenthos Greenland (OBIS 17493494-2170-4e2d-bc37-d1c7334c6521) and Southeastern Chukchi Sea epibenthos 1976, Falk (GBIF
40ee219d-ab5f-4917-9c7a-6137dba77b05, doi 10.15468/pdbroz): `samplesize` without a unit (found 2026-12-11, checked again 2026-12-22).** (to check)
- Records: 532 and 1,621 in the final file of 2026-12-21. Both datasets give `samplesize=` in `dynamicProperties` (ArcOD style), no unit.
- Megabenthos Greenland (underwater video, Hopcroft 2019): one value per station (82-1,153, 25 stations), so probably the seabed area seen per
  transect, unit unknown (m2?). Its `observedindividualcount` is fractional in 89 % of records, so a density with an unknown reference
  (already stored as `density` without unit, `Recovery/observedindividualcount_manual.xlsx`).
- Falk 1976 (Feder et al. 2005, Polar Biology 28:402-421, doi 10.1007/s00300-004-0683-4): 6-37 different values per station (0.01-8,178), one
  per taxon, so NOT a sampled area. SOLVED 2026-12-22: every record (OBIS copy 392bc81f-4a51-429e-93d2-be78799fdd82, 1,626; GBIF copy, 1,637) has
  `occurrenceRemarks` "Sample size: wet wt kg km2": the OBIS-schema field SampleSize holds the taxon's wet-weight biomass in kg/km2 (= g/1000 m2).
  Plausible: per station (70 stations, cruise FN762, `locality` "FN762, A22") the sum is 0.06-17.3 g/m2, median 1.7, mainly sea stars
  (*Asterias amurensis*), *Neptunea*, *Chionoecetes opilio*. No other OBIS/GBIF dataset of the harvests has a "Sample size:" remark. Our harvest
  tables drop `occurrenceRemarks` for these records, so Recovery never saw the remark.
  CONFIRMED by the paper (`Recovery/Evidence/s00300-004-0683-4.pdf`, read 2026-12-22): p. 404, "Abundance and biomass were converted to
  individuals km-2 and kg km-2"; Table 2 "wet weight (kg km-2)". Table 3 equals the dataset: A54 *Strongylocentrotus droebachiensis* 4,111,
  *Psolus japonicus* 412, *Hyas coarctatus alutaceus* 216; A55 total 61 (data 61.2), *Asterias amurensis* 58 (data 57.7). The dataset's A54 total
  is 1,071 higher than the paper's 5,004 because it includes Porifera (1,085): the paper left "epifauna that could not be quantified" out of
  abundance and biomass. Also from p. 404: NOAA ship Miller Freeman, 5-16 September 1976; modified Eastern otter trawl, 17 m horizontal opening
  (Feder & Jewett 1978 had used 12.2 m for the same data); tows of 30 min at 6.5 km/h (Table 4, p. 411: mean distance 3.176 km, total 222.34 km for 70 tows, so about 54,000 m2 swept per tow), usually one tow per
  station; 70 stations, 15-64 m. The dataset has no gear, only the year 1976 and no abundance (the paper's ind/km2 is not published).
- Megabenthos Greenland: no remark, no unit in the records or the EML.
- BENTH-MARC (Falk, user 2026-12-22, built, from the next run): `samplesize` -> `biomass` g/1000 m2, `biomassType` wet, no `areaSampled`
  (Recovery `SAMPLE_SIZE_BIOMASS`); gear "modified Eastern otter trawl, 17 m horizontal opening" (`DATASET_GEAR_CHECKED`, category trawl);
  dates 1976-09-05/1976-09-16, the whole survey (Date `MANUAL_DATASET_DATES`); each flagged with the paper. Megabenthos: `samplesize` stays
  `areaSampled` without unit, flagged "unit unknown (probably m2 of seabed seen per video transect, one value per station)" (user 2026-12-23,
  Recovery `AREA_UNIT_UNKNOWN_NOTES`; from the next run). Ask the publisher for the unit when reporting.
- Status: not reported.

OG-70. **Nansen Legacy JC3 macrobenthos (GBIF 1a8e24f2-98dd-4028-9a6a-66539db4e2ef, doi 10.15468/dq2gus; also CRITTERBASE "Nansen Legacy (AeN) - JC3"): title says 2023, the samples are from 2022 (found 2026-12-22).**
- Records: GBIF copy 152, CRITTERBASE copy 153 (final file of 2026-12-21), all dated 2022-03-01 or 2022-03-05.
- Error: title "Macrobenthos of the continental slope north of Svalbard from the Nansen Legacy joint cruise JC3 in Feb/Mar 2023"; the JC3
  (Winter Gaps) cruise was 19 February - 11 March 2022 (see OG-26). The CRITTERBASE export repeats the title.
- BENTH-MARC: title kept as the source gives it.
- Status: not reported.

OG-71. **SponGES deep-sea sponges (OBIS 8e8fa6e1-42c5-4793-bb2d-1ec67b670787, doi 10.5281/zenodo.24779617) and Pachastrella nodulosa distribution (GBIF 70ffd6db-ec96-47d9-a580-1dde2b16be6f, doi 10.15468/nvtafw): different depths for the same Polarstern PS70 sample (found 2026-12-22).** (to check)
- Records: *Pachastrella nodulosa*, event PS70-24-2 (66.968 N, 11.134 E, 2007-06-13): SponGES 386 m (occurrenceID `PS70- 24-2_596978`), the other
  dataset 316 m (`PS70-24-2-596978`); GEBCO 2026 324 m. Also inside SponGES: event PS70-14-4 (67.498 N, 9.405 E) has 688 m and 228 m in its two
  records (`PS70-14-4_1`, `_2`); GEBCO 281 m.
- Error (suspected): 386 m and 688 m do not fit GEBCO; 316 m and 228 m do. Not checked against the cruise station list (PANGAEA events
  PS70/024-2 and PS70/014-4 would settle it).
- BENTH-MARC: depths kept as given. The PS70-24-2 pair is a station duplicate (`Deduplicate/station_duplicates_manual.xlsx`); on decision
  "duplicate" the SponGES copy (386 m) is kept, because the titles tie and SponGES sorts first.
- Status: not reported.

OG-72. **Invertebrates Collection of the Swedish Museum of Natural History (GBIF 56aa0680-0c60-11dd-84cd-b8a03c50a862, doi 10.15468/eyda6l): negative minimum depths (found 2026-12-22).**
- Records: gbifID 1099458456 and 1099458410 (min -68, max 68; GEBCO 2026 83 m), 1099472845, 1099472850, 1099472853 (min -900, max 900;
  GEBCO 878 and 1,138 m). Final file of 2026-12-22: 5 records.
- Error: `minimumDepthInMeters` is the negative of `maximumDepthInMeters` in the publisher's verbatim.txt (checked 2026-12-22); probably
  one depth written as min = -d, max = d. GBIF turns this into depth 0 +- d, which GBIF/GBIF.ipynb turns back into min -d, max d.
- BENTH-MARC: since 2026-12-22 (user decision) `All_data/merge_all.ipynb` sets both depths to d where the minimum is the negative of
  the maximum, and flags the record. (Before: kept as given, not flagged.)
- Status: not reported.

OG-73. **Literal text "NA" for empty values in three OBIS datasets (found 2026-12-22).**
- Records (OBIS harvest of 2026-12-18): Okeanos Explorer EX2304 Aleutians (76870ffd-cad1-4940-beba-347c0fcbfa75, also OG-47):
  `footprintWKT` 10,468, `eventRemarks` 8,613; Grab samples data from subarctic fjords in the Norwegian Sea 2013-2015
  (ada76241-de5c-47e1-9937-5774dc88e009): `identificationQualifier` 3,402; ICES Historical Plankton Dataset
  (4e2cf30c-b238-4ca9-ae05-0809da31d4cc): all three columns, 1,119 (not in the final file). Final file of 2026-12-22: footprintWKT 9,416,
  eventRemarks 7,602, identificationQualifier 3,388.
- Error: "NA" (R's missing value written as text) in place of an empty cell; "NA" is not valid WKT.
- BENTH-MARC: since 2026-12-22 (user decision) `All_data/merge_all.ipynb` empties "NA" in these three columns (`NA_TEXT_COLUMNS`),
  not flagged. (Before: kept as given.)
- Status: not reported.

OG-74. **1776-1997 Paul F. Clark North East Atlantic Crab Atlas (OBIS): 27 records dated 1776-12-31 (found 2026-12-22).** (to check)
- Records: 27 records, eventDate 1776-12-31 (year 1776), final file of 2026-12-22.
- Error (suspected): 31 December of the atlas's first year looks like a stand-in for "1776 or earlier", perhaps the year of a publication
  (e.g. O.F. Mueller 1776, Zoologiae Danicae Prodromus), not a sampling date. Not checked against the atlas.
- BENTH-MARC: kept as given.
- Status: not reported.

OG-75. **CAS Invertebrate Zoology (IZ) (GBIF 44bcde48-ac71-46f2-bf73-24fc3c008b6c, doi 10.15468/tiac99): eventDate in the year 196 (found 2026-12-22).**
- Records: gbifID 3855708055, 3855708564, 3855732573, 3855746561, 3855744063 (one station, 53.63168 N 165.1278 W, Aleutians;
  *Neptunea*, *Styela rustica*, *Stegophiura ponderosa*, *Crossaster borealis*, Actiniaria). Final file of 2026-12-22: 5 records.
- Error: eventDate 0196-05-29; a digit is missing (1960s or 1996?). Not checked against the specimen labels.
- BENTH-MARC: `year` stays empty (Date/date.ipynb takes no year before 1700). User decision 2026-12-23: `eventDate` empty and
  flagged; general rule in Final/event_date.py (a source ISO date with a year outside 1700 to the current year, the limits
  of Date/date.ipynb). The source's text stays in `verbatimDate`. Until then the final file had eventDate 0196-05-29, unflagged.
- Status: not reported.

OG-76. **Environmental Monitoring database (MOD) DNV (GBIF bed78790-cbec-44af-82af-fe78e9692287): "Euchone chiade" with a deleted
AphiaID (found 2026-12-25).**
- Records: 10 in the GBIF copy (merged data of the run of 2026-12-23), verbatimScientificName "Euchone chiade", scientificNameID
  urn:lsid:marinespecies.org:taxname:152258. GBIF matches them to the genus *Euchone* Malmgren, 1866. Not in the OBIS raw download
  of this dataset (OBIS e2c4a839-89b5-484f-a63c-df89c2f9f974).
- Error: the name is not available and its AphiaID is deleted. WoRMS (REST API, 2026-12-25; record modified 2013-12-09): status
  deleted, "At best a nomen nudum, but we cannot keep it as I could not find evidence that it has been published (in ICZN sense)
  as a binominal anywhere. Perhaps stems from the thesis of Sabine Cochrane (not online). (Read, Geoff)". The genus *Euchone*
  (AphiaID 129528, Sabellidae) is accepted.
- BENTH-MARC: removed in the run of 2026-12-23, as a side effect: GBIF/gbif_aphiaid.py used the publisher's id 152258, a taxon
  without a phylum, and the rule keep_phyla removed the records. Fixed 2026-12-25 (user): "deleted" is in LSID_SKIP_STATUS, and an
  id that the publisher's name leads to is checked by id too (WoRMS's search by name gives 152258 as "unaccepted", valid 152258).
  The 10 records get *Euchone* (129528) and are flagged ("the publisher's WoRMS id ... is not used for the AphiaID: 152258 has status
  deleted in WoRMS"), from the next run from step 8 on. 965 GBIF records in all have a deleted publisher's id (also OG-60, OG-78,
  OG-79); only these 10 and the 46 *Dacrydium vitreum* of OG-60 get another AphiaID.
- Status: not reported.

OG-77. **Zooplankton distribution in the Arctic Ocean based on samples collected at Ice Island T-3 in 1964 (OBIS
7666cde7-83ef-4161-b0f1-798770d33ca0): *Calanus hyperboreus* given the AphiaID of a nomen nudum (found 2026-12-25).** (to check)
- Records: all 9 records with originalScientificName "Calanus hyperboreus" have aphiaID / scientificNameID 833070 (*Augaptilus
  polaris* Harding, 1967) instead of 104467 (*Calanus hyperboreus*); 1 more record is named *A. polaris* itself (OBIS raw download
  of 2026-12-18, west; 149 records in the dataset, 1964-06-23/1964-09-08).
- Error (suspected): wrong scientificNameID for *C. hyperboreus*. Also, *A. polaris* is a nomen nudum. WoRMS (REST API,
  2026-12-25): "A. polaris was establish in his Master's Thesis, but never formally published"; no valid name.
- BENTH-MARC: no effect (pelagic copepods, left out at the OBIS harvest by the rule order Calanoida). Its blank name showed up in
  `Filters/taxon_filter_audit_manual.xlsx` of 2026-12-23 (the check takes WoRMS's valid_name).
- Status: not reported.

OG-78. **Offshore reference stations, Norwegian/Barents Sea (GBIF b92ae968-1714-401e-aff5-f08a7ded369b, doi 10.15468/mdt5md) and
Offshore reference stations (Finnmark) (GBIF e456656a-43b1-4bdf-a6dc-64da6a6370ad, doi 10.15468/qpsewz): a deleted AphiaID for
*Onchnesoma steenstrupii* (found 2026-12-25).** (to check)
- Records: 147 and 55 (GBIF harvest of 2026-12-18), verbatimScientificName "Onchnesoma steenstrupi", scientificNameID
  urn:lsid:marinespecies.org:taxname:136066. GBIF matches them to the subspecies *O. steenstrupii steenstrupii* (410742).
- Error: 136066 is deleted in WoRMS (REST API, 2026-12-25; record modified 2012-05-30: "AphiaID resurrection"); it points to
  *Onchnesoma steenstrupii* Koren & Danielssen, 1875 (424622, accepted). The epithet is also misspelt (steenstrupi).
- BENTH-MARC: no effect: 424622 before and after 2026-12-25 (then from the publisher's name; GBIF/gbif_aphiaid.py skips deleted ids).
- Status: not reported.

OG-79. **Nematodes of the central Arctic Ocean (GBIF b448c33d-6374-471a-a8b6-cbf96c6ca89b, doi 10.15468/uynp6z): "Raracanthonchinae"
with a deleted AphiaID (found 2026-12-25).** (to check)
- Records: 1 (GBIF harvest of 2026-12-18), verbatimScientificName "Raracanthonchinae", scientificNameID
  urn:lsid:marinespecies.org:taxname:2221. GBIF matches it to the family Cyatholaimidae (2163).
- Error: a misspelling of Paracanthonchinae; 2221 is deleted in WoRMS (REST API, 2026-12-25; record modified 2015-02-25: "misspelling")
  and points to Paracanthonchinae (582948, accepted).
- BENTH-MARC: no effect: 582948 before and after 2026-12-25.
- Status: not reported.

OG-80. **Environmental Monitoring database (MOD) DNV (GBIF bed78790-cbec-44af-82af-fe78e9692287, doi 10.15468/q8qykg): polychaete
*Monticellina* given the AphiaID of a flatworm genus with the same name (found 2026-12-25).** (to check)
- Records: 357 (GBIF harvest of 2026-12-18), verbatimScientificName "Monticellina", scientificNameID
  urn:lsid:marinespecies.org:taxname:479441; all 357 are in the final file.
- Error (suspected): 479441 is *Monticellina* Westblad, 1953 (Platyhelminthes, Umagillidae). The polychaete genus *Monticellina* Laubier,
  1961 is 129247, a junior homonym, accepted as *Kirkegaardia* Blake, 2016 (884676, Cirratulidae) (WoRMS REST API, 2026-12-25).
  Evidence: the same dataset has 86 records of *Kirkegaardia* and 217 of *Caulleriella serrata* (= *Kirkegaardia serrata*); umagillids are
  symbionts of other invertebrates and not expected in this number in benthic monitoring.
- BENTH-MARC: corrected to 884676 from the next merge on (user 2026-12-25; `Corrections/record_corrections_manual.xlsx`), also the 357
  records of the OBIS copy (e2c4a839-89b5-484f-a63c-df89c2f9f974), which have the same id.
- Status: not reported.

OG-81. **NMNH Extant Specimen Records (GBIF 821cc27a-e3bb-4bc5-ac34-89ada245069d): a hydrothermal vent copepod from the White Sea at 15 m** (found 2026-12-27). (to check)
- Records: 1 (*Aphotopontius mammillatus*, GBIF 1321778856, 66.52 N 33.12 E, 15 m, 1994-07-15) + its copy in OBIS (NMNH Invertebrate Zoology
  89e23fc8-3f61-4480-9de3-358fe6eefe0b, 53d3493b-8868-4389-9fe4-d5e47db64d3f), which has 33.12 W: the sign error of OG-59.
- Error (suspected): identification or locality. The family Dirivultidae is known only from deep-sea hydrothermal vents, with one exception
  at 1,125 m (Gollner et al. 2010, doi 10.1371/journal.pone.0009801, abstract and discussion read).
- BENTH-MARC: not in the final file (rule order Siphonostomatoida).
- Status: not reported.

OG-82. **Colección de Zoología Invertebrados - Otros invertebrados (GBIF 4716b85e-7a3f-4d9e-b97c-539162514313, Museo de La Plata): latitude and longitude swapped, country Antarctica** (found 2026-12-27).
- Records: 1 (the leech *Piscicola rectangulata*, GBIF 1078921421, catalogue number 1433, 1888-07-21).
- Error: published as latitude -166.8505, longitude 53.1833, country "Antártida"; the locality is "Bering Sea, Estación H-1141".
  Evidence: the publisher's own values (GBIF API, verbatim record, read 2026-12-27). GBIF swaps the two back (53.1833 N, 166.8505 W), which
  fits the locality. The station itself was not looked up.
- BENTH-MARC: kept (user 2026-12-27, `Spatial_checks/country_mismatch_manual.xlsx`; new because fish leeches are kept since 2026-12-27).
- Status: not reported.

OG-83. **White Sea records with west instead of east longitude, which GBIF and OBIS did not correct (as OG-59)** (found 2026-12-27).
- Records: 32, at about 66.1-66.55 N 33.1-33.7 W, in the sea off East Greenland (Greenland Sea LME):
  - NMNH in OBIS (89e23fc8-3f61-4480-9de3-358fe6eefe0b): 25 *Urasterias lincki*, 66.10 N 33.667 W, 1999. The GBIF record at 33.67 E has the
    locality "Chupa Bay, Near White Sea Biological Marine Station - Kartesh" (OG-59).
  - NMNH in GBIF (821cc27a-e3bb-4bc5-ac34-89ada245069d): *Nebalia*, *Asterocheres lilljeborgi*, *Dermatomyzon nigripes* (66.52 N 33.12 W, 2001,
    locality "Karelian Coast, In the vicinity of Biological Station of Moscow State University") and 2 *Tegastes falcatus* (66.55 N 33.10 W).
  - Natural History Museum (London) Collection Specimens (GBIF 7e380070-f762-11e1-a439-00145eb45e9a): *Asterocheres robustia* (GBIF 1055357260,
    1994) and *A. flustrae* (GBIF 1056381921, 1995), 66.5167 N 33.1167 W; the locality text itself says "White Sea" and "33%07'W".
- Evidence: locality and waterBody ("White Sea") of the records; the same dataset of NMNH also has 3 records at 66.52 N 33.12 E.
- BENTH-MARC: 28 were in the final file of 2026-12-25 at the wrong position (25 *Urasterias*, *Nebalia*, 2 *Tegastes*); the 4 copepods are new
  because their families are kept since 2026-12-27. Decided (user 2026-12-27), from the next run of step 9 on: the 25 *Urasterias* removed
  (`Corrections/record_removals_manual.xlsx`; the position of their GBIF copy is marked as land), the others get the east longitude
  (`Corrections/record_corrections_manual.xlsx`, 3 rows; also *Scottomyzon gibberum*, GBIF 1057336041, which the taxon filter removes).
- Status: not reported.

OG-84. **NMNH Invertebrate Zoology in OBIS (89e23fc8-3f61-4480-9de3-358fe6eefe0b): longitude with another sign than in the GBIF copy** (found 2026-12-27).
- Records: 18, besides those of OG-83. All have the same USNM catalogue number as a GBIF record (821cc27a-e3bb-4bc5-ac34-89ada245069d), so they are the same
  specimens. OBIS -> GBIF: 2 *Delectopecten vitreus* 68.50 N 15.00 W -> E; *Amphiporus* 55.00 N 166.25 W -> E; 3 *Chlamys behringiana* 60.4-61.3 N 171.2-174.5 E -> W;
  *Boreomysis arctica* 53.73 N 167.49 E -> W; 2 *Colossendeis colossea* and *Eucopia unguiculata* 55.38 N 170.52 E -> W; *Paragorgia arborea* 57.33 N 172.71 E -> W;
  *Molpadia arctica* 72.88 N 21.85 E -> W; *Ascidia* 75.43 N 124.42 E -> W; *Eurycyde depressa*, *Notostomum cyclostomum* (W -> E), *Gymnodoris striata*,
  2 *Tochuina tetraquetra* (E -> W), all at 51.6-52.2 N near the 180 degree meridian.
- Which side is right:
  - OBIS wrong, by the depth (GEBCO 2026): *Eurycyde* (121 m; 2,193 m at OBIS's position, 126 m at GBIF's), *Boreomysis* (589 m; 6,738 and 698 m), *Paragorgia* (115 m;
    3,652 and 115 m). By OBIS's own locality: *Delectopecten* (Lofoten), *Amphiporus* (Bering Island), *Ascidia* (Banks Island), *Eucopia* (Pribilof Islands).
  - OBIS probably wrong: *Colossendeis* (GBIF's locality: Pribilof Islands), *Gymnodoris* and *Tochuina* (99 m; 75 and 101 m), *Notostomum* (GBIF has another date, depth and
    locality too, probably a later correction by the museum).
  - Not settled: *Chlamys* at 61.31 and 60.43 N (the depth fits both sides).
  - OBIS probably right: *Chlamys* at 60.55 N (102 m; 106 m east, 62 m west) and *Molpadia* (408 m; 438 m east, 27 m west, although the locality is Foster Bugt, Greenland).
    BENTH-MARC keeps the east position for their GBIF copies too (`GBIF/negated_coordinates.py`).
- BENTH-MARC: 17 are in the final file of 2026-12-27, each with its GBIF copy, so they are counted twice. From the next run of step 9 on 15 are removed (user 2026-12-27,
  `Corrections/record_removals_manual.xlsx`), and also *Chlamys* at 60.55 N and *Molpadia* (user 2026-12-27: remove, as duplicates).
- Status: not reported.

OG-85. **PANGAEA bundles in OBIS: one date for many stations instead of each station's own date** (found 2026-12-27).
- "PANGAEA - Data from marine animal ecology @ AWI" (OBIS 64f3e2d5-9e2c-4e18-ad50-3847d62152db): 1,436 records in the final file at 95 positions have
  three dates only (1996-08-02: 1,280 records, 1991-09-09: 144, 2002-07-02: 12). "PANGAEA - Data from Global environmental change: the Northern North
  Atlantic" (OBIS 1bcef367-cb04-4cf6-ab1e-eab1c2b0172a): 1,144 records at 106 positions; the six most frequent dates hold 1,051 of them.
- Evidence: the same records (equal densities or catalogue numbers) in the single PANGAEA tables in GBIF have the station's own day, e.g. doi
  10.1594/PANGAEA.734774, 734952, 317597, 317601, 317155. AWI bundle: 182 of 183 compared records are earlier than in the table, by up to 37 days;
  North Atlantic bundle: 218 of 276, by up to 15 days, 58 agree. The bundle's date is probably the start of the cruise (not confirmed). The HERMES
  bundle (OBIS b922024c-ae33-45dd-88fc-70c82d65b365) is right: 776 of 776 agree.
- The bundles also give 0 m as depth (PG-5).
- BENTH-MARC (user 2027-01-01; in the data since the run of 2027-01-01, 22:02; details in PG-11): records that are also in the single table are removed from the bundle; the others get the
  date of the station from the single table where it is known, flagged; other dates are kept and flagged. Left in the final file of 2027-01-02, 07:38: 25 records of the AWI bundle (its GBIF copy
  7afab8e4-93ad-49fb-b0f8-ed6665a35ad4; 18 with the station's date, 7 flagged as doubtful) and 125 of the North Atlantic bundle (101 and 7).
- Status: same error as PG-11; not reported (report both together, to OBIS / PANGAEA).

OG-86. **Reference stations and MOD (DNV): the same stations 85-220 m apart, map datum (ED50 / WGS84) mixed up** (found 2026-12-27, `to check`).
- Offshore reference stations (Finnmark) (GBIF e456656a-43b1-4bdf-a6dc-64da6a6370ad, doi 10.15468/qpsewz) and Norwegian/Barents Sea (GBIF
  b92ae968-1714-401e-aff5-f08a7ded369b, doi 10.15468/mdt5md) against Environmental Monitoring database (MOD) DNV (GBIF
  bed78790-cbec-44af-82af-fe78e9692287, doi 10.15468/q8qykg): 14,012 matched records at 109 stations, every compared count above 1 equal.
- Finnmark, 52 stations, MOD 211-223 m away: MOD's position is reproduced to 0.1 m at all 52 when the reference position is written as UTM zone 33
  in ED50 and read as UTM zone 33 in WGS84. MOD's positions are then wrong by about 200 m, whichever datum the reference positions have.
- Norwegian/Barents Sea, 57 stations, MOD about 87 m away: at 54 MOD equals the reference position converted from ED50 to WGS84 (within 10 m). The
  reference dataset then gives ED50 positions without saying so: GBIF assumed WGS84 (issue GEODETIC_DATUM_ASSUMED_WGS84, both reference
  datasets). Three stations of 2000 (64.413 N 7.548 E, 65.389 N 7.161 E, 66.002 N 8.250 E) are 222 m apart; not explained.
- Not confirmed: calculated from the positions only (pyproj, EPSG:4230 / 23033 / 32633); no publication or publisher was consulted.
- BENTH-MARC: positions not changed; the shift is smaller than the 0.01 degrees that step 19 allows between two copies.
- Status: not reported (to DNV / the GBIF dataset contacts).

OG-87. **Canadian Museum of Nature Mollusc Collection (GBIF 0b94e07b-898e-47fc-b95f-31a5538f326b, doi 10.15468/esfi97): two fossils not marked
in `basisOfRecord`** (found 2026-12-27).
- Records: gbifID 1804257449 (CMNML 022719, *Buccinum*) and 1804292825 (CMNML 022718, *Macoma*), both 1963-07-21, 56.2111 N 76.0103 W.
- Error: `basisOfRecord` is PRESERVED_SPECIMEN, but `preparations` says "dry; fossil" and "dry; ; fossil", and the locality is on land ("bank of
  Clearwater Riv., 1 mi Above Richmond Gulf"). FossilSpecimen would be the Darwin Core term.
- BENTH-MARC: both are in the final file of 2026-12-27 (morning run). The harvest filter only removed `preparations` that is exactly "FOSSIL".
  User 2026-12-27: both removed (`Corrections/record_removals_manual.xlsx`, from the next run of step 9); the filter now finds the word in longer
  texts and both spellings of the basisOfRecord term (`is_fossil()` in `Filters/harvest_exclusions.R`, from the next harvest).
- Status: not reported.

OG-88. **Morphotaxa Occurrence Data on Schulz Bank 2017-2018 (OBIS 4b667f4a-2c2c-401e-8fbb-9be0bdf41421, GBIF c4db5fd0-e2b6-4737-995e-d895bc596d86): the
minimum depth of three ROV dives belongs to another dive** (found 2026-12-27).
- Records: 3,635 of 8,386 in the final file: dives ROV_12-2017 (467), ROV_14 (1,864) and ROV_19-2017 (1,304).
- Error: `maximumDepthInMeters` is the depth of the observation; `minimumDepthInMeters` is one value per dive, the dive's shallowest observation. In
  three dives these values changed places: ROV_12-2017 has 579 m (observations at 2,172-2,774 m), ROV_14 has 1,669 m (579-586 m), ROV_19-2017 has
  2,172 m (1,669-2,072 m). Two of the dives then have a minimum above the maximum (OG-17), ROV_12-2017 has a range that is 1,593 m too wide.
- Evidence: the records per dive. The GBIF copy gives one depth per record, equal to `maximumDepthInMeters` in all 8,387 (same occurrenceIDs). GEBCO
  2026 fits it (0.8-1.25 x) in all records of the three dives.
- BENTH-MARC: until the run of 2026-12-27 ROV_14 and ROV_19-2017 were swapped and flagged, so 581-1,669 m and 1,874-2,172 m (medians) instead of one
  depth, and ROV_12-2017 was kept, not flagged. From the next run of step 9 on (user 2026-12-27) both depths = the observation's depth for the whole
  dataset, flagged (`ONE_DEPTH_BY_DATASET` in `All_data/merge_all.ipynb`; it warns when the publisher's values change).
- Status: not reported.

OG-89. **Greenland macrobenthos 2006 (OBIS 34370444-238d-4908-9ffb-73d98e2057b0, GBIF ddf006f2-5c76-47d5-9180-4a52d8d5d4e0) and Greenland Macrobenthos Young
Sound, 1996 (OBIS 2f6e3dbd-64b0-4371-9a67-6e98305a32e0, GBIF 78fb84f9-b5e1-4067-a1b1-730aca8c1bdc): `maximumDepthInMeters` is 1 in every record** (found
2026-12-27).
- Records: all 555 and all 214 in the final file.
- Error: the station's depth is in `minimumDepthInMeters` (47-956 m and 20-85 m); the 1 is not a depth, what it means is unknown. In the GBIF copies it
  is hidden: GBIF turns the pair into the middle of 1 m and the depth, e.g. 478.5 m for a station at 956 m.
- Evidence: Sejr et al. 2010 (doi 10.1007/s00300-009-0717-z) Table 1 gives one depth per station; 7 of 9 are equal to the data (956, 72, 47, 102, 357,
  626, 476 m). The other two differ: station 5 273 m (data 330 m), station 8 579 m (data 552 m), to check. No paper was checked for Young Sound:
  suspected there from the same pattern.
- BENTH-MARC: until the run of 2026-12-27 2006 was swapped and flagged, so 1-956 m etc., and Young Sound (GBIF copy) had 1-85 m etc., not flagged. From
  the next run of step 9 on (user 2026-12-27) both depths = the station's depth in all four copies, flagged (`ONE_DEPTH_BY_DATASET`, as OG-88).
- Status: not reported.

OG-90. **Environmental Monitoring database (MOD) DNV (GBIF bed78790-cbec-44af-82af-fe78e9692287, doi 10.15468/q8qykg; OBIS
e2c4a839-89b5-484f-a63c-df89c2f9f974): the survey of 2021 is published twice** (found 2026-12-28).
- Records: 2021 (eventDate 2021-05/2021-06): all 3,214 events form 1,607 pairs, 66,211 of 132,422 records are surplus. Also 10 pairs of 2000, 10 of 2006 and 1 of 2014.
  Together 1,628 surplus events with 67,117 records, 8.4 % of the dataset in the final file (counted again 2026-12-29; before: 1,618 events with at least 5 taxa and no difference at all).
- Error: each of these events is there twice, with another eventID and other occurrenceIDs, but the same position, date, species list and counts.
  Example: events 47be2591-8cf7-4f0a-81d5-79e58ab06219 and f24b1b9a-bbf3-4625-bf5b-379144cb44f5 (field "Ærfugl G-1H", 44 records each), e.g. *Abra
  longicallus* gbifID 3989764303 and 3989698507.
- Evidence: events with at least 5 taxa compared in pairs at the same position and date (46,160 pairs): real replicates share 0-20 % of their taxon + count
  combinations, almost none share 20-90 %, and 1,618 pairs share all. The example is unchanged in GBIF (API, 2026-12-28).
- Evidence 2026-12-29: both events of each pair of 2021 have the same field, station AND grab number (`locality`, `locationRemarks`, `eventRemarks`, e.g. "Natalia, station NAT09, grab 2");
  in no other year do two events share all three. The OBIS copy has the same event IDs, so the same pairs.
- 2000 and 2006 are another error: two reference stations are published under two field names each, grab by grab (Heidrun HEI-27A = Regional06 REG6-10-00; Norne-SW NOSW-RefA = Regional06
  REG6-01-00); 8 of these 20 pairs differ in one or two rows. 2014: grabs 4 and 5 of Goliat Eye1 station EY1-3 have the same 25 records (one of the two is probably overwritten).
- BENTH-MARC: from the next run on one event of each pair is kept (step 20, `Deduplicate/dedup_events.py`, user 2026-12-29). Two pairs of 2021 (11 surplus records) stay: 4 and 7 taxa with
  only counts of 1, too little to tell them from real replicates by a rule.
- Status: not reported (to DNV / the GBIF dataset contacts).

OG-91. **Offshore reference stations (Finnmark) (GBIF e456656a-43b1-4bdf-a6dc-64da6a6370ad, doi 10.15468/qpsewz): one position far from the others**
(found 2026-12-28). (to check)
- Records: 178 of June 1998 at 71.326763 N 8.327241 E, depth 316 m.
- Error (suspected): the longitude. GEBCO 2026 has 2,772 m there; the other stations of 1998 lie at 18-24 E, and their depths fit GEBCO (mostly within 7 m).
- BENTH-MARC: kept as published, position not corrected.
- Status: not reported.

OG-92. **Positions on land whose longitude has the same digits as the latitude (found 2026-12-28).** (to check)
- Records: Monitoring Invertebrate Collection of Russia's Arctic Seas (GBIF dbd8a5e8-88d3-45e5-94cb-cb87f9a49ced), 15 of 2022-08-25 at 71.7201 N
  71.7201 E; LACM Echinoderms (GBIF fe1cedbd-3171-4370-b5b1-1323fc8492c7), 3 of 1978-09-01 at 70.1008 N 70.1008 W, 42 m; UAM Invertebrate Collection
  (GBIF 80ebe7f9-00ee-4fe3-80f6-303729cf5bac), 1 of 1980-09-08 at 70.102222 N 70.102222 W, 40 m; molluscs of the MNHN (GBIF
  0214a6a7-898f-4ee8-b888-0be60ecde81f), 1 at 66.483333 N 66.483333 W, 568 m.
- Error (suspected): the latitude was typed or copied into the longitude. GEBCO 2026 has land at all four (7, 961, 961 and 494 m above the sea).
- Other records with equal digits lie in the sea and fit their depth; they are probably right.
- BENTH-MARC: removed from the next run of step 19 on (more than 2 km inland in GEBCO and GSHHG, rule of 2026-12-29).
- Status: not reported.

OG-93. **Positions on land that do not fit the place name or the depth of the same record (found 2026-12-29).** (to check)
- Gastropoda collection (TSZG) The Arctic University Museum (OBIS 4fe9ae81-84f2-4807-adbf-4ddaa2045b21, GBIF 7d3fbc21-38f9-43b5-98d4-1ed7c65f7103), *Bela*, 1938, one
  record in each copy: 70.1167 N 22.7367 E, locality "Spildra - Jøkelfjorden". Suspected: longitude, the island Spildra lies about 1 degree further west (from
  memory, not looked up).
- Invertebrates Collection of the Swedish Museum of Natural History (GBIF 56aa0680-0c60-11dd-84cd-b8a03c50a862), 8 records of 1898: 78.06666 N 14.88333 E, on
  Spitsbergen, but the locality is "West Spitsbergen, 12 miles S off Prins Karls Foreland" and the depth 240 m.
- UAM Invertebrate Collection (Arctos) (GBIF 80ebe7f9-00ee-4fe3-80f6-303729cf5bac), 3 records of 1980 at 69.85 N 174.2 E, depth 17 m: named "Chukchi Sea" twice and "East Siberian
  Sea, New Siberian Islands, Kotelny Island" once (gbifID 1837259129).
- CRITTERBASE "Polychaeta ArcOD Beaufort Sea Carey", 17 records of 1976 at 71.22 N 156.22 W, depth 16 m: 3.6 km inland near Point Barrow.
- Marine invertebrate collection NTNU University Museum, two places with marine species: 65.0811 N 11.5956 E, "Lekafjorden Leka" (256 records before the deduplication, 1927-1979, stated
  uncertainty 100 m): open land, 166 m above sea level; 65.6043 N 12.7843 E and 65.6008 N 12.7955 E, "Indre Visten Lakselvvatnet" (474 + 16 records, 1982-1983, 5-25 m): a lake, 1 m above
  sea level, possibly a saltwater lake, then not an error. Source: height service of Kartverket (ws.geonorge.no/hoydedata), 2026-12-29.
- Evidence: GEBCO 2026 and GSHHG 2.3.7 have all of them more than 2 km inland. No publication was consulted.
- BENTH-MARC: decided in `Spatial_checks/inland_positions_manual.xlsx` (2026-12-29): removed, except Indre Visten (kept).
- Status: not reported.

OG-94. **Vannmiljø - artsforekomster (GBIF 46293000-ddd1-4c32-a1e7-b5e793223ecd): the same sample under two station numbers (found 2026-12-29).** (to check)
- Records: events 102285-20200929000000 and 102916-20200929000000 (64.82125 N 10.94902 E, 66 records each, all equal); 116231-20230118000000 and 116353-20230118000000 (66.81985 N 13.2646 E,
  139 records each, 138 equal). 205 records are surplus.
- Error (suspected): one sample registered for two stations (VannlokalitetID) with the same position and date.
- Evidence: identical species lists; all counts are 1, so only the lists can be compared, but identical lists of real samples have at most 15 species in the data. The stations
  were not looked up in Vannmiljø.
- BENTH-MARC: from the next run on one event of each pair is kept (step 20, `Deduplicate/repeated_events_manual.xlsx`, user 2026-12-29).
- Status: not reported.

OG-95. **Biodiversity of benthic assemblages on the Arctic continental shelf: historical data from Canada (OBIS 8dbd0669-92d1-41ef-a5db-527bc6aa1ec9, GBIF c6ba3acf-b013-44c1-bedc-92e6d53453c4), also in CRITTERBASE (Archambault Cusson, PANGAEA.964260): decimal minutes read as seconds (found 2026-12-30).**
- Records: the whole dataset (checked 2026-12-30): 100 of 212 positions, 5,367 records in OBIS and 5,311 in GBIF; in CRITTERBASE 123 of 235 events, 4,937 records (51 of them right again by the rounding). The other positions are whole minutes and not affected.
- Error: 53 deg 49.1' became 53 deg 49'01". The positions are up to 0.0125 degrees off in latitude and in longitude (up to about 1.4 km north-south). CRITTERBASE has the same positions rounded to 2 decimals.
- Evidence: Wacasey et al. 1976, Tech. Rep. 661, Table 1 (`Recovery/Evidence/wacasey.pdf`): all 11 stations of 1974 that have records are in OBIS exactly at the position read as seconds, none at the right one. Wacasey et al. 1979, Data Rep. 164,
  Table 2: stations 5c, 5d, 5e, 5f the same way (5f: 63 deg 39.8' N, in OBIS 63.65222 = 63 deg 39'08").
  All 212 positions have 0 to 9 seconds, none 10 to 59 (true seconds would): the "seconds" are the tenths of a minute. Read back like that (degrees + (minutes + seconds / 10) / 60) they are exactly the printed positions at all 44 stations compared: 22
  (Data Rep. 205 Table 1: 5; Data Rep. 164 Table 2: 6; Tech. Rep. 661 Table 1: 11) and at the 22 stations of 1971-1974 with tenths in Data Rep. 41 (Wacasey et al. 1977, Table 1), where none of the published positions is right. The positions are off by 0.8 km (median), at most 1.5 km. No other of the 925 datasets shows this pattern.
  Another OBIS dataset (1febfcdd-3e1b-46db-b73d-1bbe81ce22a6) has records of the same day at the right positions of 5c and 5f (63.65, -68.431667; 63.663333, -68.435).
- BENTH-MARC: stations 5c and 5f corrected to the report's positions in all three copies (user 2026-12-30; twelve rows, with the stop positions of CRITTERBASE, in `Corrections/record_corrections_manual.xlsx`, step merge; 883 records). They were too far from their copies in
  GBIF 31c8db7d (OG-45), so that 265 records were in the data twice. The other stations are corrected by rule (user 2026-12-30; sheet `position_rules` of the same file, step 9):
  OBIS and GBIF by the formula, CRITTERBASE takes the position of the OBIS station with the same date, depth and place.
- Status: not reported.

OG-96. **Environmental Monitoring database (MOD) DNV (GBIF bed78790-cbec-44af-82af-fe78e9692287, doi 10.15468/q8qykg; OBIS
e2c4a839-89b5-484f-a63c-df89c2f9f974): some samples are probably several grabs pooled, published as "grab 1"** (found 2026-12-30, to check).
- Records: 131 of 18,909 events (8,591 records) of 1994-1998, 2003 and 2004 are the only grab number at their station (Draugen, Heidrun, Norne-SW, Åsgard, Njord, Voring,
  Ellida, Ormen Lange, Regional07); all 80 events of 1994-1996 are among them. 3,293 of 3,551 stations have five grab numbers.
- Evidence: these events have a median of 64 taxa and 281 animals, grabs of stations with four or five numbers 41 and 105; in the same fields the ratio is 2.0 for taxa and 2.8 for
  animals (117 events). The dataset does not say that samples are pooled; no publication or publisher was consulted.
- Also: 1,246 records of 27 of these events are in Offshore reference stations (Finnmark) / Norwegian/Barents Sea (GBIF e456656a-43b1-4bdf-a6dc-64da6a6370ad,
  b92ae968-1714-401e-aff5-f08a7ded369b) with "SampleSize=0.1 m²". If the samples are pooled, that area is too small there too.
- Missing: gear and area are not given per record, only in the dataset's description (GBIF API, 2026-12-30): "Biology samples are taken with a van Veen grab and from a
  surface area of 0.5 m^2 ... Approximately five grabs are made at each station".
- BENTH-MARC: since the run of 2026-12-30 (step 16) all records get the gear, and records of stations with two or more grab numbers 0.1 m2 per grab (named in column `filledFromDocumentation`, not flagged); the 131 events get no area.
- Status: not reported (to DNV / the GBIF dataset contacts).

OG-97. **Benthic Fauna in the Barents Sea (OBIS 877a23ca-4950-4237-a405-be49217cfc94, GBIF 0c245bb7-5de8-4abe-89c5-de60aa764ec4) and Benthic fauna around Franz Josef Land
(GBIF 92ad30f5-171f-41d3-9436-99fe7d5d4b56): the month is wrong** (found 2026-12-30).
- Records: 1,399 and 1,712 records, all with eventDate 1992-06. The description of the first one says July 1992.
- Evidence: Andrade et al. 2017, Akvaplan-niva report 6770-001 (https://epic.awi.de/id/eprint/45284/), sections 2.1 (Polar Front 1992, 3-16 August 1992, RV Johan Ruud) and 2.3 (Franz Josef Land, August 1992, "Pomor").
  The same samples in CRITTERBASE "Benthos Barents and Pechora Seas Renaud" have 8-13 August and 17-29 August 1992: all 10 and all 9 stations at the same position (0.1 degree), 646 of 653 and 742 of 755 station x taxon pairs in both.
- BENTH-MARC: since the runs of 2026-12-31 both are removed as duplicates of that CRITTERBASE dataset, which has the right dates (user 2026-12-30). The wrong month is one reason why they were not found before.
- Status: not reported (to VLIZ/EurOBIS and Akvaplan-niva).

OG-98. **Benthic fauna in the Pechora Sea (OBIS f7328e9a-79f6-40e1-8805-530c1e61a181): SampleSize 0.1 m2, but the counts are station totals of five or six grabs** (found 2026-12-30).
- Records: all 1,297 (1,264 in BENTH-MARC): 1,240 of 1,252 station x taxon pairs have one record. The sister datasets of the same institute (OG-97) have up to six records, one per grab.
- Evidence: the source table (Andrade et al. 2017, https://doi.org/10.1594/PANGAEA.877932) gives counts per station for 5 or 6 grabs of 0.1 m2; 937 of the 1,026 station x taxon pairs found in both have the same number.
  Densities from count / 0.1 m2 are therefore about five times too high.
- BENTH-MARC: since the runs of 2026-12-31 removed as a duplicate of CRITTERBASE "Benthos Barents and Pechora Seas Renaud", which has the right area (user 2026-12-30; GBIF copy adb5e2ad-e660-4143-ac81-688dfd7221f6 too).
- Status: not reported (to VLIZ/EurOBIS and Akvaplan-niva).

OG-99. **Global Kelp Timeseries from NCEAS/KEEN Working Group (OBIS 9656db40-e4f9-4d8f-9023-38c7782efd9c): a kelp published as the snail genus *Thala*** (found 2026-12-30).
- Records: 16,422, every record of this dataset in BENTH-MARC (Aleutian Islands and neighbouring LMEs), also in version 1 on Zenodo. `scientificName` Thala, AphiaID 205783
  (Gastropoda, Costellariidae); the publisher's own name (`originalScientificName`) is "thal".
- Error: "thal" is a code for a kelp, very probably *Thalassiophyllum* (*T. clathrus* is a kelp of the Aleutians; the full name is not given in the dataset), matched to an animal genus with a similar name.
- Evidence: the dataset is about kelp only (its abstract: "structure of reef-based kelp dominated communities"). OBIS checklist of the dataset (api.obis.org, 2026-12-30): 43 names, 39 of them kelps; the other four are
  wrong matches of short codes: Thala ("thal"), Pleurophomopsis, a fungus ("Pleuroph", kelp *Pleurophycus*), Costa and Macroarthrus, Arthropoda (probably *Costaria* and *Macrocystis*). No other dataset in BENTH-MARC has the genus Thala.
- Also: `organismQuantity` is "NA" in all 16,422 records and `occurrenceStatus` "present"; the same kelps are listed for every quadrat, so "present" may only mean "looked for" (to check).
- BENTH-MARC: dataset removed since the runs of 2026-12-31 (user 2026-12-31). Costa and Macroarthrus are not in the data.
- Status: not reported (to the dataset contact and the OBIS node).

OG-100. **Atlantic Reference Centre Museum of Canadian Atlantic Organisms - Invertebrates and Fishes Data (OBIS ce1d93f3-8b0f-4ee7-9a4d-0393a6ec7fea): snailfish published as an amphipod** (found 2026-12-30).
- Records: 36 with the name "Liparis" and `scientificNameID` 503293 = *Liparis* Bosc, 1801, an unaccepted homonym of the fish genus (valid name *Caprella*). The right id is 126160, *Liparis* Scopoli, 1777 (Teleostei).
- Evidence: WoRMS REST API, 2026-12-30 (503293: "Homonym of Liparis Scopoli, 1777 (Pisces)"); the dataset's 34 other *Liparis* records, all with a species name, are fishes; 1,695 of its 2,538 harvested records are Teleostei.
- BENTH-MARC: removed, with the 36 copies in GBIF 83a517aa-f762-11e1-a439-00145eb45e9a (user 2026-12-31, `Corrections/record_removals_manual.xlsx`).
- Status: not reported.

OG-101. **Four small name matches that change the animal group** (found 2026-12-30, to check). One-word names for which WoRMS has an accepted taxon of the same name in another group (all 338 such names of the final file were compared with the WoRMS REST API):
- "Alcyonidium" read by GBIF as *Alcyonium* (Octocorallia) in Arctic Ocean Diversity (GBIF 84b72ee4-f762-11e1-a439-00145eb45e9a, 17 records); *Alcyonidium* Lamouroux, 1813 (AphiaID 110993) is an accepted bryozoan.
- One record each: "Harpacticoida" as Annelida (GBIF d08d1487-0429-4912-89b8-75ffe764ffd9), "Spio" as *Delavalia*, a copepod (GBIF 97c87ac4), "Colus" as Echinodermata (GBIF 8ac5c750).
- BENTH-MARC: unchanged. Status: to check (whether the name or the id is wrong), not reported.

OG-102. **ICES Vulnerable Marine Ecosystems (GBIF 5a6d2961-83d6-4f8d-a743-d44355607030, OBIS e5389590-6d7e-4752-b84b-faa2a411db87): all dates lost** (found 2026-12-30).
- Records: 13,053 harvested, none with a date; 12,637 undated records in the final file of 2026-12-28. GBIF, 2026-12-30: 59,504 of the dataset's 59,505 records have the issue RECORDED_DATE_INVALID.
- Error: `eventDate` is "00:00.0" in the publisher's text (`verbatim.txt` of our download: all 13,053), the form in which Excel shows a date-time as minutes and seconds. The OBIS copy has no date at all.
- BENTH-MARC: the records stay without a date. The dates exist at the publisher (the ICES VME database): ask for them.
- Status: not reported (to ICES).

OG-103. **Monitoring Invertebrate Collection of Russia's Arctic Seas (GBIF dbd8a5e8-88d3-45e5-94cb-cb87f9a49ced): dates written day-month-year ("08-07-2020"), which GBIF could not read** (found 2026-12-30).
- Records: 10,611 of the harvest of 2026-12-18 without a date (years 2015-2024): all those whose day is 12 or less, so that day and month could be exchanged. GBIF reads the others.
- Evidence: `verbatim.txt` of our download: 18,669 of the dataset's dates in this form have a first number above 12, none a second one. ISO 8601 (2020-07-08) would avoid it.
- BENTH-MARC: step 14 reads the publisher's text since 2026-12-31 (user), day first.
- Status: GBIF reads them since 2026-12-21 (seen 2026-12-30); not reported.

OG-104. **Global benthic biogeographical regions ... ophiuroids (OBIS c80e637a-8cf3-484a-b6b0-587b1a7893e9, doi 10.5281/zenodo.7656699): densities given as numbers of individuals for some surveys** (found 2026-12-31).
- Records: `organismQuantityType` is "individuals" everywhere, but for four groups of surveys (named in `occurrenceRemarks`) the value is the density of the source: PS25 ARK-IX/2 and PS26 ARK-IX/3, "ROV images" (45 records); Chukchi, "Van Veen Grab 0.1 m2" 1986-87 (43);
  Beaufort, "Petterson grab", "Wildco Peterson grab", "Wildco Ponar grab" 1971-75 (13 of 16). PS19 ARK VIII/3, "Box core" 1991 (1). The other surveys with a partner to compare (BIOICE, Albatross, PS07, Beaufort 2008, Vityaz, ...) are counts.
- Evidence: every one of these records was found in the dataset of its survey, and the value equals the density there, not density x area: Megabenthos-Epibenthos Greenland (OBIS 17493494, GBIF 47bfdc62, 45: e.g. 757 for 756.7); Macrobenthos Chukchi Sea, 1986 (OBIS 3dbbeff2, 42 of 43; the
  43rd, 8, is the sum of two rows, 6 + 2); Southern Beaufort Sea 1971-75 (OBIS ad96e7c9, 13: e.g. 52 for 52.5 ind/m2 in 0.27 m2; two of them at the swapped longitude of OG-19); Ophiura robusta at 80.471 N 8.182 E, 888 m: 250 for 250 ind/m2 (OBIS 739c0486, GBIF 9bfd4499).
- Not densities: 3 of the 16 Beaufort records (72, 4 and 59, 1975, "Wildco Peterson grab") are counts from a dredge (803 and 988 m2) in the survey's dataset: the count is right, the collection method is not.
- BENTH-MARC: since the evening run of 2026-12-31 (user 2026-12-31; `SURVEY_DENSITIES`, step 16) the 102 numbers are emptied and flagged with the old value; the
  exact density comes from the survey's own dataset at the deduplication; the Chukchi records are removed as duplicates of the survey's dataset; the 3 dredge records stay counts.
- Status: not reported.

OG-105. **Macrobenthos Chukchi Sea, 1986 (OBIS 3dbbeff2-2801-411f-80e5-438222f1aaa4, GBIF bffa8458-36d3-4580-b446-7ac281a4785f): depth 1 m in every record** (found 2026-12-31).
- Records: all 2,269 in OBIS and all 2,262 in GBIF, at 38 positions; minimum and maximum depth are both 1.
- Evidence: GEBCO gives 10 to 49 m there (10th to 90th percentile). The brittle-star dataset OBIS c80e637a has records of the same samples with other depths, e.g. 47 m at 67.06 N 169.00 W and 32 m at 67.83 N 165.42 W. The gear is a van Veen grab. The survey's report was not checked.
- Consequence: the depths contradict each other, so 40 of the 43 records that both datasets have were not recognized as duplicates.
- BENTH-MARC: the depth is emptied and flagged since the evening run of 2026-12-31 (user 2026-12-31; `NOT_A_DEPTH_BY_DATASET`, step 9).
- Status: not reported.

OG-107. **22 datasets, mostly museum collections: dates on 1 January that probably stand for the year only** (found 2026-12-31). (to check)
- Records: 638 in the final file of that evening with eventDate yyyy-01-01 and no flag. Most: Visuelle undersøkelser - petroleumsvirksomhet (GBIF b6b4502f, 162), Swedish Museum of Natural History (56aa0680, 136, all 2008), NTNU University Museum (ead6339f, 84), LACM Malacology
  (ec0ad39f, 84), NHMD (58fc397b, 36), Zoological Museum Amsterdam (b6ca95b0, 32 of its 39 records, 1881-1884), DFO Quebec MLI collection (OBIS 1febfcdd, 28).
- Error (suspected): a year without month and day was stored as its first day. Evidence: LACM has 84 records on 1 January and 18 on all other days of January, Amsterdam 32 and 1. No label or catalogue was checked. In Vannmiljø (46293000) 1,603 records have this date, 1,579 of them in 2021;
  it has about 2,000 on an average day of January, so they may be right.
- BENTH-MARC: date kept, flagged "1 January: may stand for the year only" since the run of 2026-12-31, 22:56 (step 14; user 2026-12-31): 642 records of 23 datasets in the final file, some of them with another flag too. Vannmiljø is not flagged.
- Status: not reported.

OG-108. **American Museum of Natural History (AMNH) Bryozoa Collection (GBIF 55e07df4-82a3-4363-9e81-98d5f61a0e2d, doi 10.15468/uh57rx): a date in the future** (found 2027-01-01).
- Record: gbifID 5939114533, catalogue number AMNH_IZC 00334632, Bryozoa, 68.28 N 166.75 W, 37 m. Published eventDate and verbatimEventDate "7/9/2027", harvested 2026-12-18. Probably a two-digit year read as 20xx (1927?); not checked.
- BENTH-MARC: no date in the final file of 2026-12-31. The rule "no year after this year" (`Date/date.ipynb`, `Final/event_date.py`) lets it through in a run made in 2027: seen in the sample run of 2027-01-01. Since 2027-01-01 (user) the limit is the day of the harvest (`harvest_date.py`).
- Status: not reported.

OG-109. **Amphipoda of the Greenland shelf 2001-2004 (ArcOD collection 2006B1): every name published as present at every station** (found 2027-01-01).
- Records: the collection is published four times: as its own dataset (GBIF 0491f582-2bb3-4787-9324-05f1a77f20b7, doi 10.15468/rydjgb; OBIS fd1d4384-f317-47ee-aa8c-c20347bae849) and inside two bundles (GBIF 84b72ee4-f762-11e1-a439-00145eb45e9a
  Arctic Ocean Diversity; OBIS 708b76e0-8e52-4387-834c-4f0d863cce0e Alaska Ocean Observing System). In the final file of 2026-12-31: 4,751 records in Arctic Ocean Diversity and 32 in Alaska Ocean Observing System.
- Evidence: GBIF 0491f582 has 4,872 records = 174 names x 28 stations, without counts, all "present" (GBIF API, 2027-01-01). In Arctic Ocean Diversity each of the 28 stations has 168 to 172 of them. So the empty cells of a table of species and
  stations were published as finds. Independent lists of the same survey have fewer taxa per station: the museum specimens (GBIF d3dc5f22, Zoological Museum Hamburg, collector B. Stransky) confirm 841 of 2,163 taxa (39 %) at 17 stations, the list compiled
  from Stransky et al. 2007 (OBIS 88bb5351, with counts) 616 of 1,361 (45 %) at the 10 stations of 2001. No other dataset of this size has such a table (all datasets with 4 stations or more of 8 taxa or more checked).
- BENTH-MARC: both copies under the collection's own name are removed in step 18 (user decision 2026-12-07); the copies in the two bundles were overlooked; they are removed in step 9 since the run of 2027-01-01, 22:02 (`TABLE_COLLECTIONS`, user 2027-01-01). The real finds that the two lists above confirm are in the data through them.
- Status: not reported (to ArcOD / CAFF, GBIF and OBIS).

OG-110. **IceAGE isopods: the same animals of the family Haploniscidae in two datasets, with other counts** (found 2027-01-01). (to check)
- Records: "North Atlantic and Arctic Isopoda sampled during the IceAGE project" (OBIS cd1f299a-929a-4a51-b59e-bd5417d65d9c, GBIF d9d10838-a90f-4622-8ab0-9fdea67b9ba6) has 19 records of Haploniscidae, one per sample (12 named only to the family).
  "Benthic Haploniscidae (Isopoda) collected around Iceland ..." (OBIS 9afe0ed9-4d76-4325-a3ef-45714dc8afe7, GBIF 20e04d23-08f8-46e6-b063-cae8cf4fef17) has 268 records, named to species, for exactly the same 19 samples (the same eventID).
- Evidence: 493 animals in the first, 454 in the second. Equal in 10 samples; fewer in the second in 7 (e.g. POS 456 880-2: 133 and 99; 869-3: 85 and 63); more in 2 (M 85-3 1194-1: 2 and 17; 1219-1: 2 and 23).
  Smaller overlaps of the second dataset: 3 records without a count that the BIOICE Isopoda dataset (OBIS 7137155d-f555-449c-9a9b-28af6f17c4a4) has with counts (63, 9 and 4), and 1 of IceAGE-3 station 55 (OBIS 3b00bf46-5fb6-49fc-bf89-5bde09fb63ac).
- BENTH-MARC: the second dataset is kept (named to species); the 19 records of the first are removed in all its copies, also in CRITTERBASE "Brix et al 2019 Isopoda", and so are the 4 smaller overlaps (`Corrections/record_removals_manual.xlsx`, user 2027-01-01; since the run of 2027-01-01, 22:02).
- Status: not reported (ask the authors which counts are right).

OG-111. **NHMO Invertebrate collection (GBIF 9fdf31e5-8a56-4b65-86ce-acd8170eab97): one specimen published up to five times, as animal, tissue and DNA** (found 2027-01-01).
- Records: 755 in the final file of 2026-12-31, but only 336 specimens (number before the slash in `catalogNumber`): 419 are surplus.
- Evidence: NHMO-IN-7426/1-P, /2-T, /3-D, ... have the same name, date and position. P = preserved specimen (220 records), T = tissue (310), D = extracted DNA (225; `preparations` "gDNA"). 191 specimens have all three. T and D have
  `basisOfRecord` MATERIAL_SAMPLE. The sister collection NHMO Lophophorata (342 records) has only P, one per specimen.
- BENTH-MARC: one record per specimen is kept, the animal before tissue before DNA (step 20, `SPECIMEN_PARTS`, user 2027-01-01; since the run of 2027-01-01, 22:02).
- Status: not reported (the publisher could link the tissue and DNA to the specimen, e.g. with `organismID` or `associatedOccurrences`).

OG-112. **Structures and Nutrition Requirements of Macrozoobenthic Communities in the area of the Lomonossov Ridge (ArcOD 2009B2; GBIF 4aeef7f2-a35b-405e-bcc6-7024a251ddab, OBIS 51078b37-d4a9-4a1d-9c94-92ee60299a3d; also in Arctic Ocean Diversity, GBIF 84b72ee4-f762-11e1-a439-00145eb45e9a): values of some taxa at a neighbouring station, and taxa missing** (found 2027-01-01).
- Records: Ampharetidae (18 of 33 stations differ from the source) and *Epizoanthus erdmanni* (11 of 14), most of them shifted by one station; single values of other taxa (e.g. Cirratulidae, *Aglaophamus malmgreni*, *Chaetozone setosa*, Capitellidae). Terebellidae (26 stations) is missing.
- Evidence: Deubel 2000 (doi 10.2312/BzP_0370_2000), tables A-2.1 to A-2.7. Example: Ampharetidae at St045a, 045b, 046a, 046b, 047a, 047b, 048, 049a, 049b: thesis 36, 40, 32, 76, 44, 64, 56, 20, 56; ArcOD 40, 32, 76, 44, 64, 56, 20, 56, none. *Epizoanthus erdmanni* at St052b, 055a, 055b:
  thesis 16, 52, 12; ArcOD 52, 12, none. PANGAEA.734952 has the right numbers for both taxa (but see PG-14). 1,344 of the 1,619 ArcOD values are in rows that agree at all 79 cores.
- BENTH-MARC: nine taxa are removed from this version in all copies and taken from PANGAEA.734952 (`Corrections/misplaced_rows.py`, user 2027-01-01; since the run of 2027-01-01, 22:02). About ten single values of other taxa (e.g. *Aglaophamus malmgreni*) stay at the neighbouring station.
- Status: not reported.

OG-113. **DFO Newfoundland and Labrador Region Ecosystem Trawl Surveys (OBIS f1a11336-64b8-46f4-ba10-5095d150039f): shrimps identified to species are published as the genus *Pandalus*** (found 2027-01-02).
- Records: 15,637 at the merge (harvest of 2026-12-18), all with the name *Pandalus*.
- Evidence: the publisher's own name (`verbatimName` in our `dynamicProperties`) gives species with sex and stage, e.g. "PANDALUS BOREALIS(MALE)", "PANDALUS MONTAGUI(FEE OVIG.)": *Pandalus borealis* 12,100 and *P. montagui* 3,537 records.
  They stand for 5,088 combinations of species and tow (position, day, depth): one row per sex and stage, without counts.
- BENTH-MARC: step 9 takes the species from that name (`Corrections/published_names.py`, flagged; user 2027-01-02, since the run of 14:41). Before, all 15,637 were removed in step 13, because WoRMS gives the genus as macroplankton (WO-9).
- Status: not reported.

OG-114. **OBIS records with a country far from the Arctic at a position in the study area** (found 2027-01-02; the OBIS counterpart of OG-23).
- Records: 11 in the final file of 2027-01-02, 07:38 (`sourceID`). National Museum of Natural History Invertebrate Zoology Collections, 9: Fiji, three *Limnoria insulae* at 70.15 N 125.08 W (128d67f0-6279-4871-b697-11da90fdf514, 6022d33a-d6c8-4598-bcfd-9bd16c1a6165, 76083c39-7a89-41f8-891c-29e101beebac);
  Bahamas, *Elatopathes abietina* at 56.56 N 164.53 W (24d73c16-7a26-4ca8-8382-2274f0f10dc5); Panama, *Eiconaxius albatrossae* at 63.50 N 81.73 W (648833d2-aa46-4463-82cd-14d3543fb6a4) and *Echinolittorina ziczac* at 79.86 N 9.40 W (f5d4e417-a510-469c-befd-606072ff0042);
  Dominican Republic, *Poliometra prolixa* at 70.07 N 17.97 W (940b1970-6bf9-440e-9e1c-492770da117f); Puerto Rico, *Leodamas* at 66.78 N 18.82 W (fabea17f-69af-4967-b89a-f76b7998a296); Guadeloupe, *Echinolittorina meleagris* at 51.92 N 178.33 E (d69caf87-994f-4720-8ec2-fa2b1f78849a).
  BMSM Bailey-Matthews National Shell Museum, 1: Maldives, *Engina mendicaria* at 74 N 5 E (3f825f57-4cc6-4502-bf95-6a6b26040570). Marine apostome ciliates, 1: *Balanus* at 70.73 N 38.67 E with country Tunisia, locality "English Channel", state "Brittany" and water body "Arctic" (96c1fffd-949f-41bc-a6c1-f2e099d2c98c).
- Evidence: `country` and `locality` in `OBIS/merged_OBIS.parquet` (harvest of 2026-12-18), e.g. "New Providence Island, SE Of Nassau", "Coiba Island, South Of". For *Poliometra prolixa* the position may be right and the country wrong (to check). The right positions were not looked up.
- BENTH-MARC: step 19 checks OBIS records too (`Spatial_checks/country_mismatch.py`; user 2027-01-02, since the run of 14:41): ten removed, *Poliometra prolixa* kept (an Arctic species: 378 records between 61 and 82 N). Only 18 % of the OBIS records in the final file give a country, so others cannot be found this way.
- Status: to check; not reported.

OG-115. **ICES contaminants and biological effects: the lancelet *Branchiostoma bermudae* in the Kara Sea (to check)** (found 2027-01-02).
- Records: 2 in OBIS (1eaf67ae-8d32-4ed6-9c30-e7785de1135c at 76.25 N 94.80 E, 1995-08-07; 2b1bfdbb-e8d0-485f-9f0a-7a3b1d9ecdc0 at 70.00 N 67.28 E, 1995-08-02; occurrenceID 3926284 and 3926300) and the same 2 in GBIF.
- Evidence: the species lives in the West North Atlantic (WoRMS, AphiaID 266205, distribution; looked up 2027-01-02). Name or position is probably wrong, perhaps a species code read wrongly; the original data were not seen.
- BENTH-MARC: not in the data until the harvest of 2026-12-18, because lancelets were left out. In the harvest of 2027-01-02; all four removed (user 2027-01-02, `Corrections/record_removals_manual.xlsx`).
- Status: to check; not reported.

OG-116. **GBIF: names without a phylum or without any taxon, mostly Vannmiljø** (found 2027-01-02).
- Records: 105,395 records without a phylum in the study area and in the kept datasets. Vannmiljø (46293000-ddd1-4c32-a1e7-b5e793223ecd) has 65,477 of them under 692 names: by its own sample types (`organismQuantityType`) 37,381 marine bottom fauna (nearly all from van Veen
  grabs: Oligochaeta, Hermania, Terebellidae, Pholoe, Chone, Edwardsia, Owenia, Glycera, Spio, Thracia, *Diastyloides biplicata* ...), 7,237 freshwater bottom fauna, the rest plankton and algae. The other datasets hold mostly bacteria and phytoplankton.
- Error: about 20,000 of the Vannmiljø records are classified only as Animalia (issue TAXON_MATCH_HIGHERRANK), about 45,000 have no taxon at all, not even a kingdom (TAXON_MATCH_NONE). Vannmiljø publishes these names without author, phylum or scientificNameID.
  Many are homonyms (Chone, Owenia, Edwardsia); that this is the reason is inferred, GBIF gives none. Two names hold remarks of its register: "Amphitrite - slettet 04.05.2020 15:07:58 cirrata - slettet ..." (746 records; Norwegian "deleted"), "Phakellia.ventilabrum" (228).
- Evidence: GBIF occurrences 6196151405, 6181881910, 6160533661, 6196149586; counts of the download request (GBIF API, 2027-01-02). GBIF's normal search leaves out the records without a kingdom, so a first count gave only about 16,100.
- BENTH-MARC: missing until the harvest of 2027-01-02 (also in version 1, apart from a few hundred), because the download asked for phyla. Since then requested in the kept datasets; step 8 takes the taxon from the publisher's name in WoRMS and leaves out samples of plants, algae and freshwater.
- Status: open; not reported. Vannmiljø (Norwegian Environment Agency) could add phylum or scientificNameID.

OG-117. **OBIS: records dropped because the name was not matched with WoRMS** (found 2027-01-02).
- Records: 20,629 in the kept datasets and the study area; 2,633 are zero counts or absences, 10,298 are in our GBIF harvest (same occurrenceID), 7,698 are not found there, at least 3,206 of them with a genus or family that BENTH-MARC holds.
- Error: OBIS flag NO_MATCH. Examples: names with coded characters ("Ophioscolex%20%28s.str.%29", 242 records), misspelt or outdated names ("Styela rustica macrenteron"), but also ordinary ones ("Terebellidae", "Capitella").
- Evidence: OBIS API, `dropped=true`, 2027-01-02. Most in ZINRAS_Arctic_Benthos, the amphipods of the Greenland shelf, NMNH and NTNU.
- BENTH-MARC: not in the data (robis leaves dropped records out). Some may be in another copy with another occurrenceID: not checked.
- Status: open; not reported.

OG-118. **Vannmiljø - artsforekomster (GBIF 46293000-ddd1-4c32-a1e7-b5e793223ecd): the lancelet *Branchiostoma belcheri* off northern Norway (to check)** (found 2027-01-02).
- Records: 1 (gbifID 5835067008; 69.149 N 16.091 E, 2023-04-13, marine soft-bottom fauna from a grab).
- Evidence: the species lives in the Indo-West Pacific (WoRMS, AphiaID 214516, distribution; looked up 2027-01-02). The dataset has *B. lanceolatum*, the European species (AphiaID 104906), elsewhere; probably the wrong name was chosen from a list. The data sheet was not seen.
- BENTH-MARC: new with the harvest of 2027-01-02; removed (user 2027-01-02, as OG-115; `Corrections/record_removals_manual.xlsx`).
- Status: to check; not reported.

## OGSL (Université Laval BIOME laboratory, Amundsen benthos; doi 10.26071/805a32b6-347b-49e0, Darwin Core export v1)

OS-1. **`acceptedNameUsageID` is the genus's AphiaID for four accepted species (found 2026-12-11).**
- Records: 40 occurrences in `DwC_ulaval_biome_amd_occurr_v1.csv`: Nuculana pernula (22) and Nuculana minuta (1) have
  acceptedNameUsageID 138259 (= Nuculana); Aricidea (Strelzovia) suecica (15) and A. (S.) quadrilobata (2) have 129430
  (= Aricidea). `acceptedNameUsage` repeats the species name, so name and ID disagree.
- Evidence: WoRMS (checked 2026-12-11 via the WoRMS REST API): 140579 Nuculana pernula, 140577 Nuculana minuta, 734532
  Aricidea (Strelzovia) suecica and 734529 A. (S.) quadrilobata are all `accepted`, valid AphiaID = their own; the
  export's own `scientificNameID` holds these correct IDs. Related, not errors but noted: three taxa inquirenda are
  given their genus as acceptedNameUsage (Halitholus yoldiaearcticae 17, Aricidea nolani 6, Nuculana radiata 1), and
  Parathyasira dunbari (2) is a superseded combination in WoRMS (accepted: Cryothyas dunbari) but kept as accepted.
- BENTH-MARC: `aphiaID` = `scientificNameID`; the accepted name comes from BENTH-MARC's own WoRMS validation
  (`OGSL/OGSL.ipynb`). The export's acceptedNameUsage/acceptedNameUsageID are not used. The three taxa inquirenda
  therefore stay at species, with `taxonomicStatus` "taxon inquirendum", as in all other sources (user decision
  2026-12-11).
- Status: not reported.

OS-2. **One event's occurrenceIDs differ between the occurrence and the measurement file (found 2026-12-11).**
- Records: event `amd2017_leg2b_301_2_boxcore` (51 occurrences). `DwC_ulaval_biome_amd_occurr_v1.csv` writes their IDs
  `amd2017_leg2b_301_boxcore_2_NN`, `DwC_ulaval_biome_amd_xmof_v1.csv` writes `amd2017_leg2b_301_2_boxcore_NN` (100
  density/biomass rows). The data dictionary's pattern (projectID_legX_stationID_samplingProtocol_...) fits neither
  exactly; the measurement file follows the eventID.
- Evidence: the eventID is the same in both files; the sequence numbers line up (51 biomass rows, 49 densities; the two
  occurrences without a density, 03 Alcyonidium and 24 Hydrozoa, are colonial taxa, which have no density anywhere in
  the export).
- BENTH-MARC: `OGSL/OGSL.ipynb` matches measurements to occurrences on eventID + sequence number where the occurrenceID
  does not match (prints the events concerned; stops on anything still unmatched).
- Status: not reported.

OS-3. **Box-core densities from a smaller sorted area at 16 cores; the area is not stated (found 2026-12-21).** (to check)
- Records: 794 of the 2,138 box-core densities, 16 of 43 cores: amd2011 leg1 310, 314, leg3b 312, 314; amd2014 leg1 305; amd2015 leg3 310, 314;
  amd2016 leg2b 312, 314, QMG1, QMG4, QMGM; amd2017 leg2b QMG1, QMG2; amd2018 leg3 QMG1, QMG2.
- Not an error as such, but missing information: the export gives densities per m2 and no sampled area. At these cores every density is a multiple of 16
  (11 cores) or 32 (5 cores; stations 314 and 2017 QMG1), so one animal stands for 16 or 32 per m2: 0.0625 or 0.03125 m2 was sorted (or a subsample
  scaled up). At the other 27 cores the smallest density is 8 per m2 (one animal in 0.125 m2).
- Evidence: the values (`Recovery/count_sample_divisors.csv`, amd rows). No publication or method text checked.
- BENTH-MARC: counts = density x 0.125 m2 for all cores (assumption, flagged), so these 16 cores probably have counts 2 or 4 times too high. User
  decision 2026-12-21: keep counts and densities, flag the counts of the 16 cores ("count doubtful: every density of this box core is a multiple of
  16 / 32 ind/m2 ..."; `COUNT_VALUE_DOUBTS` in `Recovery/recovery.ipynb`, by eventID). To ask the BIOME laboratory (P. Archambault): which area was
  sorted per core, or was a subsample scaled up?
- Status: not reported.

## WoRMS (info@marinespecies.org)

WO-1. **Environment flags of two marine species** (found 2026-12-16 by `Filters/taxon_filter_check.py`).
- Records: Abietinaria turgida (AphiaID 157609) 8, Bathypelagobia polaris 22, in `All_data/merged_all.parquet`.
- Error: A. turgida (hydroid) has isMarine = 0 and isBrackish = 0; B. polaris (pelagic polychaete) has isTerrestrial = 1
  beside isMarine = 1.
- Evidence: the WoRMS records themselves, and these taxa occur in marine samples. A. turgida: SeaLifeBase gives 10-46 m, Atlantic,
  Pacific and Arctic. B. polaris: doi 10.1016/j.dsr.2020.103327 (bathypelagic, Arctic Ocean).
- Also suspected: Coloephora levinseni (153147; marine 0, brackish 0, type locality on the Greenland coast, 1 record) and
  Acanthobdella peledina (763070; marine 1, but a parasite of freshwater salmonids, 5 records).
- BENTH-MARC: no effect on the records (the taxon lists decide, not the flags alone).
- Status: to check.

WO-2. ***Mancikellia divae* (706613) has isExtinct = 1** (found 2026-12-20). (to check)
- Records: 17 of "Mancikellia pumila (S.V. Wood, 1850)" in the Swedish Museum of Natural History, collected 1980-2010 off Norway, Iceland and
  Greenland. WoRMS gives M. divae as the valid name of "Mancikellia pumila (S. V. Wood, 1848) sensu auctorum" (156234).
- Error (suspected): the species that these authors meant was collected in recent times, so it would not be extinct. Not checked whether the
  specimens were alive.
- Evidence: the WoRMS record (REST API, 2026-12-20) and the collection dates.
- BENTH-MARC: M. divae is removed by the fossil rule (`Validate_nomenclature/validated_nomenclature_manual.xlsx`). The 17 records are in
  `GBIF/publisher_names_manual.xlsx`, where the genus (156233) is suggested.
- Status: not reported.

WO-3. ***Neptunea denselirata* (423556): a fossil species (WoRMS isExtinct = 1) in a recent MAREANO beam-trawl catch** (found 2026-12-20, revised 2026-12-21). (to check)
- Records: 23 at the merge = one beam-trawl catch, 24 Sep 2013, 74.7-75.0 N, 26 E, in three copies (MAREANO epifauna OBIS, imr_mareano_beamtrawl GBIF, and a
  third); 9 in the final file of 2026-12-18.
- Error (suspected): either the catch was misidentified (a living *Neptunea* species), or the specimens were empty subfossil shells. Not known whether they were alive.
- Evidence: WoRMS/MolluscaBase marks the species † (record modified 2026-12-04; the flag was empty before); original description Brøgger 1900-1901, Norges
  Geologiske Undersøgelse 31 (the molluscs of the late-glacial and post-glacial deposits of the Oslo area); basis of record Fraussen & Terryn 2007 (A Conchological
  Iconography, Neptunea). The earlier claim here that it is a living Pacific whelk had no source and was wrong (2026-12-21).
- BENTH-MARC: removed (user 2026-12-21): rule in `Filters/taxon_removals_manual.xlsx`, sheet remove. To be asked: IMR, whether the specimens were alive.
- Status: not reported (question to IMR / MAREANO).

WO-4. ***Epomidiostomum* (1584794): status accepted, but no valid_AphiaID and no valid_name** (found 2026-12-25).
- Records: 1 at the merge (NMNH Extant Biology, "Epomidiostomum crami"; run of 2026-12-23).
- Error: an accepted record should give itself as valid_AphiaID / valid_name. WoRMS REST API AphiaRecordByAphiaID/1584794
  (2026-12-25; record modified 2024-01-19): status accepted, rank Genus, valid_AphiaID and valid_name null.
- BENTH-MARC: no effect on the records (removed by the rule family Trichostrongylidae, parasites). Its name is blank in the tables
  of `Filters/taxon_filter_check.py`, which take valid_name.
- Status: not reported.

WO-5. ***Clavelina lepadiformis* (103552): a sea squirt with the interaction "symbiotic > parasitic > ectoparasitic"** (found 2026-12-25). (to check)
- Records: 9 in the final file.
- Error (suspected): the species is a sea squirt attached to the sea floor. The source WoRMS cites (Costanzo 1969) is about *Lichomolgus canui*,
  a copepod, so the sea squirt is probably its host (paper not read).
- Evidence: WoRMS REST API, AphiaAttributesByAphiaID/103552, 2026-12-25 (stated for the species itself, status "trusted").
- BENTH-MARC: kept (user 2026-12-27; `Filters/taxon_removals_manual.xlsx`, sheet not_removed).
- Status: not reported.

WO-6. ***Litoditis marina* (760681) and other free-living nematodes marked "symbiotic > parasitic"** (found 2026-12-25, extended 2026-12-31). (to check)
- Records: 8 in the final file.
- Error (suspected): the value is inherited from two old orders of vertebrate parasites, Strongylida and Spirurida (22820, 22825; source
  Anderson 2000, Nematode parasites of vertebrates). The species eats bacteria on decaying seaweed (PMC3567977, search summary read).
- Evidence: WoRMS REST API, AphiaAttributesByAphiaID/760681?include_inherited=true, 2026-12-27.
- Also (2026-12-31): *Rhabditis* (2595), Rhabditidae (2213), *Panagrolaimus* (153395), *Aphelenchoides* (227509) and other taxa of Rhabditida (2143) inherit it in the same way. Both old orders are unaccepted (now Rhabditida), but still pass the value on.
- BENTH-MARC: *Litoditis marina* kept (user 2026-12-27; `Filters/taxon_removals_manual.xlsx`, sheet not_removed); *Rhabditis*, Rhabditidae, *Buetschlinema nidrosiensis*, *Panagrolaimus* and *Aphelenchoides* kept too since the run of 2026-12-31, 22:56 (user 2026-12-31; same sheet): 62 records at the merge, 43 in the final file.
- Status: not reported.

WO-7. ***Amphitrite cirrata* (131474): a tube-dwelling polychaete marked "symbiotic > parasitic > ectoparasitic"** (found 2026-12-25). (to check)
- Records: 447 in the final file.
- Error (suspected): the source WoRMS cites (Dvoretsky & Dvoretsky 2026, Animals 16(1): 78) is by its title a first record "in association
  with" the red king crab; paper not read. The species normally lives in tubes on the sea floor (general knowledge, no source looked up).
- Evidence: WoRMS REST API, AphiaAttributesByAphiaID/131474, 2026-12-27 (stated for the species itself, status "checked").
- BENTH-MARC: kept (user 2026-12-27; `Filters/taxon_removals_manual.xlsx`, sheet not_removed).
- Status: not reported.

WO-8. **Dirivultidae (135519): the family is marked "symbiotic > parasitic"** (found 2026-12-27). (to check)
- Error (suspected): "most dirivultids are not parasitic, but are free-living and bacterivorous"; only *Ceuthoecetes*, *Dirivultus* and *Nilva*
  are thought to be parasites (Gollner et al. 2010, doi 10.1371/journal.pone.0009801, read). WoRMS cites Boxshall & Halsey 2004 (not read).
- Evidence: WoRMS REST API, AphiaAttributesByAphiaID/135519, 2026-12-27.
- BENTH-MARC: no effect on the final file (its only record is doubtful, OG-81).
- Status: not reported.

WO-9. **Pandalidae (106789) and *Sarsinebalia typhlops* (147144): "plankton" inherited from a name that is no longer accepted** (found 2027-01-02).
- Records: 19,326 of Pandalidae (*Pandalus* 16,111, the family name 2,433, *Pandalina* 258, *Pandalus goniurus* 257, others 267) and 310 of *Sarsinebalia typhlops* at the merge (harvest of 2026-12-18).
- Error: Pandalidae and its members without a value of their own are given as macroplankton and zooplankton, inherited from Physetocarididae (513954), a family that is now a synonym of Pandalidae. *Sarsinebalia typhlops* inherits
  "zooplankton" from *Nebalia typhlops* (149679), its own unaccepted name; the order Leptostraca (146996) has macrobenthos.
- Evidence: WoRMS REST API, AphiaAttributesByAphiaID and AphiaRecordsByAphiaIDs, 2027-01-02. All species of Pandalidae in `Functional_groups/functional_groups_manual.xlsx` that have a value of their own have benthos (among them *Pandalus borealis*, *P. montagui*,
  *Atlantopandalus propinqvus*, *Dichelopandalus bonnieri*, *Pandalina brevirostris*, *P. profunda*). The same kind of error as WO-6.
- BENTH-MARC: kept (user 2027-01-02, since the run of 14:41): `remove` = x deleted in `Functional_groups/functional_groups_manual.xlsx`, reasons in `Filters/taxon_removals_manual.xlsx`, sheet `not_removed`; step 12 lists groups inherited like this (problem 7).
- Status: not reported.

## LME boundaries (PAME / CAFF; abds@caff.is, pame@pame.is)

LM-1. **Names in the Arctic LME shapefiles of 2013/2014** (found 2026-12-17; Arctic Biodiversity Data Service record
4572e579-6e05-4365-85d7-b8db81a641d7, `LME_boundaries_2014.zip`, all three shapefiles).
- Error: the names of the East and West Bering Sea LMEs are swapped (the area named "East Bering Sea LME", Id 9, lies at
  157-180 E). Misspelled: "Fareo Plateau", "Norwegain Sea", "Alutian Islands".
- Evidence: positions of the areas; PAME 2013, Revision of the Arctic LME map (http://hdl.handle.net/11374/61).
- BENTH-MARC: corrected in `LME_2013_polygon_projected.shp` (`NAMES` in `LME_boundaries_2014/lme_download.py`).
- Status: not reported.

## Seafloor geomorphology (GRID-Arendal, Blue Habitats; Harris et al. 2014, doi 10.1016/j.margeo.2014.01.011)

GM-1. **Damaged polygon in `Shelf_Classification.shp`** (found 2026-12-17; zip file linked on https://bluehabitats.org/?page_id=58).
- Error: record 23441 (counted from 0; Class "low", 1,296,144 km2, shelf off eastern Siberia) has a ring of a single point
  (179.99916 E, 69.90733 N). geopandas / GEOS cannot read the polygon; with errors ignored the whole polygon is lost.
- Evidence: the bytes of the .shp file; 1,523 BENTH-MARC positions lie in this polygon.
- BENTH-MARC: the ring is removed by `Geo/geo_download.py`. Until 2026-12-17 a copy repaired by hand (June 2025) was used; both
  give the same class at all 185,746 positions.
- Status: not reported.

GM-2. **Contradicting license** (found 2026-12-17). The download page says CC BY 4.0; `Readme.txt` in the zip (2014) says "All rights
reserved" and forbids copying, modifying and transfer.
- BENTH-MARC: layers downloaded by script, not redistributed.
- Status: to check with GRID-Arendal (which of the two holds).

GM-3. **Polygons with almost no area in `Shelf_Classification.shp`** (found 2026-12-25; same zip file as GM-1).
- Records: 38 of 46,039 polygons (25 "high", 13 "medium") are smaller than 1e-9 square degrees (all below 1 m2); 28 lie north of 49 N.
- Error: slivers, probably left over from processing (not confirmed). Examples (counted from 0, all "high"): 7305 (53.468 W, 54.444 N),
  7940 (67.314 W, 62.100 N), 8016 (65.926 W, 62.955 N), 9222 (44.004 W, 83.200 N), each below 0.001 m2.
- Evidence: the polygons' coordinates and their own `area_km2` (at most 8.3e-7 km2). Projected to north polar stereographic with
  cartopy 0.26.0, these four turn inside out and cover the whole map.
- BENTH-MARC: left out of the map in `Manuscript/manuscript_figures.ipynb` only; the layer and the geomorphology categories are unchanged.
- Status: not reported.

## Publications (errata for the authors)

PU-1. **Vedenin et al. 2018 (PLoS ONE 13:e0200121, doi 10.1371/journal.pone.0200121) Table 1, station 54.**
- Longitude 122.907 E; PANGAEA start/end (119.94 / 119.79 E), two other datasets and GEBCO (3,008 m vs 3,201 m;
  recorded 3,039-3,054 m) give 119.94 E. Station 17's longitude (37.740 E) is right there (see PG-1).
- Status: not reported.

PU-2. **Bluhm et al. 1998 (Polar Biology 20:325-334) Table 1:** biomass values 0.63 and 7.76 g AFDM/m2 contradict the
text (see OG-9). Status: not reported.

PU-3. **Crossref metadata of Kröncke 1994 (Polar Biology 14, doi 10.1007/BF00238221): author name with a broken character (found 2026-12-22).**
- Crossref gives the family name as "Kr\ufffdncke" (replacement character for ö; api.crossref.org/works/10.1007/bf00238221, read 2026-12-22),
  so the doi.org citation reads "Kr�ncke, I. (1994)".
- BENTH-MARC: relatedPublication of "Benthos European Arctic ArcOD Kröncke (1994)" in Final/datasets.xlsx has the broken name (to correct in
  Final/datasets_metadata_manual.xlsx).
- Status: not reported (to Springer, via Crossref metadata).
