# Draft text: counts, densities and biomass (for version 2 of the data paper)

Proposed replacements for the passages in `BENTH-MARC.docx` that describe quantities. [X] = number from the full rerun.
Claude's draft of 2026-12-09; nothing in the Word files was changed.

## Methods: replaces "To preserve as much of the desired information as possible, selected columns were keyed in from the eMoF files prior to the deduplication process."

To preserve as much of the associated information as possible, missing values were recovered before deduplication
from the source records, their eMoF extensions, CRITTERBASE and, where the data did not state a unit or a reference
area, the datasets' publications. Sources report the number of animals in different ways: as whole animals in a sample,
as densities per area, or occasionally as percentages. BENTH-MARC keeps these apart. individualCount holds only whole
animals counted in the sample. Densities are stored in a separate column (density, with densityUnit ind/m2 or ind/m3),
converted to individuals per m2 or m3 where the reference area is known. areaSampled holds the area actually sampled and
never the reference area of a density. Whether a dataset's values are counts or densities was decided per dataset, from
its publication where one was available (e.g. Deubel 2000; Feder et al. 2007; Sejr et al. 2010), and the decision is
documented with its evidence in two review files. Biomass keeps the unit of the source, including the weight type
where it is known (wet weight, dry weight or ash-free dry mass). A biomass of 0 was kept, because it denotes a value
below weighing precision rather than an absence. Every recovered or changed value is logged with its source, and
records that rest on an assumption or an uncertain reading (e.g. a density whose reference area is not stated) are
flagged, with the reason in flaggedComment.

## Results: replaces "In terms of the number of records, 8.9% have biomass data and 9.5% have abundance data."

In terms of the number of records, [X]% have biomass data, [X]% have a count of individuals and [X]% have a density.
[X]% of the records with a count also have the area sampled.

## Usage notes (new paragraph)

individualCount and density are not interchangeable: only individualCount is a number of animals, and only records with
both a count and areaSampled (or a density) can be standardized per area. biomassUnit must be read together with
biomass: units differ between datasets (e.g. g per sample, g/m2, mg/m2, g dw/m2, g AFDM/m2). For [X] records densityUnit is
empty because the source gives no reference area. flagged marks several kinds of doubt; flaggedComment tells them apart.

## Reminder: flaggedComment in the usage notes (user, 2026-12-16)

Tell all users to look at flaggedComment. Draft sentence: "Records marked as flagged should not be removed without reading flaggedComment, which gives the reason for each flag. The reasons range from an uncertain gear category to counts that may only denote presence, and many flagged records are suitable for most analyses."

## Note: many counts without a sampled area (2026-12-16) - to mention in the manuscript

Numbers from the final file of 2026-12-15 (2,792,551 records); update after a new run.

- 2,080,504 records (74.5 % of all, 97.7 % of the records with a count) have an individualCount but neither areaSampled nor a
  density. They cannot be standardized per area.
- The manuscript counts a record as "count or density" only with a density with a known reference area, or a count with a
  known sampled area (user, 2026-12-16): 295,277 records (10.6 %). The others are shown as "Presence" in the occurrence
  metrics figure although they have a count: say so in the text or the caption.
- 1,448,213 of them (69.6 %) have a count of exactly 1. Of these, 820,151 are all records of Vannmiljø - artsforekomster
  (GBIF, doi 10.15468/u35j52), where 1 probably means "present" (not confirmed, SOURCE_ERRORS OG-30).

Draft sentence (Usage notes): "A further 74.5% of the records have an individual count but no information about the sampled
area. These counts are retained in the database, but cannot be standardized per area and are therefore shown as presence
in Figure 4. Users should also note that a count of one may denote presence rather than a single counted individual in
some source datasets."

## References to add

- Deubel H (2000) Struktureigenschaften und Nahrungsbedarf der Zoobenthosgemeinschaften im Bereich des Lomonossowrückens im Arktischen Ozean. Berichte zur Polarforschung 370. https://doi.org/10.2312/BzP_0370_2000
- Feder HM, Jewett SC, Blanchard AL (2007) Southeastern Chukchi Sea (Alaska) macrobenthos. Polar Biology 30:261–275. https://doi.org/10.1007/s00300-006-0180-z
- Sejr MK, Włodarska-Kowalczuk M, Legeżyńska J, Blicher ME (2010) Macrobenthic species composition and diversity in the Godthaabsfjord system, SW Greenland. Polar Biology 33:421–431. https://doi.org/10.1007/s00300-009-0717-z
- Others used for decisions (cite only if the paper names examples): Kröncke 1994; Bluhm et al. 1998; Schnack 1998; Wacasey et al. 1977; Sejr et al. 2000; Piepenburg 1988.
