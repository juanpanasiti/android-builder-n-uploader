# Proposal

## Why

As the number of registered Expo projects and scanned native Android projects grows, finding and launching frequent builds becomes tedious because projects are displayed in fixed insertion/filesystem order with no way to prioritize or declutter the list. Adding favorites, custom ordering, and visibility controls directly in the GUI keeps the workspace focused on active projects without losing access to archived or rarely used ones.

## What Changes

- Introduce persistent per-project organization preferences (`favorite`, `hidden`, `order`) keyed by normalized project path in `AppConfig` (`~/.android-builder/config.toml`), covering both registered Expo projects and dynamically scanned native Android projects.
- Render Expo and native Android projects in a unified GUI list sorted with favorites pinned at the top, followed by non-favorites, preserving manual order within each group.
- Add GUI card controls on every project card to toggle favorite status (`★`), move a project up or down (`↑` / `↓`) within its group, and hide or unhide the project.
- Add a `"Ver ocultos"` / `"Ver ocultos (N)"` toggle in the project list header to reveal hidden projects (styled as dimmed with an `"Oculto"` badge), while automatically keeping hidden projects visible whenever they are actively queued, building, or uploading.

## User Impact

- **Faster access**: Users can pin frequently built Expo or native Android projects to the top of the list and arrange them in their preferred order.
- **Cleaner workspace**: Inactive or legacy projects can be hidden from the default view without deleting their configuration or removing them from disk.
- **Safe background visibility**: Hidden projects that are currently queued, building, or uploading remain visible until execution finishes so users never lose track of active jobs.

## Goals

- Persist favorite, hidden, and manual order preferences for both Expo and native Android projects in `config.toml` while preserving full backward compatibility with existing configurations.
- Provide intuitive, reliable GUI controls for favoriting, reordering (`↑` / `↓`), hiding/unhiding, and toggling hidden project visibility.
- Ensure hidden projects remain visible while active (`QUEUED`, `BUILDING`, `UPLOADING`) and automatically return to hidden state once idle/finished.

## Non-Goals

- Adding project listing, filtering, favoriting, hiding, or ordering commands to the CLI (`ab`).
- Implementing drag-and-drop reordering in the GUI.
- Syncing project organization preferences across machines.

## Capabilities

### New Capabilities
<!-- None; all changes extend the existing GUI capability. -->

### Modified Capabilities
- `gui-interface`: Extend project list rendering and management with unified favorite-first sorting, manual per-group reordering (`↑` / `↓`), hide/unhide controls, `"Ver ocultos"` header toggle, and active-state visibility override for hidden projects across both Expo and native Android projects.

## Constraints and Dependencies

- Native Android projects are discovered dynamically via `NativeProjectInspector.scan_directory` and do not have entries in `config.projects`; therefore, organization preferences must be stored separately by normalized path so native projects are supported without altering project discovery.
- Reordering must remain scoped within the favorite group or the non-favorite group so favorites always stay above non-favorites.
- All code, comments, and documentation must remain in English and use modern Python 3.12+ typing syntax.

## Impact

- **Config models & manager**: `android_builder/config/models.py`, `android_builder/config/manager.py`
- **GUI**: `android_builder/gui/app.py`
- **Tests**: Unit tests for config preference persistence/sorting/reordering and GUI visibility/sorting logic.
- **Release metadata**: Version bump in `pyproject.toml` (from `0.3.0`) and documentation review in `README.md`.

