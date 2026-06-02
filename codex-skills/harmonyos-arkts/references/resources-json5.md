# Resources And JSON5

Use this reference when editing `resources/`, `module.json5`, `app.json5`, `build-profile.json5`, or package metadata.

## Resource Files

- App strings usually live under `resources/base/element/string.json`.
- Colors usually live under `resources/base/element/color.json` and dark overrides under `resources/dark/element/color.json`.
- Media assets live under `resources/base/media/`.
- Profile JSON files live under `resources/base/profile/`.

Prefer resource references for user-facing strings, colors, media, and app metadata when the surrounding project does.

## JSON5 Editing

- Preserve JSON5 syntax and comments.
- Keep trailing commas consistent with the file.
- Do not rewrite whole metadata files for a small change.
- Maintain module names, ability names, labels, icons, and profile paths consistently across files.

## Common Files

- `AppScope/app.json5`: app-level bundle and icon/label metadata.
- `entry/src/main/module.json5`: module, ability, page, and permission metadata.
- `build-profile.json5`: project/module build configuration.
- `oh-package.json5`: package name, dependencies, and native package metadata.
- `resources/base/profile/main_pages.json`: page route list for ArkUI pages.

## Checks

- If adding a page, update both the source file and relevant page/profile route list.
- If adding media or strings, ensure resource names are valid identifiers and references match exactly.
- For permissions, verify official permission names and required declarations with `harmonyos-docs search permission --json`.
