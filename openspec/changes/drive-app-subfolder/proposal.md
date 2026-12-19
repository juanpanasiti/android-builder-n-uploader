# Proposal

## Why

Currently, all APK uploads—from both Expo builds and native Android projects—are placed flat inside the configured root Google Drive folder. As the number of apps and versions grows, finding a specific app's builds becomes cluttered. Automatically organizing uploads into a subfolder named after each app (creating it if it does not yet exist) keeps the Drive directory structured with zero manual intervention.

## What Changes

- Add subfolder resolution/creation to `GoogleDriveUploader`: locate an existing non-trashed folder matching the app name inside the target parent folder ID, or create one if missing (supporting Shared Drives).
- Extend `GoogleDriveUploader.upload_apk()` with an optional `subfolder_name: str | None = None` parameter to upload artifacts into the resolved app subfolder instead of the root folder directly.
- Update `BuildPipeline.execute()` (Expo flow) to pass the app name (`metadata.name`) as `subfolder_name` when uploading the renamed APK.
- Update `NativeUploadRunner.upload()` (native Android flow) to pass `artifact.app_name` as `subfolder_name` when uploading the pre-built APK.
- Log whether an existing subfolder was reused or a new one was created, including the subfolder name and ID.
- Bump project version in `pyproject.toml` (from `0.4.0` to `0.4.1`).

## Capabilities

### New Capabilities
<!-- None -->

### Modified Capabilities
- `build-pipeline`: Update the `Google Drive Upload` requirement so Expo APK uploads are saved inside an app-named subfolder (created if absent) within the target Google Drive folder.
- `native-android-support`: Update the `Google Drive Direct Upload Without Renaming` requirement so native Android APK uploads are saved inside an app-named subfolder (created if absent) within the configured Google Drive folder.

## User Impact

- Users will automatically find uploaded APKs organized under `<target-drive-folder>/<app-name>/<apk-file>` for both Expo and native Android uploads.
- Existing flat APKs already in the root Drive folder are untouched; only new uploads are placed inside app subfolders.

## Goals

- Automatically route every APK upload (Expo and native Android) into a subfolder named after the app inside the configured Google Drive folder (including when a project-level `drive_folder_id` override is set).
- Reuse an existing non-trashed subfolder with the same name when present, avoiding duplicate folders on repeated uploads.
- Safely handle Shared Drives (`supportsAllDrives=True`, `includeItemsFromAllDrives=True`) and special characters in folder names (e.g., single quotes, backslashes) in Drive API search queries.

## Non-Goals

- Migrating or moving previously uploaded APKs from the root folder into subfolders.
- Adding a GUI/CLI toggle to disable subfolder creation (always enabled for all uploads).
- Creating nested folder hierarchies beyond a single `<app-name>` subfolder level.
- Deleting or renaming existing Google Drive folders.

## Constraints and Dependencies

- Uses the existing Google Drive API v3 client (`google-api-python-client`) and existing `DRIVE_SCOPES` (`drive.file` and `drive`).
- No new runtime dependencies are required.
- Drive API `files().list` and `files().create` must include Shared Drive parameters (`supportsAllDrives=True`, `includeItemsFromAllDrives=True`) to match existing uploader behavior.

## Impact

- `android_builder/core/uploader.py`: New `get_or_create_folder()` helper and optional `subfolder_name` parameter in `upload_apk()`.
- `android_builder/core/pipeline.py`: Pass `subfolder_name=metadata.name` in `BuildPipeline.execute()` and `subfolder_name=artifact.app_name` in `NativeUploadRunner.upload()`.
- `tests/test_uploader.py` and `tests/test_pipeline.py`: Unit tests covering subfolder lookup, creation, reuse, query escaping, Shared Drives flags, and pipeline forwarding.
- `pyproject.toml`: Version bump.
- `README.md`: Review and update if Drive upload behavior documentation mentions flat root uploads.
