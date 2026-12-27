"""Number of errors found in the source data, for the manuscript: counts the entries of SOURCE_ERRORS.md.

The log is read at every call, so the numbers follow it without a run of the pipeline or of manuscript_figures.ipynb.
In a code cell of data_paper_manuscript.ipynb:

    from source_errors import count_source_errors
    globals().update(count_source_errors())  # source_errors, source_errors_confirmed, source_errors_suspected

Table per source, with the entries that are not counted:

    python Manuscript/source_errors.py

What counts (also described at the top of SOURCE_ERRORS.md):
- One entry = one error, however many records or datasets it covers.
- Only the databases the records come from (SOURCES). WoRMS, the LME boundaries, the geomorphology layers and
  publications are in the log too, but are not source data.
- Not counted: Status "not a source error" and Status "same error as <entry>".
- Suspected: "(to check)" in the title, or a Status that begins with "to check". Entries that are only partly to check
  ("(partly to check)") are confirmed. Confirmed = by the evidence in the entry, not by the data holder.
Stops on an entry it cannot read, so that none is left out unnoticed.
"""
import re
from pathlib import Path

LOG = Path(__file__).resolve().parents[1] / "SOURCE_ERRORS.md"
SOURCES = {"CB": "CRITTERBASE", "PG": "PANGAEA", "OG": "OBIS / GBIF", "OS": "OGSL"}
NOT_SOURCES = {"WO": "WoRMS", "LM": "LME boundaries", "GM": "Geomorphology", "PU": "Publications"}


def read_entries(log=LOG):
    """{entry id: "confirmed", "suspected", "not a source error" or "same error as <entry>"}"""
    text = Path(log).read_text(encoding="utf-8")
    unreadable = re.findall(r"(?m)^(?![A-Z]{2}-\d+\. )(?:[*#]+ *)?[A-Z]{2}-\d+.*", text)
    if unreadable:
        raise ValueError(f"{LOG.name}: an entry must begin with its number and a full stop ('OG-1. '): {unreadable[0][:80]}")

    entries = {}
    for block in re.split(r"(?m)^(?=[A-Z]{2}-\d+\. |## )", text):
        found = re.match(r"([A-Z]{2})-\d+(?=\. )", block)
        if not found:
            continue  # the introduction and the section headings
        name, prefix = found[0], found[1]
        if prefix not in SOURCES and prefix not in NOT_SOURCES:
            raise ValueError(f"{LOG.name}: {name}: add the prefix {prefix} to SOURCES or NOT_SOURCES in {Path(__file__).name}")
        if name in entries:
            raise ValueError(f"{LOG.name}: {name} is there twice")
        status = re.search(r"Status: *(.+)", block)
        if not status:
            raise ValueError(f"{LOG.name}: {name} has no 'Status:' line")
        title = re.split(r"(?m)^- ", block)[0]
        same_as = re.match(r"same error as ([A-Z]{2}-\d+)", status[1])
        if status[1].startswith("not a source error"):
            entries[name] = "not a source error"
        elif same_as:
            entries[name] = same_as[0]
        elif re.search(r"\(to check\)|`to check`", title) or status[1].startswith("to check"):
            entries[name] = "suspected"
        else:
            entries[name] = "confirmed"

    for name, kind in entries.items():
        if kind.startswith("same error as") and entries.get(kind.split()[-1]) not in ("confirmed", "suspected"):
            raise ValueError(f"{LOG.name}: {name} is the '{kind}', which is not a counted entry")
    return entries


def count_source_errors(log=LOG):
    """The numbers for the text: all errors in the source data, and how many of them are confirmed and suspected."""
    kinds = [kind for name, kind in read_entries(log).items() if name[:2] in SOURCES]
    confirmed, suspected = kinds.count("confirmed"), kinds.count("suspected")
    return {
        "source_errors": confirmed + suspected,
        "source_errors_confirmed": confirmed,
        "source_errors_suspected": suspected,
    }


if __name__ == "__main__":
    entries = read_entries()
    print(f"{'':16}{'confirmed':>10}{'suspected':>10}{'total':>7}")
    for prefix, source in SOURCES.items():
        kinds = [kind for name, kind in entries.items() if name.startswith(prefix)]
        confirmed, suspected = kinds.count("confirmed"), kinds.count("suspected")
        print(f"{source:16}{confirmed:>10}{suspected:>10}{confirmed + suspected:>7}")
    total = count_source_errors()
    print(f"{'Source data':16}{total['source_errors_confirmed']:>10}{total['source_errors_suspected']:>10}{total['source_errors']:>7}")
    print("\nNot counted:")
    for name, kind in entries.items():
        if name[:2] in SOURCES and kind not in ("confirmed", "suspected"):
            print(f"  {name}: {kind}")
    for prefix, source in NOT_SOURCES.items():
        print(f"  {source}: {sum(name.startswith(prefix) for name in entries)} entries (not source data)")
