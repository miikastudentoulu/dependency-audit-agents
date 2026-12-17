import json
import textwrap
import time
from pathlib import Path


def preview(content, length: int = 160) -> str:
    if not isinstance(content, str):
        content = json.dumps(content, ensure_ascii=False)
    return textwrap.shorten(content, length, placeholder=" ...")


class Trace:
    def __init__(self, target: Path):
        self.file = target.open("w", encoding="utf-8")
        self.started = time.monotonic()
        self.stats = {"model_calls": 0, "tool_calls": 0, "tool_errors": 0, "tokens_in": 0, "tokens_out": 0}

    def _write(self, agent: str, kind: str, name: str, content):
        seconds = round(time.monotonic() - self.started, 1)
        row = {"seconds": seconds, "agent": agent, "type": kind, "name": name, "content": content}
        self.file.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")
        self.file.flush()

    def add(self, event):
        usage = event.usage_metadata
        if usage:
            self.stats["model_calls"] += 1
            self.stats["tokens_in"] += usage.prompt_token_count or 0
            self.stats["tokens_out"] += usage.candidates_token_count or 0
        for part in (event.content.parts if event.content else None) or []:
            if part.function_call:
                call = part.function_call
                self.stats["tool_calls"] += 1
                self._write(event.author, "call", call.name, call.args)
                print(f"{event.author:>17} -> {call.name} {preview(call.args or {})}", flush=True)
            elif part.function_response:
                answer = part.function_response
                error = (answer.response or {}).get("error")
                self._write(event.author, "result", answer.name, answer.response)
                if error:
                    self.stats["tool_errors"] += 1
                    details = preview(answer.response.get("problems") or "", 200)
                    print(f"{event.author:>17} <- {answer.name} refused: {preview(error)} {details}".rstrip(), flush=True)
            elif part.text and part.text.strip() and not part.thought:
                self._write(event.author, "text", "", part.text)
                print(f"{event.author:>17} says: {preview(part.text, 400)}", flush=True)

    def close(self) -> dict:
        self.file.close()
        return self.stats
