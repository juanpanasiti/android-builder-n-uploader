# Tasks

## 1. Configuration & Models

- [x] 1.1 Add `android_projects_dir` field to `AppConfig` in `android_builder/config/models.py` and verify configuration loads with default empty string.
- [x] 1.2 Update `ConfigManager` in `android_builder/config/manager.py` to handle `android_projects_dir` persistence and validation.

## 2. Native Project Inspector & Artifact Parsing

- [x] 2.1 Implement `NativeProjectMetadata`, `NativeVariantArtifact`, and `NativeProjectInspector` in `android_builder/core/native_inspector.py` to identify pure Android projects and extract launcher icon from `app/src/main/res/mipmap-xxxhdpi/ic_launcher.webp` (with fallbacks).
- [x] 2.2 Implement `output-metadata.json` scanning and parsing in `NativeProjectInspector` for `app/<variant>/` and `app/build/outputs/apk/<variant>/`, generating target name `{appName}-v{versionName}-{variantName}.apk` without renaming files on disk.
- [x] 2.3 Implement directory scanner method in `NativeProjectInspector` to inspect child subdirectories of `android_projects_dir` and return detected native projects.

## 3. Direct APK Upload Flow

- [x] 3.1 Implement a direct upload routine using `GoogleDriveUploader.upload_apk` with `target_name` override so local files remain intact.
- [x] 3.2 Wire upload progress and console logging for native APK uploads.

## 4. GUI Enhancements

- [x] 4.1 Update the Global Settings modal in `android_builder/gui/app.py` to include the Android Projects Directory input and persist changes.
- [x] 4.2 Update `refresh_projects()` in `android_builder/gui/app.py` to scan `android_projects_dir` and render native Android project cards with folder name title, launcher icon, and "Android Native" badge.
- [x] 4.3 Add independent variant upload buttons (e.g., "Upload Debug", "Upload Release") to native Android project cards, or display an indicator when no APK is generated.
- [x] 4.4 Connect variant upload button clicks to direct upload execution, updating console logs, progress indicators, and displaying Google Drive file links upon completion.

## 5. Testing & Quality Assurance

- [x] 5.1 Create unit tests in `tests/test_native_inspector.py` covering native Android project detection, icon extraction, and `output-metadata.json` parsing.
- [x] 5.2 Create unit tests in `tests/test_config.py` verifying `android_projects_dir` persistence and default values.
- [x] 5.3 Run full test suite with `pytest` and verify all tests pass.

## 6. Documentation & Final Validation

- [x] 6.1 Update version in `pyproject.toml` and `android_builder/__init__.py`.
- [x] 6.2 Review and update `README.md` to document native Android project scanning, configuration, and direct APK uploading.
- [x] 6.3 Execute final validation to verify that all requirements from `proposal.md` and spec deltas are satisfied.
