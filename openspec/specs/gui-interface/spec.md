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

### Requirement: Project Favorite Pinning
The GUI SHALL allow users to mark or unmark any Expo or native Android project as a favorite from its project card, pinning all favorite projects at the top of the unified project list above non-favorite projects.

#### Scenario: Marking a project as favorite
- **WHEN** the user clicks the favorite toggle button on a non-favorite project card
- **THEN** the project is marked as a favorite, its card moves into the favorites section at the top of the list, and the preference is persisted

#### Scenario: Unmarking a favorite project
- **WHEN** the user clicks the favorite toggle button on a favorite project card
- **THEN** the project is unmarked as a favorite, its card moves into the non-favorite section below all favorites, and the preference is persisted

### Requirement: Project Manual Ordering
The GUI SHALL allow users to reorder Expo and native Android projects using move-up and move-down controls on each project card, scoped within the project's current group (favorites or non-favorites).

#### Scenario: Moving a project up within its group
- **WHEN** the user clicks the move-up button on a project card that is not the first item in its group
- **THEN** the project swaps position with the preceding project in the same group and the updated order is persisted

#### Scenario: Moving a project down within its group
- **WHEN** the user clicks the move-down button on a project card that is not the last item in its group
- **THEN** the project swaps position with the following project in the same group and the updated order is persisted

#### Scenario: Disabling boundary move controls
- **WHEN** a project card is the first item in its group or the last item in its group
- **THEN** the corresponding move-up or move-down button is disabled so projects cannot be moved across the favorite/non-favorite boundary

### Requirement: Project Hiding and Visibility Toggle
The GUI SHALL allow users to hide or unhide any Expo or native Android project from its project card and SHALL provide a "Ver ocultos" toggle in the project list header to show or hide hidden projects.

#### Scenario: Hiding a project in default view
- **WHEN** the "Ver ocultos" toggle is off and the user clicks the hide button on an idle project card
- **THEN** the project is marked as hidden, disappears from the visible project list, and the hidden count in the header updates

#### Scenario: Revealing hidden projects with the header toggle
- **WHEN** the user enables the "Ver ocultos" toggle in the project list header
- **THEN** hidden projects are rendered in the list with dimmed styling, an "Oculto" badge, and an unhide action button

#### Scenario: Unhiding a project
- **WHEN** the user clicks the unhide button on a hidden project card while "Ver ocultos" is enabled
- **THEN** the project is marked as visible, its dimmed styling and "Oculto" badge are removed, and it remains visible when "Ver ocultos" is turned off

### Requirement: Active Hidden Project Visibility
The GUI SHALL automatically display a hidden project while it is actively queued, building, or uploading, and SHALL hide it again once it is no longer active when "Ver ocultos" is off.

#### Scenario: Hidden project becomes active
- **WHEN** a hidden project is in the `Queued`, `Building`, or `Uploading` state while "Ver ocultos" is off
- **THEN** the project card remains visible in the project list with an "Oculto" badge so the user can monitor or cancel it

#### Scenario: Active hidden project finishes execution
- **WHEN** a previously active hidden project transitions out of `Queued`, `Building`, and `Uploading` while "Ver ocultos" is off
- **THEN** the project card is automatically hidden from the list again

### Requirement: Project Organization Preferences Persistence
The configuration manager SHALL persist per-project organization preferences (`favorite`, `hidden`, `order`) keyed by normalized project path in `~/.android-builder/config.toml` for both Expo and native Android projects while remaining backward-compatible with existing configuration files.

#### Scenario: Loading a legacy config without project preferences
- **WHEN** `~/.android-builder/config.toml` does not contain a `project_preferences` section
- **THEN** the application loads successfully with default preferences (`favorite=false`, `hidden=false`, `order=None`) for all projects
