"""Unit tests for desktop shortcut and icon installer."""

from pathlib import Path
from unittest.mock import patch

from android_builder.core.desktop import get_icon_source_path, install_desktop_entry


def test_get_icon_source_path() -> None:
    """Icon source path points to existing SVG asset."""
    icon_path = get_icon_source_path()
    assert icon_path.exists()
    assert icon_path.suffix == ".svg"


def test_install_desktop_entry(tmp_path: Path) -> None:
    """Desktop entry installation creates .desktop file and copies icon."""
    fake_home = tmp_path / "userhome"
    fake_home.mkdir()

    with patch("pathlib.Path.home", return_value=fake_home), \
         patch("shutil.which", return_value="/usr/local/bin/ab"), \
         patch("subprocess.run") as mock_run:
        
        res = install_desktop_entry()

        desktop_file = Path(res["desktop_file"])
        icon_file = Path(res["icon_file"])

        assert desktop_file.exists()
        assert icon_file.exists()
        assert "Exec=/usr/local/bin/ab gui --native" in desktop_file.read_text()
        assert "Icon=android-builder" in desktop_file.read_text()
        assert "Name=Android Builder" in desktop_file.read_text()
