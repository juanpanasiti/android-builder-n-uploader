"""Configuration models and schemas."""

from pydantic import BaseModel, Field


class ProjectEntry(BaseModel):
    """Registered Expo project."""

    name: str = ""
    slug: str = ""
    path: str
    last_build: str | None = None
    drive_folder_id: str | None = None


class AppConfig(BaseModel):
    """Global configuration model."""

    drive_folder_id: str = Field(default="", description="Default Google Drive Folder ID for uploads")
    naming_template: str = Field(default="{slug}-v{version}.apk", description="Template for output APK naming")
    android_projects_dir: str = Field(default="", description="Directory containing native Android Studio projects")
    projects: list[ProjectEntry] = Field(default_factory=list, description="List of registered projects")
