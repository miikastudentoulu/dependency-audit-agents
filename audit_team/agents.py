import os

import litellm
from google.adk.agents import LlmAgent
from google.adk.models.lite_llm import LiteLlm
from google.genai import types

from . import prompts, tools

litellm.suppress_debug_info = True


def chat_model(variable: str) -> LiteLlm:
    missing = [name for name in ("API_BASE", "API_KEY", variable) if not os.getenv(name, "").strip()]
    if missing:
        raise SystemExit(f"Fill in {', '.join(missing)} in the .env file")
    return LiteLlm(
        model=f"openai/{os.environ[variable].strip()}",
        api_base=os.environ["API_BASE"].strip(),
        api_key=os.environ["API_KEY"].strip(),
        timeout=240,
        num_retries=2,
    )


def report_tool_error(tool, args, tool_context, error) -> dict:
    return {"error": f"{type(error).__name__}: {error}"}


def limit_reviews(callback_context):
    used = callback_context.state.get("reviews", 0)
    if used >= tools.MAX_REVIEWS:
        text = "No reviews are left. Save the report with the open problems."
        return types.Content(role="model", parts=[types.Part(text=text)])
    callback_context.state["reviews"] = used + 1
    return None


def specialist(name: str, description: str, instruction: str, model, agent_tools: list, **options) -> LlmAgent:
    return LlmAgent(
        name=name,
        mode="single_turn",
        description=description,
        instruction=instruction,
        model=model,
        tools=agent_tools,
        generate_content_config=types.GenerateContentConfig(temperature=0.1),
        on_tool_error_callback=report_tool_error,
        disallow_transfer_to_parent=True,
        disallow_transfer_to_peers=True,
        **options,
    )


def build_team() -> LlmAgent:
    model = chat_model("MODEL")
    team = [
        specialist(
            "security_analyst",
            "Finds known vulnerabilities of package versions and the versions that fix them.",
            prompts.SECURITY,
            model,
            [tools.read_requirements, tools.check_vulnerabilities],
        ),
        specialist(
            "release_analyst",
            "Finds available versions, release dates and the maintenance status of packages.",
            prompts.RELEASE,
            model,
            [tools.read_requirements, tools.list_versions],
        ),
        specialist(
            "code_analyst",
            "Reads the project's code and finds where packages are used, unused packages and code that breaks in newer versions.",
            prompts.CODE,
            model,
            [tools.read_requirements, tools.list_files, tools.read_file, tools.search_code],
        ),
        specialist(
            "reviewer",
            "Checks the saved plan with its own tools and approves it or lists the problems.",
            prompts.REVIEWER,
            chat_model("REVIEWER_MODEL"),
            [
                tools.read_plan,
                tools.check_vulnerabilities,
                tools.list_files,
                tools.read_file,
                tools.search_code,
                tools.submit_review,
            ],
            before_agent_callback=limit_reviews,
        ),
    ]
    return LlmAgent(
        name="lead",
        description="Plans the audit, delegates to the specialists and decides what to do with every package.",
        instruction=prompts.LEAD,
        model=model,
        tools=[tools.read_requirements, tools.set_decision, tools.save_report],
        sub_agents=team,
        generate_content_config=types.GenerateContentConfig(temperature=0.1),
        on_tool_error_callback=report_tool_error,
    )
