import argparse
import subprocess
import sys
from pathlib import Path

from evaluate import table

PROJECTS = ["sample_project", "sample_project_2"]
SYSTEMS = ["team", "single"]


def main():
    parser = argparse.ArgumentParser(description="Run the team and the single agent many times and compare them")
    parser.add_argument("--runs", type=int, default=5, help="runs for every system and project")
    parser.add_argument("--out", type=Path, default=Path("runs"), help="folder for all results")
    args = parser.parse_args()
    planned = [
        (system, project, args.out / f"{system}_{project}_run{number}")
        for number in range(1, args.runs + 1)
        for project in PROJECTS
        for system in SYSTEMS
    ]
    failed = []
    for index, (system, project, out) in enumerate(planned, 1):
        if (out / "result.json").is_file():
            print(f"[{index}/{len(planned)}] {out.name} is already done")
            continue
        print(f"[{index}/{len(planned)}] {out.name}", flush=True)
        out.mkdir(parents=True, exist_ok=True)
        command = [sys.executable, "audit.py", "--yes", "--project", project, "--out", str(out)]
        with (out / "console.log").open("w", encoding="utf-8") as log:
            code = subprocess.call(command + (["--single"] if system == "single" else []), stdout=log, stderr=log)
        if code:
            failed.append(out.name)
            print(f"    failed, see {out}/console.log")
    print()
    table(sorted(out for out in args.out.iterdir() if (out / "result.json").is_file()))
    if failed:
        print(f"\nThese runs failed: {', '.join(failed)}. Run benchmark.py again to repeat only them.")


if __name__ == "__main__":
    main()
