"""Command line for opus-5-6-lint."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .checks import check_request, check_settings, check_source, is_claude_settings, load_rules, requests_in

USER_SETTINGS = Path.home() / ".claude" / "settings.json"

SOURCE_SUFFIXES = {".py", ".ts", ".tsx", ".js", ".mjs", ".cjs"}


def _files(paths: list[str]) -> list[Path]:
    out = []
    for raw in paths:
        path = Path(raw)
        if path.is_dir():
            out.extend(
                p
                for p in sorted(path.rglob("*"))
                if p.is_file()
                and p.suffix in SOURCE_SUFFIXES | {".json", ".jsonl"}
                and not any(part in {"node_modules", ".git", ".venv", "venv"} for part in p.parts)
            )
        else:
            out.append(path)
    return out


def _is_user_settings(path: Path) -> bool:
    try:
        return path.resolve() == USER_SETTINGS.resolve()
    except OSError:
        return False


def lint_file(path: Path, force: bool = False, user_settings: bool = False) -> list:
    text = path.read_text(encoding="utf-8", errors="replace")
    if path.suffix == ".jsonl":
        findings = []
        for number, line in enumerate(text.splitlines(), start=1):
            if line.strip():
                for where, body in requests_in(json.loads(line)):
                    findings += check_request(body, f"{path}:{number}:{where}", force)
        return findings
    if path.suffix == ".json":
        try:
            document = json.loads(text)
        except json.JSONDecodeError:
            return []
        if is_claude_settings(path.name, document):
            user_file = path.name == "settings.json" and (user_settings or _is_user_settings(path))
            return check_settings(document, f"{path}:", user_file)
        findings = []
        for where, body in requests_in(document):
            findings += check_request(body, f"{path}:{where}", force)
        return findings
    return check_source(text, str(path))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="opus-5-6-lint",
        description="Find Claude Opus 5.6 request settings that return a 400 or quietly cost you.",
    )
    parser.add_argument(
        "paths",
        nargs="*",
        help="JSON request bodies, batch files, Claude Code settings files, or source folders",
    )
    parser.add_argument("--format", choices=["text", "json"], default="text")
    parser.add_argument("--strict", action="store_true", help="also fail on warnings")
    parser.add_argument("--force", action="store_true", help="check JSON bodies for any model")
    parser.add_argument(
        "--user-settings",
        action="store_true",
        help="treat settings.json files as your user settings (~/.claude/settings.json)",
    )
    parser.add_argument("--ignore", default="", help="comma-separated rule codes to skip")
    parser.add_argument("--rules", action="store_true", help="list the rules and their sources")
    args = parser.parse_args(argv)

    if args.rules:
        for rule in load_rules().values():
            print(f"{rule['code']} {rule['severity']:<7} {rule['name']}: {rule['message']}")
            print(f"{'':15}{rule['source']}")
        return 0
    if not args.paths:
        parser.error("give at least one path, or --rules")

    missing = [raw for raw in args.paths if not Path(raw).exists()]
    if missing:
        for raw in missing:
            print(f"✗ {raw}: no such file or folder", file=sys.stderr)
        return 2

    ignored = {c.strip() for c in args.ignore.split(",") if c.strip()}
    findings = [
        f
        for p in _files(args.paths)
        for f in lint_file(p, args.force, args.user_settings)
        if f.code not in ignored
    ]
    if args.format == "json":
        print(json.dumps([f.as_dict() for f in findings], indent=2, ensure_ascii=False))
    else:
        for f in findings:
            mark = "✗" if f.severity == "error" else "⚠"
            print(f"{mark} {f.location}  {f.code} {f.name}")
            print(f"    {f.message}")
            print(f"    {f.source}")
        errors = sum(f.severity == "error" for f in findings)
        warnings = len(findings) - errors
        print(f"{'✓' if not findings else '•'} {errors} error(s), {warnings} warning(s)")
    errors = any(f.severity == "error" for f in findings)
    return 1 if errors or (args.strict and findings) else 0
