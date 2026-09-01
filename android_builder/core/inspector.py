"""Project metadata inspector for Expo React Native projects."""

import base64
from collections.abc import Callable
from dataclasses import dataclass
import json
import mimetypes
from pathlib import Path


@dataclass
class ProjectMetadata:
    """Extracted Expo project metadata."""

    name: str
    slug: str
    version: str
    version_code: int | None = None
    project_dir: Path = Path(".")
    icon_path: Path | None = None
    icon_data_uri: str | None = None


class ProjectInspector:
    """Inspects an Expo project directory and extracts metadata from app.json."""

    def __init__(self, project_dir: Path | str) -> None:
        self.project_dir = Path(project_dir).expanduser().resolve()

    def get_app_json_path(self) -> Path | None:
        """Find app.json or app.config.json in project directory."""
        app_json = self.project_dir / "app.json"
        if app_json.is_file():
            return app_json

        app_config_json = self.project_dir / "app.config.json"
        if app_config_json.is_file():
            return app_config_json

        return None

    def get_icon_path(self) -> Path | None:
        """Find the application icon file from app.json or default asset locations."""
        app_json_path = self.get_app_json_path()
        candidate_paths: list[str] = []

        if app_json_path is not None:
            try:
                with open(app_json_path, encoding="utf-8") as f:
                    data = json.load(f)

                expo_data = data.get("expo", data)
                if isinstance(expo_data, dict):
                    # 1. expo.icon
                    if "icon" in expo_data and isinstance(expo_data["icon"], str):
                        candidate_paths.append(expo_data["icon"].strip())

                    # 2. expo.android.adaptiveIcon.foregroundImage
                    android_data = expo_data.get("android", {})
                    if isinstance(android_data, dict):
                        adaptive_icon = android_data.get("adaptiveIcon", {})
                        if isinstance(adaptive_icon, dict):
                            fg = adaptive_icon.get("foregroundImage")
                            if isinstance(fg, str):
                                candidate_paths.append(fg.strip())
            except Exception:
                pass

        # 3. Fallback filesystem relative paths
        candidate_paths.extend([
            "assets/icon.png",
            "assets/adaptive-icon.png",
            "assets/images/icon.png",
            "assets/images/adaptive-icon.png",
            "icon.png",
        ])

        for rel_path in candidate_paths:
            if not rel_path:
                continue
            # Strip leading ./ if present
            clean_rel = rel_path.lstrip("./")
            candidate_file = (self.project_dir / clean_rel).resolve()
            if candidate_file.is_file() and candidate_file.stat().st_size > 0:
                # Size limit of 5MB
                if candidate_file.stat().st_size < 5 * 1024 * 1024:
                    return candidate_file

        return None

    def get_icon_data_uri(self) -> str | None:
        """Encode the project icon as a Base64 data URI for UI display."""
        icon_file = self.get_icon_path()
        if icon_file is None:
            return None

        try:
            mime_type, _ = mimetypes.guess_type(str(icon_file))
            if not mime_type:
                mime_type = "image/png"

            raw_bytes = icon_file.read_bytes()
            encoded = base64.b64encode(raw_bytes).decode("utf-8")
            return f"data:{mime_type};base64,{encoded}"
        except Exception:
            return None

    def inspect(
        self,
        prompt_callback: Callable[[str, str], str] | None = None,
    ) -> ProjectMetadata:
        """Parse project metadata.

        If slug or version are missing and prompt_callback is provided,
        it invokes prompt_callback(field_name, default_value).
        """
        app_json_path = self.get_app_json_path()
        name = ""
        slug = ""
        version = ""
        version_code: int | None = None

        if app_json_path is not None:
            try:
                with open(app_json_path, encoding="utf-8") as f:
                    data = json.load(f)

                expo_data = data.get("expo", data)
                name = str(expo_data.get("name", "")).strip()
                slug = str(expo_data.get("slug", "")).strip()
                version = str(expo_data.get("version", "")).strip()

                android_data = expo_data.get("android", {})
                if isinstance(android_data, dict) and "versionCode" in android_data:
                    try:
                        version_code = int(android_data["versionCode"])
                    except (ValueError, TypeError):
                        version_code = None
            except Exception:
                pass

        # Fallbacks and prompts
        if not slug:
            default_slug = self.project_dir.name.lower().replace(" ", "-")
            if prompt_callback:
                slug = prompt_callback("Project Slug (expo.slug)", default_slug).strip()
            else:
                slug = default_slug

        if not name:
            name = slug.replace("-", " ").title()

        if not version:
            default_version = "1.0.0"
            if prompt_callback:
                version = prompt_callback("Project Version (expo.version)", default_version).strip()
            else:
                version = default_version

        icon_file = self.get_icon_path()
        icon_data_uri = self.get_icon_data_uri()

        return ProjectMetadata(
            name=name,
            slug=slug,
            version=version,
            version_code=version_code,
            project_dir=self.project_dir,
            icon_path=icon_file,
            icon_data_uri=icon_data_uri,
        )
