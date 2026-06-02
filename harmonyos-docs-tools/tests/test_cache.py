"""Tests for cache module."""

import tempfile
from pathlib import Path

from harmonyos_docs_tools.cache import DocCache


def _make_cache(tmp_path: Path) -> DocCache:
    return DocCache(db_path=tmp_path / "test.db")


def test_put_and_get(tmp_path):
    cache = _make_cache(tmp_path)
    cache.put(
        slug="test-doc",
        title="Test Document",
        category="test",
        markdown="# Test",
        html="<h1>Test</h1>",
    )
    doc = cache.get("test-doc")
    assert doc is not None
    assert doc.slug == "test-doc"
    assert doc.title == "Test Document"
    assert doc.category == "test"
    assert doc.markdown == "# Test"
    cache.close()


def test_get_nonexistent(tmp_path):
    cache = _make_cache(tmp_path)
    assert cache.get("nonexistent") is None
    cache.close()


def test_put_update(tmp_path):
    cache = _make_cache(tmp_path)
    cache.put(slug="doc", title="V1", category="cat", markdown="# V1")
    cache.put(slug="doc", title="V2", category="cat", markdown="# V2")
    doc = cache.get("doc")
    assert doc is not None
    assert doc.title == "V2"
    assert doc.fetch_count == 2
    cache.close()


def test_search(tmp_path):
    cache = _make_cache(tmp_path)
    cache.put(slug="doc1", title="AVPlayer Guide", category="guides", markdown="How to use AVPlayer for playback")
    cache.put(slug="doc2", title="Network Guide", category="guides", markdown="How to make HTTP requests")
    results = cache.search("AVPlayer")
    assert len(results) >= 1
    assert any(r.slug == "doc1" for r in results)
    cache.close()


def test_search_with_category(tmp_path):
    cache = _make_cache(tmp_path)
    cache.put(slug="d1", title="A", category="guides", markdown="hello world")
    cache.put(slug="d2", title="B", category="refs", markdown="hello world")
    results = cache.search("hello", category="guides")
    assert len(results) == 1
    assert results[0].slug == "d1"
    cache.close()


def test_stats(tmp_path):
    cache = _make_cache(tmp_path)
    cache.put(slug="d1", title="A", category="guides", markdown="text")
    cache.put(slug="d2", title="B", category="refs", markdown="text")
    stats = cache.stats()
    assert stats["total_docs"] == 2
    assert stats["categories"] == {"guides": 1, "refs": 1}
    cache.close()


def test_clear_stale(tmp_path):
    cache = _make_cache(tmp_path)
    cache.put(slug="d1", title="A", category="cat", markdown="text")
    # With max_age_days=0, everything is stale
    deleted = cache.clear_stale(max_age_days=0)
    assert deleted == 1
    assert cache.get("d1") is None
    cache.close()


def test_clear_category(tmp_path):
    cache = _make_cache(tmp_path)
    cache.put(slug="d1", title="A", category="guides", markdown="text")
    cache.put(slug="d2", title="B", category="refs", markdown="text")
    deleted = cache.clear_category("guides")
    assert deleted == 1
    assert cache.get("d1") is None
    assert cache.get("d2") is not None
    cache.close()


def test_clear_all(tmp_path):
    cache = _make_cache(tmp_path)
    cache.put(slug="d1", title="A", category="cat", markdown="text")
    cache.put(slug="d2", title="B", category="cat", markdown="text")
    deleted = cache.clear_all()
    assert deleted == 2
    assert cache.stats()["total_docs"] == 0
    cache.close()
