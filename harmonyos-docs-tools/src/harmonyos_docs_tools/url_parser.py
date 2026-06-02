"""Parse HarmonyOS documentation URLs to extract slugs and categories."""

from __future__ import annotations

import re
from dataclasses import dataclass

from .config import DOC_BASE

# Known URL path patterns and their category names
_CATEGORY_PATTERNS: list[tuple[str, str]] = [
    ("/doc/harmonyos-guides-V5/", "harmonyos-guides-V5"),
    ("/doc/harmonyos-guides/", "harmonyos-guides"),
    ("/doc/harmonyos-references-V5/", "harmonyos-references-V5"),
    ("/doc/harmonyos-references-V2/", "harmonyos-references-V2"),
    ("/doc/harmonyos-references/", "harmonyos-references"),
    ("/doc/harmonyos-faqs/", "harmonyos-faqs"),
]

# Regex to match HarmonyOS doc URLs (supports both /cn/ and /en/)
_DOC_URL_RE = re.compile(
    r"/consumer/(?:cn|en)/doc/([\w-]+(?:-V\d+)?)/([^?#]+)"
)


@dataclass
class DocRef:
    """A reference to a HarmonyOS document extracted from a URL."""

    slug: str
    category: str


def parse_harmonyos_url(url: str) -> DocRef | None:
    """Parse a HarmonyOS doc URL and extract the slug and category.

    Supports these URL patterns:
    - .../doc/harmonyos-guides/<slug>
    - .../doc/harmonyos-guides-V5/<slug>-V5
    - .../doc/harmonyos-references/<slug>
    - .../doc/harmonyos-faqs/<slug>

    Args:
        url: A full HarmonyOS documentation URL.

    Returns:
        A ``DocRef`` with slug and category, or ``None`` if not recognized.
    """
    match = _DOC_URL_RE.search(url)
    if not match:
        return None

    category = match.group(1)
    raw_slug = match.group(2).strip("/")
    if not raw_slug:
        return None

    return DocRef(slug=raw_slug, category=category)


def build_url(slug: str, category: str, language: str = "cn") -> str:
    """Construct a canonical HarmonyOS doc URL from slug and category.

    Args:
        slug: Document slug.
        category: Documentation category (e.g. ``harmonyos-guides``).
        language: Language code.

    Returns:
        Full URL string.
    """
    return f"{DOC_BASE}/consumer/{language}/doc/{category}/{slug}"


def extract_links_from_html(html: str) -> list[DocRef]:
    """Extract all HarmonyOS doc links from HTML content.

    Args:
        html: Raw HTML string.

    Returns:
        Deduplicated list of ``DocRef`` objects found in ``<a>`` tags.
    """
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, "html.parser")
    seen: set[str] = set()
    results: list[DocRef] = []

    for a_tag in soup.find_all("a"):
        href = (a_tag.get("href") or "").strip()
        if not href:
            continue
        # Resolve relative URLs
        if href.startswith("/"):
            href = DOC_BASE + href
        ref = parse_harmonyos_url(href)
        if ref and ref.slug not in seen:
            seen.add(ref.slug)
            results.append(ref)

    return results
