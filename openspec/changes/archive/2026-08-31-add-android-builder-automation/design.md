# Design Document: Android Builder Automation

## Context
See [proposal.md](proposal.md) for background and motivation.
The system needs to operate both as an in-terminal CLI tool and as a standalone GUI desktop application. It interfaces with local Node tooling (`npx eas-cli`), local filesystems, and the remote Google Drive v3 REST API.

## Goals / Non-Goals

**Goals:**
- Provide a modular, clean Python architecture where the core pipeline is decoupled from the user interfaces (CLI and GUI).
- Use modern Python (Python 3.12+ with `type | None` union types, no `Optional`).
- Package as a standard `pyproject.toml` with console scripts ready for `uv tool install .` or `uv run`.
- Resilient error handling when configuration, credentials, or project metadata are incomplete.

**Non-Goals:**
- Custom web server deployment / hosting; NiceGUI runs locally on `127.0.0.1` / native desktop window mode.
- Non-Expo build systems (e.g. raw Gradle projects without Expo).

## Architecture & Module Layout

```
android_builder/
├── __init__.py
├── config/
│   ├── __init__.py
│   ├── manager.py        # Validates and manages ~/.android-builder/{config.toml, service_account.json}
│   └── models.py         # Dataclasses / Pydantic schemas for AppConfig, ProjectEntry
├── core/
│   ├── __init__.py
│   ├── inspector.py      # Parses app.json for slug and version, fallback prompts
│   ├── builder.py        # Asynchronously executes EAS build and streams output
│   ├── renamer.py        # Finds generated .apk and renames to <slug>-v<version>.apk
│   ├── uploader.py       # Authenticates with Service Account and uploads to Google Drive
│   └── pipeline.py       # Orchestrates the full end-to-end workflow
├── cli/
│   ├── __init__.py
│   └── main.py           # Typer CLI entrypoint (`android-builder build`, `gui`, `doctor`)
└── gui/
    ├── __init__.py
    ├── app.py            # NiceGUI main window and page layout
    ├── components/       # Project list card, log console, settings modal
    └── state.py          # Reactive state manager for projects and build status
```

## Decisions

### 1. Unified Architecture with Shared Engine
- **Decision**: Decouple the pipeline logic into `android_builder.core.pipeline.BuildPipeline` which emits progress callbacks and log line events. Both Typer CLI and NiceGUI subscribe to these events.
- **Rationale**: Guarantees consistent behavior across CLI and GUI without duplicate code.
- **Alternatives Considered**: Separate CLI and GUI scripts (creates divergence risk).

### 2. Google Drive API with Service Account
- **Decision**: Use `google-api-python-client` and `google-auth` with a Service Account JSON key (`~/.android-builder/service_account.json`).
- **Rationale**: Fully headless, non-interactive authentication that never expires and requires no local browser redirect server or token refreshes.
- **Alternatives Considered**: OAuth2 user login (requires interactive browser popup on every initial session).

### 3. NiceGUI for Desktop Window
- **Decision**: Use `nicegui` for the graphical interface.
- **Rationale**: Python-native, reactive, clean UI components, simple async event loops, easily run as a native window (`native=True`) or local browser tab.
- **Alternatives Considered**: Tkinter / PyQt (outdated / heavy native dependencies).

### 4. Configuration Storage
- **Decision**: Store all global configs in `~/.android-builder/config.toml`.
- **Rationale**: Standard user home location, human-readable format, easy to inspect and edit manually.

## Risks / Trade-offs

- **[Risk] EAS CLI execution varies across environments (local npx vs global eas)**
  → *Mitigation*: Run `npx eas-cli build ...` which works out of the box regardless of whether `eas-cli` is installed globally.
- **[Risk] APK output name or location change in newer EAS versions**
  → *Mitigation*: The renamer searches the project root for newly created `.apk` files within the build timeframe and handles single and multi-apk edge cases gracefully.
- **[Risk] Target Google Drive folder not shared with Service Account**
  → *Mitigation*: Add pre-flight validation in `doctor` / pipeline to test folder access and show clear sharing instructions (`Share folder with <service_account_email>`).
