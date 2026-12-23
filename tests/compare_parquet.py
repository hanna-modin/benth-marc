"""Compares two versions of a parquet file, record by record in the same order (added 2026-12-17).

    python tests/compare_parquet.py old.parquet new.parquet

Use it after a change that should not change the data: run the step with the old and the new code on copies of the repository
and compare the two outputs. Exit code 0 = identical values, 1 = different.
"""
import sys

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

KEY = ["sourceDatabase", "sourceID"]


def values(column):
    """The column without differences that do not matter: text type, NaN or missing."""
    column = column.combine_chunks()
    if pa.types.is_dictionary(column.type):
        column = column.dictionary_decode()
    if pa.types.is_string(column.type):
        return column.cast(pa.large_string())
    if pa.types.is_floating(column.type):
        return pc.if_else(pc.is_nan(column), None, column)
    return column


def records(table):
    """Number of records per source database (text), and the records' IDs"""
    ids = pc.binary_join_element_wise(*[table[k].cast(pa.large_string()) for k in KEY], pa.scalar("|", pa.large_string()), null_handling="replace")
    return ids.combine_chunks()


def compare(old_path, new_path):
    """Prints the differences; True when the values are identical."""
    old, new = pq.read_table(old_path), pq.read_table(new_path)
    print(f"old: {len(old):,} records, {old.num_columns} columns\nnew: {len(new):,} records, {new.num_columns} columns")
    same = True
    for text, names in [("only in old", set(old.column_names) - set(new.column_names)), ("only in new", set(new.column_names) - set(old.column_names))]:
        names = sorted(n for n in names if not n.startswith("__"))
        if names:
            print(f"columns {text}: {names}")
            same = False
    if all(k in t.column_names for t in (old, new) for k in KEY):
        a, b = records(old), records(new)
        if not a.equals(b):
            in_new, in_old = pc.is_in(a, value_set=b), pc.is_in(b, value_set=a)
            gone, added = len(a) - pc.sum(in_new).as_py(), len(b) - pc.sum(in_old).as_py()
            print(f"records only in old: {gone:,} (e.g. {a.filter(pc.invert(in_new))[:3].to_pylist()})\n"
                  f"records only in new: {added:,} (e.g. {b.filter(pc.invert(in_old))[:3].to_pylist()})")
            same = False
            old, new = old.filter(in_new), new.filter(in_old)
            if not records(old).equals(records(new)):
                print("the records that both have are in another order: their values are not compared")
                return False
    elif len(old) != len(new):
        return False
    for name in [n for n in old.column_names if n in new.column_names]:
        a, b = values(old[name]), values(new[name])
        if a.equals(b):
            continue
        try:
            b = b.cast(a.type)
        except pa.ArrowInvalid:
            a, b = a.cast(pa.large_string()), b.cast(pa.large_string())
        both_missing = pc.and_(pc.is_null(a), pc.is_null(b))
        differs = pc.invert(pc.or_(pc.fill_null(pc.equal(a, b), False), both_missing))
        number = pc.sum(differs).as_py() or 0
        if number:
            same = False
            print(f"{name}: {number:,} values differ, e.g. old {a.filter(differs)[:3].to_pylist()}, new {b.filter(differs)[:3].to_pylist()}")
    print("IDENTICAL" if same else "DIFFERENT")
    return same


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")   # values such as 'ę' also when the output goes to a file
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    sys.exit(0 if compare(*sys.argv[1:]) else 1)
