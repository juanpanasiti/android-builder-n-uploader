# Tasks

## 1. Google Drive Subfolder Support

- [x] 1.1 Add `FOLDER_MIMETYPE = "application/vnd.google-apps.folder"` and implement `GoogleDriveUploader.get_or_create_folder(service, folder_name, parent_id=None, log_callback=None)` in `android_builder/core/uploader.py` with query escaping (`\` and `'`), `trashed = false`, `orderBy="createdTime"`, Shared Drives flags (`supportsAllDrives=True`, `includeItemsFromAllDrives=True`), and descriptive log messages; verify with Python syntax check (`uv run python -m py_compile android_builder/core/uploader.py`).
- [x] 1.2 Extend `GoogleDriveUploader.upload_apk()` with optional `subfolder_name: str | None = None` so that non-empty names resolve/create the subfolder under `self.folder_id` and upload the APK into that folder ID; verify `py_compile` passes and omitting `subfolder_name` preserves existing behavior.

## 2. Pipeline Integration

- [x] 2.1 Update `BuildPipeline.execute()` in `android_builder/core/pipeline.py` to pass `subfolder_name=metadata.name.strip() or metadata.slug` to `uploader.upload_apk()` and log the target subfolder name; verify with `uv run python -m py_compile android_builder/core/pipeline.py`.
- [x] 2.2 Update `NativeUploadRunner.upload()` in `android_builder/core/pipeline.py` to pass `subfolder_name=artifact.app_name` to `uploader.upload_apk()` and log the target subfolder name; verify with `uv run python -m py_compile android_builder/core/pipeline.py`.

## 3. Version and Documentation

- [x] 3.1 Bump the package version in `pyproject.toml` from `0.4.0` to `0.4.1` and verify `uv run python -c "import tomllib; print(tomllib.load(open('pyproject.toml','rb'))['project']['version'])"` prints `0.4.1`.
- [x] 3.2 Review `README.md` and update the Google Drive upload description if needed to document automatic per-app subfolder creation.

## 4. Tests and Validation

- [x] 4.1 Add unit tests in `tests/test_uploader.py` covering `get_or_create_folder()` reuse of an existing folder, creation when missing, special character escaping (`'` and `\`), Shared Drives query flags, and `upload_apk()` with and without `subfolder_name`.
- [x] 4.2 Update/add unit tests in `tests/test_pipeline.py` verifying that `BuildPipeline.execute()` forwards `metadata.name` (with `metadata.slug` fallback) and `NativeUploadRunner.upload()` forwards `artifact.app_name` as `subfolder_name`.
- [x] 4.3 Run the full test suite with `uv run pytest` and confirm all tests pass.
- [x] 4.4 Perform final validation against `proposal.md`, `design.md`, and both delta specs (`build-pipeline` and `native-android-support`), and run `openspec validate drive-app-subfolder --strict` to confirm all OpenSpec artifacts are valid.
