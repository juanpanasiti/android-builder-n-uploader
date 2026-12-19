# Tasks

## 1. Configuration Models and Persistence

- [x] 1.1 Add `ProjectPreferences` (`favorite: bool = False`, `hidden: bool = False`, `order: int | None = None`) and `project_preferences: dict[str, ProjectPreferences]` to `AppConfig` in `android_builder/config/models.py`, and verify existing `config.toml` files without `project_preferences` validate cleanly.
- [x] 1.2 Add normalized-path preference helpers in `ConfigManager` (`android_builder/config/manager.py`): `get_project_preferences(path)`, `set_project_favorite(path, favorite)`, `set_project_hidden(path, hidden)`, and `reorder_project_group(ordered_paths, path, direction)` (or swap/normalize helper), and verify changes persist to `config.toml`.

## 2. GUI Unified Sorting, Controls, and Visibility

- [x] 2.1 Implement unified project list assembly and sorting in `android_builder/gui/app.py` (merging Expo `config.projects` and `NativeProjectInspector.scan_directory` results, sorted by `(not favorite, order, display_name)`), and verify favorites appear above non-favorites.
- [x] 2.2 Add the `"Ver ocultos"` header toggle (showing hidden count when > 0) and active-state visibility override (`show_hidden or state.queue_manager.is_busy(norm_path)`) in `android_builder/gui/app.py`, and verify hidden projects are hidden by default, shown when active, and re-hidden when execution completes.
- [x] 2.3 Add per-card organization controls (`★` favorite toggle, `↑`/`↓` group-scoped reorder buttons with boundary disable states, and hide/unhide button with dimmed styling + `"Oculto"` badge when hidden) to both Expo and native Android project cards in `android_builder/gui/app.py`, and verify interactive state updates and persistence.

## 3. Release Metadata and Documentation

- [x] 3.1 Bump the package version in `pyproject.toml` (e.g., `0.3.0` → `0.4.0`) and verify `pyproject.toml` metadata is valid.
- [x] 3.2 Review and update `README.md` to document GUI project favorites, custom ordering, and hidden project controls if applicable, and verify documentation accuracy.

## 4. Tests and Final Validation

- [x] 4.1 Add unit tests in `tests/` covering `ProjectPreferences` backward compatibility, `ConfigManager` favorite/hidden/reorder persistence, unified sorting (`(not favorite, order, name)`), and active-hidden visibility filtering.
- [x] 4.2 Run the full test suite (`uv run pytest`) and `openspec validate gui-project-organization`, and verify all tests pass and all proposal requirements and spec scenarios are satisfied.
