"""Unit tests for ProjectInspector."""

import json
from pathlib import Path
from android_builder.core.inspector import ProjectInspector


def test_inspect_valid_app_json(tmp_path: Path) -> None:
    app_json = tmp_path / "app.json"
    app_json.write_text(
        json.dumps(
            {
                "expo": {
                    "name": "Baby Care",
                    "slug": "baby-care",
                    "version": "1.3.0",
                    "android": {"versionCode": 5},
                }
            }
        )
    )

    inspector = ProjectInspector(tmp_path)
    meta = inspector.inspect()

    assert meta.name == "Baby Care"
    assert meta.slug == "baby-care"
    assert meta.version == "1.3.0"
    assert meta.version_code == 5


def test_inspect_missing_fields_with_prompt_callback(tmp_path: Path) -> None:
    app_json = tmp_path / "app.json"
    app_json.write_text(json.dumps({"expo": {"name": "Test App"}}))

    def mock_prompt(field: str, default: str) -> str:
        if "Slug" in field:
            return "prompted-slug"
        if "Version" in field:
            return "2.1.0"
        return default

    inspector = ProjectInspector(tmp_path)
    meta = inspector.inspect(prompt_callback=mock_prompt)

    assert meta.slug == "prompted-slug"
    assert meta.version == "2.1.0"


def test_inspect_without_app_json_defaults(tmp_path: Path) -> None:
    custom_dir = tmp_path / "my-expo-app"
    custom_dir.mkdir()

    inspector = ProjectInspector(custom_dir)
    meta = inspector.inspect()

    assert meta.slug == "my-expo-app"
    assert meta.version == "1.0.0"
