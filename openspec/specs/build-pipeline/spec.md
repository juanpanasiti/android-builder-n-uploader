## Purpose

Provides the core automation pipeline for validating configuration and credentials, inspecting Expo project metadata, executing local EAS builds, renaming APK artifacts, and uploading them to Google Drive.

## Requirements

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
The system SHALL invoke `npx eas-cli build --platform android --profile preview --local` (or configured EAS profile) within the target project directory, stream live build stdout and stderr output in real time, and support cancellation.

#### Scenario: Successful local EAS build
- **WHEN** the EAS command completes with exit code 0
- **THEN** the system logs success and searches the project directory for the generated `.apk` file

#### Scenario: Failed local EAS build
- **WHEN** the EAS command fails with a non-zero exit code
- **THEN** the system logs the error details, halts the pipeline, and does not attempt renaming or uploading

#### Scenario: Cancelled EAS build
- **WHEN** cancellation is invoked while EAS build is in progress
- **THEN** the EAS process is terminated immediately and the pipeline returns a cancelled status without proceeding to renaming or uploading

### Requirement: Sequential Build Queue
The system SHALL maintain an asynchronous build queue that processes build pipeline jobs sequentially (concurrency limit = 1), ensuring that only one EAS build executes on the host at any given time.

#### Scenario: Sequential build execution
- **WHEN** multiple projects are enqueued for building
- **THEN** the first enqueued project executes immediately while subsequent projects wait in FIFO order until the active build finishes or is cancelled

### Requirement: Process Group Subprocess Cancellation
The system SHALL execute EAS build subprocesses in isolated process groups and provide a termination mechanism that sends `SIGTERM` / `SIGKILL` signals to the entire process group upon cancellation.

#### Scenario: Cancelling active EAS subprocess
- **WHEN** cancellation is requested for an ongoing build
- **THEN** all child processes in the EAS build process group are terminated, avoiding orphaned Node/Gradle background processes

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
