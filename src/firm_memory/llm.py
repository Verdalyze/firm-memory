"""Locked-down headless Claude (the user's own subscription) plus reply parsing."""
import json
import re
import subprocess
import time
from pathlib import Path


class ModelCallError(RuntimeError):
    """The model service failed, rather than returning a bad candidate."""


def lockdown_cmd(prompt: str, model: str, tools: str = "Read") -> list[str]:
    # Inputs are third-party content: only the Read tool (or none), no MCP servers, none of the user's settings or hooks.
    return ["claude", "-p", prompt, "--model", model, "--tools", tools,
            *(["--allowedTools", tools] if tools else []),
            "--strict-mcp-config", "--setting-sources", "", "--output-format", "json"]


def ask(prompt: str, cwd: Path, model: str, timeout: int = 300, tools: str = "Read", usage: list | None = None) -> str:
    """Run the prompt in `cwd`; return the `result` text (raw stdout+stderr if the CLI did not emit JSON).
    usage (opt-in): gets one dict per call (model, token counts, cost in USD as the CLI reports them)."""
    for attempt in range(4):  # the claude binary can vanish for seconds while it auto-updates
        try:
            r = subprocess.run(lockdown_cmd(prompt, model, tools), cwd=cwd, capture_output=True, text=True,
                               timeout=timeout)
            break
        except OSError:  # FileNotFoundError, ENOEXEC, ETXTBSY mid-update
            if attempt == 3:
                raise
            time.sleep(15)
    if getattr(r, "returncode", 0):
        raise ModelCallError("Claude process failed; check login, service availability and usage limits")
    data = json.loads(r.stdout) if r.stdout.strip().startswith("{") else None
    if data and (data.get("is_error") or str(data.get("subtype", "")).startswith("error")):
        raise ModelCallError("Claude reported an error; check login, service availability and usage limits")
    used = list((data or {}).get("modelUsage") or {})
    if model.startswith("claude-") and model not in used:  # a pinned id must be the model that answered
        raise ModelCallError(f"asked for {model} but {used or 'no model'} answered; aliases may have moved")
    if usage is not None and data:
        u = data.get("usage") or {}
        usage.append({"model": model, **{k: u.get(k, 0) for k in ("input_tokens", "output_tokens",
                      "cache_read_input_tokens", "cache_creation_input_tokens")}, "cost_usd": data.get("total_cost_usd", 0)})
    result = data.get("result", "") if data is not None else r.stdout + r.stderr
    if result.strip().lower().startswith(("you've hit your", "you have hit your")):
        raise ModelCallError("Claude usage limit reached; resume after the limit resets")
    return result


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
    """The last complete document (<!DOCTYPE or <html … </html>), case-insensitive; ValueError if absent.
    A reply that writes the page twice, with chat between the copies, yields only the final copy."""
    low = text.lower()
    end = low.rfind("</html>")
    prev = low.rfind("</html>", 0, max(end, 0))
    after = prev + len("</html>") if prev >= 0 else 0
    start = re.search(r"<!doctype|<html", text[after:max(end, 0)], re.I)
    if end < 0 or not start:
        raise ValueError("no HTML document in reply")
    return text[after + start.start():end + len("</html>")]
