"""Command-line interface for HarmonyOS documentation tools."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any

from . import config, docs


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    args.json = bool(getattr(args, "global_json", False) or getattr(args, "json", False))
    try:
        result = args.func(args)
    except docs.DocsError as exc:
        _emit({"error": str(exc)}, json_mode=getattr(args, "json", False), error=True)
        return 2

    if result is not None:
        _emit(result, json_mode=getattr(args, "json", False))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="harmonyos-docs")
    parser.add_argument("--json", dest="global_json", action="store_true", help="print machine-readable JSON")
    parser.add_argument("--language", default=config.DEFAULT_LANGUAGE, help="documentation language, default: cn")
    subparsers = parser.add_subparsers(dest="command", required=True)

    search = subparsers.add_parser("search", help="search HarmonyOS docs online or local cache")
    search.add_argument("--json", action="store_true", help="print machine-readable JSON")
    search.add_argument("query")
    search.add_argument("--local", action="store_true", help="search only the local cache")
    search.add_argument("--category")
    search.add_argument("--page", type=int, default=1)
    search.add_argument("--limit", type=int, default=10)
    search.add_argument("--max-highlights", type=int, default=3)
    search.set_defaults(func=_cmd_search)

    fetch = subparsers.add_parser("fetch", help="fetch a HarmonyOS doc as Markdown")
    fetch.add_argument("--json", action="store_true", help="print machine-readable JSON")
    fetch.add_argument("slug")
    fetch.add_argument("--force-refresh", action="store_true")
    fetch.set_defaults(func=_cmd_fetch)

    assets = subparsers.add_parser("assets", help="extract code blocks, images, and links")
    assets.add_argument("--json", action="store_true", help="print machine-readable JSON")
    assets.add_argument("slug")
    assets.add_argument("--no-links", action="store_true")
    assets.add_argument("--max-code-blocks", type=int, default=20)
    assets.add_argument("--max-code-chars", type=int, default=4000)
    assets.add_argument("--max-images", type=int, default=50)
    assets.add_argument("--max-links", type=int, default=80)
    assets.set_defaults(func=_cmd_assets)

    outline = subparsers.add_parser("outline", help="show metadata and anchors")
    outline.add_argument("--json", action="store_true", help="print machine-readable JSON")
    outline.add_argument("slug")
    outline.set_defaults(func=_cmd_outline)

    cache = subparsers.add_parser("cache", help="manage the local cache")
    cache.add_argument("--json", action="store_true", help="print machine-readable JSON")
    cache_sub = cache.add_subparsers(dest="cache_action", required=True)
    cache_stats = cache_sub.add_parser("stats")
    cache_stats.add_argument("--json", action="store_true", help="print machine-readable JSON")
    cache_stats.set_defaults(func=_cmd_cache)
    cache_stale = cache_sub.add_parser("clear-stale")
    cache_stale.add_argument("--json", action="store_true", help="print machine-readable JSON")
    cache_stale.set_defaults(func=_cmd_cache)
    clear_category = cache_sub.add_parser("clear-category")
    clear_category.add_argument("category")
    clear_category.add_argument("--json", action="store_true", help="print machine-readable JSON")
    clear_category.set_defaults(func=_cmd_cache)
    cache_all = cache_sub.add_parser("clear-all")
    cache_all.add_argument("--json", action="store_true", help="print machine-readable JSON")
    cache_all.set_defaults(func=_cmd_cache)

    seed = subparsers.add_parser("seed", help="crawl and cache a predefined topic")
    seed.add_argument("--json", action="store_true", help="print machine-readable JSON")
    seed.add_argument("topic")
    seed.add_argument("--max-pages", type=int, default=30)
    seed.set_defaults(func=_cmd_seed)

    categories = subparsers.add_parser("categories", help="list known categories and seed topics")
    categories.add_argument("--json", action="store_true", help="print machine-readable JSON")
    categories.add_argument("--stats", action="store_true")
    categories.set_defaults(func=_cmd_categories)
    return parser


def _cmd_search(args: argparse.Namespace) -> dict[str, Any]:
    if args.local:
        return docs.search_local(args.query, category=args.category, limit=args.limit)
    return docs.search_online(
        args.query,
        language=args.language,
        page=args.page,
        page_size=args.limit,
        max_highlights=args.max_highlights,
    )


def _cmd_fetch(args: argparse.Namespace) -> str | dict[str, str]:
    markdown = docs.fetch_doc(args.slug, language=args.language, force_refresh=args.force_refresh)
    if args.json:
        return {"slug": args.slug, "markdown": markdown}
    return markdown


def _cmd_assets(args: argparse.Namespace) -> dict[str, Any]:
    return docs.get_doc_assets(
        args.slug,
        language=args.language,
        include_links=not args.no_links,
        max_code_blocks=args.max_code_blocks,
        max_code_chars=args.max_code_chars,
        max_images=args.max_images,
        max_links=args.max_links,
    )


def _cmd_outline(args: argparse.Namespace) -> dict[str, Any]:
    return docs.get_doc_outline(args.slug, language=args.language)


def _cmd_cache(args: argparse.Namespace) -> dict[str, Any]:
    return docs.cache_manage(args.cache_action, category=getattr(args, "category", None))


def _cmd_seed(args: argparse.Namespace) -> dict[str, Any]:
    return docs.seed_topic(args.topic, max_pages=args.max_pages)


def _cmd_categories(args: argparse.Namespace) -> str | dict[str, str]:
    text = docs.list_categories(show_stats=args.stats)
    if args.json:
        return {"categories": text}
    return text


def _emit(value: Any, json_mode: bool, error: bool = False) -> None:
    stream = sys.stderr if error else sys.stdout
    if json_mode or isinstance(value, (dict, list)):
        print(json.dumps(value, ensure_ascii=False, indent=2), file=stream)
    else:
        print(value, file=stream)


if __name__ == "__main__":
    raise SystemExit(main())
