"""Configuration via environment variables."""

from __future__ import annotations

import os
from pathlib import Path

# SQLite database directory
CACHE_DIR = Path(
    os.environ.get("HARMONYOS_DOCS_TOOLS_CACHE_DIR", Path.home() / ".cache" / "harmonyos-docs-tools")
).expanduser()

# Document staleness threshold (days)
TTL_DAYS = int(os.environ.get("HARMONYOS_DOCS_TOOLS_TTL_DAYS", "7"))

# Default language for API requests
DEFAULT_LANGUAGE = os.environ.get("HARMONYOS_DOCS_TOOLS_LANGUAGE", "cn")

# Log level for crawler and CLI diagnostics.
LOG_LEVEL = os.environ.get("HARMONYOS_DOCS_TOOLS_LOG_LEVEL", "info").upper()

# DocumentPortal API endpoint
API_URL = (
    "https://svc-drcn.developer.huawei.com/community/servlet/consumer/cn/documentPortal/getDocumentById"
)

# Base URL for resolving relative HarmonyOS doc links
DOC_BASE = "https://developer.huawei.com"
