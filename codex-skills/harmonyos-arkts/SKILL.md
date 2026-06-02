---
name: harmonyos-arkts
description: HarmonyOS ArkTS and ArkUI development guidance for Codex. Use when creating, editing, reviewing, or migrating HarmonyOS NEXT/OpenHarmony app code, ArkTS UI components, Hvigor/ohpm project files, resource files, or Native C/C++ NAPI bridge code; use especially when converting TypeScript/JavaScript patterns to ArkTS-safe syntax or enforcing ArkTS language restrictions.
---

# HarmonyOS ArkTS

Use this skill when working on HarmonyOS app code. Prefer the repository's existing ArkTS, ArkUI, Hvigor, resource, and NAPI patterns before introducing new structure.

## Workflow

1. Inspect nearby `.ets`, `.json5`, `oh-package.json5`, `build-profile.json5`, `CMakeLists.txt`, and native files before editing.
2. Write ArkTS with explicit types and static structure. Avoid JavaScript-style dynamic patterns even when they would be valid TypeScript.
3. For unknown HarmonyOS APIs or page behavior, query the configured HarmonyOS docs MCP before guessing:
   - `search_online` for official document discovery.
   - `fetch_doc` or `get_doc_by_url` for full official Markdown.
   - `get_doc_assets` for code snippets, images, and links.
   - `get_doc_outline` for anchors, labels, and update metadata.
4. Validate changes with the project's existing build/test command when available.

## References

Read only the needed reference:

- `references/arkts-syntax.md`: ArkTS restrictions and safe replacements for TypeScript/JavaScript idioms.
- `references/migration-patterns.md`: Patterns for converting web/React/JS thinking to ArkUI declarative UI and ArkTS state.
- `references/native-napi.md`: Adding or changing C/C++ NAPI libraries called from ArkTS.

## Core Rules

- Do not use `any`, `unknown`, implicit dynamic object shapes, prototype manipulation, `eval`, dynamic property creation, or JavaScript reflection-heavy patterns.
- Declare `interface` or `class` types for object literals, arrays of objects, function parameters, and return values.
- Prefer `let`/`const`; do not use `var`.
- Use ArkUI state decorators and declarative rendering instead of DOM-style mutation.
- Keep resources in HarmonyOS resource files when they are app strings, colors, media, profiles, or module metadata.
