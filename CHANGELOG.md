# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [0.2.0] - 2026-12-22

### Added

- Claude Code settings files: O56023 flags a top-level `effortLevel` in `~/.claude/settings.json`, which Claude Code ignores for Opus 5.5 and newer, and O56024 flags an effort level saved for another Opus model but not for Opus 5.6. `--user-settings` treats any `settings.json` as the user file.
- An example settings file in `examples/claude-code/`.

### Fixed

- A path that doesn't exist now prints a message and exits with 2 instead of a traceback.

## [0.1.0] - 2026-12-22

### Added

- 22 rules for Messages API request bodies, each linked to the Anthropic page it comes from.
- Line-based checks for Python, TypeScript and JavaScript files that use `claude-opus-5-6`.
- Support for single bodies, lists, Message Batches files and JSONL.
- `--format json`, `--strict`, `--force`, `--ignore` and `--rules`.
- `facts.json`, `SOURCES.md` and `tools/verify_sources.py` to check every source.
- Issue and pull request templates, and a CI workflow that runs only when started by hand.

