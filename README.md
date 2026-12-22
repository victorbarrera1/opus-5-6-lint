# opus-5-6-lint

![Rules](https://img.shields.io/badge/rules-24-blue)
![Dependencies](https://img.shields.io/badge/dependencies-0-brightgreen)
![License](https://img.shields.io/badge/license-MIT-green)

**Catch the Claude Opus 5.6 request settings that return a 400, or quietly cost you, before you send them.**

![opus-5-6-lint demo](docs/demo.gif)

Claude Opus 5.6 rejects settings that worked on earlier models: a thinking budget, forced
`tool_choice`, `temperature`, assistant prefill, `nullable` in a strict schema. Other settings
don't fail but cost you, like leaving `effort` at its default or giving compaction too little
`max_tokens`. `opus-5-6-lint` checks request bodies, Message Batches files, the Python or
TypeScript code that builds them, and your Claude Code settings. Every rule links to the Anthropic page it comes from.

## Install

```bash
pip install git+https://github.com/victorbarrera1/opus-5-6-lint
```

Python 3.10 or later, no dependencies.

## Use

```bash
opus-5-6-lint request.json                 # one request body
opus-5-6-lint batch.jsonl                  # a Message Batches file
opus-5-6-lint src/                         # .py .ts .js .json files in a folder
opus-5-6-lint src/ --format json --strict  # machine-readable; warnings fail too
opus-5-6-lint ~/.claude/settings.json      # Claude Code: is Opus 5.6 still on medium?
opus-5-6-lint --rules                      # every rule with its source
```

It exits with 1 when it finds an error (or a warning with `--strict`), so it fits in a pre-commit
hook or a CI step. JSON bodies for other models are skipped unless you pass `--force`, and source
files are checked only when they mention `claude-opus-5-6`. Add `# opus56lint: ignore` to a line
to skip it.

### Claude Code switched to Opus 5.6 and feels worse?

Claude Code saves an effort level for each model, and in `~/.claude/settings.json` it ignores a
top-level `effortLevel` for Opus 5.5 and newer. So a level you raised on Opus 5.5 doesn't follow
you to Opus 5.6, which starts at its default `medium` ([source](https://code.claude.com/docs/en/model-config#adjust-effort-level)).
Point the linter at your settings file:

```text
$ opus-5-6-lint ~/.claude/settings.json
⚠ ~/.claude/settings.json:effortLevel  O56023 user-settings-effort-ignored
⚠ ~/.claude/settings.json:modelSettings  O56024 effort-saved-for-other-model
```

Then run `/effort` while you're on Opus 5.6. Files named `settings.json` or `settings.local.json`
that have an `effortLevel` or `modelSettings` key are read as Claude Code settings. A top-level
`effortLevel` still applies in project and local settings, so O56023 fires only for your user file
(or any `settings.json` with `--user-settings`).

In Python:

```python
from opus56lint import check_request

for finding in check_request(body):
    print(finding.code, finding.message, finding.source)
```

## Rules

| Code | Severity | Name | What it catches | Source |
| ---- | -------- | ---- | --------------- | ------ |
| O56001 | error | `thinking-disabled` | `thinking` type `disabled` returns a 400 at every effort level. Omit `thinking` and lower the effort instead. | [F09](https://platform.claude.com/docs/en/build-with-claude/effort#recommended-effort-levels) |
| O56002 | error | `thinking-budget` | Thinking budgets and thinking types other than `adaptive` return a 400. Omit `thinking` or set it to `adaptive`. | [F10](https://platform.claude.com/docs/en/models/opus-5-6/migration-guide#request-requirements) |
| O56003 | error | `forced-tool-choice` | `tool_choice` `any` or `tool` returns a 400. Use `auto` and ask for the tool in the prompt. | [F14](https://platform.claude.com/docs/en/models/opus-5-6/migration-guide#request-requirements) |
| O56004 | error | `sampling-parameter` | `temperature`, `top_p` and `top_k` must be left out. | [F15](https://platform.claude.com/docs/en/models/opus-5-6/migration-guide#request-requirements) |
| O56005 | error | `assistant-prefill` | `messages` ends with an assistant turn (prefill), which is rejected. | [F16](https://platform.claude.com/docs/en/models/opus-5-6/migration-guide#request-requirements) |
| O56006 | error | `old-computer-tool` | Use the `computer_toolset_20260801` toolset instead of an earlier computer use tool. | [F17](https://platform.claude.com/docs/en/models/opus-5-6/migration-guide#request-requirements) |
| O56007 | error | `nonstandard-schema-keyword` | `nullable` is not JSON Schema and returns a 400. Use `anyOf` with `{"type": "null"}`. | [F25](https://platform.claude.com/docs/en/models/opus-5-6/migration-guide#schema-keywords) |
| O56008 | warning | `mcp-server-name` | MCP server names other than short ASCII letters, digits, hyphens and underscores can return a 400. Test it or rename it. | [F27](https://platform.claude.com/docs/en/models/opus-5-6/whats-new-opus-5-6#mcp-server-names) |
| O56009 | warning | `fast-mode` | Fast mode for this model is listed only on Claude Models on Google Cloud; elsewhere `speed: "fast"` can return an error. | [F28](https://platform.claude.com/docs/en/build-with-claude/fast-mode) |
| O56010 | error | `max-tokens-too-high` | `max_tokens` is above the 128K output limit. | [F02](https://platform.claude.com/docs/en/models/opus-5-6/overview) |
| O56011 | warning | `batch-300k-beta` | The `output-300k-2026-03-24` beta has no effect on this model. | [F29](https://platform.claude.com/docs/en/models/opus-5-6/whats-new-opus-5-6#extended-batch-output) |
| O56012 | warning | `effort-not-set` | `output_config.effort` is not set, so the request runs at the default `medium`. Set it explicitly. | [F07](https://platform.claude.com/docs/en/build-with-claude/effort#recommended-effort-levels) |
| O56013 | warning | `compaction-max-tokens` | With compaction, `max_tokens` below 16,000 can leave the summary cut off or missing (64,000 at `xhigh` or `max`). | [F35](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-6#compaction-summaries) |
| O56014 | error | `dated-model-id` | The model ID is `claude-opus-5-6`, with no date suffix. | [F01](https://platform.claude.com/docs/en/models/opus-5-6/overview) |
| O56015 | error | `output-format` | `output_format` is deprecated. Move it to `output_config.format`. | [F89](https://platform.claude.com/docs/en/models/opus-5-6/migration-guide) |
| O56016 | warning | `small-max-tokens-high-effort` | At `xhigh` or `max` effort, start `max_tokens` at 64,000 (128,000 for agentic coding). | [F11](https://platform.claude.com/docs/en/build-with-claude/effort#recommended-effort-levels) |
| O56017 | error | `invalid-effort` | Effort must be `low`, `medium`, `high`, `xhigh` or `max`; `adaptive` is a thinking mode. | [F90](https://platform.claude.com/docs/en/build-with-claude/effort#effort-with-thinking) |
| O56018 | error | `task-budget-too-small` | `task_budget.total` must be at least 20,000 tokens. | [F67](https://platform.claude.com/docs/en/build-with-claude/task-budgets) |
| O56019 | error | `cache-ttl-order` | A 1-hour `cache_control` entry must come before any 5-minute entry. | [F80](https://platform.claude.com/docs/en/build-with-claude/prompt-caching#1-hour-cache-duration) |
| O56020 | error | `too-many-breakpoints` | A request can define up to 4 cache breakpoints. | [F61](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) |
| O56021 | warning | `split-tool-results` | Return every `tool_result` for a turn in the next user message; splitting them teaches the model to avoid parallel calls. | [F66](https://platform.claude.com/docs/en/agents-and-tools/tool-use/parallel-tool-use#troubleshooting) |
| O56022 | warning | `text-before-tool-result` | Put every `tool_result` before any text in the user message. | [F65](https://platform.claude.com/docs/en/agents-and-tools/tool-use/parallel-tool-use) |
| O56023 | warning | `user-settings-effort-ignored` | A top-level `effortLevel` in `~/.claude/settings.json`, which Claude Code ignores for Opus 5.5 and newer. | [F105](https://code.claude.com/docs/en/settings-reference#effortlevel) |
| O56024 | warning | `effort-saved-for-other-model` | An effort level saved under `modelSettings` for another Opus model but not for `claude-opus-5-6`, which then starts at `medium`. | [F106](https://code.claude.com/docs/en/model-config#adjust-effort-level) |

JSON bodies get every rule. Source files get line-based checks for the rules that can be seen in
one line (O56001–O56004, O56006, O56007, O56009, O56011, O56014, O56015), so they can miss a
setting built across several lines. They can also flag a value in a comment or in a call to a
different model in the same file.

## Related

- [opus-5-6-field-guide](https://github.com/victorbarrera1/opus-5-6-field-guide): why each rule exists, with the rest of the advice.

## Disclaimer and license

Unofficial; not affiliated with Anthropic. When the docs change, they win: open an issue with the
page. [MIT](LICENSE).
