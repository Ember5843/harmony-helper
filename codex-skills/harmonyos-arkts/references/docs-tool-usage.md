# HarmonyOS Docs Tool Usage

Use this reference when official HarmonyOS API facts are needed.

## Commands

Search online official docs:

```bash
harmonyos-docs search avplayer --json
```

Search local cache only:

```bash
harmonyos-docs search avplayer --local --json
```

Fetch a full document:

```bash
harmonyos-docs fetch using-avplayer-for-playback
```

Extract code blocks, images, and links:

```bash
harmonyos-docs assets using-avplayer-for-playback --json
```

Show metadata and anchors:

```bash
harmonyos-docs outline using-avplayer-for-playback --json
```

Seed a topic for local search:

```bash
harmonyos-docs seed media --max-pages 20 --json
```

## Use Rules

- Use online search first when exact API behavior, names, version labels, permissions, or component attributes matter.
- Use `fetch` only after identifying a relevant slug.
- Use `assets` when examples or diagrams are needed, because output is clipped by default.
- Use `seed` when online search is unavailable or a topic will be searched repeatedly.
