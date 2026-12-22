import json

from opus56lint import check_settings
from opus56lint.cli import main


def codes(document, user_file=False):
    return [f.code for f in check_settings(document, user_file=user_file)]


def test_top_level_effort_is_flagged_only_in_user_settings():
    assert codes({"effortLevel": "high"}, user_file=True) == ["O56023"]
    assert codes({"effortLevel": "high"}) == []


def test_level_saved_for_another_opus_only():
    saved = {"modelSettings": {"claude-opus-5-5": {"effortLevel": "high"}}}
    assert codes(saved) == ["O56024"]
    assert codes(saved, user_file=True) == ["O56024"]


def test_level_saved_for_opus_5_6_is_fine():
    both = {
        "modelSettings": {
            "claude-opus-5-5": {"effortLevel": "high"},
            "claude-opus-5-6": {"effortLevel": "high"},
        }
    }
    assert codes(both) == []


def test_project_top_level_effort_covers_opus_5_6():
    project = {"effortLevel": "high", "modelSettings": {"claude-opus-5-5": {"effortLevel": "xhigh"}}}
    assert codes(project) == []
    assert codes(project, user_file=True) == ["O56023", "O56024"]


def test_other_families_and_other_keys_are_ignored():
    assert codes({"modelSettings": {"claude-sonnet-5-5": {"effortLevel": "high"}}}) == []
    assert codes({"modelSettings": {"claude-opus-5-5": {"autoCompactWindow": 500000}}}) == []


def test_cli_reads_settings_files(tmp_path, capsys):
    folder = tmp_path / ".claude"
    folder.mkdir()
    settings = folder / "settings.json"
    settings.write_text(
        json.dumps({"effortLevel": "high", "modelSettings": {"claude-opus-5-5": {"effortLevel": "high"}}})
    )
    assert main([str(settings), "--strict", "--user-settings"]) == 1
    out = capsys.readouterr().out
    assert "O56023" in out and "O56024" in out
    assert main([str(settings), "--strict"]) == 0  # a project file: the top-level level applies


def test_unrelated_settings_file_is_not_read_as_a_request(tmp_path):
    other = tmp_path / "settings.json"
    other.write_text(json.dumps({"theme": "dark"}))
    assert main([str(other), "--strict"]) == 0


def test_missing_path_is_reported_without_a_traceback(tmp_path, capsys):
    assert main([str(tmp_path / "nope.json")]) == 2
    assert "no such file" in capsys.readouterr().err
