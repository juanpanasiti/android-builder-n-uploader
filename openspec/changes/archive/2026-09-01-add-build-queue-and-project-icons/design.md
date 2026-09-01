## Context

Currently, `android_builder/gui/app.py` triggers builds via a single global coroutine task that sets a global `state.is_building` boolean. The pipeline does not support subprocess cancellation and project cards only show a static smartphone icon with no individual status awareness. See `proposal.md` for background and motivation.

## Goals / Non-Goals

**Goals:**
- Provide a centralized asynchronous queue manager (`BuildQueueManager`) with strict FIFO ordering and a concurrency limit of 1.
- Enable clean process group cancellation (`SIGTERM`/`SIGKILL` via `os.killpg`) for active EAS builds.
- Resolve and serve project app icons as base64 data URIs or static assets for seamless rendering in NiceGUI.
- Render dynamic per-project status badges and context-aware action buttons on project cards.

**Non-Goals:**
- Multi-worker parallel compilation.
- Multi-tab historical log viewer (kept as a single console attached to the actively running build).

## Decisions

### 1. Centralized Asynchronous Build Queue Manager (`BuildQueueManager`)
- **Choice**: Create `android_builder/core/queue.py` containing `BuildQueueManager`, maintaining an internal job queue and an asyncio worker task.
- **Rationale**: Decouples queue orchestration and concurrency logic from the UI layer, enabling robust testability and clean state updates.
- **Alternatives Considered**:
  - Direct UI-level queueing in `app.py`: Hard to test, prone to race conditions across UI re-renders.

### 2. Process Group Isolation for EAS Subprocesses
- **Choice**: Launch the EAS build subprocess with `preexec_fn=os.setsid` on Linux/Unix systems, storing the process reference in `EasBuildRunner`. When cancelled, terminate the entire process group using `os.killpg(os.getpgid(process.pid), signal.SIGTERM)`.
- **Rationale**: `npx eas-cli` spawns child Node, Gradle, and JVM processes. Standard `process.kill()` only terminates the parent wrapper, leaving Gradle/Node hoarding CPU and memory. Process groups guarantee complete termination.
- **Alternatives Considered**:
  - Standard `process.terminate()`: Leaves background Java/Gradle daemon workers orphan.

### 3. Base64 Data URI for Project Icon Rendering
- **Choice**: Detect icon image paths during project inspection, read and encode small icon files to `data:image/png;base64,...` data URIs for direct use in `ui.image()`.
- **Rationale**: Avoids NiceGUI static path routing configuration or permission issues across arbitrary user directories. App icons are small (typically < 100KB) and load instantly.
- **Alternatives Considered**:
  - FastAPI static file mount: Requires registering multiple directory mounts dynamically as user adds new project paths.

### 4. Per-Project Card Status and Adaptive Action Controls
- **Choice**: State machine for each project:
  - `IDLE`: `[▶ Build & Upload]`, delete enabled.
  - `QUEUED`: `[❌ Cancelar Cola]` (badge: `En cola #X`), delete disabled.
  - `BUILDING` / `UPLOADING`: `[🛑 Cancelar Build]` (badge: `Compilando...` / `Subiendo...`), delete disabled.
  - `SUCCESS` / `ERROR` / `CANCELLED`: `[▶ Build & Upload]`, badge with result summary.
- **Rationale**: Clear visual feedback and foolproof interaction prevention.

## Risks / Trade-offs

- **[Process Group Signal Permissions on Non-Unix]** → `os.setsid` is Unix/Linux specific; guard with platform checks (`sys.platform != 'win32'`) and fallback to process termination on Windows.
- **[Corrupted / Large Icon Files]** → Validate icon file existence, format, and enforce a size limit (< 5MB) before Base64 encoding; fall back to generic avatar if invalid.
