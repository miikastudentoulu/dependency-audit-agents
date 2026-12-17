import os
import time

import litellm
from dotenv import load_dotenv

from audit_team.pypi import package_info
from audit_team.source import package_source

litellm.suppress_debug_info = True

ADD_TOOL = {
    "type": "function",
    "function": {
        "name": "add",
        "description": "Adds two whole numbers.",
        "parameters": {
            "type": "object",
            "properties": {"a": {"type": "integer"}, "b": {"type": "integer"}},
            "required": ["a", "b"],
        },
    },
}


def ask(model: str, messages: list):
    response = litellm.completion(
        model=f"openai/{model}",
        api_base=os.environ["API_BASE"],
        api_key=os.environ["API_KEY"],
        messages=messages,
        tools=[ADD_TOOL],
        timeout=120,
    )
    return response.choices[0].message


def check_model(variable: str) -> bool:
    model, started = os.environ[variable], time.monotonic()
    messages = [{"role": "user", "content": "Use the add tool to add 1234 and 4321. Then tell me the sum."}]
    try:
        first = ask(model, messages)
        if not first.tool_calls:
            print(f"{variable} {model}: FAILED, the model did not call the tool")
            return False
        call = first.tool_calls[0]
        messages += [first.model_dump(exclude_none=True), {"role": "tool", "tool_call_id": call.id, "content": "5555"}]
        answer = ask(model, messages).content or ""
    except Exception as error:
        print(f"{variable} {model}: FAILED, {str(error)[:300]}")
        return False
    print(f"{variable} {model}: OK, answered '{answer.strip()[:60]}' in {time.monotonic() - started:.0f} s")
    return True


def main():
    load_dotenv()
    missing = [name for name in ("API_BASE", "API_KEY", "MODEL", "REVIEWER_MODEL") if not os.getenv(name)]
    if missing:
        raise SystemExit(f"Fill in {', '.join(missing)} in the .env file")
    newest = package_info("flask")["info"]["version"]
    print(f"PyPI: OK, read the source of flask {newest} with {len(package_source('flask', newest).trees)} modules")
    team, reviewer = check_model("MODEL"), check_model("REVIEWER_MODEL")
    if team and not reviewer:
        print("Set REVIEWER_MODEL to the same value as MODEL in .env and try again.")
    elif not team:
        print("Check the VPN, the key and the model name in .env.")
    else:
        print("Everything works, run python audit.py")


if __name__ == "__main__":
    main()
