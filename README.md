# Dependency audit team

A team of five agents checks the pinned packages of a Python project and makes an upgrade plan. The lead delegates the work to three analysts, decides what to do with every package and sends the plan to a reviewer. The developer accepts the plan or asks for changes. Built with Google ADK for the final project of AI Engineering (IC00BD87).

![Architecture](architecture.png)

## Setup

Python 3.11 or newer is needed. Lehmus works only in the University of Oulu network or with the VPN.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Write the Lehmus API key to `.env` after `API_KEY=`.

## Run

```bash
python check_setup.py
python audit.py
python evaluate.py
```

- `check_setup.py` checks that PyPI and both models answer.
- `audit.py` runs the agents on `sample_project` and asks you to accept the plan.
- `evaluate.py` checks the result against the known answers of the sample project.

Options of `audit.py`:

- `--project FOLDER` audits another project that has a requirements.txt with versions pinned with ==
- `--out FOLDER` changes the result folder
- `--yes` accepts an approved plan without asking
- `--single` uses one agent instead of the team, only for comparison

## Results

The results are saved in the `output` folder:

- `report.md` is the upgrade plan for the developer
- `requirements.new.txt` is the new requirements file, written only after the plan is accepted
- `result.json` has the decisions and run statistics
- `trace.jsonl` has every message and tool call of the agents

The audited project is never changed. Package source is read from PyPI but nothing is installed or run.

## Benchmark

```bash
python benchmark.py
python evaluate.py runs/*
```

`benchmark.py` runs the team and a single agent five times on both sample projects and compares them. It takes over an hour and continues from where it stopped when it is started again. The results are in the `runs` folder. The folders called first_version are from the version before the agents could read the package source. The folders called second_version are from the version before the check could see settings that are made too late.

## AI use

Claude (Anthropic) was used to design and write the code. The details are in the project report.
