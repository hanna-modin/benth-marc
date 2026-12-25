"""Help for steps that stop for a curator's decision (2026-12-17, user: as automatic as possible).

A step that finds something new first adds the new rows to its manual file by itself, then stops and says what to do.
run_review(script): runs the script that adds the rows (it keeps all decisions already made).
stop(...): the message, in the same form everywhere; run_pipeline.py shows it on screen.
warn(...): a message that does not stop the run (e.g. flag comments that disappeared, step 23); run_pipeline.py shows it too.
"""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def run_review(script, *args):
    result = subprocess.run([sys.executable, str(ROOT / script), *map(str, args)], cwd=ROOT, capture_output=True, text=True,
                            encoding="utf-8", errors="replace", env={**__import__("os").environ, "PYTHONUTF8": "1"})
    print(result.stdout)
    if result.returncode:
        if "PermissionError" in result.stderr or "is open" in result.stderr:
            raise RuntimeError(f"The new rows could not be written: the manual file is open in Excel. Close it and run the step again. "
                               f"({script}: {result.stderr.strip().splitlines()[-1]})")
        raise RuntimeError(f"{script} failed:\n{result.stderr[-3000:]}")


def message(what, file, how, step, more=""):
    return (f"{what}\nWHAT TO DO:\n  1. Open {file} (the new rows have been added).\n  2. {how}\n"
            f"  3. Save and close the file, then run: python run_pipeline.py --from {step}" + (f"\n{more}" if more else ""))


def stop(what, file, how, step, more=""):
    raise ValueError(message(what, file, how, step, more))


# run_pipeline.py sets this to a file in the run's log folder and shows what a step wrote there (since 2026-12-25)
WARNINGS_ENV = "BENTH_MARC_WARNINGS"


def warn(what, file, how, step, more=""):
    """Something to look at that does not stop the run: printed, and shown on screen by run_pipeline.py after the step and
    at the end of the run."""
    text = f"WARNING (step {step}): {what}\n  Look at {file}.\n  {how}" + (f"\n{more}" if more else "")
    print(text)
    path = os.environ.get(WARNINGS_ENV)
    if path:
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(text + "\n\n")
