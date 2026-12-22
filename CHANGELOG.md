# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [0.1.0] - 2026-12-22

### Added

- 22 rules for Messages API request bodies, each linked to the Anthropic page it comes from.
- Line-based checks for Python, TypeScript and JavaScript files that use `claude-opus-5-6`.
- Support for single bodies, lists, Message Batches files and JSONL.
- `--format json`, `--strict`, `--force`, `--ignore` and `--rules`.
- `facts.json`, `SOURCES.md` and `tools/verify_sources.py` to check every source.
- Issue and pull request templates, and a CI workflow that runs only when started by hand.

