"""HarmonyOS Documentation MCP Server —

Provides tools for fetching, caching, and searching HarmonyOS developer docs.
"""

from __future__ import annotations

import json
import logging
import sys

from mcp.server.fastmcp import FastMCP

from . import api_client, converter, crawler, cache as cache_module, catalog as catalog_module, config, url_parser
from .converter import extract_assets, extract_images

logger = logging.getLogger(__name__)
logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL, logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    stream=sys.stderr,  # MCP JSON-RPC uses stdout; logs go to stderr
)

# ---------------------------------------------------------------------------
# Server initialization
# ---------------------------------------------------------------------------
mcp = FastMCP("harmonyos-docs")
_doc_cache = cache_module.DocCache()

# ---------------------------------------------------------------------------
# Tool: fetch_doc
# ---------------------------------------------------------------------------
@mcp.tool()
def fetch_doc(slug: str, language: str = "cn", force_refresh: bool = False) -> str:
    """Fetch a single HarmonyOS document by its slug.

    Args:
        slug: The document slug (e.e. typescript-to-arkts-migration-guide)
        language: Language code (cn or en)
        force_refresh: Bypass cache and re-fetch from API

    Returns:
        Full Markdown document with metadata header
    """
    if not force_refresh:
        cached = _doc_cache.get(slug)
        if cached is not None:
            return cached.markdown

    try:
        value = api_client.fetch_raw(slug, language=language)
    except api_client.ApiError as e:
        return f"Error fetching document: {e}"

    html = api_client.extract_html(value)
    md_body = converter.html_to_markdown(html)
    doc = converter.render_document(slug, value, md_body)

    category = value.get("catalogName") or ""
    file_name = value.get("fileName") or slug
    source_url = (
        f"https://developer.huawei.com/consumer/{language}/doc/{category}/{file_name}"
        if category
        else ""
    )

    _doc_cache.put(
        slug=slug,
        title=value.get("title") or slug,
        category=category,
        markdown=doc,
        html=html,
        source_url=source_url,
        navigation=value.get("navigationAddress") or "",
        api_updated=value.get("updatedDate") or "",
    )

    return doc

# ---------------------------------------------------------------------------
# Tool: search_docs
# ---------------------------------------------------------------------------
@mcp.tool()
def search_docs(query: str, category: str | None = None, limit: int = 10) -> str:
    """Full-text search across all cached HarmonyOS documents.

    Args:
        query: Search query (supports FTS5 syntax: phrases, AND, OR, NOT, prefix*)
        category: Limit to a specific category
        limit: Maximum results (1-50)

    Returns:
        JSON array of search results
    """
    limit = max(1, min(limit, 50))
    results = _doc_cache.search(query, category=category, limit=limit)
    if not results:
        return json.dumps({"results": [], "message": "No results found. Try seed_catalog first to populate the cache."})
    return json.dumps({
        "results": [
            {
                "slug": r.slug,
                "title": r.title,
                "category": r.category,
                "snippet": r.snippet,
                "score": r.score,
                "updated": r.api_updated,
            }
            for r in results
        ]
    }, ensure_ascii=False, indent=2)

# ---------------------------------------------------------------------------
# Tool: crawl_topic
# ---------------------------------------------------------------------------
@mcp.tool()
def crawl_topic(seed_slugs: list[str], max_pages: int = 20, keyword_filter: list[str] | None = None, language: str = "cn") -> str:
    """BFS crawl starting from seed slugs to discover and cache related documents.

    Args:
        seed_slugs: Starting document slugs
        max_pages: Maximum pages to fetch (1-100)
        keyword_filter: Only follow links containing at least one keyword
        language: Language code

    Returns:
        JSON summary of crawl results
    """
    max_pages = max(1, min(max_pages, 100))
    result = crawler.crawl(
        seed_slugs=seed_slugs,
        cache=_doc_cache,
        keyword_filter=keyword_filter,
        max_pages=max_pages,
        language=language,
    )
    return json.dumps(result.to_dict(), ensure_ascii=False, indent=2)

# ---------------------------------------------------------------------------
# Tool: seed_catalog
# ---------------------------------------------------------------------------
@mcp.tool()
def seed_catalog(topic: str, max_pages: int = 30) -> str:
    """Pre-populate cache by crawling a known topic area.

    Args:
        topic: Topic name (use list_categories to see available topics)
        max_pages: Maximum pages to crawl (1-100)

    Returns:
        JSON summary of crawl results
    """
    topic_seed = catalog_module.get_topic(topic)
    if topic_seed is None:
        available = catalog_module.get_topic_names()
        return json.dumps({"error": f"Unknown topic: {topic}", "available_topics": available})

    result = crawler.crawl(
        seed_slugs=topic_seed.seeds,
        cache=_doc_cache,
        keyword_filter=topic_seed.keywords or None,
        max_pages=max_pages,
        language=config.DEFAULT_LANGUAGE,
    )

    stats = _doc_cache.stats()
    return json.dumps({
        "topic": topic,
        "pages_fetched": len(result.pages_fetched),
        "pages_skipped": len(result.pages_skipped),
        "errors": len(result.errors),
        "total_in_cache": stats["total_docs"],
        "categories": stats["categories"],
    }, ensure_ascii=False, indent=2)

# ---------------------------------------------------------------------------
# Tool: list_categories
# ---------------------------------------------------------------------------
@mcp.tool()
def list_categories(show_stats: bool = False) -> str:
    """List known HarmonyOS documentation categories.

    Args:
        show_stats: Include cache statistics per category

    Returns:
        Formatted list of categories with descriptions and example slugs
    """
    lines = ["## HarmonyOS Documentation Categories", ""]
    for name, cat in catalog_module.CATEGORIES.items():
        lines.append(f"### {cat.name}")
        lines.append(f"  {cat.description}")
        lines.append(f"  URL: {cat.url_prefix}")
        if cat.example_slugs:
            lines.append(f"  Example slugs: {', '.join(cat.example_slugs[:3])}")
        lines.append("")

    # Available topics for seed_catalog
    lines.append("## Available Topics for seed_catalog")
    lines.append("")
    for name, topic in catalog_module.TOPIC_SEEDS.items():
        lines.append(f"- **{topic.name}**: {topic.description}")
        lines.append(f"  Seeds: {', '.join(topic.seeds)}")
    lines.append("")

    if show_stats:
        stats = _doc_cache.stats()
        lines.append("## Cache Statistics")
        lines.append(f"Total documents: {stats['total_docs']}")
        lines.append(f"Database: {stats['db_path']}")
        lines.append(f"FTS5 available: {stats['fts5_available']}")
        if stats["categories"]:
            lines.append("")
            lines.append("Per-category counts:")
            for cat_name, count in stats["categories"].items():
                lines.append(f"  {cat_name}: {count}")
    return "\n".join(lines)

# ---------------------------------------------------------------------------
# Tool: get_doc_by_url
# ---------------------------------------------------------------------------
@mcp.tool()
def get_doc_by_url(url: str, force_refresh: bool = False) -> str:
    """Parse a HarmonyOS documentation URL and fetch the document.

    Args:
        url: Full HarmonyOS developer documentation URL
        force_refresh: Bypass cache

    Returns:
        Markdown document or error message
    """
    ref = url_parser.parse_harmonyos_url(url)
    if ref is None:
        return f"Unrecognized HarmonyOS doc URL: {url}"
    return fetch_doc(slug=ref.slug, force_refresh=force_refresh)

# ---------------------------------------------------------------------------
# Tool: search_online
# ---------------------------------------------------------------------------
@mcp.tool()
def search_online(query: str, language: str = "cn", page: int = 1, page_size: int = 10) -> str:
    """Search HarmonyOS documentation via Huawei's live search API.

    Unlike search_docs (which only searches the local cache), this queries
    Huawei's servers directly and returns results for any document, even those
    not yet cached locally. Use this when search_docs returns no results.

    Args:
        query: Search keywords (Chinese or English)
        language: Language code (cn or en)
        page: Page number for pagination (1-based)
        page_size: Results per page (max 20)

    Returns:
        JSON array of results with title, slug, category, url, summary
    """
    try:
        results = api_client.search_online(query, language=language, page=page, page_size=page_size)
    except api_client.ApiError as e:
        return json.dumps({"error": str(e)})
    if not results:
        return json.dumps({"results": [], "message": "No results found for query."})
    return json.dumps({"results": results, "total": len(results)}, ensure_ascii=False, indent=2)


# ---------------------------------------------------------------------------
# Tool: get_doc_images
# ---------------------------------------------------------------------------
@mcp.tool()
def get_doc_images(slug: str, language: str = "cn") -> str:
    """Return a list of image URLs found in a HarmonyOS document.

    Fetches (and caches) the document if not already cached, then extracts
    all image URLs. Useful for accessing diagrams, API flow charts, and
    screenshots embedded in official documentation.

    Args:
        slug: The document slug
        language: Language code (cn or en)

    Returns:
        JSON with slug, title, and list of image URLs
    """
    cached = _doc_cache.get(slug)
    if cached is None:
        # Fetch and cache first
        fetch_doc(slug=slug, language=language)
        cached = _doc_cache.get(slug)
    if cached is None:
        return json.dumps({"error": f"Could not fetch document: {slug}"})
    images = extract_images(cached.html)
    return json.dumps({
        "slug": slug,
        "title": cached.title,
        "image_count": len(images),
        "images": images,
    }, ensure_ascii=False, indent=2)


# ---------------------------------------------------------------------------
# Tool: get_doc_assets
# ---------------------------------------------------------------------------
@mcp.tool()
def get_doc_assets(slug: str, language: str = "cn", include_links: bool = True) -> str:
    """Return structured code blocks, images, and links from a HarmonyOS doc.

    Args:
        slug: The document slug
        language: Language code (cn or en)
        include_links: Include outbound and cross-document links

    Returns:
        JSON with code_blocks, images, links, and counts
    """
    cached = _doc_cache.get(slug)
    if cached is None:
        fetch_doc(slug=slug, language=language)
        cached = _doc_cache.get(slug)
    if cached is None:
        return json.dumps({"error": f"Could not fetch document: {slug}"}, ensure_ascii=False)

    assets = extract_assets(cached.html)
    data = assets.to_dict()
    if not include_links:
        data.pop("links", None)
    return json.dumps({
        "slug": slug,
        "title": cached.title,
        "source_url": cached.source_url,
        "counts": {
            "code_blocks": len(assets.code_blocks),
            "images": len(assets.images),
            "links": len(assets.links) if include_links else 0,
        },
        **data,
    }, ensure_ascii=False, indent=2)


# ---------------------------------------------------------------------------
# Tool: get_doc_outline
# ---------------------------------------------------------------------------
@mcp.tool()
def get_doc_outline(slug: str, language: str = "cn") -> str:
    """Return document metadata and anchor outline without the full body."""
    cached = _doc_cache.get(slug)
    if cached is None:
        fetch_doc(slug=slug, language=language)
        cached = _doc_cache.get(slug)
    if cached is None:
        return json.dumps({"error": f"Could not fetch document: {slug}"}, ensure_ascii=False)

    try:
        value = api_client.fetch_raw(slug, language=language)
    except api_client.ApiError:
        value = {}
    return json.dumps({
        "slug": slug,
        "title": cached.title,
        "category": cached.category,
        "source_url": cached.source_url,
        "navigation": cached.navigation,
        "updated": cached.api_updated,
        "anchors": value.get("anchorList") or [],
        "keywords": value.get("keywords") or "",
        "version_labels": value.get("versionLabels") or [],
        "content_labels": value.get("contentLabels") or [],
        "device_version": value.get("deviceVersion") or "",
    }, ensure_ascii=False, indent=2)


# ---------------------------------------------------------------------------
# Tool: cache_manage
# ---------------------------------------------------------------------------
@mcp.tool()
def cache_manage(action: str, category: str | None = None) -> str:
    """Manage the local document cache.

    Args:
        action: One of: stats, clear_stale, clear_category, clear_all
        category: Required when action is clear_category

    Returns:
        JSON result of the operation
    """
    if action == "stats":
        return json.dumps(_doc_cache.stats(), ensure_ascii=False, indent=2)
    elif action == "clear_stale":
        count = _doc_cache.clear_stale()
        return json.dumps({"deleted": count, "message": f"Removed {count} stale documents"})
    elif action == "clear_category":
        if not category:
            return json.dumps({"error": "category parameter is required for clear_category"})
        count = _doc_cache.clear_category(category)
        return json.dumps({"deleted": count, "category": category})
    elif action == "clear_all":
        count = _doc_cache.clear_all()
        return json.dumps({"deleted": count, "message": "All documents cleared"})
    else:
        return json.dumps({"error": f"Unknown action: {action}. Use: stats, clear_stale, clear_category, clear_all"})
