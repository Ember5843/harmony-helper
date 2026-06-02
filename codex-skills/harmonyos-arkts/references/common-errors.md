# Common Errors

Use this reference when diagnosing HarmonyOS, ArkTS, ArkUI, Hvigor, ohpm, or native build failures.

## ArkTS Type Errors

- Inline object return types or anonymous nested object shapes: define a named `interface`.
- `any` or `unknown`: replace with explicit union, generic, interface, or class.
- Dynamic property creation: model all properties up front.
- Unsupported utility types: replace with a small explicit interface.

## ArkUI Refresh Issues

- Mutating nested fields may not refresh the expected UI. Replace the state object or array item explicitly when needed.
- Missing stable keys in `ForEach` can cause stale rows or reorder issues.
- Child state updates should use `@Link` or typed callbacks when parent-owned data changes.

## Resource And Metadata Errors

- Resource names must match references exactly.
- Page routes must be listed in the project profile when the app uses a page registry.
- Ability names, module names, labels, and icons must remain consistent across JSON5 files.

## Native NAPI Errors

- ArkTS import path, `.d.ts` package, CMake target, and module registration name must align.
- Validate native argument count/types before conversion.
- Update mocks when tests or previews import native modules.

## Command-Line Build Errors

- `arkts-*` lint/compiler rules: search the exact rule, then use `arkts-syntax.md`.
- `ohpm install` errors: inspect package name/version, `.ohpmrc`, registry, local HAR/HSP paths, and `oh-package.json5`.
- `Task xxx was not found`: run `hvigorw tasks` or `hvigorw taskTree`, then inspect `hvigorfile.ts`.
- `Unknown resource name` or JSON5 schema failures: inspect resource paths and metadata files with `resources-json5.md`.
- Build memory/performance issues: use `hvigorw <task> --analyze=normal` and check Build Analyzer docs.

For command syntax and CI flow, read `command-line-tools.md`.

## Docs Check

When an error mentions an official API, permission, component attribute, or SDK version rule, query:

```bash
harmonyos-docs search "<error keyword>" --json
```
