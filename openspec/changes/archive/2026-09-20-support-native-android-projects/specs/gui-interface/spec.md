# Spec Delta: GUI Interface

## ADDED Requirements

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
