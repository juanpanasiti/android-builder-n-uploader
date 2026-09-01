# Implementation Tasks: Android Builder Automation

## 1. Project Initialization & Packaging

- [x] 1.1 Initialize project structure with `pyproject.toml`, set initial version to `0.1.0`, define dependencies (Typer, Rich, NiceGUI, google-api-python-client, google-auth, pydantic, tomli-w), and verify installation with `uv sync`.
- [x] 1.2 Configure CLI entrypoints (`android-builder` and `ab`) in `pyproject.toml` and verify script registration.

## 2. Configuration & Credential Management

- [x] 2.1 Implement `ConfigManager` and Pydantic schemas in `android_builder/config/` for managing `~/.android-builder/config.toml` and `~/.android-builder/service_account.json`.
- [x] 2.2 Implement validation checks that provide formatted error messages, template output, and clean exit code 1 when credentials or configs are missing.

## 3. Core Engine Implementation

- [x] 3.1 Implement `ProjectInspector` in `android_builder/core/inspector.py` to parse `app.json` for `expo.slug` and `expo.version`, with interactive fallback prompts when missing.
- [x] 3.2 Implement `EasBuildRunner` in `android_builder/core/builder.py` to execute `npx eas-cli build --platform android --profile preview --local` asynchronously and stream output lines via callbacks.
- [x] 3.3 Implement `ArtifactRenamer` in `android_builder/core/renamer.py` to locate the newly generated `.apk` and rename it to `<slug>-v<version>.apk`.
- [x] 3.4 Implement `GoogleDriveUploader` in `android_builder/core/uploader.py` using Service Account credentials to upload APKs to the configured target folder and retrieve the web view link.
- [x] 3.5 Implement `BuildPipeline` orchestrator in `android_builder/core/pipeline.py` combining inspection, building, renaming, and uploading into an event-driven workflow.

## 4. Command-Line Interface (CLI)

- [x] 4.1 Implement Typer CLI commands in `android_builder/cli/main.py` (`build`, `doctor`, `gui`) with rich terminal progress bars, colored status badges, and interactive prompts.
- [x] 4.2 Connect CLI `build` command to `BuildPipeline` with real-time terminal output streaming and verify execution from project root.

## 5. Graphical User Interface (NiceGUI)

- [x] 5.1 Implement NiceGUI layout, project cards, and state manager in `android_builder/gui/app.py` for adding, listing, and removing Expo project paths.
- [x] 5.2 Implement live build trigger, real-time log viewer modal/panel, and Google Drive link display upon build completion in the GUI.

## 6. Testing & Quality Assurance

- [x] 6.1 Create unit tests for `ConfigManager`, `ProjectInspector`, and `ArtifactRenamer` under `tests/` and verify with `pytest`.
- [x] 6.2 Create integration mock tests for `BuildPipeline` and `GoogleDriveUploader` verifying end-to-end event flow.
- [x] 6.3 Run test suite and linting with `pytest` and verify 100% pass rate.

## 7. Documentation & Final Validation

- [x] 7.1 Create and update `README.md` with installation guides (`uv tool install .`), configuration instructions (Google Service Account setup & `config.toml`), CLI usage examples, and NiceGUI usage instructions.
- [x] 7.2 Verify package versioning in `pyproject.toml` and `android_builder/__init__.py`.
- [x] 7.3 Perform final end-to-end verification validating all requirements and acceptance criteria established in the proposal and specs.
