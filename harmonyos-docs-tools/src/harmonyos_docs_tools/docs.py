"""High-level HarmonyOS documentation operations for CLI and library use."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from . import api_client, catalog as catalog_module, config, converter, crawler, url_parser
from .cache import DocCache
from .converter import extract_assets, extract_images


class DocsError(Exception):
    """Raised when a documentation operation cannot be completed."""


def clamp(value: int, minimum: int, maximum: int) -> int:
    return max(minimum, min(value, maximum))


def make_cache() -> DocCache:
    return DocCache()


def fetch_doc(
    slug: str,
    language: str = "cn",
    force_refresh: bool = False,
    cache: DocCache | None = None,
) -> str:
    """Fetch a document by slug and return rendered Markdown."""
    doc_cache = cache or make_cache()
    close_cache = cache is None
    try:
        if not force_refresh:
            cached = doc_cache.get(slug)
            if cached is not None:
                return cached.markdown

        try:
            value = api_client.fetch_raw(slug, language=language)
        except api_client.ApiError as exc:
            raise DocsError(f"Error fetching document '{slug}': {exc}") from exc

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

        doc_cache.put(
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
    finally:
        if close_cache:
            doc_cache.close()


def fetch_doc_by_url(url: str, force_refresh: bool = False, cache: DocCache | None = None) -> str:
    ref = url_parser.parse_harmonyos_url(url)
    if ref is None:
        raise DocsError(f"Unrecognized HarmonyOS doc URL: {url}")
    return fetch_doc(ref.slug, force_refresh=force_refresh, cache=cache)


def search_local(
    query: str,
    category: str | None = None,
    limit: int = 10,
    cache: DocCache | None = None,
) -> dict[str, Any]:
    doc_cache = cache or make_cache()
    close_cache = cache is None
    try:
        results = doc_cache.search(query, category=category, limit=clamp(limit, 1, 50))
        return {
            "results": [
                {
                    "slug": result.slug,
                    "title": result.title,
                    "category": result.category,
                    "snippet": result.snippet,
                    "score": result.score,
                    "updated": result.api_updated,
                }
                for result in results
            ],
            "message": None
            if results
            else "No local results found. Try online search, or run `harmonyos-docs seed <topic>` first.",
        }
    finally:
        if close_cache:
            doc_cache.close()


def search_online(
    query: str,
    language: str = "cn",
    page: int = 1,
    page_size: int = 10,
    max_highlights: int = 3,
    max_highlight_chars: int = 240,
) -> dict[str, Any]:
    try:
        results = api_client.search_online(
            query,
            language=language,
            page=max(page, 1),
            page_size=clamp(page_size, 1, 20),
        )
    except api_client.ApiError as exc:
        raise DocsError(
            f"Online search failed for '{query}': {exc}. Try local cache search, or run `harmonyos-docs seed <topic>` when network access is available."
        ) from exc

    return {
        "results": [
            _trim_search_result(result, max_highlights, max_highlight_chars)
            for result in results
        ],
        "total": len(results),
        "message": None
        if results
        else "No online results found. Try a broader query or seed a topic for local search.",
    }


def _trim_search_result(result: dict[str, Any], max_highlights: int, max_chars: int) -> dict[str, Any]:
    trimmed = dict(result)
    highlights = trimmed.get("highlights") or []
    trimmed["highlights"] = [
        {**highlight, "content": _truncate(str(highlight.get("content") or ""), max_chars)}
        for highlight in highlights[: max(0, max_highlights)]
    ]
    return trimmed


def get_doc_assets(
    slug: str,
    language: str = "cn",
    include_links: bool = True,
    max_code_blocks: int = 20,
    max_code_chars: int = 4000,
    max_images: int = 50,
    max_links: int = 80,
    cache: DocCache | None = None,
) -> dict[str, Any]:
    doc_cache = cache or make_cache()
    close_cache = cache is None
    try:
        cached = _get_or_fetch_cached(slug, language, doc_cache)
        assets = extract_assets(cached.html)
        code_blocks = [
            {**asdict(block), "code": _truncate(block.code, max_code_chars)}
            for block in assets.code_blocks[: max(0, max_code_blocks)]
        ]
        images = [asdict(image) for image in assets.images[: max(0, max_images)]]
        links = [asdict(link) for link in assets.links[: max(0, max_links)]] if include_links else []
        return {
            "slug": slug,
            "title": cached.title,
            "source_url": cached.source_url,
            "counts": {
                "code_blocks": len(assets.code_blocks),
                "images": len(assets.images),
                "links": len(assets.links) if include_links else 0,
            },
            "code_blocks": code_blocks,
            "images": images,
            "links": links,
        }
    finally:
        if close_cache:
            doc_cache.close()


def get_doc_images(slug: str, language: str = "cn", cache: DocCache | None = None) -> dict[str, Any]:
    doc_cache = cache or make_cache()
    close_cache = cache is None
    try:
        cached = _get_or_fetch_cached(slug, language, doc_cache)
        images = extract_images(cached.html)
        return {"slug": slug, "title": cached.title, "image_count": len(images), "images": images}
    finally:
        if close_cache:
            doc_cache.close()


def get_doc_outline(slug: str, language: str = "cn", cache: DocCache | None = None) -> dict[str, Any]:
    doc_cache = cache or make_cache()
    close_cache = cache is None
    try:
        cached = _get_or_fetch_cached(slug, language, doc_cache)
        try:
            value = api_client.fetch_raw(slug, language=language)
        except api_client.ApiError:
            value = {}
        return {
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
        }
    finally:
        if close_cache:
            doc_cache.close()


def crawl_topic(
    seed_slugs: list[str],
    max_pages: int = 20,
    keyword_filter: list[str] | None = None,
    language: str = "cn",
    cache: DocCache | None = None,
) -> dict[str, Any]:
    doc_cache = cache or make_cache()
    close_cache = cache is None
    try:
        result = crawler.crawl(
            seed_slugs=seed_slugs,
            cache=doc_cache,
            keyword_filter=keyword_filter,
            max_pages=clamp(max_pages, 1, 100),
            language=language,
        )
        return result.to_dict()
    finally:
        if close_cache:
            doc_cache.close()


def seed_topic(topic: str, max_pages: int = 30, cache: DocCache | None = None) -> dict[str, Any]:
    topic_seed = catalog_module.get_topic(topic)
    if topic_seed is None:
        return {"error": f"Unknown topic: {topic}", "available_topics": catalog_module.get_topic_names()}

    doc_cache = cache or make_cache()
    close_cache = cache is None
    try:
        result = crawler.crawl(
            seed_slugs=topic_seed.seeds,
            cache=doc_cache,
            keyword_filter=topic_seed.keywords or None,
            max_pages=clamp(max_pages, 1, 100),
            language=config.DEFAULT_LANGUAGE,
        )
        stats = doc_cache.stats()
        return {
            "topic": topic,
            "pages_fetched": len(result.pages_fetched),
            "pages_skipped": len(result.pages_skipped),
            "errors": len(result.errors),
            "total_in_cache": stats["total_docs"],
            "categories": stats["categories"],
        }
    finally:
        if close_cache:
            doc_cache.close()


def list_categories(show_stats: bool = False, cache: DocCache | None = None) -> str:
    lines = ["## HarmonyOS Documentation Categories", ""]
    for cat in catalog_module.CATEGORIES.values():
        lines.append(f"### {cat.name}")
        lines.append(f"  {cat.description}")
        lines.append(f"  URL: {cat.url_prefix}")
        if cat.example_slugs:
            lines.append(f"  Example slugs: {', '.join(cat.example_slugs[:3])}")
        lines.append("")

    lines.append("## Available Topics for seed")
    lines.append("")
    for topic in catalog_module.TOPIC_SEEDS.values():
        lines.append(f"- **{topic.name}**: {topic.description}")
        lines.append(f"  Seeds: {', '.join(topic.seeds)}")
    lines.append("")

    if show_stats:
        doc_cache = cache or make_cache()
        close_cache = cache is None
        try:
            stats = doc_cache.stats()
        finally:
            if close_cache:
                doc_cache.close()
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


def cache_manage(action: str, category: str | None = None, cache: DocCache | None = None) -> dict[str, Any]:
    doc_cache = cache or make_cache()
    close_cache = cache is None
    try:
        if action == "stats":
            return doc_cache.stats()
        if action == "clear-stale":
            count = doc_cache.clear_stale()
            return {"deleted": count, "message": f"Removed {count} stale documents"}
        if action == "clear-category":
            if not category:
                return {"error": "category is required for clear-category"}
            count = doc_cache.clear_category(category)
            return {"deleted": count, "category": category}
        if action == "clear-all":
            count = doc_cache.clear_all()
            return {"deleted": count, "message": "All documents cleared"}
        return {"error": f"Unknown action: {action}. Use: stats, clear-stale, clear-category, clear-all"}
    finally:
        if close_cache:
            doc_cache.close()


def _get_or_fetch_cached(slug: str, language: str, cache: DocCache):
    cached = cache.get(slug)
    if cached is None:
        fetch_doc(slug=slug, language=language, cache=cache)
        cached = cache.get(slug)
    if cached is None:
        raise DocsError(f"Could not fetch document: {slug}")
    return cached


def _truncate(text: str, max_chars: int) -> str:
    if max_chars <= 0 or len(text) <= max_chars:
        return text
    return text[:max_chars].rstrip() + "\n...[truncated]"
