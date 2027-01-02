# BENTH-MARC pipeline, developed by Hanna Modin, Jannik Schnier and Bodil Bluhm.
# Copyright (c) 2027 Hanna Modin and UiT The Arctic University of Norway
# SPDX-License-Identifier: GPL-3.0-or-later
# License (LICENSE) and additional term on the author attribution (NOTICE): for all scripts and notebooks of this repository.
"""Run the BENTH-MARC pipeline, from the harvests to the final file, in order, from the repository root.

Notebooks are executed with papermill and saved in place with their outputs; R scripts with Rscript. The run stops at
the first failing step. Logs go to logs/pipeline/<date_time>/ (one file per step + progress.txt).

Setup (once): see "Running the pipeline" in README.md: conda env create -f environment.yml, the Jupyter kernel
(python -m ipykernel install --user --name benth-marc), Rscript install_R_packages.R, a GBIF account in GBIF_USER /
GBIF_PWD / GBIF_EMAIL, and the inputs that cannot be downloaded by a script (CRITTERBASE export; see the
README). OGSL/OGSL.ipynb downloads the OGSL Darwin Core archive when its folder is missing;
GEBCO/gebco_download.py downloads the GEBCO grid of the study area (OPeNDAP, CEDA) when it is missing or of another release;
LME_boundaries_2014/lme_download.py downloads the LME boundaries when they are missing (before steps 6, 19 and 21);
Spatial_checks/coastline_download.py downloads the GSHHG coastline when it is missing (before step 19);
Geo/geo_download.py downloads the seafloor geomorphology layers when they are missing (before step 23).

Usage (from the repository root):
    python run_pipeline.py --list              # show the steps and their numbers
    python run_pipeline.py                     # everything after the harvests (step 3 to the end)
    python run_pipeline.py --from 1            # new harvests from GBIF and OBIS first (hours; needs the GBIF account)
    python run_pipeline.py --from 12           # restart at a step, e.g. after filling a review file
    python run_pipeline.py --from 16 --to 18   # only some steps

Steps that need a curator's decision add the new rows to the manual file, then STOP with a message that says what to do (new
taxa: step 11, Validate_nomenclature/validated_nomenclature_manual.xlsx; taxon rules that do not fit WoRMS: Filters/taxon_filter_manual.xlsx; new gear strings, count/density candidates, low-resolution datasets,
observedindividualcount datasets, table datasets in absences: the step's own message). New datasets are
appended to Datasets/datasets_GBIF_OBIS_manual.xlsx and step 3 stops until each is marked keep or remove. Step 6 stops on new
CRITTERBASE datasets whose Abundance may not be per m2 (Recovery/count_density_manual.xlsx, sheet critterbase). Step 8 stops on
publisher's names that WoRMS does not settle (GBIF/publisher_names_manual.xlsx). Step 19 stops on
GBIF and OBIS records whose country contradicts their position (Spatial_checks/country_mismatch_manual.xlsx) and on exceptions to the
land rule without a decision (Spatial_checks/inland_positions_manual.xlsx). Step 16 stops on GBIF records whose
coordinates GBIF negated and whose position cannot be checked (GBIF/negated_coordinates_manual.xlsx). The stop message is shown on screen.
Fill the file, then rerun with --from <that step> (see "Rerunning with new data" in README.md).
Some steps also give WARNINGS that do not stop the run (since 2026-12-25; e.g. step 24: flag comments that records had in the
last run and have no more). They are shown after the step and in logs/pipeline/<date_time>/warnings.txt.

Before the first step the runner checks that the inputs of the chosen steps are there (harvest files, CRITTERBASE export,
R, the Jupyter kernel) and lists what is missing. A fresh clone has no harvest files: start with --from 1.
Before the run and before every step it also stops when one of the pipeline's xlsx files is open in Excel (open_workbooks).

Every step reads the file of the step before it and saves its own file once, at the end (since 2026-12-17), so any step can be run again.
Restart at the beginning of a step, never at a single cell.
After the last step Final/records_per_dataset.xlsx shows how many records each dataset has after every step and in earlier versions.

After changing code: python tests/sample_run.py runs steps 3-24 on a small sample, in logs/sample_run/.

Kernel: "benth-marc" (set BENTH_MARC_KERNEL to use another Jupyter kernel, e.g. the one of an existing environment).
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
KERNEL = os.environ.get("BENTH_MARC_KERNEL", "benth-marc")
# The steps print in UTF-8, the encoding of the logs (2026-12-22; before, Python on Windows printed in the Windows code page and
# names such as Vannmiljø came out garbled in the logs). Only the standard streams change: files are read and written as before.
STEP_ENV = {**os.environ, "PYTHONIOENCODING": "utf-8"}

# (script, what it does). Order = workflow.xlsx.
STEPS = [
    ("GBIF/GBIFharvest.R", "harvest GBIF (download with DOI; needs GBIF_USER/GBIF_PWD/GBIF_EMAIL)"),
    ("OBIS/OBISharvest.R", "harvest OBIS"),
    ("Datasets/datasets.ipynb", "dataset list; appends new datasets to the manual file (stops until decided)"),
    ("GBIF/GBIF.ipynb", "prepare GBIF"),
    ("OBIS/OBIS.ipynb", "prepare OBIS"),
    ("CB/CB.ipynb", "prepare CRITTERBASE (CB/original.xlsx): counts, densities, biomass (stops on undecided Abundance groups)"),
    ("OGSL/OGSL.ipynb", "prepare OGSL"),
    ("GBIF/gbif_aphiaid.py", "AphiaIDs for GBIF records (publisher's id, publisher's name, GBIF's name; stops on undecided names)"),
    ("All_data/merge_all.ipynb", "merge, removals of datasets and single records, record corrections"),
    ("Validate_nomenclature/validate_nomenclature.r", "WoRMS records of NEW AphiaIDs, appended to the manual file"),
    ("Functional_groups/functional_groups.r", "functional groups of NEW accepted taxa, appended to the manual file (stops on undecided taxa)"),
    ("Filters/taxon_filter_check.py", "check the taxon filter and harvest exclusions against WoRMS (stops on undecided rows)"),
    ("Filters/filters.ipynb", "taxonomy, specificEpithet, taxon rules"),
    ("Date/date.ipynb", "fill dates"),
    ("GEBCO/gebco_download.py", "download the GEBCO grid of the study area (skipped when it is there)"),
    ("Recovery/recovery.ipynb", "counts, densities, biomass, areas, gear from the sources"),
    ("Gear/gear.ipynb", "gear categories, uncertain flags, gear removals, low-resolution and medusa filters"),
    ("Filters/absences.ipynb", "remove absences"),
    ("Spatial_checks/spatial_checks.ipynb", "remove wrong positions: country does not fit, on land (stops on undecided records)"),
    ("Deduplicate/deduplicate.ipynb", "remove duplicate datasets, stations and records"),
    ("LME_boundaries_2014/lme.ipynb", "LMEs; removes records outside them"),
    ("GEBCO/GEBCO.ipynb", "GEBCO depth of every record (overwrites gebcoDepth)"),
    ("Geo/geo.ipynb", "geomorphology"),
    ("Final/final.ipynb", "final file, dataset table, per-LME csv"),
]
# run before a step, in the same log: COL XR keys of the taxa that the GBIF harvest leaves out (rules with harvest = x)
# before and after steps 10-13: one decision per new taxon (adds the new rows to the manual files, stops while one is undecided)
TAXA = "Validate_nomenclature/taxa_decisions.py"
# LME boundaries: downloaded before the steps that read them (skipped when they are there; not in git, no license)
LME = ["LME_boundaries_2014/lme_download.py"]
COASTLINE = ["Spatial_checks/coastline_download.py"]   # GSHHG, for the land check; skipped when it is there
BEFORE = {"GBIF/GBIFharvest.R": [["GBIF/gbif_taxon_keys.py"]], "CB/CB.ipynb": [LME], "Spatial_checks/spatial_checks.ipynb": [LME, COASTLINE],
          "LME_boundaries_2014/lme.ipynb": [LME],
          "Geo/geo.ipynb": [["Geo/geo_download.py"]],   # geomorphology layers, skipped when they are there
          "Filters/taxon_filter_check.py": [[TAXA, "check"]],
          "Filters/filters.ipynb": [[TAXA, "check"]]}
AFTER = {"Validate_nomenclature/validate_nomenclature.r": [TAXA, "add-taxa"],
         "Functional_groups/functional_groups.r": [TAXA, "add-groups"],
         "Final/final.ipynb": ["Final/dataset_counts.py"]}   # records per dataset after every step
DEFAULT_START = 3  # after the harvests

# Inputs checked before the run: (step that reads them, step that writes them or None, files, what to do when missing).
# Files that a step of the same run writes are not checked.
HARVEST_HINT = "harvest files are not in git: run python run_pipeline.py --from 1 (new harvests from GBIF and OBIS)"
INPUTS = [
    ("Datasets/datasets.ipynb", "GBIF/GBIFharvest.R", ["GBIF/datasets_GBIF.parquet"], HARVEST_HINT),
    ("Datasets/datasets.ipynb", "OBIS/OBISharvest.R", ["OBIS/datasets_OBIS.parquet"], HARVEST_HINT),
    ("GBIF/GBIF.ipynb", "GBIF/GBIFharvest.R",
     ["GBIF/merged_GBIF.parquet", "GBIF/west_data/verbatim.txt", "GBIF/east_data/verbatim.txt"], HARVEST_HINT),
    ("OBIS/OBIS.ipynb", "OBIS/OBISharvest.R", ["OBIS/merged_OBIS.parquet", "OBIS/mof_OBIS.parquet"], HARVEST_HINT),
    ("CB/CB.ipynb", None, ["CB/original.xlsx"], "CRITTERBASE export, see README.md"),
    ("All_data/merge_all.ipynb", "GBIF/GBIF.ipynb", ["GBIF/gbif_final.parquet"], "run from step 4"),
    ("All_data/merge_all.ipynb", "OBIS/OBIS.ipynb", ["OBIS/obis_final.parquet"], "run from step 5"),
    ("All_data/merge_all.ipynb", "CB/CB.ipynb", ["CB/cb_final.parquet"], "run from step 6"),
    ("All_data/merge_all.ipynb", "OGSL/OGSL.ipynb", ["OGSL/ogsl_final.parquet"], "run from step 7"),
    ("Recovery/recovery.ipynb", "GBIF/GBIFharvest.R", ["GBIF/merged_GBIF.parquet"], HARVEST_HINT),
    ("Recovery/recovery.ipynb", "OBIS/OBISharvest.R", ["OBIS/merged_OBIS.parquet", "OBIS/mof_OBIS.parquet"], HARVEST_HINT),
]


def command(step, *args):
    if step.endswith(".ipynb"):
        return [sys.executable, "-m", "papermill", step, step, "--kernel", KERNEL, "--cwd", str(ROOT),
                "--log-output", "--progress-bar"]
    if step.endswith(".py"):
        return [sys.executable, step, *args]
    return ["Rscript", step]


def missing_inputs(first, last):
    """What the steps first-last need and cannot find, as lines of text (empty = everything is there)."""
    number = {step: i for i, (step, _) in enumerate(STEPS, 1)}
    missing = {}   # hint -> files, each once
    for reader, writer, files, hint in INPUTS:
        if not first <= number[reader] <= last or (writer and first <= number[writer] < number[reader]):
            continue
        absent = missing.setdefault(hint, [])
        absent += [f for f in files if not (ROOT / f).exists() and f not in absent]
    lines = [f"{', '.join(files)}\n    -> {hint}" for hint, files in missing.items() if files]

    chosen = [step for step, _ in STEPS[first - 1:last]]
    if any(step.lower().endswith(".r") for step in chosen) and not shutil.which("Rscript"):
        lines.append("Rscript\n    -> install R and put its bin folder on the PATH")
    elif "GBIF/GBIFharvest.R" in chosen:   # asked through R, which also reads ~/.Renviron
        names = ["GBIF_USER", "GBIF_PWD", "GBIF_EMAIL"]
        code = "cat(nzchar(Sys.getenv(c('" + "','".join(names) + "'))))"
        result = subprocess.run(["Rscript", "-e", code], cwd=ROOT, capture_output=True, text=True)
        unset = [name for name, value in zip(names, result.stdout.split()) if value != "TRUE"]
        if unset:
            lines.append(f"{', '.join(unset)}\n    -> GBIF account, set them in ~/.Renviron (see README.md)")
    if any(step.endswith(".ipynb") for step in chosen):
        from jupyter_client.kernelspec import KernelSpecManager
        if KERNEL not in KernelSpecManager().find_kernel_specs():
            lines.append(f"Jupyter kernel {KERNEL}\n    -> python -m ipykernel install --user --name {KERNEL}, or set BENTH_MARC_KERNEL")
    return lines


# Workbooks the steps read or write. Excel locks a workbook it has open: a step that writes it fails, a step that reads it
# may miss unsaved edits. Checked before the run and before every step (2026-12-21). Not checked: folders the pipeline
# does not use and the root files other than ROOT_WORKBOOKS (workflow.xlsx, glossary.xlsx, column_mapping.xlsx).
NOT_PIPELINE_DIRS = {"Manuscript", "Version1", "Zenodo upload_v1", "logs"}
ROOT_WORKBOOKS = ["column_data_types.xlsx"]


def open_workbooks():
    """The pipeline's xlsx files that another program (Excel) has open, as paths relative to the root."""
    found = []
    for folder, dirs, files in os.walk(ROOT):
        here = Path(folder)
        if here == ROOT:
            dirs[:] = [d for d in dirs if d not in NOT_PIPELINE_DIRS and not d.startswith((".", "Review_"))]
            files = [f for f in files if f in ROOT_WORKBOOKS]
        for name in files:
            if not name.lower().endswith(".xlsx") or name.startswith("~$"):
                continue
            path = here / name
            # Windows: Excel holds the file so that nobody else may write; opening it for writing (nothing is written) fails.
            # Elsewhere Excel only leaves its lock file ~$<name> (Office writes ~$ over the first two letters of long names).
            try:
                with open(path, "r+b"):
                    locked = False
            except PermissionError:
                locked = True
            if locked or (os.name != "nt" and any((here / lock).exists() for lock in ("~$" + name, "~$" + name[2:]))):
                found.append(path.relative_to(ROOT).as_posix())
    return sorted(found)


def stop_message(log, most=25):
    """The error text at the end of a step's log (it says what to do when a decision is missing)."""
    text = re.sub(r"\x1b\[[0-9;]*m", "", Path(log).read_text(encoding="utf-8", errors="replace"))
    lines = [line.rstrip() for line in text.splitlines()]
    while lines and (not lines[-1] or lines[-1] == "Execution halted"):
        lines.pop()
    starts = [i for i, line in enumerate(lines) if re.match(r"(Error\b|[\w.]*(Error|Exception): )", line)]
    start = starts[-1] if starts and len(lines) - starts[-1] <= 80 else max(len(lines) - 12, 0)
    return "\n".join(lines[start:][:most])


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--from", dest="start", type=int, default=DEFAULT_START, help="first step (see --list)")
    parser.add_argument("--to", dest="stop", type=int, default=len(STEPS), help="last step")
    parser.add_argument("--list", action="store_true", help="list the steps and exit")
    args = parser.parse_args()

    if args.list:
        for number, (step, what) in enumerate(STEPS, 1):
            default = "" if number >= DEFAULT_START else "  (only with --from 1 or 2)"
            print(f"{number:>2}  {step:<46} {what}{default}")
        return 0
    if not 1 <= args.start <= args.stop <= len(STEPS):
        parser.error(f"--from/--to must satisfy 1 <= from <= to <= {len(STEPS)}")

    missing = missing_inputs(args.start, args.stop)
    if missing:
        print(f"NOT STARTED: inputs of steps {args.start}-{args.stop} are missing:\n\n  " + "\n  ".join(missing))
        return 1
    opened = open_workbooks()
    if opened:
        print("NOT STARTED: these files are open in Excel (or another program); save and close them, then start again:\n\n  "
              + "\n  ".join(opened))
        return 1

    log_dir = ROOT / "logs" / "pipeline" / datetime.now().strftime("%Y-%m-%d_%H%M")
    log_dir.mkdir(parents=True, exist_ok=True)
    progress = log_dir / "progress.txt"
    # warnings that do not stop the run (review_stop.warn): shown after the step and at the end
    warnings = log_dir / "warnings.txt"
    env = {**STEP_ENV, "BENTH_MARC_WARNINGS": str(warnings)}

    def new_warnings(seen):
        text = warnings.read_text(encoding="utf-8") if warnings.exists() else ""
        if len(text) > seen:
            note("\n" + text[seen:].rstrip() + "\n")
        return len(text)
    seen = 0

    def note(text):
        line = f"{datetime.now():%H:%M:%S} {text}"
        print(line, flush=True)
        with open(progress, "a", encoding="utf-8") as handle:
            handle.write(line + "\n")

    note(f"steps {args.start}-{args.stop}, kernel {KERNEL}, logs in {log_dir}")
    for number in range(args.start, args.stop + 1):
        step = STEPS[number - 1][0]
        log = log_dir / f"{number:02d}_{Path(step).stem}.log"
        opened = open_workbooks()
        if opened:
            note(f"STOPPED before {number:>2} {step}: these files are open in Excel (or another program); save and close them:\n  "
                 + "\n  ".join(opened))
            note(f"Then: python run_pipeline.py --from {number}")
            return 1
        note(f"START {number:>2} {step}")
        started = time.time()
        with open(log, "w", encoding="utf-8") as handle:
            for part in [p for p in (*BEFORE.get(step, []), [step], AFTER.get(step)) if p]:
                result = subprocess.run(command(*part), cwd=ROOT, stdout=handle, stderr=subprocess.STDOUT, env=env)
                if result.returncode != 0:
                    break
        minutes = (time.time() - started) / 60
        seen = new_warnings(seen)
        if result.returncode != 0:
            note(f"STOPPED {number:>2} {step} after {minutes:.1f} min. Message of the step (whole log: {log}):")
            note("\n" + stop_message(log) + "\n")
            note(f"When this is solved: python run_pipeline.py --from {number} (unless the message names another step)")
            return 1
        note(f"done  {number:>2} {step} ({minutes:.1f} min)")
    note("ALL DONE" + (f", WITH WARNINGS (shown above; all in {warnings})" if warnings.exists() else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
