"""Artifact locator and renamer for generated Android APK files."""

from pathlib import Path
import time

from android_builder.core.inspector import ProjectMetadata


class ArtifactRenamer:
    """Finds generated APK in project directory and renames it according to metadata."""

    def __init__(self, project_dir: Path | str, naming_template: str = "{slug}-v{version}.apk") -> None:
        self.project_dir = Path(project_dir).expanduser().resolve()
        self.naming_template = naming_template

    def find_latest_apk(self, build_start_time: float | None = None) -> Path | None:
        """Find the latest .apk file in the project directory.

        If build_start_time is given, prioritizes files created/modified after that time.
        """
        # First check project root directory
        apks = list(self.project_dir.glob("*.apk"))

        # If none in root, check common build subdirectories (e.g. android/app/build/outputs/apk/)
        if not apks:
            apks = list(self.project_dir.glob("android/app/build/outputs/apk/**/*.apk"))

        if not apks:
            return None

        # Filter by build start time if provided
        if build_start_time is not None:
            recent_apks = [apk for apk in apks if apk.stat().st_mtime >= (build_start_time - 10.0)]
            if recent_apks:
                apks = recent_apks

        # Sort by modification time descending
        apks.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        return apks[0]

    def format_filename(self, metadata: ProjectMetadata) -> str:
        """Render the target APK filename using the naming template."""
        # Sanitize slug
        clean_slug = metadata.slug.strip().replace(" ", "-").lower()
        clean_name = metadata.name.strip().replace(" ", "_")
        clean_version = metadata.version.strip()
        version_code = str(metadata.version_code) if metadata.version_code is not None else "1"

        filename = self.naming_template.format(
            slug=clean_slug,
            name=clean_name,
            version=clean_version,
            version_code=version_code,
        )

        if not filename.endswith(".apk"):
            filename += ".apk"

        return filename

    def rename_artifact(
        self,
        metadata: ProjectMetadata,
        source_apk: Path | None = None,
        build_start_time: float | None = None,
    ) -> Path:
        """Locate and rename the APK artifact.

        Raises FileNotFoundError if no APK is located.
        """
        target_name = self.format_filename(metadata)
        target_path = self.project_dir / target_name

        apk_to_rename = source_apk or self.find_latest_apk(build_start_time)
        if apk_to_rename is None or not apk_to_rename.is_file():
            raise FileNotFoundError(f"No generated .apk file found in {self.project_dir}")

        # If already named correctly at destination, return it
        if apk_to_rename.resolve() == target_path.resolve():
            return target_path

        # If target file already exists and is different from source, overwrite
        if target_path.is_file():
            target_path.unlink()

        apk_to_rename.rename(target_path)
        return target_path
