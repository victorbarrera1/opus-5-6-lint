import json
from pathlib import Path

import pytest

from opus56lint import check_request, load_rules

ROOT = Path(__file__).resolve().parent.parent
FACTS = {f["id"]: f for f in json.loads((ROOT / "facts.json").read_text(encoding="utf-8"))}


def base(**extra):
    body = {
        "model": "claude-opus-5-6",
        "max_tokens": 16000,
        "output_config": {"effort": "medium"},
        "messages": [{"role": "user", "content": "hi"}],
    }
    body.update(extra)
    return body


def codes(body, **kw):
    return sorted(f.code for f in check_request(body, **kw))


def test_clean_request_has_no_findings():
    assert codes(base()) == []


def test_every_rule_has_an_official_source():
    for rule in load_rules().values():
        assert rule["source"] == FACTS[rule["fact"]]["url"]
        assert rule["severity"] in ("error", "warning")


def test_other_models_are_skipped_unless_forced():
    body = base(model="claude-opus-5-5", temperature=0.5)
    assert codes(body) == []
    assert codes(body, force=True) == ["O56004"]


@pytest.mark.parametrize(
    ("extra", "expected"),
    [
        ({"thinking": {"type": "disabled"}}, ["O56001"]),
        ({"thinking": {"type": "enabled", "budget_tokens": 5000}}, ["O56002"]),
        ({"thinking": {"type": "between_tools"}}, ["O56002"]),
        ({"thinking": {"type": "adaptive", "display": "summarized"}}, []),
        ({"tool_choice": {"type": "any"}}, ["O56003"]),
        ({"tool_choice": {"type": "tool", "name": "x"}}, ["O56003"]),
        ({"tool_choice": {"type": "auto"}}, []),
        ({"temperature": 0, "top_k": 5}, ["O56004", "O56004"]),
        ({"tools": [{"type": "computer_20251124", "name": "computer"}]}, ["O56006"]),
        ({"tools": [{"type": "computer_toolset_20260801"}]}, []),
        ({"max_tokens": 200000}, ["O56010"]),
        ({"speed": "fast"}, ["O56009"]),
        ({"betas": ["output-300k-2026-03-24"]}, ["O56011"]),
        ({"output_format": {"type": "json_schema"}}, ["O56015"]),
        ({"mcp_servers": [{"type": "url", "name": "localhost:8080", "url": "https://x"}]}, ["O56008"]),
        ({"mcp_servers": [{"type": "url", "name": "github_tools-2", "url": "https://x"}]}, []),
    ],
)
def test_single_rules(extra, expected):
    assert codes(base(**extra)) == expected


def test_dated_model_id():
    assert codes(base(model="claude-opus-5-6-20261221")) == ["O56014"]


def test_prefill():
    messages = [{"role": "user", "content": "hi"}, {"role": "assistant", "content": "Sure:"}]
    assert codes(base(messages=messages)) == ["O56005"]


def test_effort_missing_and_invalid():
    assert codes(base(output_config={})) == ["O56012"]
    assert codes(base(output_config={"effort": "adaptive"})) == ["O56017"]
    assert codes(base(output_config={"effort": "xhigh"}, max_tokens=16000)) == ["O56016"]


def test_nullable_in_strict_tool_and_output_schema():
    schema = {"type": "object", "properties": {"a": {"type": "string", "nullable": True}}}
    tool = {"name": "t", "strict": True, "input_schema": schema}
    assert codes(base(tools=[tool])) == ["O56007"]
    assert codes(base(tools=[{**tool, "strict": False}])) == []
    out = {"effort": "low", "format": {"type": "json_schema", "schema": schema}}
    assert codes(base(output_config=out)) == ["O56007"]


def test_task_budget_minimum():
    out = {"effort": "high", "task_budget": {"type": "tokens", "total": 10000}}
    assert codes(base(output_config=out)) == ["O56018"]


def test_compaction_needs_room():
    edits = {"edits": [{"type": "compact_20260112"}]}
    assert codes(base(max_tokens=4096, context_management=edits)) == ["O56013"]
    assert codes(base(max_tokens=16000, context_management=edits)) == []
    high = {"effort": "max"}
    assert "O56013" in codes(base(max_tokens=32000, output_config=high, context_management=edits))


def test_cache_ttl_order_and_breakpoints():
    one_hour = {"type": "ephemeral", "ttl": "1h"}
    five_min = {"type": "ephemeral"}
    system = [{"type": "text", "text": "a", "cache_control": five_min}]
    messages = [{"role": "user", "content": [{"type": "text", "text": "b", "cache_control": one_hour}]}]
    assert codes(base(system=system, messages=messages)) == ["O56019"]
    ok_system = [{"type": "text", "text": "a", "cache_control": one_hour}]
    ok_messages = [{"role": "user", "content": [{"type": "text", "text": "b", "cache_control": five_min}]}]
    assert codes(base(system=ok_system, messages=ok_messages)) == []
    many = [{"type": "text", "text": str(i), "cache_control": five_min} for i in range(5)]
    assert codes(base(system=many)) == ["O56020"]


def test_split_tool_results_and_text_first():
    call = {
        "role": "assistant",
        "content": [
            {"type": "tool_use", "id": "a", "name": "x", "input": {}},
            {"type": "tool_use", "id": "b", "name": "x", "input": {}},
        ],
    }
    split = [
        {"role": "user", "content": "go"},
        call,
        {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "a", "content": "1"}]},
    ]
    assert codes(base(messages=split)) == ["O56021"]
    text_first = [
        {"role": "user", "content": "go"},
        call,
        {
            "role": "user",
            "content": [
                {"type": "text", "text": "here"},
                {"type": "tool_result", "tool_use_id": "a", "content": "1"},
                {"type": "tool_result", "tool_use_id": "b", "content": "2"},
            ],
        },
    ]
    assert codes(base(messages=text_first)) == ["O56022"]
