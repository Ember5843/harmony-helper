"""Tests for high-level docs operations."""

from harmonyos_docs_tools import docs


def test_list_categories():
    result = docs.list_categories(show_stats=False)
    assert "harmonyos-guides" in result
    assert "Available Topics" in result
    assert "cli-tools" in result


def test_list_categories_with_stats():
    result = docs.list_categories(show_stats=True)
    assert "Cache Statistics" in result


def test_cache_manage_stats():
    result = docs.cache_manage(action="stats")
    assert "total_docs" in result
    assert "db_path" in result
    assert "fts5_available" in result


def test_cache_manage_unknown_action():
    result = docs.cache_manage(action="unknown")
    assert "error" in result


def test_search_local_empty_message(tmp_path):
    cache = docs.DocCache(db_path=tmp_path / "docs.db")
    try:
        result = docs.search_local("missing", cache=cache)
    finally:
        cache.close()
    assert result["results"] == []
    assert "seed" in result["message"]
