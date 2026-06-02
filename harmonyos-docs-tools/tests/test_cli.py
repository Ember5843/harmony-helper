"""Tests for the harmonyos-docs CLI."""

import json

from harmonyos_docs_tools import cli


def test_cache_stats_json(capsys):
    exit_code = cli.main(["--json", "cache", "stats"])
    out = capsys.readouterr().out
    data = json.loads(out)
    assert exit_code == 0
    assert "total_docs" in data


def test_categories_summary(capsys):
    exit_code = cli.main(["categories"])
    out = capsys.readouterr().out
    assert exit_code == 0
    assert "HarmonyOS Documentation Categories" in out


def test_fetch_json_uses_service(monkeypatch, capsys):
    monkeypatch.setattr(cli.docs, "fetch_doc", lambda slug, language, force_refresh: "# Demo")

    exit_code = cli.main(["--json", "fetch", "demo-slug"])
    out = capsys.readouterr().out
    data = json.loads(out)

    assert exit_code == 0
    assert data == {"slug": "demo-slug", "markdown": "# Demo"}
