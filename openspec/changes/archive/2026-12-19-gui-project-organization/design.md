# Design

## Context

See `proposal.md` for motivation. Currently, `AppConfig` stores registered Expo projects in `config.projects` (`list[ProjectEntry]`), while native Android projects are discovered dynamically on each GUI refresh via `NativeProjectInspector.scan_directory(config.android_projects_dir)`. In `android_builder/gui/app.py`, `refresh_projects()` renders all Expo projects followed by all native projects without filtering, pinning, or user-defined ordering.

## Goals / Non-Goals

**Goals:**
- Store organization preferences (`favorite`, `hidden`, `order`) uniformly for both Expo and native Android projects without breaking existing `config.toml` files.
- Merge Expo and native projects into a single sorted list in the GUI, ordered by `(not favorite, order_index, fallback_name)`.
- Provide deterministic, group-scoped reordering (`↑` / `↓`), favorite toggling (`★`), and visibility toggling (`hide` / `unhide` + `"Ver ocultos"`).
- Automatically override `hidden` while a project is active (`is_busy`: `QUEUED`, `BUILDING`, `UPLOADING`).

**Non-Goals:**
- CLI (`ab`) support for project listing or organization.
- Drag-and-drop UI reordering.
- Automatic pruning of stale `project_preferences` entries for temporarily unmounted or renamed directories (safe no-op if a path is absent).

## Decisions

### 1. Store preferences in `AppConfig.project_preferences` keyed by normalized path
- **Decision:** Add a `ProjectPreferences(BaseModel)` model (`favorite: bool = False`, `hidden: bool = False`, `order: int | None = None`) and `project_preferences: dict[str, ProjectPreferences]` on `AppConfig`, keyed by `str(Path(path).expanduser().resolve())`.
- **Rationale:** Native Android projects are discovered dynamically from disk and do not belong in `config.projects`. A separate `dict[str, ProjectPreferences]` handles both Expo and native projects identically, keeps `config.projects` clean, and preserves 100% backward compatibility with existing `config.toml` files.
- **Alternatives considered:**
  - Adding fields only to `ProjectEntry` and persisting native projects in `config.projects`: rejected because it mixes manual Expo registration with dynamic directory scanning and would leave stale native entries if folders are removed.

### 2. Unified project list sorted by `(not favorite, order, display_name)`
- **Decision:** Build a unified list of displayable project items (wrapping either `ProjectEntry` or `NativeProjectMetadata`) in `refresh_projects()` and sort them by:
  1. `not pref.favorite` (favorites always first)
  2. `pref.order if pref.order is not None else sys.maxsize`
  3. Case-insensitive display name (tie-breaker for newly discovered or unordered projects)
- **Rationale:** Matches the requirement to pin favorites at the top while allowing Expo and native projects to be organized together in one list.
- **Alternatives considered:**
  - Keeping Expo and native projects in two separate sections: rejected because users work across both types and expect favorites from either type to appear at the top.

### 3. Group-scoped `↑` / `↓` reordering with dense index normalization
- **Decision:** Provide `↑` and `↓` buttons on each project card. Moving a project swaps its position with its neighbor within the same group (`favorite=True` or `favorite=False`) and normalizes `order` indices (`0, 1, 2, ...`) for all items in that group in `ConfigManager`.
- **Rationale:** NiceGUI `↑` / `↓` buttons are reliable across desktop/webview environments, require no custom JS drag-and-drop plumbing, and normalizing indices prevents collisions or `None` gaps when new projects are added.
- **Alternatives considered:**
  - Drag-and-drop with SortableJS/Quasar events: rejected as brittle in pywebview/NiceGUI and harder to test deterministically.

### 4. Active-state visibility override via `QueueManager.is_busy`
- **Decision:** Keep a local `show_hidden: bool = False` state in the GUI session for the `"Ver ocultos"` toggle. A hidden project is rendered if `show_hidden` is `True` OR `state.queue_manager.is_busy(norm_path)` is `True`.
- **Rationale:** `QueueManager.is_busy` already defines active execution (`QUEUED`, `BUILDING`, `UPLOADING`) and triggers `safe_ui_update` listeners on state transitions, so hidden projects automatically appear when queued/running and disappear as soon as they finish.

## Risks / Trade-offs

- **Path normalization mismatch** → Always normalize paths with `str(Path(path).expanduser().resolve())` in both `ConfigManager` and `app.py` before reading/writing `project_preferences`.
- **Reordering when hidden projects exist and `"Ver ocultos"` is off** → Move-up/move-down should operate on the currently visible list within the same group so clicking `↓` always moves the card past the next visible neighbor rather than silently swapping with an invisible hidden project.

