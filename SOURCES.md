# Sources

Every fact below was read on the official page on 22 December 2026. `facts.json` keeps the exact
quote from each page, and `python tools/verify_sources.py` checks that the quote is still there.

| ID | Fact | Page |
| -- | ---- | ---- |
| F01 | The Claude API model ID is `claude-opus-5-6` (no date suffix). | [models/opus-5-6/overview](https://platform.claude.com/docs/en/models/opus-5-6/overview) |
| F02 | Context window is 1M tokens and the maximum output is 128K tokens. | [models/opus-5-6/overview](https://platform.claude.com/docs/en/models/opus-5-6/overview) |
| F07 | The default effort is `medium`. Set it explicitly and test other levels on your own tasks. | [build-with-claude/effort#recommended-effort-levels](https://platform.claude.com/docs/en/build-with-claude/effort#recommended-effort-levels) |
| F09 | `thinking: {"type": "disabled"}` returns a 400 error at every effort level; omit `thinking` instead. | [build-with-claude/effort#recommended-effort-levels](https://platform.claude.com/docs/en/build-with-claude/effort#recommended-effort-levels) |
| F10 | Omit `thinking` or set its type to `adaptive`; budgets and other thinking types are rejected. | [models/opus-5-6/migration-guide#request-requirements](https://platform.claude.com/docs/en/models/opus-5-6/migration-guide#request-requirements) |
| F11 | Set `max_tokens` to 128,000 for agentic coding, and start at 64,000 for other work at `xhigh` or `max`. | [build-with-claude/effort#recommended-effort-levels](https://platform.claude.com/docs/en/build-with-claude/effort#recommended-effort-levels) |
| F14 | Only `tool_choice` types `auto` (the default) and `none` are accepted; forced `any`/`tool` returns a 400. | [models/opus-5-6/migration-guide#request-requirements](https://platform.claude.com/docs/en/models/opus-5-6/migration-guide#request-requirements) |
| F15 | Omit `temperature`, `top_p` and `top_k`. | [models/opus-5-6/migration-guide#request-requirements](https://platform.claude.com/docs/en/models/opus-5-6/migration-guide#request-requirements) |
| F16 | Do not end `messages` with a prefilled assistant turn. | [models/opus-5-6/migration-guide#request-requirements](https://platform.claude.com/docs/en/models/opus-5-6/migration-guide#request-requirements) |
| F17 | Computer use needs the `computer_toolset_20260801` toolset; `computer_20251124` returns a 400, also on Amazon Bedrock. | [models/opus-5-6/migration-guide#request-requirements](https://platform.claude.com/docs/en/models/opus-5-6/migration-guide#request-requirements) |
| F20 | Change the system prompt only in new conversations; mid-conversation, add instructions in a new message. | [build-with-claude/prompt-engineering/prompting-claude-opus-5-6](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-6) |
| F25 | Non-standard schema keywords such as `nullable` return a 400; use `anyOf` with `{"type": "null"}` instead. | [models/opus-5-6/migration-guide#schema-keywords](https://platform.claude.com/docs/en/models/opus-5-6/migration-guide#schema-keywords) |
| F27 | MCP connector server names should be short ASCII letters, digits, hyphens and underscores; names such as `localhost:8080` return a 400. | [models/opus-5-6/whats-new-opus-5-6#mcp-server-names](https://platform.claude.com/docs/en/models/opus-5-6/whats-new-opus-5-6#mcp-server-names) |
| F28 | Fast mode for this model is listed only on Claude Models on Google Cloud; elsewhere `speed: "fast"` can return an error. | [build-with-claude/fast-mode](https://platform.claude.com/docs/en/build-with-claude/fast-mode) |
| F29 | The `output-300k-2026-03-24` batch beta has no effect; keep batch `max_tokens` within 128K. | [models/opus-5-6/whats-new-opus-5-6#extended-batch-output](https://platform.claude.com/docs/en/models/opus-5-6/whats-new-opus-5-6#extended-batch-output) |
| F35 | For compaction, set `max_tokens` to at least 16,000 (64,000 at `xhigh` or `max`), or the summary can come back cut off or missing. | [build-with-claude/prompt-engineering/prompting-claude-opus-5-6#compaction-summaries](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-6#compaction-summaries) |
| F61 | A request can define up to 4 cache breakpoints. | [build-with-claude/prompt-caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) |
| F65 | Return one `tool_result` per `tool_use`, all together in the next user message, before any text. | [agents-and-tools/tool-use/parallel-tool-use](https://platform.claude.com/docs/en/agents-and-tools/tool-use/parallel-tool-use) |
| F66 | A separate user message per tool result teaches the model to avoid parallel calls. | [agents-and-tools/tool-use/parallel-tool-use#troubleshooting](https://platform.claude.com/docs/en/agents-and-tools/tool-use/parallel-tool-use#troubleshooting) |
| F67 | Task budgets (beta) accept a minimum `total` of 20,000 tokens. | [build-with-claude/task-budgets](https://platform.claude.com/docs/en/build-with-claude/task-budgets) |
| F80 | When mixing TTLs, 1-hour entries must come before 5-minute entries. | [build-with-claude/prompt-caching#1-hour-cache-duration](https://platform.claude.com/docs/en/build-with-claude/prompt-caching#1-hour-cache-duration) |
| F89 | `output_format` is deprecated; use `output_config.format`. | [models/opus-5-6/migration-guide](https://platform.claude.com/docs/en/models/opus-5-6/migration-guide) |
| F90 | `adaptive` is a thinking mode, not an effort value. | [build-with-claude/effort#effort-with-thinking](https://platform.claude.com/docs/en/build-with-claude/effort#effort-with-thinking) |
| F91 | The effort levels are `low`, `medium` (the default), `high`, `xhigh` and `max`. | [models/opus-5-6/migration-guide#request-requirements](https://platform.claude.com/docs/en/models/opus-5-6/migration-guide#request-requirements) |
| F105 | In the user settings file `~/.claude/settings.json`, Claude Code ignores a top-level `effortLevel` for Opus 5.5 and newer models. | [settings-reference#effortlevel](https://code.claude.com/docs/en/settings-reference#effortlevel) |
| F106 | Claude Code saves the effort level per model under `modelSettings`, so each model keeps its own level. | [model-config#adjust-effort-level](https://code.claude.com/docs/en/model-config#adjust-effort-level) |
| F116 | In Claude Code, Opus 5.5 and later models default to `medium` effort. | [model-config#adjust-effort-level](https://code.claude.com/docs/en/model-config#adjust-effort-level) |
