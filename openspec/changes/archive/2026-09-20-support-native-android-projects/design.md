# Design: Native Android Support and Direct APK Upload

## Context

The current `android-builder` architecture is centered around React Native Expo projects (`app.json`), where `BuildPipeline` orchestrates an EAS build subprocess, renames the output APK locally, and uploads it to Google Drive.
Native Android projects (created in Android Studio with Gradle) already produce signed or unsigned APKs directly in `app/<variant>/` or `app/build/outputs/apk/<variant>/`, accompanied by an Android Gradle Plugin `output-metadata.json` descriptor.

This design introduces native Android project scanning, metadata extraction from `output-metadata.json`, and direct uploading to Google Drive without modifying local files.

## Goals / Non-Goals

**Goals:**
- Provide a `NativeProjectInspector` class to detect native Android projects, extract app icons from `mipmap` resources, and discover generated APK variants from `output-metadata.json`.
- Implement a dedicated upload flow that sets `target_name` in `GoogleDriveUploader` so the APK arrives in Google Drive as `{appName}-v{versionName}-{variantName}.apk` without renaming the file on disk.
- Extend `AppConfig` to store `android_projects_dir`.
- Update the NiceGUI desktop interface to scan `android_projects_dir`, render native Android project cards, and provide variant-specific upload buttons.

**Non-Goals:**
- Invoking Gradle (`./gradlew`) to build or assemble native projects.
- Altering the existing EAS build pipeline for Expo projects.

## Decisions

### 1. Dedicated `NativeProjectInspector` vs Modifying `ProjectInspector`
- **Choice**: Create a separate `NativeProjectInspector` class in `android_builder/core/native_inspector.py`.
- **Rationale**: Keeps Expo-specific logic (`app.json`, EAS profiles) cleanly separated from Gradle-specific logic (`build.gradle`, `output-metadata.json`, `mipmap` resources).
- **Alternative considered**: Extending `ProjectInspector` with polymorphic behavior. Rejected because the metadata sources, build tools, and artifact lifecycles share very little overlap.

### 2. Output Metadata Parsing & File Naming
- **Choice**: Parse `output-metadata.json` for each variant folder under `app/`.
  - Application Name: `applicationId.split(".")[-1]` (e.g., `com.giosoft.galicare` -> `galicare`). If no dot exists, use `applicationId` directly.
  - Version: `elements[0].versionName` (with fallback to folder or "1.0.0").
  - Variant: `variantName` (e.g., `debug`, `release`).
  - Target Drive Name: `{app_name}-v{version}-{variant}.apk`.
- **Location precedence**: Check `app/<variant>/output-metadata.json` (signed APKs) and `app/build/outputs/apk/<variant>/output-metadata.json` (standard Gradle build directory).
- **Alternative considered**: Regex parsing `build.gradle.kts` for `versionName` and `applicationId`. Rejected because `output-metadata.json` represents the ground truth of the compiled artifact and is guaranteed to match the generated `.apk`.

### 3. Uploading Without Local Renaming
- **Choice**: Invoke `GoogleDriveUploader.upload_apk(apk_path, target_name=target_drive_name)`.
- **Rationale**: The `uploader.upload_apk` implementation already supports `target_name` by setting the Google Drive resource name in `file_metadata["name"]` while streaming from `apk_path`. This guarantees that the original file on disk (e.g., `app-debug.apk`) is never renamed or moved.

### 4. Icon Resolution
- **Choice**: Look for `app/src/main/res/mipmap-xxxhdpi/ic_launcher.webp` first, then fall back to other densities (`xxhdpi`, `xhdpi`, `hdpi`, `mdpi`) and formats (`ic_launcher.png`, `ic_launcher_round.webp`).
- **Data format**: Convert the image bytes directly to a Base64 data URI (`data:image/webp;base64,...`) for instant rendering in NiceGUI without temporary files or static server mounts.

### 5. UI Layout & Settings
- **Choice**:
  - Add `android_projects_dir` to Global Settings modal.
  - In `refresh_projects()`, scan `android_projects_dir` (if configured) and list discovered native projects.
  - Native project cards display:
    - Project folder name as title (e.g., `GaliCare`).
    - "Android Native" badge.
    - Launcher icon.
    - Path label.
    - Independent action buttons for each variant: e.g., `Upload Debug (v0.8.1)` and `Upload Release (v0.8.1)`.
    - If no APKs are found, display `No APK found in app/`.

## Risks / Trade-offs

- **[Risk] `output-metadata.json` missing or corrupt** → Mitigation: Validate JSON structure safely; if missing or invalid, fall back to searching for `*.apk` files directly in `app/` and extracting name/version from the folder or project directory.
- **[Risk] Large directory scan slowing down GUI startup** → Mitigation: Only scan immediate child subdirectories of `android_projects_dir` (depth 1) and check for `app/` before reading files.
