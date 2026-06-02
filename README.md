# Harmony Helper

Harmony Helper contains two installable development tools for HarmonyOS work:

- `harmonyos-docs-mcp/`: an MCP server for searching, fetching, caching, and extracting Huawei HarmonyOS developer documentation.
- `codex-skills/harmonyos-arkts/`: a Codex skill for ArkTS/ArkUI syntax constraints, migration patterns, and Native NAPI bridge guidance.

## HarmonyOS Docs MCP

Install and test:

```bash
cd harmonyos-docs-mcp
uv sync --extra dev
uv run python -m pytest -q
```

Run the MCP server:

```bash
cd harmonyos-docs-mcp
uv run harmonyos-docs-mcp
```

Useful MCP tools:

- `search_online`: search Huawei developer docs online.
- `fetch_doc`: fetch a document by slug and return Markdown.
- `get_doc_assets`: extract code blocks, images, and links from a document.
- `get_doc_outline`: return metadata, anchors, labels, and update info.
- `search_docs`: search the local cache.
- `seed_catalog` / `crawl_topic`: prefetch related documents.

## Codex Skill

The installable skill lives at:

```text
codex-skills/harmonyos-arkts
```

Install it into Codex by copying or symlinking that directory into your Codex skills directory, for example:

```bash
mkdir -p ~/.codex/skills
cp -R codex-skills/harmonyos-arkts ~/.codex/skills/
```

The skill keeps `SKILL.md` short and loads detailed guidance from `references/` only when needed.
