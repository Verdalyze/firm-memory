"""Locked-down headless Claude (the user's own subscription) plus reply parsing."""
import json
import re
import subprocess
import time
from pathlib import Path


def lockdown_cmd(prompt: str, model: str, tools: str = "Read") -> list[str]:
    # Inputs are third-party content: only the Read tool (or none), no MCP servers, none of the user's settings or hooks.
    return ["claude", "-p", prompt, "--model", model, "--tools", tools,
            *(["--allowedTools", tools] if tools else []),
            "--strict-mcp-config", "--setting-sources", "", "--output-format", "json"]


def ask(prompt: str, cwd: Path, model: str, timeout: int = 300, tools: str = "Read") -> str:
    """Run the prompt in `cwd`; return the `result` text (raw stdout+stderr if the CLI did not emit JSON)."""
    for attempt in range(4):  # the claude binary can vanish for seconds while it auto-updates
        try:
            r = subprocess.run(lockdown_cmd(prompt, model, tools), cwd=cwd, capture_output=True, text=True,
                               timeout=timeout)
            break
        except OSError:  # FileNotFoundError, ENOEXEC, ETXTBSY mid-update
            if attempt == 3:
                raise
            time.sleep(15)
    return json.loads(r.stdout).get("result", "") if r.stdout.strip().startswith("{") else r.stdout + r.stderr


def extract_json(text: str) -> dict:
    """First `{` to last `}` parsed as JSON; ValueError if absent or invalid."""
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise ValueError("no JSON object in reply")
    try:
        return json.loads(text[start:end + 1])
    except json.JSONDecodeError as e:
        raise ValueError(f"invalid JSON: {e}") from e


def extract_html(text: str) -> str:
    """From the first <!DOCTYPE or <html to the last </html>, case-insensitive; ValueError if absent."""
    start = re.search(r"<!doctype|<html", text, re.I)
    end = text.lower().rfind("</html>")
    if not start or end < start.start():
        raise ValueError("no HTML document in reply")
    return text[start.start():end + len("</html>")]
