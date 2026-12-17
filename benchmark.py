import argparse
import subprocess
import sys
from pathlib import Path

from evaluate import table

PROJECTS = ["sample_project", "sample_project_2"]
SYSTEMS = ["team", "single"]


def run(system: str, project: str, out: Path) -> bool:
    out.mkdir(parents=True, exist_ok=True)
    command = [sys.executable, "audit.py", "--yes", "--project", project, "--out", str(out)]
    if system == "single":
        command.append("--single")
    with (out / "console.log").open("w", encoding="utf-8") as log:
        subprocess.call(command, stdout=log, stderr=log)
    return (out / "result.json").is_file()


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
    repeated, failed = [], []
    for index, (system, project, out) in enumerate(planned, 1):
        if (out / "result.json").is_file():
            print(f"[{index}/{len(planned)}] {out.name} is already done")
            continue
        print(f"[{index}/{len(planned)}] {out.name}", flush=True)
        if run(system, project, out):
            continue
        last = (out / "console.log").read_text(encoding="utf-8").strip().splitlines()[-2:]
        print(f"    stopped with: {' '.join(last)[:300]}\n    trying once more", flush=True)
        repeated.append(out.name)
        if not run(system, project, out):
            failed.append(out.name)
            print(f"    failed again, see {out}/console.log")
    print()
    table(sorted(out for out in args.out.iterdir() if (out / "result.json").is_file()))
    if repeated:
        print(f"\nThese runs needed a second try: {', '.join(repeated)}")
    if failed:
        print(f"These runs failed twice: {', '.join(failed)}. Run benchmark.py again to repeat only them.")


if __name__ == "__main__":
    main()
