"""Rows of one published table whose numbers belong to another taxon or another station: removed at the merge (step 9; user decision 2027-01-01;
SOURCE_ERRORS PG-14, OG-112). Used by All_data/merge_all.ipynb.

Deubel 2000 (Ber. Polarforsch. 370, doi 10.2312/BzP_0370_2000), tables A-2.1 to A-2.7: macrobenthos of 79 box cores, 1995-1998. Published twice:
- PANGAEA.734952 (GBIF 7c425360, and in the bundles OBIS 64f3e2d5 and GBIF 7afab8e4): right numbers and stations, but 89 taxa have the numbers of their
  neighbour in the alphabetical list (PG-14). The rows are in the ArcOD version under the name of the thesis, except
  *Artacama proboscidea* (five values, here as *Astarte acuticostata*), which ArcOD does not have.
- ArcOD collection 2009B2 (GBIF 4aeef7f2, OBIS 51078b37, and in the bundle GBIF 84b72ee4): right names, but a few taxa have values at a
  neighbouring station (OG-112). PANGAEA has these rows right.
So the wrong rows are removed from each version; the right ones of the other version stay. No record gets another name or number.
Evidence: 242 values of tables A-2.2 and A-2.3 compared by eye; every row of one version compared with every row of the other at all 79 cores.
Not caught: single values of taxa whose row is wrong in PANGAEA and shifted at some stations in ArcOD (e.g. Aglaophamus malmgreni, about ten values).
"""
import re

PANGAEA_TABLE = r"PANGAEA\.734952\b"
PANGAEA_WRONG_NAMES = [
    "Aglaophamus malmgreni", "Aglaophamus sp.", "Aphelochaeta marioni", "Arctinula greenlandica", "Aricidea (Aricidea) albatrossae",
    "Aricidea suecica", "Arrhis phyllonyx arcticus", "Artacama proboscidea", "Astarte acuticostata", "Astarte crenata", "Athenaria sp.",
    "Axinulus ferruginosis", "Axinulus sp.", "Bathyarca frielei", "Bathyarca glacialis", "Bathyarca sp.", "Chone duneri", "Chone infundibuliformis",
    "Chone sp.", "Cuspidaria arctica", "Cuspidaria obesa", "Cuspidaria sp.", "Desmosoma globiceps", "Desmosoma gracilipes", "Desmosoma lineare",
    "Desmosoma sp.", "Diastylis glabra", "Diastylis goodsiri", "Diastylis rathkei", "Diastylis sp.", "Dorvillea sp.", "Dorvilleidae", "Eteone longa",
    "Eteone sp.", "Euchone analis", "Euchone sp.", "Eurycope cornuta", "Eurycope inermis", "Eurycope sp.", "Gnathia albescens", "Gnathia bicolor",
    "Gnathia elongata", "Gnathia maxillaris", "Gnathia sp.", "Ilyarachna bergendahli", "Ilyarachna bicornis", "Ilyarachna hirticeps",
    "Ilyarachna longicornis", "Ilyarachna sp.", "Lanassa nordenskioldi", "Lanassa sp.", "Leptognathia gracilis", "Leptognathia manca",
    "Leptognathia sp.", "Lumbrineris fragilis", "Lumbrineris sp.", "Munna acanthifera", "Munna fabricii", "Munna sp.", "Myriochele heeri",
    "Myriochele oculata", "Myriochele sp.", "Nicomache (Nicomache) minor", "Nicomache personata", "Nicomache sp.", "Nothria conchylega",
    "Nothria sp.", "Nymphon macronyx", "Nymphon sp.", "Ophelina abranchiata", "Ophelina acuminata", "Ophelina cylindricaudata", "Ophelina sp.",
    "Polydora caulleryi", "Polydora sp.", "Praxillella praetermissa", "Praxillella sp.", "Sphaerodoropsis philippi", "Sphaerodoropsis sp.",
    "Spionidae", "Spiophanes kroyeri", "Spirorbis sp.", "Yoldiella annenkovae", "Yoldiella frami", "Yoldiella fraterna", "Yoldiella intermedia",
    "Yoldiella lenticula", "Yoldiella solidula", "Yoldiella sp."]
ARCOD_COLLECTION = "2009B2"
ARCOD_WRONG_STATIONS = ["Ampharetidae", "Epizoanthus erdmanni", "Cirratulidae", "Chaetozone setosa", "Capitellidae", "Nannoniscus", "Acrocirridae", "Edwardsiidae",
                        "Virgularia"]


def plain(name):
    """the published name in lower case, without "sp." and punctuation"""
    return re.sub(r"\W+", " ", re.sub(r"\bspp?\.?\s*$", "", str(name).lower())).strip()


def wrong_rows(data):
    """bool Series: the record is in a wrong row of one of the two versions"""
    code, name = data["collectionCode"].astype("string"), data["verbatimScientificName"].astype("string").map(plain, na_action="ignore")
    pangaea = code.str.contains(PANGAEA_TABLE, regex=True).fillna(False) & name.isin([plain(n) for n in PANGAEA_WRONG_NAMES]).fillna(False)
    arcod = code.str.strip().eq(ARCOD_COLLECTION).fillna(False) & name.isin([plain(n) for n in ARCOD_WRONG_STATIONS]).fillna(False)
    return (pangaea | arcod).astype(bool)


def remove_wrong_rows(data, dataset_column):
    """data without the misplaced rows, in every dataset that carries the table (new index); prints the removed records."""
    mask = wrong_rows(data)
    print(f"misplaced rows of the table of Deubel 2000 removed: {int(mask.sum()):,} records (Corrections/misplaced_rows.py, user 2027-01-01)")
    if mask.any():
        print(data[mask].groupby([dataset_column, "collectionCode"]).size().rename("records").reset_index().to_string(index=False))
    return data[~mask].reset_index(drop=True)
