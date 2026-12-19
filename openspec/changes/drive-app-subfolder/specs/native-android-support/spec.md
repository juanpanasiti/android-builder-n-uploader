# Spec Delta

## MODIFIED Requirements

### Requirement: Google Drive Direct Upload Without Renaming
The system SHALL upload a detected APK artifact directly into an app-named subfolder inside the configured Google Drive folder using the computed target filename while preserving the original filename on the local filesystem. If the app-named subfolder does not already exist (non-trashed) inside the target folder, the system SHALL create it before uploading.

#### Scenario: Uploading APK with formatted target filename
- **WHEN** the user initiates upload of a detected variant APK (e.g., `app/debug/app-debug.apk` with `applicationId="com.giosoft.galicare"` and `versionName="0.8.1"`)
- **THEN** the system uploads the file into the `galicare` app-named subfolder (reusing it or creating it if missing) with the name `galicare-v0.8.1-debug.apk` without modifying or renaming `app-debug.apk` on disk

#### Scenario: Uploading APK into existing app subfolder with formatted target filename
- **WHEN** the user initiates upload of a detected variant APK (e.g., `app/debug/app-debug.apk` with `applicationId="com.giosoft.galicare"` and `versionName="0.8.1"`) and a non-trashed folder named `galicare` already exists inside the target Google Drive folder
- **THEN** the system reuses the existing `galicare` subfolder and uploads the file into it with the name `galicare-v0.8.1-debug.apk` without modifying or renaming `app-debug.apk` on disk

#### Scenario: Uploading APK creating missing app subfolder
- **WHEN** the user initiates upload of a detected variant APK with `app_name="galicare"` and no non-trashed folder named `galicare` exists inside the target Google Drive folder
- **THEN** the system creates a folder named `galicare` inside the target Google Drive folder, uploads the APK into that subfolder with the formatted target filename, and preserves the local file untouched

#### Scenario: Preserving local file integrity
- **WHEN** an APK upload completes successfully
- **THEN** the source APK file at its original path remains untouched with its original name and content
