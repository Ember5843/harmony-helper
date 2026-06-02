"""Tests for MCP server tools (integration level, requires network for some)."""

import json

from harmonyos_docs_mcp.server import list_categories, cache_manage


def test_list_categories():
    result = list_categories(show_stats=False)
    assert "harmonyos-guides" in result
    assert "Available Topics" in result
    assert "cli-tools" in result


def test_list_categories_with_stats():
    result = list_categories(show_stats=True)
    assert "Cache Statistics" in result


def test_cache_manage_stats():
    result = cache_manage(action="stats")
    data = json.loads(result)
    assert "total_docs" in data
    assert "db_path" in data
    assert "fts5_available" in data


def test_cache_manage_unknown_action():
    result = cache_manage(action="unknown")
    data = json.loads(result)
    assert "error" in data
