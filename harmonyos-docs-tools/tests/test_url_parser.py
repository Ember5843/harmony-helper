"""Tests for url_parser module."""

from harmonyos_docs_tools.url_parser import parse_harmonyos_url, build_url, extract_links_from_html


def test_parse_guides_url():
    url = "https://developer.huawei.com/consumer/cn/doc/harmonyos-guides/hdc"
    ref = parse_harmonyos_url(url)
    assert ref is not None
    assert ref.slug == "hdc"
    assert ref.category == "harmonyos-guides"


def test_parse_guides_v5_url():
    url = "https://developer.huawei.com/consumer/cn/doc/harmonyos-guides-V5/source-obfuscation-V5"
    ref = parse_harmonyos_url(url)
    assert ref is not None
    assert ref.slug == "source-obfuscation-V5"
    assert ref.category == "harmonyos-guides-V5"


def test_parse_references_url():
    url = "https://developer.huawei.com/consumer/cn/doc/harmonyos-references/js-apis-display"
    ref = parse_harmonyos_url(url)
    assert ref is not None
    assert ref.slug == "js-apis-display"
    assert ref.category == "harmonyos-references"


def test_parse_faqs_url():
    url = "https://developer.huawei.com/consumer/cn/doc/harmonyos-faqs/faq-arkts-0001"
    ref = parse_harmonyos_url(url)
    assert ref is not None
    assert ref.slug == "faq-arkts-0001"
    assert ref.category == "harmonyos-faqs"


def test_parse_english_url():
    url = "https://developer.huawei.com/consumer/en/doc/harmonyos-guides/hdc"
    ref = parse_harmonyos_url(url)
    assert ref is not None
    assert ref.slug == "hdc"
    assert ref.category == "harmonyos-guides"


def test_parse_url_with_query():
    url = "https://developer.huawei.com/consumer/cn/doc/harmonyos-guides/hdc?tab=overview"
    ref = parse_harmonyos_url(url)
    assert ref is not None
    assert ref.slug == "hdc"


def test_parse_invalid_url():
    assert parse_harmonyos_url("https://example.com") is None
    assert parse_harmonyos_url("not a url") is None
    assert parse_harmonyos_url("https://developer.huawei.com/consumer/cn/") is None


def test_build_url():
    url = build_url("hdc", "harmonyos-guides")
    assert url == "https://developer.huawei.com/consumer/cn/doc/harmonyos-guides/hdc"


def test_build_url_english():
    url = build_url("hdc", "harmonyos-guides", language="en")
    assert url == "https://developer.huawei.com/consumer/en/doc/harmonyos-guides/hdc"


def test_extract_links_from_html():
    html = """
    <div>
        <a href="https://developer.huawei.com/consumer/cn/doc/harmonyos-guides/hdc">HDC</a>
        <a href="/consumer/cn/doc/harmonyos-guides/hilog">HiLog</a>
        <a href="https://example.com">External</a>
        <a href="https://developer.huawei.com/consumer/cn/doc/harmonyos-guides/hdc">Duplicate</a>
    </div>
    """
    refs = extract_links_from_html(html)
    slugs = [r.slug for r in refs]
    assert "hdc" in slugs
    assert "hilog" in slugs
    assert len(refs) == 2  # Deduplicated, external filtered
