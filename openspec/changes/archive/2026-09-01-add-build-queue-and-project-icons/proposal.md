## Why

Currently, Android Builder only supports a single global build trigger where starting a build immediately blocks any further build requests until it completes. Users cannot queue builds for multiple projects sequentially, cannot cancel an ongoing build without killing the entire application, cannot track build status per project item, and see generic phone icons instead of the actual application icons. Adding build queueing, per-project status tracking, process cancellation, and project icon detection enables smooth workflow management across multiple Expo projects.

## User Impact

Users can click "Build & Upload" on multiple projects; the system queues them in FIFO order, shows real-time status and icon on each project card, and allows cancelling queued or active builds directly from the UI without locking up the application.

## Goals

- Implement a sequential build queue (FIFO, 1 concurrent build worker) to prevent CPU/memory exhaustion while allowing multiple projects to be queued.
- Display individual project state badges (`Idle`, `Queued`, `Building`, `Uploading`, `Success`, `Error`, `Cancelled`) on each project card.
- Adapt project action buttons to the project's current state (e.g. `Build & Upload` when idle, `Cancel Queue` when queued, `Cancel Build` when actively running).
- Support clean cancellation of running EAS build processes by terminating the process group (`os.killpg`) so orphaned child processes are not left running.
- Detect and display the app icon from `app.json` or standard asset locations (`assets/icon.png`, `assets/adaptive-icon.png`) on project cards.

## Non-Goals

- Parallel multi-build execution (restricted to 1 concurrent build to avoid local machine overload).
- Persistent historical build log explorer across multiple past builds (focused on live console for active build).

## Constraints and Dependencies

- Expo / React Native projects following standard structure or `app.json` configuration.
- NiceGUI frontend reactive client updates.
- Linux/Unix process group management for subprocess cleanup (`os.killpg`, `signal.SIGTERM`).

## What Changes

- Add a centralized `BuildQueueManager` coordinating build tasks, queue ordering, and execution state.
- Update `ProjectInspector` to resolve project icon paths (`expo.icon`, `expo.android.adaptiveIcon.foregroundImage`, `assets/icon.png`, etc.).
- Update `EasBuildRunner` and `BuildPipeline` to support aborting/cancelling subprocesses cleanly using process groups.
- Update `gui/app.py` to render project app icons, display per-project status indicators, and support queueing and cancellation actions.

## Capabilities

### New Capabilities
<!-- None needed as this extends existing GUI and pipeline capabilities -->

### Modified Capabilities
- `gui-interface`: Add build queue status display, project icon rendering, reactive state buttons, and build/queue cancellation controls.
- `build-pipeline`: Add process group execution and cancellation capabilities for EAS builds.

## Impact

- `android_builder/core/inspector.py`: New icon detection logic.
- `android_builder/core/builder.py`: Process group creation and process termination support.
- `android_builder/core/queue.py`: New build queue manager module.
- `android_builder/gui/app.py`: Project card rendering updates and queue integration.
- `tests/`: Unit and integration tests for queue, cancellation, and icon resolution.
