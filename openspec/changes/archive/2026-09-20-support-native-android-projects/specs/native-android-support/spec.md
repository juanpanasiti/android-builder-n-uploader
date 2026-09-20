# Spec Delta: Native Android Support

## Purpose

Provides discovery, inspection, and direct Google Drive artifact upload capabilities for native Android Gradle projects without altering local filesystem files.

## ADDED Requirements

### Requirement: Native Android Project Detection
The system SHALL scan subdirectories within a configured root directory and identify native Android projects by checking for Gradle build configurations (`build.gradle`, `build.gradle.kts`, `settings.gradle`, `settings.gradle.kts`, or `gradlew`) and the existence of an `app/` directory, while excluding projects containing an Expo `app.json` configuration.

#### Scenario: Recognizing a valid native Android project
- **WHEN** the system inspects a directory containing `settings.gradle.kts` and an `app/` subdirectory without `app.json`
- **THEN** the system identifies the directory as a native Android project

#### Scenario: Distinguishing native Android from Expo projects
- **WHEN** the system inspects a directory containing both Gradle files and an Expo `app.json`
- **THEN** the system classifies it as an Expo project and does not treat it as a pure native Android project

### Requirement: APK Artifact and Output Metadata Parsing
The system SHALL scan the `app/` module for generated APKs and corresponding `output-metadata.json` files in `app/<variant>/` and `app/build/outputs/apk/<variant>/`, extracting the application ID, version name, variant name, and APK output filename.

#### Scenario: Detecting signed APK in app variant directory
- **WHEN** `app/debug/output-metadata.json` and `app/debug/app-debug.apk` exist
- **THEN** the system extracts `applicationId`, `variantName="debug"`, `versionName`, and maps the target Google Drive name as `{appName}-v{versionName}-debug.apk` where `appName` is the last component of `applicationId`

#### Scenario: Detecting release APK in standard Gradle build outputs
- **WHEN** `app/build/outputs/apk/release/output-metadata.json` and its corresponding `.apk` exist
- **THEN** the system extracts `variantName="release"` and registers the release APK for upload

#### Scenario: Handling projects with no compiled APKs
- **WHEN** a native Android project has no `output-metadata.json` or `.apk` files inside `app/`
- **THEN** the system marks the project as having no APKs generated

### Requirement: Google Drive Direct Upload Without Renaming
The system SHALL upload a detected APK artifact directly to the configured Google Drive folder using the computed target filename while preserving the original filename on the local filesystem.

#### Scenario: Uploading APK with formatted target filename
- **WHEN** the user initiates upload of a detected variant APK (e.g., `app/debug/app-debug.apk` with `applicationId="com.giosoft.galicare"` and `versionName="0.8.1"`)
- **THEN** the system uploads the file to Google Drive with the name `galicare-v0.8.1-debug.apk` without modifying or renaming `app-debug.apk` on disk

#### Scenario: Preserving local file integrity
- **WHEN** an APK upload completes successfully
- **THEN** the source APK file at its original path remains untouched with its original name and content
