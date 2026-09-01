## Purpose

Provides a desktop user interface built with NiceGUI for managing multiple React Native Expo projects, viewing project metadata, triggering builds with one click, streaming live logs, and viewing uploaded APK links.

## ADDED Requirements

### Requirement: Project List Management
The GUI SHALL display a list of saved project directories, allow adding new project directories via folder path input, remove projects from the list, and persist the project list in `~/.android-builder/config.toml`.

#### Scenario: Adding a new project to the list
- **WHEN** user inputs a valid Expo project folder path and clicks "Add Project"
- **THEN** the project is added to the UI list, its `app.json` metadata (slug, version) is previewed, and it is saved to configuration

#### Scenario: Removing a project from the list
- **WHEN** user clicks the delete button for a project in the list
- **THEN** the project is removed from the active view and updated in the configuration file

### Requirement: One-Click Build Trigger and Status
The GUI SHALL provide a "Build & Upload" action for each project in the list, updating the project's status indicator (Idle, Building, Uploading, Success, Error).

#### Scenario: Triggering a build from GUI
- **WHEN** user clicks "Build & Upload" for a selected project
- **THEN** the pipeline runs in the background, updating the UI status badge and progress in real time

### Requirement: Real-Time Live Log Viewer
The GUI SHALL include an expandable or dedicated log view panel that streams the EAS build and upload logs in real time as the pipeline executes.

#### Scenario: Viewing live EAS output in GUI
- **WHEN** a build is actively running
- **THEN** stdout and stderr from EAS and upload steps are appended live into the log component with auto-scroll

### Requirement: Upload History and Drive Link Display
The GUI SHALL display the resulting Google Drive file link and timestamp upon build completion, allowing direct clicking to open the uploaded APK in Google Drive.

#### Scenario: Build completed with uploaded file
- **WHEN** a build and upload cycle completes successfully
- **THEN** the UI presents a clickable link to the APK in Google Drive and updates the last build timestamp
