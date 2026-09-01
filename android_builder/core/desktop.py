"""Desktop integration for Linux application launchers and menus."""

import os
from pathlib import Path
import shutil
import subprocess


def get_icon_source_path() -> Path:
    """Get the source path to the bundled SVG icon."""
    return Path(__file__).parent.parent / "assets" / "icon.svg"


def install_desktop_entry() -> dict[str, str | bool]:
    """Install .desktop entry and app icon to user directory."""
    home = Path.home()
    apps_dir = home / ".local" / "share" / "applications"
    icons_dir = home / ".local" / "share" / "icons" / "hicolor" / "scalable" / "apps"

    apps_dir.mkdir(parents=True, exist_ok=True)
    icons_dir.mkdir(parents=True, exist_ok=True)

    # 1. Install Icon
    src_icon = get_icon_source_path()
    dest_icon = icons_dir / "android-builder.svg"
    if src_icon.exists():
        shutil.copy2(src_icon, dest_icon)

    # 2. Locate ab / android-builder executable
    ab_bin = shutil.which("ab")
    if not ab_bin:
        user_local_bin = home / ".local" / "bin" / "ab"
        if user_local_bin.exists():
            ab_bin = str(user_local_bin)
        else:
            ab_bin = "ab"

    # Command to run in native mode
    exec_cmd = f"{ab_bin} gui --native"

    # 3. Create .desktop file
    desktop_content = f"""[Desktop Entry]
Version=1.0
Type=Application
Name=Android Builder
GenericName=Android EAS Build Automation
Comment=Automated local EAS Android builds & Google Drive upload
Exec={exec_cmd}
Icon=android-builder
Terminal=false
Categories=Development;Building;Utility;
Keywords=android;expo;eas;build;apk;drive;
StartupNotify=true
StartupWMClass=Android Builder
"""
    desktop_file = apps_dir / "android-builder.desktop"
    desktop_file.write_text(desktop_content, encoding="utf-8")
    desktop_file.chmod(0o755)

    # 4. Update desktop database if tool available
    updated_db = False
    if shutil.which("update-desktop-database"):
        try:
            subprocess.run(
                ["update-desktop-database", str(apps_dir)],
                check=False,
                capture_output=True,
            )
            updated_db = True
        except Exception:
            pass

    return {
        "desktop_file": str(desktop_file),
        "icon_file": str(dest_icon),
        "exec_cmd": exec_cmd,
        "database_updated": updated_db,
    }
