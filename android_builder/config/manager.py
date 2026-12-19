"""Configuration manager for ~/.android-builder/."""

import os
from pathlib import Path
import tomllib
import tomli_w

from android_builder.config.models import AppConfig, ProjectEntry, ProjectPreferences

DEFAULT_CONFIG_DIR = Path.home() / ".android-builder"
CONFIG_FILENAME = "config.toml"
CREDENTIALS_FILENAME = "service_account.json"
OAUTH_CLIENT_FILENAME = "client_secret.json"
OAUTH_TOKEN_FILENAME = "token.json"


class ConfigManager:
    """Manages loading, saving, and resolving configuration and credentials."""

    def __init__(self, config_dir: Path | str | None = None) -> None:
        if config_dir is not None:
            self.config_dir = Path(config_dir).expanduser().resolve()
        else:
            env_override = os.environ.get("ANDROID_BUILDER_CONFIG_DIR")
            if env_override:
                self.config_dir = Path(env_override).expanduser().resolve()
            else:
                self.config_dir = DEFAULT_CONFIG_DIR

        self.config_file = self.config_dir / CONFIG_FILENAME
        self.credentials_file = self.config_dir / CREDENTIALS_FILENAME
        self.oauth_client_file = self.config_dir / OAUTH_CLIENT_FILENAME
        self.oauth_token_file = self.config_dir / OAUTH_TOKEN_FILENAME

    def ensure_config_dir(self) -> None:
        """Create configuration directory if it does not exist."""
        self.config_dir.mkdir(parents=True, exist_ok=True)

    @property
    def has_oauth_token(self) -> bool:
        """Check if OAuth user token file exists."""
        return self.oauth_token_file.is_file()

    @property
    def has_oauth_client(self) -> bool:
        """Check if OAuth client secrets file exists."""
        return self.oauth_client_file.is_file()

    @property
    def has_service_account(self) -> bool:
        """Check if Google Cloud Service Account JSON file exists."""
        return self.credentials_file.is_file()

    @property
    def has_valid_auth_method(self) -> bool:
        """Check if at least one Google authentication method is configured."""
        return self.has_oauth_token or self.has_oauth_client or self.has_service_account

    def load_config(self) -> AppConfig:
        """Load configuration from config.toml, returning defaults if not found."""
        if not self.config_file.is_file():
            return AppConfig()

        try:
            with open(self.config_file, "rb") as f:
                data = tomllib.load(f)
            return AppConfig.model_validate(data)
        except Exception:
            return AppConfig()

    def save_config(self, config: AppConfig) -> None:
        """Save configuration model to config.toml."""
        self.ensure_config_dir()
        data = config.model_dump(mode="json", exclude_none=True)
        with open(self.config_file, "wb") as f:
            tomli_w.dump(data, f)

    def add_project(self, path: str, name: str = "", slug: str = "", drive_folder_id: str | None = None) -> ProjectEntry:
        """Register or update a project in configuration."""
        abs_path = str(Path(path).expanduser().resolve())
        config = self.load_config()

        for project in config.projects:
            if project.path == abs_path:
                if name:
                    project.name = name
                if slug:
                    project.slug = slug
                if drive_folder_id is not None:
                    project.drive_folder_id = drive_folder_id
                self.save_config(config)
                return project

        new_entry = ProjectEntry(
            name=name,
            slug=slug,
            path=abs_path,
            drive_folder_id=drive_folder_id,
        )
        config.projects.append(new_entry)
        self.save_config(config)
        return new_entry

    def remove_project(self, path: str) -> bool:
        """Remove a project from configuration."""
        abs_path = str(Path(path).expanduser().resolve())
        config = self.load_config()
        initial_len = len(config.projects)
        config.projects = [p for p in config.projects if p.path != abs_path]
        if len(config.projects) < initial_len:
            self.save_config(config)
            return True
        return False

    @staticmethod
    def _normalize_project_path(path: str | Path) -> str:
        """Return a canonical resolved string path for preference keys."""
        return str(Path(path).expanduser().resolve())

    def get_project_preferences(self, path: str | Path) -> ProjectPreferences:
        """Return organization preferences for a project path."""
        norm_path = self._normalize_project_path(path)
        config = self.load_config()
        return config.project_preferences.get(norm_path, ProjectPreferences())

    def set_project_favorite(self, path: str | Path, favorite: bool) -> ProjectPreferences:
        """Mark or unmark a project as favorite and persist to configuration."""
        norm_path = self._normalize_project_path(path)
        config = self.load_config()
        pref = config.project_preferences.get(norm_path, ProjectPreferences())
        if pref.favorite != favorite:
            pref.favorite = favorite
            # Reset order so the moved project does not collide with indices in its new group.
            pref.order = None
        config.project_preferences[norm_path] = pref
        self.save_config(config)
        return pref

    def set_project_hidden(self, path: str | Path, hidden: bool) -> ProjectPreferences:
        """Hide or unhide a project and persist to configuration."""
        norm_path = self._normalize_project_path(path)
        config = self.load_config()
        pref = config.project_preferences.get(norm_path, ProjectPreferences())
        pref.hidden = hidden
        config.project_preferences[norm_path] = pref
        self.save_config(config)
        return pref

    def reorder_project_group(
        self,
        ordered_paths: list[str | Path],
        path: str | Path,
        direction: int,
    ) -> bool:
        """Move a project up (-1) or down (+1) within its group and normalize group order indices."""
        if direction not in (-1, 1):
            return False

        norm_paths = [self._normalize_project_path(p) for p in ordered_paths]
        target = self._normalize_project_path(path)
        if target not in norm_paths:
            return False

        idx = norm_paths.index(target)
        swap_idx = idx + direction
        if swap_idx < 0 or swap_idx >= len(norm_paths):
            return False

        norm_paths[idx], norm_paths[swap_idx] = norm_paths[swap_idx], norm_paths[idx]

        config = self.load_config()
        for order_idx, p in enumerate(norm_paths):
            pref = config.project_preferences.get(p, ProjectPreferences())
            pref.order = order_idx
            config.project_preferences[p] = pref

        self.save_config(config)
        return True

    def set_android_projects_dir(self, directory: str | Path) -> None:
        """Set or update the native Android projects root directory."""
        config = self.load_config()
        clean_dir = str(Path(directory).expanduser().resolve()) if str(directory).strip() else ""
        config.android_projects_dir = clean_dir
        self.save_config(config)

    def get_android_projects_dir(self) -> Path | None:
        """Return the resolved Path of android_projects_dir if set and exists."""
        config = self.load_config()
        raw = config.android_projects_dir.strip()
        if not raw:
            return None
        p = Path(raw).expanduser().resolve()
        if p.is_dir():
            return p
        return None

    def validate_environment(self, project_drive_folder_id: str | None = None) -> tuple[bool, list[str]]:
        """Check if all required configuration and credential files are present.

        Returns (is_valid, list_of_error_messages).
        """
        errors: list[str] = []

        if not self.has_valid_auth_method:
            errors.append(
                "Missing Google Drive authentication credentials.\n"
                f"  • For Personal Google Drive (Recommended): Place your OAuth 2.0 Desktop client credentials at:\n"
                f"     {self.oauth_client_file}\n"
                f"    or run 'ab auth login'\n"
                f"  • For Google Workspace Shared Drives: Place your Service Account JSON at:\n"
                f"     {self.credentials_file}"
            )

        if not self.config_file.is_file():
            errors.append(
                f"Missing configuration file: '{self.config_file}'\n"
                f"  -> Please create this file with your Google Drive folder ID."
            )
        else:
            config = self.load_config()
            target_folder = project_drive_folder_id or config.drive_folder_id
            if not target_folder:
                errors.append(
                    f"Google Drive folder ID is not configured in '{self.config_file}'.\n"
                    f"  -> Please set 'drive_folder_id = \"<YOUR_GOOGLE_DRIVE_FOLDER_ID>\"' in '{self.config_file}'."
                )
            if config.android_projects_dir.strip():
                proj_dir = Path(config.android_projects_dir).expanduser().resolve()
                if not proj_dir.is_dir():
                    errors.append(f"Configured Android projects directory does not exist: '{proj_dir}'")

        return len(errors) == 0, errors

    def get_setup_guide(self) -> str:
        """Return a formatted string explaining how to set up ~/.android-builder/."""
        sample_toml = (
            '# ~/.android-builder/config.toml\n'
            'drive_folder_id = "1a2b3c4d5e6f7g8h9i0j"\n'
            'naming_template = "{slug}-v{version}.apk"\n'
        )
        return (
            "======================================================================\n"
            "                      ANDROID BUILDER SETUP GUIDE                     \n"
            "======================================================================\n"
            f"Config Directory: {self.config_dir}\n\n"
            "1. Google Drive Authentication (choose one):\n"
            "   [A] OAuth 2.0 User Login (Recommended for Personal Google Drive):\n"
            "       - Create OAuth Client ID (Desktop App) in Google Cloud Console\n"
            f"       - Save as: {self.oauth_client_file}\n"
            "       - Run: ab auth login\n\n"
            "   [B] Service Account (For Google Workspace Shared Drives):\n"
            f"       - Place JSON key at: {self.credentials_file}\n\n"
            f"2. Create the configuration file at: {self.config_file}\n"
            "   Example contents:\n"
            f"{sample_toml}\n"
            "======================================================================"
        )

