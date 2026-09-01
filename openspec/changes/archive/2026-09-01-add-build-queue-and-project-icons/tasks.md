## 1. Project Icon Detection and Processing

- [x] 1.1 Update `ProjectInspector` in `android_builder/core/inspector.py` to inspect icon paths (`app.json` `expo.icon`, `expo.android.adaptiveIcon.foregroundImage`, and fallback files `assets/icon.png`, `assets/adaptive-icon.png`, `assets/images/icon.png`, `icon.png`) and convert valid icon files to base64 data URIs.

## 2. Process Group Execution and Subprocess Cancellation

- [x] 2.1 Update `EasBuildRunner` in `android_builder/core/builder.py` to run EAS build subprocesses in dedicated process groups on Unix/Linux systems and provide an `abort()` method using `os.killpg(os.getpgid(process.pid), signal.SIGTERM)`.
- [x] 2.2 Update `BuildPipeline` in `android_builder/core/pipeline.py` to handle cancellation tokens and abort active EAS subprocesses without executing subsequent renaming or uploading steps.

## 3. Asynchronous Build Queue Manager

- [x] 3.1 Implement `BuildQueueManager` in `android_builder/core/queue.py` with FIFO job scheduling (concurrency = 1), job status tracking (`Idle`, `Queued`, `Building`, `Uploading`, `Success`, `Error`, `Cancelled`), queue position queries, and cancellation methods for queued and active jobs.

## 4. GUI Integration in NiceGUI

- [x] 4.1 Update project card layout in `android_builder/gui/app.py` to display the resolved app icon thumbnail with rounded corners, falling back to the smartphone avatar if no icon is available.
- [x] 4.2 Connect `BuildQueueManager` to the NiceGUI layout in `android_builder/gui/app.py`, rendering individual reactive status badges per project item.
- [x] 4.3 Implement state-dependent action buttons on project cards (`Build & Upload` when idle/completed, `Cancel Queue` when queued, `Cancel Build` when actively building/uploading, and disabled delete button when busy).

## 5. Version Bump and Documentation

- [x] 5.1 Bump package version in `pyproject.toml` and `android_builder/__init__.py`.
- [x] 5.2 Review and update `README.md` to reflect build queueing, process cancellation, project state badges, and app icon rendering.

## 6. Testing and Validation

- [x] 6.1 Create and update unit tests in `tests/test_queue.py`, `tests/test_inspector.py`, and `tests/test_builder.py` covering icon resolution, queue ordering, state transitions, and cancellation handling.
- [x] 6.2 Execute test suite via `pytest` and verify all tests pass without errors.
- [x] 6.3 Perform final end-to-end validation verifying that all requirements from `proposal.md` and `specs/` are fully satisfied.
