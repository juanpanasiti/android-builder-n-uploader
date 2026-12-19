"""Unit tests for GUI project organization preferences, sorting, and visibility."""

from pathlib import Path

from android_builder.config.manager import ConfigManager
from android_builder.config.models import AppConfig, ProjectEntry, ProjectPreferences
from android_builder.core.native_inspector import NativeProjectMetadata
from android_builder.gui.app import (
    build_unified_project_list,
    filter_visible_projects,
    get_group_paths,
)


def test_legacy_config_without_project_preferences(tmp_path: Path) -> None:
    config_file = tmp_path / "config.toml"
    config_file.write_text('drive_folder_id = "folder_1"\nnaming_template = "{slug}.apk"\n', encoding="utf-8")

    cm = ConfigManager(tmp_path)
    config = cm.load_config()

    assert config.project_preferences == {}
    pref = cm.get_project_preferences(tmp_path / "some-app")
    assert pref == ProjectPreferences(favorite=False, hidden=False, order=None)


def test_favorite_and_hidden_persistence(tmp_path: Path) -> None:
    cm = ConfigManager(tmp_path)
    proj_dir = tmp_path / "native-app"
    proj_dir.mkdir()

    fav_pref = cm.set_project_favorite(proj_dir, True)
    assert fav_pref.favorite is True

    hidden_pref = cm.set_project_hidden(proj_dir, True)
    assert hidden_pref.hidden is True

    reloaded = ConfigManager(tmp_path).get_project_preferences(proj_dir)
    assert reloaded.favorite is True
    assert reloaded.hidden is True


def test_reorder_project_group_and_boundaries(tmp_path: Path) -> None:
    cm = ConfigManager(tmp_path)
    p1 = str((tmp_path / "app-a").resolve())
    p2 = str((tmp_path / "app-b").resolve())
    p3 = str((tmp_path / "app-c").resolve())

    # Out-of-bounds move at start or end returns False
    assert cm.reorder_project_group([p1, p2, p3], p1, -1) is False
    assert cm.reorder_project_group([p1, p2, p3], p3, 1) is False

    # Move p3 up -> [p1, p3, p2]
    assert cm.reorder_project_group([p1, p2, p3], p3, -1) is True
    assert cm.get_project_preferences(p1).order == 0
    assert cm.get_project_preferences(p3).order == 1
    assert cm.get_project_preferences(p2).order == 2


def test_unified_sorting_favorites_first_and_manual_order(tmp_path: Path) -> None:
    expo_a = ProjectEntry(name="Alpha Expo", slug="alpha", path=str(tmp_path / "alpha"))
    expo_b = ProjectEntry(name="Beta Expo", slug="beta", path=str(tmp_path / "beta"))
    native_z = NativeProjectMetadata(name="Zeta Native", project_dir=(tmp_path / "zeta").resolve())
    native_c = NativeProjectMetadata(name="Charlie Native", project_dir=(tmp_path / "charlie").resolve())

    prefs = {
        str((tmp_path / "zeta").resolve()): ProjectPreferences(favorite=True, order=0),
        str((tmp_path / "beta").resolve()): ProjectPreferences(favorite=True, order=1),
        str((tmp_path / "charlie").resolve()): ProjectPreferences(favorite=False, order=0),
        str((tmp_path / "alpha").resolve()): ProjectPreferences(favorite=False, order=1),
    }

    config = AppConfig(projects=[expo_a, expo_b], project_preferences=prefs)
    items = build_unified_project_list(config, [native_z, native_c], lambda _p: False)

    assert [item.display_name for item in items] == [
        "Zeta Native",
        "Beta Expo",
        "Charlie Native",
        "Alpha Expo",
    ]
    assert get_group_paths(items, favorite=True) == [
        str((tmp_path / "zeta").resolve()),
        str((tmp_path / "beta").resolve()),
    ]
    assert get_group_paths(items, favorite=False) == [
        str((tmp_path / "charlie").resolve()),
        str((tmp_path / "alpha").resolve()),
    ]


def test_hidden_filtering_and_active_override(tmp_path: Path) -> None:
    p_visible = str((tmp_path / "vis").resolve())
    p_hidden = str((tmp_path / "hid").resolve())

    config = AppConfig(
        projects=[
            ProjectEntry(name="Visible", slug="vis", path=p_visible),
            ProjectEntry(name="Hidden", slug="hid", path=p_hidden),
        ],
        project_preferences={
            p_hidden: ProjectPreferences(hidden=True),
        },
    )

    # Idle hidden project is excluded when show_hidden=False
    items_idle = build_unified_project_list(config, [], lambda _p: False)
    visible_idle, hidden_count = filter_visible_projects(items_idle, show_hidden=False)
    assert hidden_count == 1
    assert [i.display_name for i in visible_idle] == ["Visible"]

    # Hidden project is shown when show_hidden=True
    visible_all, _ = filter_visible_projects(items_idle, show_hidden=True)
    assert [i.display_name for i in visible_all] == ["Hidden", "Visible"]

    # Hidden project is shown while busy even when show_hidden=False
    items_busy = build_unified_project_list(config, [], lambda p: p == p_hidden)
    visible_busy, _ = filter_visible_projects(items_busy, show_hidden=False)
    assert [i.display_name for i in visible_busy] == ["Hidden", "Visible"]

