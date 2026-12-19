# Spec Delta

## ADDED Requirements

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

