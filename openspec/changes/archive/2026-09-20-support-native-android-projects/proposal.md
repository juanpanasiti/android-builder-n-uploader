# Proposal: Support Native Android Projects and Direct APK Upload

## Why

Currently, Android Builder only supports React Native Expo projects built through EAS CLI. Users who develop native Android applications in Android Studio (or pure Gradle-based Android projects) need a streamlined way to detect already-built APK artifacts (`app/debug/`, `app/release/`, etc.), extract metadata from Gradle's `output-metadata.json`, and upload them directly to Google Drive with standardized names—without executing a build step and without altering original local files on disk.

## Goals

- Scan a configured directory containing pure/native Android projects (e.g., `~/AndroidStudioProjects`).
- Automatically detect pure Android projects by recognizing Gradle structure (`build.gradle`, `build.gradle.kts`, `settings.gradle(.kts)`, `gradlew`) and the `app/` module folder.
- Detect generated APK artifacts and parse Gradle's `output-metadata.json` from `app/<variant>/` and `app/build/outputs/apk/<variant>/`.
- Extract project metadata:
  - App name from the last segment of `applicationId` (e.g., `galicare` from `com.giosoft.galicare`).
  - Version name from `elements[0].versionName` (e.g., `0.8.1`).
  - Variant name from `variantName` (e.g., `debug`, `release`).
- Format the Google Drive destination filename as `{app_name}-v{version}-{variant}.apk` (e.g., `galicare-v0.8.1-debug.apk`).
- Upload the APK to the configured Google Drive folder while keeping the original file intact on disk (no local renaming).
- Display native Android project cards in the GUI featuring:
  - Project folder name as card title (e.g., `GaliCare`).
  - Extracted app icon from `app/src/main/res/mipmap-xxxhdpi/ic_launcher.webp` (with fallback to other mipmap densities/assets).
  - An "Android Native" badge.
  - Dedicated upload buttons for each detected variant (e.g., "Upload Debug", "Upload Release").
  - Warning/badge when no APKs have been generated yet.
- Persist the native Android projects directory path in `~/.android-builder/config.toml` and allow editing it in the Global Settings dialog.

## Non-Goals

- Compiling or executing Gradle builds (e.g., running `./gradlew assembleRelease`) for native Android projects; compilation remains the responsibility of Android Studio or the developer.
- Renaming or deleting the original `.apk` or `output-metadata.json` files on the local filesystem.
- Managing Gradle signing keys or build keystores.

## User Impact

- Developers working with native Android projects can effortlessly distribute their generated debug and release APKs to Google Drive.
- The GUI seamlessly lists both Expo projects and native Android projects from the configured workspace root.
- Existing Expo build workflows remain completely unaffected.

## Known Constraints & Dependencies

- Requires access to local files in the configured Android projects directory.
- `output-metadata.json` must follow the Android Gradle Plugin (AGP) format (schema versions 2/3).
- Google Drive credentials and folder ID must be configured as per existing application requirements.

## What Changes

- Add `android_projects_dir` configuration setting to `AppConfig` and `ConfigManager`.
- Introduce a native Android project inspector (`NativeProjectInspector`) to identify Android project roots, extract icons from `mipmap` resources, and inspect available APK variants from `output-metadata.json`.
- Add upload action for native APK artifacts through `GoogleDriveUploader` using the target name override so original files are not renamed on disk.
- Update NiceGUI desktop interface:
  - Add "Android Projects Directory" input in Global Settings dialog.
  - Render native Android project cards with project directory title, `ic_launcher.webp` icon, and separate variant upload buttons.
  - Stream upload progress and display Google Drive download link upon completion.

## Capabilities

### New Capabilities
- `native-android-support`: Discovery, metadata parsing, icon extraction, and direct Google Drive uploading for native Android Gradle projects and their APK artifacts without renaming local files.

### Modified Capabilities
- `gui-interface`: Rendering native Android project cards with variant-specific upload controls, displaying native app icons, and managing the `android_projects_dir` setting.

## Impact

- `android_builder/config/models.py`: Add `android_projects_dir: str = ""` to `AppConfig`.
- `android_builder/config/manager.py`: Handle loading, validation, and saving of `android_projects_dir`.
- `android_builder/core/native_inspector.py`: New module for native Android project detection, APK metadata parsing, and icon extraction.
- `android_builder/core/uploader.py` / `pipeline.py`: Reusable direct upload routine for pre-built APKs without build/rename steps.
- `android_builder/gui/app.py`: Project list rendering logic updated to scan and display native Android projects alongside Expo projects.
- `README.md` and version bump.
