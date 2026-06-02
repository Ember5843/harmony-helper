"""BFS crawler for discovering and fetching HarmonyOS documentation pages."""

from __future__ import annotations

import logging
import time
from collections import deque
from dataclasses import dataclass, field

from . import api_client, converter
from .cache import DocCache
from .url_parser import extract_links_from_html

logger = logging.getLogger(__name__)

# Delay between API calls to avoid rate limiting
_FETCH_DELAY = 0.3


@dataclass
class CrawlResult:
    """Summary of a crawl operation."""

    pages_fetched: list[str] = field(default_factory=list)
    pages_skipped: list[str] = field(default_factory=list)
    errors: list[tuple[str, str]] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "pages_fetched": len(self.pages_fetched),
            "pages_skipped": len(self.pages_skipped),
            "errors": len(self.errors),
            "slugs": self.pages_fetched,
            "error_details": [{"slug": s, "error": e} for s, e in self.errors],
        }


def _matches_filter(slug: str, keyword_filter: list[str] | None) -> bool:
    """Check if a slug matches the keyword filter."""
    if not keyword_filter:
        return True
    slug_lower = slug.lower()
    return any(kw.lower() in slug_lower for kw in keyword_filter)


def crawl(
    seed_slugs: list[str],
    cache: DocCache,
    keyword_filter: list[str] | None = None,
    max_pages: int = 20,
    language: str = "cn",
    max_age_days: int = 7,
) -> CrawlResult:
    """BFS crawl starting from seed slugs.

    Args:
        seed_slugs: Starting document slugs.
        cache: DocCache instance for storing fetched pages.
        keyword_filter: If provided, only follow links whose slug contains
            at least one keyword.
        max_pages: Maximum pages to fetch (capped at 100).
        language: Language code for API requests.
        max_age_days: Skip pages cached within this many days.

    Returns:
        CrawlResult with summary of the crawl.
    """
    max_pages = min(max_pages, 100)
    result = CrawlResult()
    queue: deque[str] = deque(seed_slugs)
    visited: set[str] = set()

    while queue and len(result.pages_fetched) < max_pages:
        slug = queue.popleft()
        if slug in visited:
            continue
        visited.add(slug)

        # Apply keyword filter
        if not _matches_filter(slug, keyword_filter):
            result.pages_skipped.append(slug)
            continue

        # Skip if already cached and fresh
        cached = cache.get(slug, max_age_days=max_age_days)
        if cached is not None:
            result.pages_skipped.append(slug)
            # Still extract links from cached HTML to discover new pages
            if cached.html:
                for ref in extract_links_from_html(cached.html):
                    if ref.slug not in visited:
                        queue.append(ref.slug)
            continue

        # Fetch from API
        try:
            value = api_client.fetch_raw(slug, language=language)
            html = api_client.extract_html(value)
            md_body = converter.html_to_markdown(html)
            doc = converter.render_document(slug, value, md_body)

            # Determine category from the API response
            category = value.get("catalogName") or ""

            # Build source URL
            file_name = value.get("fileName") or slug
            source_url = (
                f"https://developer.huawei.com/consumer/{language}/doc/{category}/{file_name}"
                if category
                else ""
            )

            # Cache the document
            cache.put(
                slug=slug,
                title=value.get("title") or slug,
                category=category,
                markdown=doc,
                html=html,
                source_url=source_url,
                navigation=value.get("navigationAddress") or "",
                api_updated=value.get("updatedDate") or "",
            )

            result.pages_fetched.append(slug)
            logger.info("Fetched: %s (%s)", slug, value.get("title", ""))

            # Extract links for BFS
            for ref in extract_links_from_html(html):
                if ref.slug not in visited:
                    queue.append(ref.slug)

            # Rate limiting
            time.sleep(_FETCH_DELAY)

        except api_client.ApiError as exc:
            result.errors.append((slug, str(exc)))
            logger.warning("Failed to fetch %s: %s", slug, exc)
        except Exception as exc:
            result.errors.append((slug, str(exc)))
            logger.error("Unexpected error fetching %s: %s", slug, exc)

    return result
