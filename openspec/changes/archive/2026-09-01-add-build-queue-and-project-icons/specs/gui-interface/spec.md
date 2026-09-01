## ADDED Requirements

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

## MODIFIED Requirements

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
