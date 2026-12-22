"""Command line for opus-5-6-lint."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .checks import check_request, check_source, load_rules, requests_in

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


def lint_file(path: Path, force: bool = False) -> list:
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
    parser.add_argument("paths", nargs="*", help="JSON request bodies, batch files, or source folders")
    parser.add_argument("--format", choices=["text", "json"], default="text")
    parser.add_argument("--strict", action="store_true", help="also fail on warnings")
    parser.add_argument("--force", action="store_true", help="check JSON bodies for any model")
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

    ignored = {c.strip() for c in args.ignore.split(",") if c.strip()}
    findings = [f for p in _files(args.paths) for f in lint_file(p, args.force) if f.code not in ignored]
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
