## Purpose

Provides a desktop user interface built with NiceGUI for managing multiple React Native Expo projects, viewing project metadata, triggering builds with one click, streaming live logs, and viewing uploaded APK links.

## Requirements

### Requirement: Project List Management
The GUI SHALL display a list of saved project directories, allow adding new project directories via folder path input, remove projects from the list, and persist the project list in `~/.android-builder/config.toml`.

#### Scenario: Adding a new project to the list
- **WHEN** user inputs a valid Expo project folder path and clicks "Add Project"
- **THEN** the project is added to the UI list, its `app.json` metadata (slug, version) is previewed, and it is saved to configuration
- 
#### Scenario: Removing a project from the list
- **WHEN** user clicks the delete button for a project in the list
- **THEN** the project is removed from the active view and updated in the configuration file

### Requirement: Project App Icon Display
The GUI SHALL inspect each registered project directory and display its app icon thumbnail (from `app.json` `expo.icon`, `expo.android.adaptiveIcon.foregroundImage`, or fallback files `assets/icon.png`, `assets/adaptive-icon.png`) on the project card. If no valid icon file is found, a fallback icon SHALL be displayed.

#### Scenario: Displaying detected app icon
- **WHEN** a registered project has an icon file located at `assets/icon.png` or specified in `app.json`
- **THEN** the project card renders the image thumbnail with rounded corners

#### Scenario: Fallback icon when no image exists
- **WHEN** a registered project does not contain a recognizable icon file
- **THEN** the project card renders a generic smartphone avatar

### Requirement: Build and Queue Cancellation
The GUI SHALL allow the user to cancel a queued project build or stop an actively executing build.

#### Scenario: Cancelling a queued build
- **WHEN** a project is in the `Queued` state and the user clicks "Cancel Queue"
- **THEN** the project is removed from the queue and its status returns to `Idle`

#### Scenario: Cancelling an active build
- **WHEN** a project is in the `Building` or `Uploading` state and the user clicks "Cancel Build"
- **THEN** the EAS subprocess process group is terminated cleanly, upload is aborted, and the project status returns to `Cancelled`

### Requirement: One-Click Build Trigger and Status
The GUI SHALL provide build queueing actions for each registered project, displaying individual project state badges (`Idle`, `Queued`, `Building`, `Uploading`, `Success`, `Error`, `Cancelled`), and managing queue position.

#### Scenario: Triggering a build from GUI
- **WHEN** user clicks "Build & Upload" for a selected project
- **THEN** the pipeline runs in the background, updating the UI status badge and progress in real time

#### Scenario: Triggering a build when worker is idle
- **WHEN** user clicks "Build & Upload" on an idle project and no other builds are active
- **THEN** the project enters the `Building` state immediately and live logs stream to the console

#### Scenario: Enqueueing a build when another build is active
- **WHEN** user clicks "Build & Upload" on an idle project while another project is building
- **THEN** the project enters the `Queued` state with its queue position indicated, and its action button changes to "Cancel Queue"

#### Scenario: Preventing duplicate build triggers for busy project
- **WHEN** a project is already in `Building`, `Uploading`, or `Queued` state
- **THEN** the "Build & Upload" trigger is blocked and replaced with a cancellation action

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

### Requirement: Native Android Project Card Rendering
The GUI SHALL display native Android projects found in the configured Android projects directory alongside registered Expo projects, displaying the project directory folder name as the card title, an "Android Native" badge, and the application icon from `app/src/main/res/mipmap-xxxhdpi/ic_launcher.webp` (falling back to other mipmap resolutions or a fallback icon if missing).

#### Scenario: Rendering native project with custom icon
- **WHEN** a native Android project has `app/src/main/res/mipmap-xxxhdpi/ic_launcher.webp`
- **THEN** the project card renders the image thumbnail and displays the folder name as the main title

#### Scenario: Rendering native project when no icon is found
- **WHEN** a native Android project has no launcher icon in mipmap directories
- **THEN** the project card renders a generic Android/smartphone avatar

### Requirement: Variant-Specific APK Upload Actions
The GUI SHALL display dedicated upload buttons for each detected APK variant on a native Android project card, or indicate when no APK has been generated.

#### Scenario: Displaying independent upload buttons for multiple variants
- **WHEN** a native Android project has both `debug` and `release` APK artifacts detected
- **THEN** the project card displays separate action buttons for uploading Debug and uploading Release

#### Scenario: Displaying status when no APKs are available
- **WHEN** a native Android project has no compiled APK artifacts in `app/`
- **THEN** the project card displays an indicator stating that no APK has been generated, disabling upload actions

### Requirement: Android Projects Root Directory Configuration
The GUI SHALL allow users to configure the root directory path for native Android projects in the Global Settings dialog and persist it in `~/.android-builder/config.toml`.

#### Scenario: Configuring Android projects directory
- **WHEN** the user opens Global Settings, enters a path for the Android Projects Directory, and saves
- **THEN** the path is persisted in `config.toml` and the project list refreshes automatically to include detected projects
