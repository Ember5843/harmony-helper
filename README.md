# Harmony Helper

Harmony Helper contains installable development tools for HarmonyOS work:

- `harmonyos-docs-tools/`: a Python CLI/library for searching, fetching, caching, and extracting Huawei HarmonyOS developer documentation.
- `codex-skills/harmonyos-arkts/`: a Codex skill for ArkTS/ArkUI syntax constraints, migration patterns, and Native NAPI bridge guidance.
- `harmonyos-arkts-guide/`: a HarmonyOS sample project and long-form guide kept outside the skill entry path.

## HarmonyOS Docs Tools

Install and test:

```bash
cd harmonyos-docs-tools
uv sync --extra dev
uv run python -m pytest -q
```

Run the CLI:

```bash
cd harmonyos-docs-tools
uv run harmonyos-docs search avplayer --json
```

Useful commands:

- `harmonyos-docs search <query>`: search Huawei developer docs online.
- `harmonyos-docs search <query> --local`: search the local cache.
- `harmonyos-docs fetch <slug>`: fetch a document by slug and return Markdown.
- `harmonyos-docs assets <slug>`: extract code blocks, images, and links.
- `harmonyos-docs outline <slug>`: return metadata, anchors, labels, and update info.
- `harmonyos-docs cache stats|clear-stale|clear-all`: manage the cache.
- `harmonyos-docs seed <topic>`: prefetch related documents.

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
