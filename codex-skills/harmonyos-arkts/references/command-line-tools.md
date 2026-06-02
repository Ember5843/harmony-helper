# Command-Line Tools

Use this reference when validating HarmonyOS projects from a terminal, setting up CI, running Code Linter, installing dependencies with ohpm, or building with hvigorw.

For exact official details, query:

```bash
harmonyos-docs outline ide-commandline-get --json
harmonyos-docs assets ide-command-line-codelinter --json
harmonyos-docs outline ide-hvigor-commandline --json
harmonyos-docs outline ide-ohpm-install --json
harmonyos-docs outline ide-command-line-building-app --json
```

## Environment Checks

Before suggesting or running commands, inspect the project and local toolchain:

```bash
pwd
ls
find . -maxdepth 2 -name oh-package.json5 -o -name build-profile.json5 -o -name hvigorfile.ts
command -v codelinter
command -v ohpm
command -v hvigorw
node --version
java -version
```

If command-line tools are not on `PATH`, official docs place common tools such as `codelinter`, `hstack`, and `hvigorw` under the Command Line Tools `bin` directory. On macOS/Linux, add that `bin` directory to the shell profile:

```bash
export PATH=${COMMAND_LINE_TOOLS}/command-line-tools/bin:$PATH
```

Do not hard-code a global SDK path unless the repo already does. If a command needs DevEco SDK or command-line-tools paths, keep the path explicit in the command or environment variable.

## YourPipe Local Toolchain

For this workspace on Windows, prefer the checked local command-line tools under:

```powershell
C:\Users\dyzxp\Desktop\npp\command-line-tools
```

Known tool versions from `version.txt`:

- Command Line Tools: `6.1.1.268`
- hvigor: `6.24.1`
- ohpm: `6.1.2.268`
- codelinter: `6.0.240`
- HarmonyOS SDK: `6.1.1 Beta1`, API `24`

Useful executable entry points:

```powershell
C:\Users\dyzxp\Desktop\npp\command-line-tools\bin\hvigorw.bat
C:\Users\dyzxp\Desktop\npp\command-line-tools\bin\ohpm.bat
C:\Users\dyzxp\Desktop\npp\command-line-tools\bin\codelinter.bat
C:\Users\dyzxp\Desktop\npp\command-line-tools\bin\Emulator.bat
C:\Users\dyzxp\Desktop\npp\command-line-tools\bin\hstack.bat
```

The command-line tools package does not include `java.exe`. Use DevEco Studio's bundled JBR when packaging HAPs:

```powershell
$env:JAVA_HOME = "C:\Program Files\Huawei\DevEco Studio\jbr"
$env:PATH = "$env:JAVA_HOME\bin;$env:PATH"
```

If a previous Hvigor daemon was started without Java on `PATH`, stop it before rebuilding so the new environment is picked up:

```powershell
& "C:\Users\dyzxp\Desktop\npp\command-line-tools\bin\hvigorw.bat" --stop-daemon
```

Verified YourPipe HAP build command:

```powershell
cd C:\Users\dyzxp\Desktop\npp\YourPipe\Application
$env:JAVA_HOME = "C:\Program Files\Huawei\DevEco Studio\jbr"
$env:PATH = "$env:JAVA_HOME\bin;$env:PATH"
& "C:\Users\dyzxp\Desktop\npp\command-line-tools\bin\hvigorw.bat" --mode module -p module=entry@default -p product=default -p requiredDeviceType=phone assembleHap --analyze=normal --parallel --incremental
```

Expected HAP outputs:

```powershell
entry\build\default\outputs\default\entry-default-signed.hap
entry\build\default\outputs\default\entry-default-unsigned.hap
```

If `:entry:default@PackageHap` fails with `spawn java ENOENT`, Java is still not visible to the Hvigor process. Re-check `JAVA_HOME`, stop the daemon, then rerun the build.

## Code Linter

Official command format:

```bash
codelinter [options] [dir]
```

Common uses:

```bash
codelinter
codelinter entry/src/main/ets
codelinter -c code-linter.json5 .
codelinter -c code-linter.json5 . --fix
codelinter . -f json
codelinter . -f json -o build/codelinter-report.json
```

Use `--fix` only when the user asked for automatic fixes or the repo convention already does this. Prefer JSON output for CI or agent parsing.

When a lint result maps to ArkTS rules such as `arkts-no-any-unknown`, `arkts-no-props-by-index`, `arkts-no-decl-merging`, or `arkts-no-destruct-assignment`, use `arkts-syntax.md` for code rewrites and query official docs when the rule details matter:

```bash
harmonyos-docs search "arkts-no-any-unknown" --json
harmonyos-docs search "Code Linter <rule-name>" --json
```

## ohpm

Use `ohpm` for HarmonyOS package dependencies. Check package root and installed module location before editing dependency files:

```bash
ohpm --version
ohpm root
ohpm install
```

Common install forms:

```bash
ohpm install
ohpm install <pkg>
ohpm install <pkg>@<version>
ohpm install --registry <registry-url>
```

If package lookup or install fails, inspect:

- `oh-package.json5`
- `oh-package-lock.json5`
- `.ohpmrc`
- registry configuration
- package name/version casing
- whether local HAR/HSP paths exist

Useful official error-code lookups:

```bash
harmonyos-docs outline ide-ohpm-install-errorcode --json
harmonyos-docs outline ide-ohpm-errorcode-universal --json
harmonyos-docs outline ide-ohpm-ping-errorcode --json
```

For registry connectivity issues, official docs mention configuring registry with `ohpm config set registry <url>`. Use the repo or organization's expected registry; do not replace it casually.

## hvigorw

Official command format:

```bash
hvigorw [taskNames...] <options>
```

Common discovery commands:

```bash
hvigorw --help
hvigorw tasks
hvigorw taskTree
```

Common build patterns:

```bash
hvigorw assembleHap
hvigorw assembleApp
hvigorw clean
hvigorw assembleHap --analyze=normal
hvigorw assembleHap --analyze=normal --config properties.hvigor.analyzeHtml=true
```

Project-specific tasks and products vary. Prefer commands already present in README, scripts, CI config, or prior successful terminal history. If the repo uses product/build mode parameters, preserve that shape:

```bash
hvigorw assembleApp -p product=default -p buildMode=debug --no-daemon
```

Performance options can be command-line flags or `hvigor-config.json5` settings:

```bash
hvigorw <task> --parallel
hvigorw <task> --no-parallel
hvigorw <task> --incremental
hvigorw <task> --no-incremental
```

Use `--no-daemon` in automated or agent-run builds when a lingering daemon would make diagnostics harder or keep processes alive.

## CI Flow

For command-line validation, prefer this order:

1. Confirm toolchain and paths.
2. Install dependencies with `ohpm install`.
3. Run `codelinter` with the repo's `code-linter.json5`.
4. Run `hvigorw` build task that matches the target artifact.
5. Capture JSON reports and build logs when available.

Example shape:

```bash
ohpm install
codelinter -c code-linter.json5 . -f json -o build/codelinter-report.json
hvigorw assembleHap --no-daemon
```

## Error Triage

Use the error text to route investigation:

- ArkTS syntax/lint: search the exact `arkts-*` rule and read `arkts-syntax.md`.
- Resource names or JSON5 schema: read `resources-json5.md`.
- Dependency install: inspect `oh-package.json5`, lockfile, `.ohpmrc`, and ohpm error-code docs.
- Task missing or build mode/product mismatch: inspect `hvigorfile.ts`, `build-profile.json5`, and run `hvigorw tasks`.
- Native/CMake/Ninja failure: read `native-napi.md` and inspect `entry/src/main/cpp`.
- Build memory/performance: try official Build Analyzer docs and `--analyze=normal`.

Useful official lookups:

```bash
harmonyos-docs outline ide-hvigor-faqs --json
harmonyos-docs outline ide-hvigor-errorcode-00305 --json
harmonyos-docs search "<exact error message>" --json
```
