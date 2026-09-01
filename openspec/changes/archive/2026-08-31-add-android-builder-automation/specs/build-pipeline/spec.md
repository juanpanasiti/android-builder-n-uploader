## Purpose

Provides the core automation pipeline for validating configuration and credentials, inspecting Expo project metadata, executing local EAS builds, renaming APK artifacts, and uploading them to Google Drive.

## ADDED Requirements

### Requirement: Configuration and Credential Validation
The system SHALL validate that `~/.android-builder/config.toml` and `~/.android-builder/service_account.json` exist and contain required properties before running any build or upload. If missing or invalid, the system SHALL output a descriptive error message indicating the exact file path and configuration format, and terminate execution cleanly with a non-zero exit code.

#### Scenario: Missing configuration directory or files
- **WHEN** the user executes a build without `~/.android-builder/service_account.json` or `config.toml`
- **THEN** the system displays the path where the missing files must be placed, provides a template for `config.toml`, and exits with code 1 without starting EAS

#### Scenario: Valid configuration and credentials
- **WHEN** valid configuration and service account key files exist in `~/.android-builder/`
- **THEN** the system initializes successfully and proceeds with the pipeline

### Requirement: Project Metadata Extraction
The system SHALL read `app.json` from the target project root, extracting `expo.slug` and `expo.version`. If `app.json` is missing, corrupted, or missing either `slug` or `version`, the system SHALL prompt the user to input the missing values.

#### Scenario: Complete app.json available
- **WHEN** `app.json` contains valid `expo.slug` = "baby-care" and `expo.version` = "1.3.0"
- **THEN** the system uses "baby-care" as slug and "1.3.0" as version without prompting

#### Scenario: Missing or empty version in app.json
- **WHEN** `app.json` exists but does not specify `expo.version`
- **THEN** the system prompts the user to enter the version string before proceeding

### Requirement: Local EAS Android Build Execution
The system SHALL invoke `npx eas-cli build --platform android --profile preview --local` (or configured EAS profile) within the target project directory and stream live build stdout and stderr output in real time.

#### Scenario: Successful local EAS build
- **WHEN** the EAS command completes with exit code 0
- **THEN** the system logs success and searches the project directory for the generated `.apk` file

#### Scenario: Failed local EAS build
- **WHEN** the EAS command fails with a non-zero exit code
- **THEN** the system logs the error details, halts the pipeline, and does not attempt renaming or uploading

### Requirement: Artifact Detection and Renaming
The system SHALL locate the generated `.apk` in the project root directory and rename it using the format `<slug>-v<version>.apk`.

#### Scenario: Renaming output APK
- **WHEN** a build finishes for slug "baby-care" and version "1.3.0", generating an APK in project root
- **THEN** the APK is renamed to `baby-care-v1.3.0.apk`

### Requirement: Google Drive Upload
The system SHALL upload the renamed `.apk` to the target Google Drive folder configured in `config.toml` (or overridden per project) using Google Drive API v3 authenticated with the Service Account. Upon completion, the system SHALL output the file name, Google Drive file ID, and web view link.

#### Scenario: Successful APK upload to Drive
- **WHEN** the renamed APK is uploaded to the specified Google Drive folder
- **THEN** the upload progress is displayed and the resulting Google Drive file link is reported
