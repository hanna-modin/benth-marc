import sys
import pandas as pd
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 300); pd.set_option("display.max_colwidth", 70)
S = sys.argv[1]
old = pd.read_parquet("MoF/merged_all_mof.parquet").reset_index(drop=True)
new = pd.read_parquet(f"{S}/merged_recovered.parquet").reset_index(drop=True)
assert len(old) == len(new)
assert (old["sourceID"].fillna("NA").astype(str).values == new["sourceID"].fillna("NA").astype(str).values).all(), "row order differs"
log = pd.read_parquet(f"{S}/recovered_values.parquet")
print("old cols not in new:", sorted(set(old.columns) - set(new.columns)), "| new not in old:", sorted(set(new.columns) - set(old.columns)))
key = old["sourceDatabase"].astype(str) + "|" + old["sourceID"].astype(str)
print("duplicate keys:", key.duplicated().sum())
log["key"] = log["sourceDatabase"].astype(str) + "|" + log["sourceID"].astype(str)
last = log.drop_duplicates(["key", "column"], keep="last").set_index(["key", "column"])["source"]

def norm(s):
    num = pd.to_numeric(s, errors="coerce") if not pd.api.types.is_bool_dtype(s) else pd.Series(float("nan"), index=s.index)
    num = num.astype("float64")
    txt = s.astype("string").str.strip().replace({"": pd.NA, "nan": pd.NA, "<NA>": pd.NA, "None": pd.NA, "-999": pd.NA, "-999.0": pd.NA})
    return num, txt

rows = []
for col in [c for c in old.columns if c in new.columns]:
    on, ot = norm(old[col]); nn, nt = norm(new[col])
    both_num = on.notna() & nn.notna()
    same = (both_num & (on - nn).abs().le(1e-9 * (1 + on.abs()))) | (~both_num & (ot.fillna("\x00") == nt.fillna("\x00")))
    same |= ot.isna() & nt.isna()
    diff = ~same
    if not diff.any():
        continue
    kind = pd.Series("changed", index=old.index)
    kind[ot.isna() & nt.notna()] = "gained"
    kind[ot.notna() & nt.isna()] = "lost"
    d = pd.DataFrame({"key": key[diff], "kind": kind[diff], "old": ot[diff], "new": nt[diff], "datasetKey": old.loc[diff, "datasetKey"]})
    d["source"] = [last.get((k, col), "(no log)") for k in d["key"]]
    d["column"] = col
    rows.append(d)
diffs = pd.concat(rows)
diffs.to_parquet(f"{S}/diffs.parquet", index=False)
summary = diffs.groupby(["column", "kind", "source"]).size().rename("n").reset_index()
print(summary.to_string())
