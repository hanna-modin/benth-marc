"""The day of the newest harvest: no record can have a later date (user decision 2027-01-01, SOURCE_ERRORS OG-108).

Until then the limit was the current year, so that a run in January let dates of the new year through (a museum record dated 7/9/2027, harvested
on 2026-12-18). Used by Date/date.ipynb (step 14) and Final/event_date.py (step 24). The harvest scripts (steps 1 and 2) write the files.
"""
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
FILES = ["GBIF/harvest_west.txt", "GBIF/harvest_east.txt", "OBIS/harvest_date.txt"]


def harvest_date(root=ROOT):
    """The latest date in FILES (lines "Date: 2026-12-18", "OBIS harvest date: 2026-12-18"), as a Timestamp"""
    dates = []
    for file in FILES:
        path = Path(root) / file
        found = re.search(r"\bdate:\s*(\d{4}-\d{2}-\d{2})", path.read_text(encoding="utf-8"), re.IGNORECASE) if path.exists() else None
        if not found:
            raise FileNotFoundError(f"{file} is missing or has no line 'Date: YYYY-MM-DD'. The harvest writes it (run_pipeline.py --from 1); "
                                    "without a new harvest: write the file with the day on which the data were downloaded.")
        dates.append(pd.Timestamp(found.group(1)))
    return max(dates)
