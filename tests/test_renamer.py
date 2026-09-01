"""Unit tests for ArtifactRenamer."""

from pathlib import Path
import pytest
from android_builder.core.inspector import ProjectMetadata
from android_builder.core.renamer import ArtifactRenamer


def test_format_filename() -> None:
    renamer = ArtifactRenamer(".", naming_template="{slug}-v{version}.apk")
    meta = ProjectMetadata(name="Baby Care", slug="baby-care", version="1.3.0")
    assert renamer.format_filename(meta) == "baby-care-v1.3.0.apk"


def test_format_filename_with_version_code() -> None:
    renamer = ArtifactRenamer(".", naming_template="{slug}_{version}_{version_code}.apk")
    meta = ProjectMetadata(name="Baby Care", slug="baby-care", version="1.3.0", version_code=7)
    assert renamer.format_filename(meta) == "baby-care_1.3.0_7.apk"


def test_rename_artifact_in_root(tmp_path: Path) -> None:
    # Create mock generated APK
    raw_apk = tmp_path / "build-1234.apk"
    raw_apk.write_text("dummy apk binary content")

    renamer = ArtifactRenamer(tmp_path, naming_template="{slug}-v{version}.apk")
    meta = ProjectMetadata(name="Baby Care", slug="baby-care", version="1.3.0")

    renamed = renamer.rename_artifact(meta)
    assert renamed.is_file()
    assert renamed.name == "baby-care-v1.3.0.apk"
    assert not raw_apk.exists()


def test_rename_artifact_not_found(tmp_path: Path) -> None:
    renamer = ArtifactRenamer(tmp_path)
    meta = ProjectMetadata(name="Baby Care", slug="baby-care", version="1.3.0")
    with pytest.raises(FileNotFoundError):
        renamer.rename_artifact(meta)
