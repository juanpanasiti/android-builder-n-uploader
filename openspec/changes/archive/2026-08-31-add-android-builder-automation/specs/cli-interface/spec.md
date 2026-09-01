## Purpose

Provides a command-line interface for developers to run Android build automation directly within any project directory, inspect configuration status, and launch the graphical interface.

## ADDED Requirements

### Requirement: Build Command
The CLI SHALL provide a `build` command (and default invocation when run without subcommands in a project directory) that triggers the full automated pipeline for the current working directory.

#### Scenario: Running build command in Expo project root
- **WHEN** user runs `android-builder build` (or `ab build`) in a valid Expo project folder
- **THEN** the CLI runs the full build-and-upload pipeline with rich terminal output

#### Scenario: Running build with custom project path
- **WHEN** user runs `android-builder build /path/to/project`
- **THEN** the CLI executes the pipeline for the specified project directory path

### Requirement: Configuration Diagnostic Command
The CLI SHALL provide a `config` (or `doctor`) command that verifies the existence and validity of `~/.android-builder/config.toml`, test Google Drive API authentication, and print the active configuration.

#### Scenario: Checking config health
- **WHEN** user runs `android-builder doctor`
- **THEN** the CLI prints status of `service_account.json`, `config.toml`, drive folder accessibility, and EAS CLI availability

### Requirement: GUI Launch Command
The CLI SHALL provide a `gui` command to start and open the NiceGUI desktop window.

#### Scenario: Launching GUI from terminal
- **WHEN** user runs `android-builder gui`
- **THEN** the NiceGUI application starts and opens the user interface in the default browser/desktop window
