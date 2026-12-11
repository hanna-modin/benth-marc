"""Run the BENTH-MARC pipeline from the merge to the final file, in order, from the repo root (DRAFT 2026-12-10).

Notebooks are executed with papermill (kernel "arctic-benthic-hotspots-conda" = a-b-h's .conda/python.exe, the
environment a-b-b uses) and saved in place with their outputs. The run stops at the first failing step. Logs go to
logs/pipeline/<date_time>/ (one file per step + progress.txt). Modelled on arctic-benthic-hotspots/run_pipeline.py.

Usage (from the repo root):
    python run_pipeline.py --list              # show the steps
    python run_pipeline.py                     # run all steps
    python run_pipeline.py --from 3            # start at step 3 (dates)
    python run_pipeline.py --from 4 --to 6     # only Recovery, gear, absences

NOT covered (run by hand before step 1 or between steps, as in workflow.xlsx): the harvests (GBIF/GBIFharvest.R,
OBIS/OBISharvest.R), Datasets/datasets.ipynb, the per-source notebooks (GBIF, OBIS, CB, OGSL), gbifID_to_aphiaID.R,
Validate_nomenclature/validate_nomenclature.r and Functional_groups/functional_groups.r (both need the curator's
review of new AphiaIDs in their manual xlsx files before Filters/filters.ipynb runs).

Inputs and outputs (each step reads the previous step's file):
 1 All_data/merge_all.ipynb        -> All_data/merged_all.parquet (last cell: record corrections, step merge)
 2 Filters/filters.ipynb           -> Filters/merged_all_filtered.parquet, then Filters/merged_all_lowres.parquet
 3 Date/date.ipynb                 -> Date/merged_all_dated.parquet
 4 Recovery/recovery.ipynb         -> Recovery/merged_recovered.parquet
 5 Gear/gear.ipynb                 -> Gear/merged_all_gear.parquet (first: record corrections, step gear)
 6 Filters/absences.ipynb          -> Filters/merged_all_no_absences.parquet
 7 Deduplicate/deduplicate.ipynb   -> Deduplicate/merged_all_deduplicated.parquet (some cells write back into their
                                      input: rerun from step 6, not step 7 alone)
 8 LME_boundaries_2014/lme.ipynb, 9 GEBCO/GEBCO.ipynb, 10 Geo/geo.ipynb, 11 Final/final.ipynb
    (several of these overwrite their own file in place: rerun from step 8 after a failure)

Steps 1, 2 and 7-11 have no papermill parameters cell yet (paths are hard-coded), so the runner always works on the
real pipeline files. Commit and push before a real run (the user's backup rule). Close the manual xlsx files in Excel
before running (some steps stop otherwise).
"""
import argparse
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
KERNEL = "arctic-benthic-hotspots-conda"

STEPS = [
    "All_data/merge_all.ipynb",
    "Filters/filters.ipynb",
    "Date/date.ipynb",
    "Recovery/recovery.ipynb",
    "Gear/gear.ipynb",
    "Filters/absences.ipynb",
    "Deduplicate/deduplicate.ipynb",
    "LME_boundaries_2014/lme.ipynb",
    "GEBCO/GEBCO.ipynb",
    "Geo/geo.ipynb",
    "Final/final.ipynb",
]


def command(step):
    if step.endswith(".ipynb"):
        return [sys.executable, "-m", "papermill", step, step, "--kernel", KERNEL, "--cwd", str(ROOT),
                "--log-output", "--progress-bar"]
    return ["Rscript", *step.split()]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--from", dest="start", type=int, default=1, help="first step (1-based)")
    parser.add_argument("--to", dest="stop", type=int, default=len(STEPS), help="last step (1-based)")
    parser.add_argument("--list", action="store_true", help="list the steps and exit")
    args = parser.parse_args()

    if args.list:
        for number, step in enumerate(STEPS, 1):
            print(f"{number:>2}  {step}")
        return 0
    if not 1 <= args.start <= args.stop <= len(STEPS):
        parser.error(f"--from/--to must satisfy 1 <= from <= to <= {len(STEPS)}")

    log_dir = ROOT / "logs" / "pipeline" / datetime.now().strftime("%Y-%m-%d_%H%M")
    log_dir.mkdir(parents=True, exist_ok=True)
    progress = log_dir / "progress.txt"

    def note(text):
        line = f"{datetime.now():%H:%M:%S} {text}"
        print(line, flush=True)
        with open(progress, "a", encoding="utf-8") as handle:
            handle.write(line + "\n")

    note(f"steps {args.start}-{args.stop}, logs in {log_dir}")
    for number in range(args.start, args.stop + 1):
        step = STEPS[number - 1]
        log = log_dir / f"{number:02d}_{Path(step.split()[0]).stem}.log"
        note(f"START {number:>2} {step}")
        started = time.time()
        with open(log, "w", encoding="utf-8") as handle:
            result = subprocess.run(command(step), cwd=ROOT, stdout=handle, stderr=subprocess.STDOUT)
        minutes = (time.time() - started) / 60
        if result.returncode != 0:
            note(f"FAILED {number:>2} {step} after {minutes:.1f} min (see {log.name})")
            return 1
        note(f"done  {number:>2} {step} ({minutes:.1f} min)")
    note("ALL DONE")
    return 0


if __name__ == "__main__":
    sys.exit(main())
