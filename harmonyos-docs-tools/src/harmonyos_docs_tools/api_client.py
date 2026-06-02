"""DocumentPortal API client for fetching HarmonyOS documentation."""

from __future__ import annotations

import json
from datetime import datetime
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlparse
from urllib.request import Request, urlopen

from .config import API_URL, DOC_BASE
from .url_parser import parse_harmonyos_url

_TIMEOUT = 30
_HEADERS = {
    "Content-Type": "application/json",
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
    "Accept": "application/json, text/plain, */*",
    "Referer": "https://developer.huawei.com/",
}

_SEARCH_URL = "https://svc-drcn.developer.huawei.com/community/servlet/consumer/partnerCommunityService/developer/search"


class ApiError(Exception):
    """Raised when the DocumentPortal API returns an error."""


def fetch_raw(slug: str, language: str = "cn") -> dict:
    """POST to DocumentPortal API and return the raw ``value`` dict.

    Args:
        slug: The document slug (used as ``objectId``).
        language: Language code (``cn`` or ``en``).

    Returns:
        The ``value`` field from the API response.

    Raises:
        ApiError: On network errors or non-zero API response codes.
    """
    payload = json.dumps({"objectId": slug, "language": language}).encode("utf-8")
    req = Request(API_URL, data=payload, headers=_HEADERS, method="POST")
    try:
        with urlopen(req, timeout=_TIMEOUT) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except HTTPError as exc:
        raise ApiError(f"HTTP {exc.code} for slug '{slug}'") from exc
    except URLError as exc:
        raise ApiError(f"Network error for slug '{slug}': {exc.reason}") from exc

    if str(data.get("code")) != "0":
        raise ApiError(
            f"API error for slug '{slug}': code={data.get('code')} msg={data.get('message')}"
        )

    value = data.get("value")
    if not value:
        raise ApiError(f"Empty document payload for slug '{slug}'")
    return value


def search_online(query: str, language: str = "cn", page: int = 1, page_size: int = 10) -> list[dict]:
    """Search HarmonyOS documentation via the Huawei search API.

    Args:
        query: Search keywords.
        language: Language code (``cn`` or ``en``).
        page: Page number (1-based).
        page_size: Results per page (max 20).

    Returns:
        List of result dicts with keys: title, slug, category, url, summary.

    Raises:
        ApiError: On network or API errors.
    """
    page = max(page, 1)
    page_size = max(1, min(page_size, 20))
    search_lang = "zh" if language == "cn" else language
    payload = {
        "deviceId": "ESN",
        "deviceType": "1",
        "language": search_lang,
        "country": "CN" if language == "cn" else "",
        "keyWord": query[:100],
        "requestOrgin": 5,
        "ts": datetime.now().strftime("%Y%m%d%H%M%S"),
        "developerVertical": {
            "category": 1,
            "language": search_lang,
            "searchSubTitle": 0,
            "scene": 2,
            "subType": 4,
        },
        "cutPage": {
            "offset": (page - 1) * page_size,
            "length": page_size,
        },
    }
    payload_bytes = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = {
        **_HEADERS,
        "Origin": "https://developer.huawei.com",
        "Referer": f"https://developer.huawei.com/consumer/{language}/doc/search?keyword={quote(query)}",
    }
    req = Request(_SEARCH_URL, data=payload_bytes, headers=headers, method="POST")
    try:
        with urlopen(req, timeout=_TIMEOUT) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except HTTPError as exc:
        raise ApiError(f"HTTP {exc.code} searching '{query}'") from exc
    except URLError as exc:
        raise ApiError(f"Network error searching '{query}': {exc.reason}") from exc
    except UnicodeEncodeError as exc:
        raise ApiError(f"Network error searching '{query}': {exc}") from exc

    if str(data.get("code")) not in {"0", "00000"} and str(data.get("rtnCode")) not in {"0", "00000"}:
        raise ApiError(
            f"Search API error: code={data.get('code')} msg={data.get('message')}"
        )

    search_results = data.get("searchResult") or []
    items = search_results[0].get("developerInfos", []) if search_results else []
    results: list[dict] = []
    for item in items:
        raw_url = item.get("url") or ""
        if raw_url.startswith("//"):
            url = "https:" + raw_url
        elif raw_url.startswith("/"):
            url = DOC_BASE + raw_url
        else:
            url = raw_url

        ref = parse_harmonyos_url(url) if url else None
        ext = _parse_ext(item.get("ext"))
        highlights = item.get("highlightInfos") or []
        results.append({
            "title": _strip_html(item.get("name") or ""),
            "slug": ref.slug if ref else "",
            "category": ref.category if ref else "",
            "url": url,
            "summary": _strip_html(item.get("description") or ""),
            "anchors": ext.get("anchorList") or [],
            "kit": ext.get("kitName") or "",
            "node_names": ext.get("nodeNames") or [],
            "timestamp": item.get("timestamp") or "",
            "highlights": [
                {"type": h.get("type"), "content": _strip_html(h.get("content") or "")}
                for h in highlights
            ],
        })
    return results


def _parse_ext(raw: object) -> dict:
    if not isinstance(raw, str) or not raw:
        return {}
    try:
        value = json.loads(raw)
    except json.JSONDecodeError:
        return {}
    return value if isinstance(value, dict) else {}


def _strip_html(text: str) -> str:
    return (
        text.replace("<em>", "")
        .replace("</em>", "")
        .replace("&lt;", "<")
        .replace("&gt;", ">")
        .replace("&amp;", "&")
    )


def extract_html(value: dict) -> str:
    """Extract the HTML content string from an API ``value`` dict.

    Handles multiple content structures returned by the API:
    - ``value["content"]`` as a plain string
    - ``value["content"]["content"]`` nested string
    - ``value["content"]["text"]`` nested string
    """
    content = value.get("content")
    if isinstance(content, str):
        return content
    if isinstance(content, dict):
        raw = content.get("content")
        if isinstance(raw, str):
            return raw
        text = content.get("text")
        if isinstance(text, str):
            return text
        # Fallback: return the first string value found
        for v in content.values():
            if isinstance(v, str):
                return v
    return ""
