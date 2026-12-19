# Design

## Context

`GoogleDriveUploader.upload_apk()` in `android_builder/core/uploader.py` currently uploads APK files directly into `self.folder_id` using Google Drive API v3 (`files().create()` with `supportsAllDrives=True`). It has two callers in `android_builder/core/pipeline.py`:
- `BuildPipeline.execute()` for Expo builds (has `metadata.name` and `metadata.slug`).
- `NativeUploadRunner.upload()` for native Android projects (has `artifact.app_name`, derived from the last segment of `applicationId` in lowercase).

See `proposal.md` for motivation and scope.

## Goals / Non-Goals

**Goals:**
- Encapsulate folder lookup and creation inside `GoogleDriveUploader.get_or_create_folder()`.
- Keep `upload_apk()` backwards-compatible via an optional `subfolder_name: str | None = None` parameter.
- Ensure Shared Drives compatibility for both `files().list()` and `files().create()`.
- Safely escape Drive API query string literals (`\` and `'`).

**Non-Goals:**
- Caching folder IDs across separate pipeline runs or persisting subfolder IDs in `config.toml`.
- Reconciling or deduplicating pre-existing duplicate folders with the same name in Drive.

## Decisions

### 1. Subfolder Resolution Helper in `GoogleDriveUploader`
Add a constant `FOLDER_MIMETYPE = "application/vnd.google-apps.folder"` and method:
```python
def get_or_create_folder(
    self,
    service,
    folder_name: str,
    parent_id: str | None = None,
    log_callback: Callable[[str], None] | None = None,
) -> str:
```
- Uses `effective_parent = parent_id or self.folder_id`.
- Escapes `folder_name` by replacing `\` with `\\` and `'` with `\'` before inserting into the Drive search query:
  ```
  '{escaped_parent}' in parents and name = '{escaped_name}' and mimeType = 'application/vnd.google-apps.folder' and trashed = false
  ```
- Calls `service.files().list(q=query, fields="files(id, name)", pageSize=10, supportsAllDrives=True, includeItemsFromAllDrives=True, orderBy="createdTime")`.
- If `files` is non-empty, logs that the existing subfolder is reused and returns `files[0]["id"]`.
- Otherwise, calls `service.files().create(body={"name": clean_name, "mimeType": FOLDER_MIMETYPE, "parents": [effective_parent]}, fields="id, name", supportsAllDrives=True)`, logs creation, and returns the new folder ID.

**Rationale:** Reusing the authenticated `service` avoids creating a second HTTP client or re-authenticating. Ordering by `createdTime` deterministically picks the oldest folder if duplicates already exist.

**Alternative considered:** Creating the folder unconditionally. Rejected because it would produce duplicate folders on every upload.

### 2. Optional `subfolder_name` Parameter on `upload_apk()`
Add `subfolder_name: str | None = None` to `GoogleDriveUploader.upload_apk()`.
- If `subfolder_name` is provided and non-empty after `.strip()`, resolve `target_folder_id = self.get_or_create_folder(service, subfolder_name.strip(), parent_id=self.folder_id, log_callback=log_callback)`.
- Otherwise, use `target_folder_id = self.folder_id`.
- Pass `parents: [target_folder_id]` to `files().create()` and log the resolved folder name/ID.

**Rationale:** Preserves backwards compatibility for any direct callers that omit `subfolder_name`.

### 3. App Name Source per Pipeline
- **Expo (`BuildPipeline.execute`)**: pass `subfolder_name=metadata.name.strip() or metadata.slug`.
- **Native Android (`NativeUploadRunner.upload`)**: pass `subfolder_name=artifact.app_name`.

**Rationale:** `metadata.name` is the human-readable app name for Expo projects (with `metadata.slug` as safe fallback if blank). For native Android, `NativeUploadRunner.upload()` already receives `artifact` directly, where `artifact.app_name` is consistently extracted from `applicationId`.

### 4. Project-Level `drive_folder_id` Override
No special-case branching is needed: `BuildPipeline` already constructs `GoogleDriveUploader(folder_id=effective_folder_id, ...)`, so `get_or_create_folder()` naturally operates inside the overridden folder ID.

## Risks / Trade-offs

- **Race condition on concurrent uploads of the same app** → Both `BuildPipeline` (via sequential queue) and typical native uploads run one at a time, making simultaneous folder creation unlikely. Even if two runs overlapped, Drive allows same-name folders and subsequent runs will deterministically reuse the oldest one (`orderBy="createdTime"`).
- **Special characters or whitespace in `metadata.name`** → Stripping leading/trailing whitespace and escaping `\` and `'` prevents Drive query syntax errors.
- **Trashed folder with the same name** → Filtering `trashed = false` ensures uploads never target a deleted folder.
