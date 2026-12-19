# Android Builder

Automated tool to build React Native Expo Android applications locally using EAS CLI, manage and scan pure native Android Studio / Gradle projects, rename resulting APKs with project metadata, and upload artifacts directly to Google Drive.

Provides both a powerful terminal CLI (`android-builder` / `ab`) and a desktop NiceGUI window (`ab gui`).

---

## Features

- **Automated Local EAS Builds**: Triggers `npx eas-cli build --platform android --profile preview --local` with real-time output streaming for Expo projects.
- **Native Android Project Support**: Automatically scans a configured root directory (e.g. `~/AndroidStudioProjects`) for pure Android Gradle projects (`build.gradle`, `settings.gradle`, `gradlew`, `app/`).
- **Pre-Built APK & Metadata Detection**: Discovers compiled APKs and parses Android Gradle Plugin `output-metadata.json` files (`app/<variant>/` and `app/build/outputs/apk/<variant>/`).
- **Direct Drive Upload Without Local Renaming**: Uploads pre-built native APKs as `{appName}-v{versionName}-{variantName}.apk` to Google Drive while keeping original files on disk completely untouched.
- **Smart Project Inspection & App Icons**:
  - Expo: Extracts `expo.slug`, `expo.version`, and resolves icons from `app.json` or project assets.
  - Native Android: Extracts launcher icons from `app/src/main/res/mipmap-xxxhdpi/ic_launcher.webp` (with multi-density fallbacks) and renders them in the UI.
- **Sequential Build Queue (FIFO)**: Queue multiple projects with a safe concurrency limit of 1 to prevent CPU and RAM exhaustion.
- **Per-Project Status & Adaptive Controls**: Real-time project card indicators and action buttons (Expo: `Build & Upload`, Native Android: `Subir Debug`, `Subir Release`).
- **GUI Project Organization**: Pin favorite Expo or native Android projects to the top, reorder items within favorite/non-favorite groups (`↑` / `↓`), and hide inactive projects with a `"Ver ocultos"` toggle (active queued/building/uploading projects stay visible until finished).
- **Clean Subprocess Cancellation**: Cancel queued or running builds safely, terminating the entire EAS/Node/Gradle process group without leaving orphaned background processes.
- **Google Drive Upload**: Headless upload to an automatically resolved or created per-app subfolder inside your target Google Drive folder using OAuth 2.0 or Google Cloud Service Accounts.
- **Unified Dual Interface**:
  - **CLI**: Run `android-builder build` (or alias `ab`) directly in any project root.
  - **NiceGUI Desktop UI**: Run `android-builder gui` to manage multiple projects, queue builds, upload native APKs, and stream live build logs.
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
android_projects_dir = "/home/user/AndroidStudioProjects"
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
