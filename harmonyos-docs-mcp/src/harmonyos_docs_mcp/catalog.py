"""Predefined documentation topic categories and seed slugs."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class TopicSeed:
    """A predefined topic area with seed slugs for crawling."""

    name: str
    description: str
    seeds: list[str]
    keywords: list[str] = field(default_factory=list)


@dataclass
class Category:
    """A documentation category."""

    name: str
    description: str
    url_prefix: str
    example_slugs: list[str] = field(default_factory=list)


# Known documentation categories on developer.huawei.com
CATEGORIES: dict[str, Category] = {
    "harmonyos-guides": Category(
        name="harmonyos-guides",
        description="Development guides (ArkTS, ArkUI, IDE, build, deployment)",
        url_prefix="https://developer.huawei.com/consumer/cn/doc/harmonyos-guides/",
        example_slugs=["ide-commandline-get", "arkts-overview", "arkts-layout-development-overview"],
    ),
    "harmonyos-guides-V5": Category(
        name="harmonyos-guides-V5",
        description="Versioned guides for API 5+",
        url_prefix="https://developer.huawei.com/consumer/cn/doc/harmonyos-guides-V5/",
        example_slugs=["source-obfuscation-V5", "cloud-development-V5"],
    ),
    "harmonyos-references": Category(
        name="harmonyos-references",
        description="API references (Kit APIs, system services)",
        url_prefix="https://developer.huawei.com/consumer/cn/doc/harmonyos-references/",
        example_slugs=["js-apis-display", "share-system-share"],
    ),
    "harmonyos-references-V5": Category(
        name="harmonyos-references-V5",
        description="Versioned API references for API 5+",
        url_prefix="https://developer.huawei.com/consumer/cn/doc/harmonyos-references-V5/",
        example_slugs=["development-intro-api-V5"],
    ),
    "harmonyos-faqs": Category(
        name="harmonyos-faqs",
        description="Frequently asked questions",
        url_prefix="https://developer.huawei.com/consumer/cn/doc/harmonyos-faqs/",
        example_slugs=["faqs-compiling-and-building-10", "faq-arkts-0001"],
    ),
}

# Predefined topic areas with curated seed slugs for crawl seeding
TOPIC_SEEDS: dict[str, TopicSeed] = {
    "arkts-migration": TopicSeed(
        name="arkts-migration",
        description="ArkTS migration from TypeScript: background, guide, and common cases",
        seeds=[
            "arkts-migration-background",
            "typescript-to-arkts-migration-guide",
            "arkts-more-cases",
        ],
        keywords=["arkts", "migration", "typescript", "adapt", "ts2arkts"],
    ),
    "cli-tools": TopicSeed(
        name="cli-tools",
        description="Command-line development: hdc, hvigor, ohpm, codelinter, build tools",
        seeds=[
            "ide-commandline-get",
            "command-line-tools-overview",
        ],
        keywords=[
            "command-line", "tool", "hdc", "hilog", "aa-", "bm-",
            "packing", "unpacking", "ide-commandline", "ide-software-install",
            "hvigor", "ohpm", "codelinter",
        ],
    ),
    "ui-components": TopicSeed(
        name="ui-components",
        description="ArkUI components, layout, and declarative UI development",
        seeds=[
            "arkts-layout-development-overview",
            "arkts-layout-development-stack-layout",
            "arkts-layout-development-flex-layout",
            "arkts-common-components-button",
        ],
        keywords=[
            "arkts", "layout", "component", "ui", "flex", "grid",
            "list", "swiper", "tabs", "navigation", "dialog",
            "button", "text", "image",
        ],
    ),
    "media": TopicSeed(
        name="media",
        description="Audio/video playback: AVPlayer, audio renderer, media services",
        seeds=[
            "using-avplayer-for-playback",
            "audio-playback-overview",
        ],
        keywords=[
            "media", "avplayer", "audio", "video", "player",
            "render", "playback", "camera", "image",
        ],
    ),
    "networking": TopicSeed(
        name="networking",
        description="Network management, HTTP requests, WebSocket",
        seeds=[
            "http-request",
        ],
        keywords=[
            "network", "http", "request", "websocket", "socket",
            "fetch", "download", "upload", "tls",
        ],
    ),
    "data-management": TopicSeed(
        name="data-management",
        description="Data persistence: preferences, relational store, distributed data",
        seeds=[
            "data-persistence-by-preferences",
            "data-persistence-by-rdb-store",
            "data-persistence-by-kv-store",
        ],
        keywords=[
            "data", "preferences", "database", "rdb", "relational",
            "distributed", "kv-store", "storage", "file", "persistence",
        ],
    ),
    "app-model": TopicSeed(
        name="app-model",
        description="Application model: UIAbility, lifecycle, Stage model, routing",
        seeds=[
            "uiability-overview",
            "uiability-lifecycle",
            "stage-model-development-overview",
        ],
        keywords=[
            "application", "ability", "model", "lifecycle", "uiability",
            "router", "navigation", "window", "stage",
        ],
    ),
    "security": TopicSeed(
        name="security",
        description="Security and crypto: HUKS, certificates, permission management",
        seeds=[
            "hukit-overview",
        ],
        keywords=[
            "security", "crypto", "hukit", "huks", "certificate",
            "permission", "encrypt", "sign", "key",
        ],
    ),
    "performance": TopicSeed(
        name="performance",
        description="Performance optimization: profiling, ArkTS optimization, memory",
        seeds=[
            "performance-overview",
        ],
        keywords=[
            "performance", "optimize", "profile", "memory",
            "speed", "benchmark", "improvement",
        ],
    ),
    "internationalization": TopicSeed(
        name="internationalization",
        description="Internationalization (i18n): localization, multi-language support",
        seeds=[
            "i18n-locale-culture",
        ],
        keywords=[
            "i18n", "internationalization", "localization", "locale",
            "language", "translate", "culture",
        ],
    ),
}


def get_topic_names() -> list[str]:
    """Return all available topic names."""
    return list(TOPIC_SEEDS.keys())


def get_topic(name: str) -> TopicSeed | None:
    """Get a topic seed by name."""
    return TOPIC_SEEDS.get(name)
