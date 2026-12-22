"""Check that every quote in facts.json still appears on its official page.

Usage:
    python tools/verify_sources.py              # fetch pages from the web
    python tools/verify_sources.py --from DIR   # read saved pages (DIR/<slug>.md)
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OFFICIAL = ("https://platform.claude.com/docs/", "https://code.claude.com/docs/")


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text)


def page_url(url: str) -> str:
    """Markdown version of a docs page, without the #anchor."""
    return url.split("#", 1)[0] + ".md"


def slug(url: str) -> str:
    return page_url(url).split("/docs/en/", 1)[1].replace("/", "_")


def load_facts(path: Path = ROOT / "facts.json") -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))


def check_shape(facts: list[dict]) -> list[str]:
    problems = []
    seen = set()
    for fact in facts:
        fid = fact.get("id", "?")
        if fid in seen:
            problems.append(f"{fid}: duplicate id")
        seen.add(fid)
        for key in ("id", "claim", "url", "quote"):
            if not fact.get(key):
                problems.append(f"{fid}: missing {key}")
        if not str(fact.get("url", "")).startswith(OFFICIAL):
            problems.append(f"{fid}: not an official Anthropic docs URL")
    return problems


def fetch(url: str) -> str:
    request = urllib.request.Request(page_url(url), headers={"User-Agent": "verify-sources"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8")


def verify(facts: list[dict], saved: Path | None = None) -> list[str]:
    problems = check_shape(facts)
    cache: dict[str, str] = {}
    for fact in facts:
        key = page_url(fact["url"])
        if key not in cache:
            try:
                cache[key] = (
                    (saved / slug(fact["url"])).read_text(encoding="utf-8") if saved else fetch(fact["url"])
                )
            except Exception as error:  # noqa: BLE001 - report and continue
                cache[key] = ""
                problems.append(f"{fact['id']}: could not read {key} ({error})")
                continue
        if normalize(fact["quote"]) not in normalize(cache[key]):
            problems.append(f"{fact['id']}: quote not found on {key}")
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--from", dest="saved", type=Path, help="folder with saved pages")
    args = parser.parse_args(argv)
    facts = load_facts()
    problems = verify(facts, args.saved)
    pages = len({page_url(f["url"]) for f in facts})
    for problem in problems:
        print(f"✗ {problem}")
    if problems:
        print(f"{len(problems)} problem(s) in {len(facts)} facts")
        return 1
    print(f"✓ {len(facts)} facts confirmed on {pages} official pages")
    return 0


if __name__ == "__main__":
    sys.exit(main())
