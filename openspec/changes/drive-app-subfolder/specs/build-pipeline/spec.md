# Spec Delta

## MODIFIED Requirements

### Requirement: Google Drive Upload
The system SHALL upload the renamed `.apk` into an app-named subfolder inside the target Google Drive folder configured in `config.toml` (or overridden per project) using Google Drive API v3. If the app-named subfolder does not already exist (non-trashed) inside the target folder, the system SHALL create it before uploading. Upon completion, the system SHALL output the file name, Google Drive file ID, and web view link.

#### Scenario: Successful APK upload to Drive
- **WHEN** the renamed APK is uploaded for an Expo project to the specified Google Drive folder
- **THEN** the APK is placed inside the app-named subfolder (reusing an existing non-trashed folder or creating it if missing), the upload progress is displayed, and the resulting Google Drive file link is reported

#### Scenario: Successful APK upload to existing app subfolder
- **WHEN** the renamed APK is uploaded for an Expo project named "Baby Care" and a non-trashed folder named "Baby Care" already exists inside the target Google Drive folder
- **THEN** the system reuses the existing subfolder without creating a duplicate, uploads the APK into that subfolder, displays upload progress, and reports the resulting Google Drive file link

#### Scenario: Successful APK upload creating missing app subfolder
- **WHEN** the renamed APK is uploaded for an Expo project named "Baby Care" and no non-trashed folder named "Baby Care" exists inside the target Google Drive folder
- **THEN** the system creates a folder named "Baby Care" inside the target Google Drive folder, uploads the APK into the newly created subfolder, displays upload progress, and reports the resulting Google Drive file link

#### Scenario: App subfolder with project-level Drive folder override
- **WHEN** a project specifies its own `drive_folder_id` override
- **THEN** the system resolves or creates the app-named subfolder inside that overridden `drive_folder_id` and uploads the APK into it

#### Scenario: Subfolder name with special characters
- **WHEN** the app name contains special characters such as single quotes or backslashes (e.g., `Kid's App`)
- **THEN** the system escapes the characters properly in the Drive search query so lookup and creation succeed without query syntax errors
