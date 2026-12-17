import argparse
import asyncio
import logging
import os
import time
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")

from dotenv import load_dotenv
from google.adk.agents.invocation_context import LlmCallsLimitExceededError
from google.adk.agents.run_config import RunConfig
from google.adk.runners import InMemoryRunner
from google.genai import types
from openai import APIError

from audit_team import report
from audit_team.agents import build_single_agent, build_team
from audit_team.project import python_version, read_pins, updated_requirements
from audit_team.tools import current_plan
from audit_team.trace import Trace

APP = "dependency_audit"
USER = "developer"
MAX_MODEL_CALLS = 80
MAX_REMINDERS = 2


def arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Audit the pinned packages of a Python project with a team of agents")
    parser.add_argument("--project", type=Path, default=Path("sample_project"), help="folder with requirements.txt")
    parser.add_argument("--out", type=Path, default=Path("output"), help="folder for the results")
    parser.add_argument("--single", action="store_true", help="use one agent without a reviewer, only for comparison")
    parser.add_argument("--yes", action="store_true", help="accept the plan without asking")
    args = parser.parse_args()
    if not (args.project / "requirements.txt").is_file():
        parser.error(f"{args.project}/requirements.txt was not found")
    return args


def ask_developer() -> str:
    try:
        return input("Press Enter to accept, write what should change, or q to stop: ").strip()
    except EOFError:
        return "q"


class Audit:
    def __init__(self, project: Path, out: Path, single: bool):
        self.project, self.out, self.single = project, out, single
        self.out.mkdir(parents=True, exist_ok=True)
        (self.out / "requirements.new.txt").unlink(missing_ok=True)
        self.trace = Trace(self.out / "trace.jsonl")
        self.runner = InMemoryRunner(agent=build_single_agent() if single else build_team(), app_name=APP)
        self.models = {"main": os.environ["MODEL"], "reviewer": None if single else os.environ["REVIEWER_MODEL"]}
        self.seconds = 0.0
        self.session_id = ""

    async def start(self):
        pins, skipped = read_pins(self.project)
        if not pins:
            raise SystemExit("requirements.txt has no packages pinned with ==")
        state = {
            "project": str(self.project.resolve()),
            "python": python_version(self.project),
            "pins": pins,
            "skipped": skipped,
            "reviewer": not self.single,
        }
        session = await self.runner.session_service.create_session(app_name=APP, user_id=USER, state=state)
        self.session_id = session.id

    async def state(self) -> dict:
        session = await self.runner.session_service.get_session(
            app_name=APP, user_id=USER, session_id=self.session_id
        )
        return dict(session.state)

    async def send(self, text: str, state_delta: dict | None = None):
        started = time.monotonic()
        async for event in self.runner.run_async(
            user_id=USER,
            session_id=self.session_id,
            new_message=types.Content(role="user", parts=[types.Part(text=text)]),
            state_delta=state_delta,
            run_config=RunConfig(max_llm_calls=MAX_MODEL_CALLS),
        ):
            self.trace.add(event)
        self.seconds += time.monotonic() - started

    async def work(self, text: str):
        review = {"reviews": 0, "approved": False, "review": "The reviewer gave no result.", "report_saved": False}
        await self.send(text, review)
        for _ in range(MAX_REMINDERS):
            if (await self.state()).get("report_saved"):
                return
            await self.send("The report is not saved yet. Continue from where you stopped and finish with save_report.")
        if not (await self.state()).get("report_saved"):
            raise SystemExit("The agents stopped before the report was ready. Run the audit again.")

    async def result(self, accepted: bool) -> dict:
        stats = {"seconds": round(self.seconds), **self.trace.stats}
        data = report.result(await self.state(), self.project.as_posix(), self.models, stats, accepted)
        report.save(data, self.out)
        return data


async def main():
    args = arguments()
    audit = Audit(args.project, args.out, args.single)
    await audit.start()
    await audit.work("Audit the pinned packages of this project and make an upgrade plan.")
    while True:
        data = await audit.result(accepted=False)
        print(f"\n{data['summary']}\n\n{report.plan_table(data)}\n")
        checked = data["approved_by_reviewer"] or args.single
        if not checked:
            print(f"The reviewer did not approve this plan: {data['review_notes']}\n")
        if args.yes:
            answer = "" if checked else "q"
        else:
            answer = ask_developer()
        if answer.lower() == "q":
            print(f"The plan was not accepted. The report is in {args.out}/report.md")
            break
        if not answer:
            await audit.result(accepted=True)
            decisions = current_plan(await audit.state())
            new = updated_requirements(args.project, decisions)
            (args.out / "requirements.new.txt").write_text(new, encoding="utf-8")
            print(f"Accepted. See {args.out}/report.md and {args.out}/requirements.new.txt")
            break
        await audit.work(
            f"The developer read the plan and wants a change: {answer}\n"
            "Update the decisions, check the plan again like before and save the report again. "
            "If a tool refuses the change, keep the safe version and explain why in the summary."
        )
    audit.trace.close()


if __name__ == "__main__":
    logging.disable(logging.ERROR)
    load_dotenv()
    try:
        asyncio.run(main())
    except APIError as error:
        raise SystemExit(f"\nThe model call failed: {error}\nCheck the VPN, the key and the model names in .env.")
    except LlmCallsLimitExceededError:
        raise SystemExit(f"\nStopped because the limit of {MAX_MODEL_CALLS} model calls was reached.")
