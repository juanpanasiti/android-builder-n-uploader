"""Unit tests for ConfigManager and config models."""

from pathlib import Path
import pytest
from android_builder.config.manager import ConfigManager
from android_builder.config.models import AppConfig, ProjectEntry


def test_config_defaults(tmp_path: Path) -> None:
    cm = ConfigManager(tmp_path)
    config = cm.load_config()
    assert config.drive_folder_id == ""
    assert config.naming_template == "{slug}-v{version}.apk"
    assert config.projects == []


def test_config_save_and_load(tmp_path: Path) -> None:
    cm = ConfigManager(tmp_path)
    config = AppConfig(
        drive_folder_id="folder_123",
        naming_template="{name}_v{version}.apk",
        projects=[
            ProjectEntry(name="App One", slug="app-one", path=str(tmp_path / "app1")),
        ],
    )
    cm.save_config(config)

    loaded = cm.load_config()
    assert loaded.drive_folder_id == "folder_123"
    assert loaded.naming_template == "{name}_v{version}.apk"
    assert len(loaded.projects) == 1
    assert loaded.projects[0].name == "App One"


def test_add_and_remove_project(tmp_path: Path) -> None:
    cm = ConfigManager(tmp_path)
    proj_path = str(tmp_path / "my-project")

    entry = cm.add_project(proj_path, name="My Project", slug="my-proj")
    assert entry.slug == "my-proj"

    config = cm.load_config()
    assert len(config.projects) == 1

    removed = cm.remove_project(proj_path)
    assert removed is True
    assert len(cm.load_config().projects) == 0


def test_validate_environment_missing_files(tmp_path: Path) -> None:
    cm = ConfigManager(tmp_path)
    valid, errors = cm.validate_environment()
    assert valid is False
    assert len(errors) == 2
    assert "Missing Google Drive authentication credentials" in errors[0]
    assert "config.toml" in errors[1]


def test_validate_environment_complete_service_account(tmp_path: Path) -> None:
    cm = ConfigManager(tmp_path)
    cm.ensure_config_dir()
    cm.credentials_file.write_text('{"type": "service_account"}')
    cm.save_config(AppConfig(drive_folder_id="valid_folder_id"))

    valid, errors = cm.validate_environment()
    assert valid is True
    assert len(errors) == 0


def test_validate_environment_complete_oauth(tmp_path: Path) -> None:
    cm = ConfigManager(tmp_path)
    cm.ensure_config_dir()
    cm.oauth_token_file.write_text('{"token": "xyz"}')
    cm.save_config(AppConfig(drive_folder_id="valid_folder_id"))

    valid, errors = cm.validate_environment()
    assert valid is True
    assert len(errors) == 0


def test_android_projects_dir_default_and_persistence(tmp_path: Path) -> None:
    cm = ConfigManager(tmp_path)
    assert cm.load_config().android_projects_dir == ""
    assert cm.get_android_projects_dir() is None

    projects_dir = tmp_path / "AndroidProjects"
    projects_dir.mkdir()

    cm.set_android_projects_dir(projects_dir)
    assert cm.load_config().android_projects_dir == str(projects_dir.resolve())
    assert cm.get_android_projects_dir() == projects_dir.resolve()


def test_validate_environment_with_invalid_android_projects_dir(tmp_path: Path) -> None:
    cm = ConfigManager(tmp_path)
    cm.ensure_config_dir()
    cm.oauth_token_file.write_text('{"token": "xyz"}')
    cm.save_config(
        AppConfig(
            drive_folder_id="valid_folder_id",
            android_projects_dir=str(tmp_path / "does_not_exist"),
        )
    )

    valid, errors = cm.validate_environment()
    assert valid is False
    assert any("Configured Android projects directory does not exist" in e for e in errors)
