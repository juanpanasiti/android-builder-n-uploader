## ADDED Requirements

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

## MODIFIED Requirements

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
