"""Tests for converter module."""

from harmonyos_docs_tools.converter import extract_assets, html_to_markdown, render_document


def test_html_to_markdown_headings():
    html = "<h1>Title</h1><h2>Section</h2><p>Paragraph text.</p>"
    md = html_to_markdown(html)
    assert "# Title" in md
    assert "## Section" in md
    assert "Paragraph text." in md


def test_html_to_markdown_code_block():
    html = "<pre>console.log('hello')</pre>"
    md = html_to_markdown(html)
    assert "console.log('hello')" in md
    assert "```" in md


def test_html_to_markdown_list():
    html = "<ul><li>Item 1</li><li>Item 2</li></ul>"
    md = html_to_markdown(html)
    assert "- Item 1" in md
    assert "- Item 2" in md


def test_html_to_markdown_strips_scripts():
    html = "<p>Content</p><script>alert('xss')</script>"
    md = html_to_markdown(html)
    assert "Content" in md
    assert "alert" not in md


def test_render_document():
    value = {
        "title": "Test Doc",
        "updatedDate": "2026-01-01",
        "fileName": "test-doc",
        "catalogName": "harmonyos-guides",
        "navigationAddress": "/hmos/test",
    }
    doc = render_document("test-doc", value, "# Content\n\nHello world")
    assert "# Test Doc" in doc
    assert "- slug: `test-doc`" in doc
    assert "- updatedDate: `2026-01-01`" in doc
    assert "- category: `harmonyos-guides`" in doc
    assert "Hello world" in doc


def test_extract_assets():
    html = """
    <div>
      <pre><code class="language-ets">let message: string = 'hi';</code></pre>
      <img src="/images/demo.png" alt="Demo">
      <a href="/consumer/cn/doc/harmonyos-guides/arkts-overview">ArkTS</a>
    </div>
    """
    assets = extract_assets(html)
    assert len(assets.code_blocks) == 1
    assert assets.code_blocks[0].language == "ets"
    assert "message" in assets.code_blocks[0].code
    assert assets.images[0].url == "https://developer.huawei.com/images/demo.png"
    assert assets.images[0].alt == "Demo"
    assert assets.links[0].url == "https://developer.huawei.com/consumer/cn/doc/harmonyos-guides/arkts-overview"
