"""Checks for Messages API request bodies and for source code that builds them."""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from functools import lru_cache
from importlib import resources
from typing import Any

MODEL = "claude-opus-5-6"
EFFORTS = {"low", "medium", "high", "xhigh", "max"}
MAX_OUTPUT = 128_000
MCP_NAME = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
DATED_ID = re.compile(r"claude-opus-5-6-\d{6,8}")


@dataclass(frozen=True)
class Finding:
    code: str
    severity: str
    name: str
    message: str
    source: str
    location: str

    def as_dict(self) -> dict:
        return asdict(self)


@lru_cache(maxsize=1)
def load_rules() -> dict[str, dict]:
    raw = json.loads(resources.files("opus56lint").joinpath("rules.json").read_text("utf-8"))
    return {rule["code"]: rule for rule in raw}


def _finding(code: str, location: str, detail: str = "") -> Finding:
    rule = load_rules()[code]
    message = rule["message"] + (f" ({detail})" if detail else "")
    return Finding(code, rule["severity"], rule["name"], message, rule["source"], location)


def _targets_model(body: dict) -> bool:
    model = str(body.get("model", ""))
    return model.endswith(MODEL) or bool(DATED_ID.search(model))


def _walk_schema(schema: Any, path: str):
    """Yield (path, key) for every `nullable` key in a JSON schema."""
    if isinstance(schema, dict):
        for key, value in schema.items():
            if key == "nullable":
                yield path, key
            yield from _walk_schema(value, f"{path}.{key}")
    elif isinstance(schema, list):
        for i, value in enumerate(schema):
            yield from _walk_schema(value, f"{path}[{i}]")


def _cache_controls(body: dict):
    """Yield (location, cache_control) in prompt order: tools, system, messages."""
    for i, tool in enumerate(body.get("tools") or []):
        if isinstance(tool, dict) and isinstance(tool.get("cache_control"), dict):
            yield f"tools[{i}]", tool["cache_control"]
    system = body.get("system")
    if isinstance(system, list):
        for i, block in enumerate(system):
            if isinstance(block, dict) and isinstance(block.get("cache_control"), dict):
                yield f"system[{i}]", block["cache_control"]
    for m, message in enumerate(body.get("messages") or []):
        content = message.get("content") if isinstance(message, dict) else None
        if isinstance(content, list):
            for b, block in enumerate(content):
                if isinstance(block, dict) and isinstance(block.get("cache_control"), dict):
                    yield f"messages[{m}].content[{b}]", block["cache_control"]


def _check_tool_results(messages: list, where: str) -> list[Finding]:
    found = []
    for i, message in enumerate(messages[:-1]):
        if not isinstance(message, dict) or message.get("role") != "assistant":
            continue
        content = message.get("content")
        calls = [b.get("id") for b in content or [] if isinstance(b, dict) and b.get("type") == "tool_use"]
        if not calls:
            continue
        reply = messages[i + 1]
        blocks = reply.get("content") if isinstance(reply, dict) else None
        blocks = blocks if isinstance(blocks, list) else []
        answered = {
            b.get("tool_use_id") for b in blocks if isinstance(b, dict) and b.get("type") == "tool_result"
        }
        if len(calls) > 1 and not set(calls) <= answered:
            missing = len(set(calls) - answered)
            found.append(
                _finding("O56021", f"{where}messages[{i + 1}]", f"{missing} result(s) not in this message")
            )
        seen_text = False
        for b, block in enumerate(blocks):
            if not isinstance(block, dict):
                continue
            if block.get("type") == "text":
                seen_text = True
            elif block.get("type") == "tool_result" and seen_text:
                found.append(_finding("O56022", f"{where}messages[{i + 1}].content[{b}]"))
                break
    return found


def check_request(body: dict, where: str = "", force: bool = False) -> list[Finding]:
    """Check one Messages API request body. Bodies for other models are skipped unless forced."""
    if not isinstance(body, dict) or not (force or _targets_model(body)):
        return []
    found: list[Finding] = []
    model = str(body.get("model", ""))
    if DATED_ID.search(model):
        found.append(_finding("O56014", f"{where}model", model))

    thinking = body.get("thinking")
    if isinstance(thinking, dict):
        kind = thinking.get("type")
        if kind == "disabled":
            found.append(_finding("O56001", f"{where}thinking.type"))
        elif "budget_tokens" in thinking or kind not in (None, "adaptive"):
            found.append(_finding("O56002", f"{where}thinking", f"type {kind!r}"))

    choice = body.get("tool_choice")
    if isinstance(choice, dict) and choice.get("type") in ("any", "tool"):
        found.append(_finding("O56003", f"{where}tool_choice.type", choice["type"]))

    for param in ("temperature", "top_p", "top_k"):
        if param in body:
            found.append(_finding("O56004", f"{where}{param}"))

    messages = body.get("messages") or []
    if messages and isinstance(messages[-1], dict) and messages[-1].get("role") == "assistant":
        found.append(_finding("O56005", f"{where}messages[{len(messages) - 1}]"))
    found.extend(_check_tool_results(messages, where))

    for i, tool in enumerate(body.get("tools") or []):
        if not isinstance(tool, dict):
            continue
        kind = str(tool.get("type", ""))
        if kind.startswith("computer_") and not kind.startswith("computer_toolset_"):
            found.append(_finding("O56006", f"{where}tools[{i}].type", kind))
        if tool.get("strict"):
            for path, _ in _walk_schema(tool.get("input_schema"), f"tools[{i}].input_schema"):
                found.append(_finding("O56007", f"{where}{path}"))

    output = body.get("output_config") if isinstance(body.get("output_config"), dict) else {}
    fmt = output.get("format") if isinstance(output.get("format"), dict) else {}
    for path, _ in _walk_schema(fmt.get("schema"), "output_config.format.schema"):
        found.append(_finding("O56007", f"{where}{path}"))
    if "output_format" in body:
        found.append(_finding("O56015", f"{where}output_format"))

    effort = output.get("effort")
    if effort is None:
        found.append(_finding("O56012", f"{where}output_config.effort"))
    elif effort not in EFFORTS:
        found.append(_finding("O56017", f"{where}output_config.effort", repr(effort)))

    budget = output.get("task_budget")
    if isinstance(budget, dict) and isinstance(budget.get("total"), int) and budget["total"] < 20_000:
        found.append(_finding("O56018", f"{where}output_config.task_budget.total", str(budget["total"])))

    max_tokens = body.get("max_tokens")
    if isinstance(max_tokens, int):
        if max_tokens > MAX_OUTPUT:
            found.append(_finding("O56010", f"{where}max_tokens", f"{max_tokens:,}"))
        if effort in ("xhigh", "max") and max_tokens < 64_000:
            found.append(_finding("O56016", f"{where}max_tokens", f"{max_tokens:,} at {effort}"))
        if _uses_compaction(body):
            floor = 64_000 if effort in ("xhigh", "max") else 16_000
            if max_tokens < floor:
                found.append(_finding("O56013", f"{where}max_tokens", f"{max_tokens:,} < {floor:,}"))

    if body.get("speed") == "fast":
        found.append(_finding("O56009", f"{where}speed"))
    if "output-300k-2026-03-24" in _betas(body):
        found.append(_finding("O56011", f"{where}betas"))

    for i, server in enumerate(body.get("mcp_servers") or []):
        name = server.get("name") if isinstance(server, dict) else None
        if isinstance(name, str) and not MCP_NAME.match(name):
            found.append(_finding("O56008", f"{where}mcp_servers[{i}].name", name))

    controls = list(_cache_controls(body))
    if isinstance(body.get("cache_control"), dict):
        controls.append(("cache_control", body["cache_control"]))
    if len(controls) > 4:
        found.append(_finding("O56020", f"{where}cache_control", f"{len(controls)} breakpoints"))
    seen_short = False
    for location, control in controls:
        ttl = control.get("ttl", "5m")
        if ttl == "5m":
            seen_short = True
        elif ttl == "1h" and seen_short:
            found.append(_finding("O56019", f"{where}{location}"))
            break
    return found


def _betas(body: dict) -> list[str]:
    betas = body.get("betas") or body.get("anthropic-beta") or []
    if isinstance(betas, str):
        betas = [b.strip() for b in betas.split(",")]
    return [str(b) for b in betas]


def _uses_compaction(body: dict) -> bool:
    if "compaction" in body:
        return True
    edits = (body.get("context_management") or {}).get("edits") or []
    return any(isinstance(e, dict) and str(e.get("type", "")).startswith("compact") for e in edits)


def requests_in(document: Any) -> list[tuple[str, dict]]:
    """Find request bodies in a JSON document: a body, a list, or a Message Batches file."""
    if isinstance(document, dict) and "requests" in document:
        document = document["requests"]
    if isinstance(document, dict):
        document = [document]
    found = []
    for i, item in enumerate(document if isinstance(document, list) else []):
        if isinstance(item, dict) and isinstance(item.get("params"), dict):
            found.append((f"[{item.get('custom_id', i)}].params.", item["params"]))
        elif isinstance(item, dict):
            found.append((f"[{i}]." if len(document) > 1 else "", item))
    return found


SOURCE_PATTERNS = [
    ("O56001", re.compile(r"""["']type["']\s*:\s*["']disabled["']""")),
    ("O56002", re.compile(r"""\bbudget_tokens\b|\bbudgetTokens\b|["']between_tools["']""")),
    ("O56003", re.compile(r"""tool_?[cC]hoice\s*[=:]\s*\{\s*["']?type["']?\s*:\s*["'](?:any|tool)["']""")),
    ("O56004", re.compile(r"""(?<![\w.])(?:temperature|top_p|top_k|topP|topK)\s*[=:]\s*[\d.]""")),
    ("O56006", re.compile(r"""computer_2025\d{4}""")),
    ("O56007", re.compile(r"""["']nullable["']\s*:\s*true""")),
    ("O56009", re.compile(r"""speed\s*[=:]\s*["']fast["']""")),
    ("O56011", re.compile(r"""output-300k-2026-03-24""")),
    ("O56014", DATED_ID),
    ("O56015", re.compile(r"""\boutput_format\s*[=:]""")),
]


def check_source(text: str, path: str = "<source>") -> list[Finding]:
    """Line-based heuristics for Python, TypeScript and JavaScript that call the model.

    Files that never mention `claude-opus-5-6` are skipped, because the same settings are
    valid on other models.
    """
    if MODEL not in text:
        return []
    found = []
    for number, line in enumerate(text.splitlines(), start=1):
        if "opus56lint: ignore" in line:
            continue
        for code, pattern in SOURCE_PATTERNS:
            if pattern.search(line):
                found.append(_finding(code, f"{path}:{number}", line.strip()[:80]))
    return found


SETTINGS_NAMES = {"settings.json", "settings.local.json"}
OTHER_OPUS = re.compile(r"^claude-opus-(?!5-6\b)")


def is_claude_settings(name: str, document: Any) -> bool:
    """A Claude Code settings file: the right name and an effort key."""
    return (
        name in SETTINGS_NAMES
        and isinstance(document, dict)
        and ("effortLevel" in document or "modelSettings" in document)
    )


def check_settings(document: dict, where: str = "", user_file: bool = False) -> list[Finding]:
    """Check the effort keys of a Claude Code settings file for Opus 5.6.

    `user_file` marks `~/.claude/settings.json`, where a top-level `effortLevel` no longer
    applies to Opus 5.5 and newer models.
    """
    if not isinstance(document, dict):
        return []
    found: list[Finding] = []
    top_level = document.get("effortLevel")
    if top_level is not None and user_file:
        found.append(_finding("O56023", f"{where}effortLevel", repr(top_level)))
    models = document.get("modelSettings")
    if not isinstance(models, dict) or MODEL in models:
        return found
    if top_level is not None and not user_file:
        return found  # the top-level level applies to Opus 5.6 in this file
    saved = sorted(
        name
        for name, entry in models.items()
        if OTHER_OPUS.match(str(name)) and isinstance(entry, dict) and "effortLevel" in entry
    )
    if saved:
        found.append(_finding("O56024", f"{where}modelSettings", "saved for " + ", ".join(saved)))
    return found
