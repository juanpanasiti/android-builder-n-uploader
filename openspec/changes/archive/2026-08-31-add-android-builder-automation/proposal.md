# Proposal: Android Builder Automation

## Why
Building React Native Expo applications locally with EAS (`npx eas-cli build --platform android --profile preview --local`), identifying the resulting `.apk`, renaming it according to project metadata (`<slug>-v<version>.apk`), and uploading it to Google Drive is currently a manual, repetitive, and error-prone process. A unified global system tool is needed to fully automate this workflow with zero friction, providing both a direct terminal CLI command and a desktop NiceGUI window.

## Goals
- Provide a unified tool installable globally via `uv tool` (or executable via `uv run` / `uvx`).
- Provide an automatic configuration & credential validation mechanism located in `~/.android-builder/` (`config.toml` and `service_account.json`), presenting descriptive error messages with exact instructions if missing.
- Parse `app.json` in Expo project roots to extract `expo.slug` and `expo.version`, prompting interactively if values are missing or invalid.
- Execute local EAS preview builds (`npx eas-cli build --platform android --profile preview --local`) with live log streaming.
- Automatically find, rename (`<slug>-v<version>.apk`), and upload the generated APK to a configured Google Drive folder using Google Cloud Service Account authentication.
- Provide dual interaction modes: a CLI command for in-repo execution and a desktop NiceGUI window for managing multi-project builds.

## Non-Goals
- Cloud EAS builds (only local builds `--local` are in scope).
- iOS / IPA compilation (scoped strictly to Android preview APK builds).
- Multi-user remote authentication server (local Service Account credentials only).

## What Changes
- **New Project Structure**: Initialize a Python 3.12+ package managed by `uv` with Typer, Rich, NiceGUI, and Google API client dependencies.
- **Config & Credential Manager**: Centralized configuration handler at `~/.android-builder/` validating `config.toml` (drive folder id, project list) and `service_account.json`.
- **Project Inspector**: Module to parse and validate Expo `app.json`, with fallback prompts.
- **EAS Build Runner**: Async subprocess wrapper to execute local EAS builds and stream real-time output.
- **Artifact Handler**: Locator and renamer for generated APK files.
- **Google Drive Uploader**: Service Account-based Google Drive v3 client to upload APKs and return view links.
- **CLI Interface**: Typer-powered commands (`android-builder build`, `android-builder gui`, `android-builder config`).
- **NiceGUI Interface**: Visual dashboard allowing users to select projects, trigger builds, monitor logs, and view upload status.

## Capabilities

### New Capabilities
- `build-pipeline`: Core engine orchestrating config validation, `app.json` inspection, EAS build execution, artifact renaming, and Google Drive upload.
- `cli-interface`: Command-line interface with interactive prompts, formatted output, and terminal log streaming.
- `gui-interface`: Desktop NiceGUI dashboard for visual project selection, live log viewing, and one-click build triggering.

### Modified Capabilities
<!-- No existing capabilities to modify -->

## Constraints & Dependencies
- **Runtime**: Python >= 3.12, managed with `uv`.
- **System Dependencies**: Node.js / `npx` with `@expo/eas-cli` accessible in environment.
- **Google Cloud**: Google Cloud Project with Google Drive API enabled and a Service Account with write permissions to the destination folder.
- **Filesystem**: Config and credentials stored under `~/.android-builder/`.

## User Impact
- Developers can run `android-builder build` in any Expo project root to produce and upload APKs automatically in one step.
- Developers can open `android-builder gui` to manage their list of apps, inspect previous builds, and build without remembering CLI flags.
