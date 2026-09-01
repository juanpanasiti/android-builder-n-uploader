# Android Builder

Automated tool to build React Native Expo Android applications locally using EAS CLI, rename the resulting `.apk` with project metadata, and upload it directly to a designated Google Drive folder.

Provides both a powerful terminal CLI (`android-builder` / `ab`) and a desktop NiceGUI window (`ab gui`).

---

## Features

- **Automated Local EAS Builds**: Triggers `npx eas-cli build --platform android --profile preview --local` with real-time output streaming.
- **Smart Project Inspection & App Icons**: Extracts `expo.slug`, `expo.version`, and resolves app icons from `app.json` or project assets (`assets/icon.png`, `assets/adaptive-icon.png`).
- **Sequential Build Queue (FIFO)**: Queue multiple projects with a safe concurrency limit of 1 to prevent CPU and RAM exhaustion.
- **Per-Project Status & Adaptive Controls**: Real-time project card indicators (`En cola #X`, `Compilando (EAS)...`, `Subiendo a Drive...`, `Éxito`, `Error`, `Cancelado`) with state-aware action buttons (`Build & Upload`, `Cancelar Cola`, `Cancelar Build`).
- **Clean Subprocess Cancellation**: Cancel queued or running builds safely, terminating the entire EAS/Node/Gradle process group without leaving orphaned background processes.
- **Automatic Artifact Renaming**: Renames the generated APK to `<slug>-v<version>.apk` (e.g. `baby-care-v1.3.0.apk`).
- **Google Drive Upload**: Headless upload to your target Google Drive folder using OAuth 2.0 or Google Cloud Service Accounts.
- **Unified Dual Interface**:
  - **CLI**: Run `android-builder build` (or alias `ab`) directly in any Expo project root.
  - **NiceGUI Desktop UI**: Run `android-builder gui` to manage multiple projects, queue builds, cancel tasks, and stream live build logs.
- **Pre-flight Doctor & Config Validation**: Checks all dependencies, credentials, and API access with helpful setup guidance if missing.

---

## Installation

Install globally using `uv`:

```bash
uv tool install .
```

Or run directly without permanent installation:

```bash
uvx --from . android-builder --help
```

---

## Configuration & Credentials Setup

Android Builder stores global configuration and credentials under `~/.android-builder/`.

### 1. Place Service Account JSON Key (or OAuth 2.0 Login)
Create a Service Account in your Google Cloud Project with the **Google Drive API** enabled. Download the JSON key file and place it at:

```
~/.android-builder/service_account.json
```

Or authenticate with your Google account using OAuth 2.0:
```bash
ab auth login
```

### 2. Create `config.toml`
Create `~/.android-builder/config.toml` with your Google Drive Folder ID:

```toml
# ~/.android-builder/config.toml
drive_folder_id = "1a2b3c4d5e6f7g8h9i0j_YOUR_FOLDER_ID"
naming_template = "{slug}-v{version}.apk"
```

### 3. Share Google Drive Folder
If using a Service Account, in Google Drive right-click your target folder, click **Share**, and grant **Editor** access to the Service Account's `client_email` address.

---

## Usage

### 1. Check Environment & Configuration (`doctor`)

```bash
android-builder doctor
# or
ab doctor
```

### 2. Build & Upload from Terminal (`build`)

Inside any Expo project root directory:

```bash
cd /path/to/my-expo-app
ab build
```

Or specifying the project path and custom profile:

```bash
ab build /path/to/my-expo-app --profile preview
```

### 3. Launch Desktop GUI Window (`gui`)

```bash
android-builder gui
# or
ab gui
```
By default, `ab gui` opens in a **native desktop window** (GTK / WebKit). To open in your default web browser instead, run:
```bash
ab gui --browser
```

### 4. Install Desktop Shortcut (`install-desktop`)

To add Android Builder to your system application launcher (GNOME, KDE, app menus, dock):

```bash
ab install-desktop
```

This creates a desktop entry at `~/.local/share/applications/android-builder.desktop` and installs the official high-resolution application icon. You can also install or update the shortcut from the **Desktop Shortcut** button directly inside the GUI header bar.

---

## CLI Reference

```
Usage: ab [OPTIONS] COMMAND [ARGS]...

Commands:
  build            Build local Android APK with EAS, rename, and upload to Drive.
  doctor           Check configuration files, OAuth & Service Account credentials.
  gui              Launch the native desktop UI (or web UI with --browser).
  auth             Manage Google Drive authentication (OAuth 2.0 user login).
  install-desktop  Install system desktop shortcut (.desktop) and application icon.

Options:
  -v, --version    Show version and exit.
  --help           Show this message and exit.
```

---

## License
MIT
