"""Unit tests for NativeProjectInspector and artifact detection."""

import json
from pathlib import Path
import pytest

from android_builder.core.native_inspector import (
    NativeProjectInspector,
    NativeProjectMetadata,
    NativeVariantArtifact,
)


def test_is_native_android_project_validation(tmp_path: Path) -> None:
    # 1. Non-existent path
    assert NativeProjectInspector.is_native_android_project(tmp_path / "non_existent") is False

    # 2. Directory without Gradle files or app/
    empty_dir = tmp_path / "empty"
    empty_dir.mkdir()
    assert NativeProjectInspector.is_native_android_project(empty_dir) is False

    # 3. Expo project (has app.json)
    expo_dir = tmp_path / "expo_app"
    expo_dir.mkdir()
    (expo_dir / "app.json").write_text('{"expo": {}}')
    (expo_dir / "settings.gradle").write_text("// gradle")
    (expo_dir / "app").mkdir()
    assert NativeProjectInspector.is_native_android_project(expo_dir) is False

    # 4. Valid native Android project
    native_dir = tmp_path / "native_app"
    native_dir.mkdir()
    (native_dir / "settings.gradle.kts").write_text("// settings")
    (native_dir / "app").mkdir()
    assert NativeProjectInspector.is_native_android_project(native_dir) is True


def test_icon_detection_and_data_uri(tmp_path: Path) -> None:
    native_dir = tmp_path / "native_app"
    native_dir.mkdir()
    (native_dir / "settings.gradle").write_text("// settings")
    app_dir = native_dir / "app"
    app_dir.mkdir()

    inspector = NativeProjectInspector(native_dir)
    assert inspector.get_icon_path() is None
    assert inspector.get_icon_data_uri() is None

    # Add xxxhdpi webp icon
    icon_dir = app_dir / "src" / "main" / "res" / "mipmap-xxxhdpi"
    icon_dir.mkdir(parents=True)
    icon_file = icon_dir / "ic_launcher.webp"
    icon_file.write_bytes(b"RIFF....WEBPVP8 ...")

    assert inspector.get_icon_path() == icon_file.resolve()
    data_uri = inspector.get_icon_data_uri()
    assert data_uri is not None
    assert data_uri.startswith("data:image/webp;base64,")


def test_output_metadata_parsing(tmp_path: Path) -> None:
    native_dir = tmp_path / "GaliCare"
    native_dir.mkdir()
    (native_dir / "build.gradle.kts").write_text("// build")
    app_dir = native_dir / "app"
    app_dir.mkdir()

    debug_dir = app_dir / "debug"
    debug_dir.mkdir()
    apk_file = debug_dir / "app-debug.apk"
    apk_file.write_bytes(b"PK\x03\x04fake_apk")

    metadata = {
        "version": 3,
        "artifactType": {"type": "APK", "kind": "Directory"},
        "applicationId": "com.giosoft.galicare",
        "variantName": "debug",
        "elements": [
            {
                "type": "SINGLE",
                "filters": [],
                "attributes": [],
                "versionCode": 9,
                "versionName": "0.8.1",
                "outputFile": "app-debug.apk",
            }
        ],
        "elementType": "File",
    }
    (debug_dir / "output-metadata.json").write_text(json.dumps(metadata))

    inspector = NativeProjectInspector(native_dir)
    artifacts = inspector.detect_artifacts()

    assert len(artifacts) == 1
    art = artifacts[0]
    assert art.variant_name == "debug"
    assert art.version_name == "0.8.1"
    assert art.version_code == 9
    assert art.application_id == "com.giosoft.galicare"
    assert art.app_name == "galicare"
    assert art.output_file == "app-debug.apk"
    assert art.apk_path == apk_file.resolve()
    assert art.target_drive_name == "galicare-v0.8.1-debug.apk"
    assert art.is_signed is True

    # Also add standard build output to test is_signed=False
    std_dir = app_dir / "build" / "outputs" / "apk" / "debug"
    std_dir.mkdir(parents=True)
    (std_dir / "app-debug.apk").write_bytes(b"unsigned apk")
    (std_dir / "output-metadata.json").write_text(json.dumps(metadata))

    artifacts_both = inspector.detect_artifacts()
    assert len(artifacts_both) == 2
    signed_art = artifacts_both[0]
    unsigned_art = artifacts_both[1]
    assert signed_art.is_signed is True
    assert signed_art.target_drive_name == "galicare-v0.8.1-debug.apk"
    assert unsigned_art.is_signed is False
    assert unsigned_art.target_drive_name == "galicare-v0.8.1-debug-unsigned.apk"


def test_scan_directory_discovers_projects(tmp_path: Path) -> None:
    workspace_root = tmp_path / "AndroidStudioProjects"
    workspace_root.mkdir()

    # Project 1: valid native project
    proj1 = workspace_root / "ProjectOne"
    proj1.mkdir()
    (proj1 / "settings.gradle.kts").write_text("// gradle")
    (proj1 / "app").mkdir()

    # Project 2: another valid project with release apk
    proj2 = workspace_root / "ProjectTwo"
    proj2.mkdir()
    (proj2 / "gradlew").write_text("#!/bin/sh")
    app2 = proj2 / "app"
    app2.mkdir()
    rel_dir = app2 / "release"
    rel_dir.mkdir()
    (rel_dir / "app-release.apk").write_bytes(b"apk bytes")
    (rel_dir / "output-metadata.json").write_text(
        json.dumps(
            {
                "applicationId": "org.example.two",
                "variantName": "release",
                "elements": [{"versionName": "2.0.0", "outputFile": "app-release.apk"}],
            }
        )
    )

    # Non-android folder
    ignored = workspace_root / "random_notes"
    ignored.mkdir()

    scanned = NativeProjectInspector.scan_directory(workspace_root)
    assert len(scanned) == 2
    names = {p.name for p in scanned}
    assert "ProjectOne" in names
    assert "ProjectTwo" in names

    proj2_meta = next(p for p in scanned if p.name == "ProjectTwo")
    assert len(proj2_meta.variants) == 1
    assert proj2_meta.variants[0].target_drive_name == "two-v2.0.0-release.apk"
