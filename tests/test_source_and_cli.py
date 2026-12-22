import json
from pathlib import Path

from opus56lint import check_source
from opus56lint.checks import requests_in
from opus56lint.cli import main

ROOT = Path(__file__).resolve().parent.parent


def test_source_checks_only_files_that_use_the_model():
    assert check_source("client.create(temperature=0.2)") == []
    text = 'model="claude-opus-5-6",\ntemperature=0.2,\nthinking={"type": "disabled"},'
    assert [f.code for f in check_source(text, "a.py")] == ["O56004", "O56001"]


def test_source_ignore_comment():
    text = 'model="claude-opus-5-6"\ntemperature=0.2  # opus56lint: ignore'
    assert check_source(text) == []


def test_typescript_source():
    text = 'model: "claude-opus-5-6",\ntool_choice: { type: "any" },\nbudget_tokens: 1024,'
    assert [f.code for f in check_source(text, "a.ts")] == ["O56003", "O56002"]


def test_requests_in_batch_and_list():
    batch = {"requests": [{"custom_id": "r1", "params": {"model": "claude-opus-5-6"}}]}
    assert requests_in(batch) == [("[r1].params.", {"model": "claude-opus-5-6"})]
    assert len(requests_in([{"model": "a"}, {"model": "b"}])) == 2


def test_cli_examples(capsys):
    assert main([str(ROOT / "examples" / "good-request.json")]) == 0
    assert main([str(ROOT / "examples" / "bad-request.json")]) == 1
    out = capsys.readouterr().out
    for code in ("O56002", "O56003", "O56004", "O56005", "O56007", "O56012"):
        assert code in out


def test_cli_folder_json_and_strict(tmp_path, capsys):
    (tmp_path / "req.json").write_text(json.dumps({"model": "claude-opus-5-6", "max_tokens": 1000}))
    assert main([str(tmp_path)]) == 0
    assert main([str(tmp_path), "--strict"]) == 1
    capsys.readouterr()
    assert main([str(tmp_path), "--format", "json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data[0]["code"] == "O56012"
    assert main([str(tmp_path), "--strict", "--ignore", "O56012"]) == 0


def test_cli_jsonl_batch(tmp_path, capsys):
    line = {"custom_id": "a", "params": {"model": "claude-opus-5-6", "max_tokens": 300000}}
    (tmp_path / "batch.jsonl").write_text(json.dumps(line) + "\n")
    assert main([str(tmp_path / "batch.jsonl")]) == 1
    assert "O56010" in capsys.readouterr().out


def test_cli_rules(capsys):
    assert main(["--rules"]) == 0
    assert capsys.readouterr().out.count("https://platform.claude.com/docs/") == 22
