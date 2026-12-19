"""Core pipeline orchestrating the entire Android build, renaming, and upload flow."""

import asyncio
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import time

from android_builder.config.manager import ConfigManager
from android_builder.core.builder import EasBuildRunner
from android_builder.core.inspector import ProjectInspector, ProjectMetadata
from android_builder.core.renamer import ArtifactRenamer
from android_builder.core.uploader import GoogleDriveUploader, UploadResult


@dataclass
class PipelineResult:
    """Comprehensive result of the automated build pipeline."""

    success: bool
    metadata: ProjectMetadata | None = None
    renamed_apk_path: Path | None = None
    upload_result: UploadResult | None = None
    error_message: str | None = None
    duration_seconds: float = 0.0
    cancelled: bool = False


class BuildPipeline:
    """Orchestrates configuration validation, project inspection, EAS build, APK renaming, and Drive upload."""

    def __init__(
        self,
        project_dir: Path | str = ".",
        config_manager: ConfigManager | None = None,
        profile: str = "preview",
        drive_folder_id: str | None = None,
        naming_template: str | None = None,
    ) -> None:
        self.project_dir = Path(project_dir).expanduser().resolve()
        self.config_manager = config_manager or ConfigManager()
        self.profile = profile
        self.drive_folder_id = drive_folder_id
        self.naming_template = naming_template
        self.builder: EasBuildRunner | None = None
        self._cancelled: bool = False

    def abort(self) -> None:
        """Abort active pipeline execution immediately."""
        self._cancelled = True
        if self.builder is not None:
            self.builder.abort()

    async def execute(
        self,
        status_callback: Callable[[str, str], None] | None = None,
        log_callback: Callable[[str], None] | None = None,
        progress_callback: Callable[[float], None] | None = None,
        prompt_callback: Callable[[str, str], str] | None = None,
    ) -> PipelineResult:
        """Execute the end-to-end build and upload pipeline."""
        start_time = time.time()
        self._cancelled = False

        def set_status(stage: str, message: str) -> None:
            if status_callback is not None:
                status_callback(stage, message)

        def emit_log(line: str) -> None:
            if log_callback is not None:
                log_callback(line)

        try:
            # ---------------------------------------------------------
            # Step 1: Validate Environment & Credentials
            # ---------------------------------------------------------
            if self._cancelled:
                return PipelineResult(success=False, cancelled=True, error_message="Build cancelled by user")

            set_status("validating", "Validating configuration and credentials...")
            emit_log("=== Step 1: Validating Configuration & Credentials ===")

            is_valid, errors = self.config_manager.validate_environment(self.drive_folder_id)
            if not is_valid:
                error_details = "\n".join(errors)
                emit_log(f"Configuration Validation Failed:\n{error_details}")
                emit_log("\n" + self.config_manager.get_setup_guide())
                set_status("error", "Configuration validation failed")
                return PipelineResult(
                    success=False,
                    error_message=f"Configuration validation failed:\n{error_details}",
                    duration_seconds=time.time() - start_time,
                )

            config = self.config_manager.load_config()
            effective_folder_id = self.drive_folder_id or config.drive_folder_id
            effective_template = self.naming_template or config.naming_template or "{slug}-v{version}.apk"

            # ---------------------------------------------------------
            # Step 2: Inspect Project Metadata
            # ---------------------------------------------------------
            if self._cancelled:
                return PipelineResult(success=False, cancelled=True, error_message="Build cancelled by user")

            set_status("inspecting", "Inspecting Expo project metadata...")
            emit_log("\n=== Step 2: Inspecting Project Metadata ===")
            inspector = ProjectInspector(self.project_dir)
            metadata = inspector.inspect(prompt_callback=prompt_callback)

            emit_log(f"Project Name:    {metadata.name}")
            emit_log(f"Project Slug:    {metadata.slug}")
            emit_log(f"Project Version: {metadata.version}")
            if metadata.version_code:
                emit_log(f"Version Code:    {metadata.version_code}")

            # ---------------------------------------------------------
            # Step 3: Run Local EAS Build
            # ---------------------------------------------------------
            if self._cancelled:
                return PipelineResult(success=False, cancelled=True, error_message="Build cancelled by user")

            set_status("building", f"Building Android APK with EAS ({self.profile} profile)...")
            emit_log("\n=== Step 3: Running Local EAS Build ===")
            build_start_time = time.time()
            self.builder = EasBuildRunner(self.project_dir, profile=self.profile)
            build_result = await self.builder.run(log_callback=emit_log)

            if build_result.cancelled or self._cancelled:
                set_status("cancelled", "Build cancelled by user")
                return PipelineResult(
                    success=False,
                    cancelled=True,
                    metadata=metadata,
                    error_message="Build cancelled by user",
                    duration_seconds=time.time() - start_time,
                )

            if not build_result.success:
                set_status("error", "EAS build failed")
                return PipelineResult(
                    success=False,
                    metadata=metadata,
                    error_message=build_result.error_message or "EAS build failed",
                    duration_seconds=time.time() - start_time,
                )

            # ---------------------------------------------------------
            # Step 4: Locate & Rename APK Artifact
            # ---------------------------------------------------------
            if self._cancelled:
                return PipelineResult(success=False, cancelled=True, error_message="Build cancelled by user")

            set_status("renaming", "Locating and renaming generated APK...")
            emit_log("\n=== Step 4: Renaming APK Artifact ===")
            renamer = ArtifactRenamer(self.project_dir, naming_template=effective_template)
            try:
                renamed_apk = renamer.rename_artifact(metadata, build_start_time=build_start_time)
                emit_log(f"APK renamed successfully: {renamed_apk.name}")
                emit_log(f"Full Path: {renamed_apk}")
            except Exception as e:
                err_msg = f"Failed to rename generated APK: {e}"
                emit_log(f"ERROR: {err_msg}")
                set_status("error", err_msg)
                return PipelineResult(
                    success=False,
                    metadata=metadata,
                    error_message=err_msg,
                    duration_seconds=time.time() - start_time,
                )

            # ---------------------------------------------------------
            # Step 5: Upload to Google Drive
            # ---------------------------------------------------------
            if self._cancelled:
                return PipelineResult(success=False, cancelled=True, error_message="Build cancelled by user")

            set_status("uploading", "Uploading APK to Google Drive...")
            emit_log("\n=== Step 5: Uploading APK to Google Drive ===")
            uploader = GoogleDriveUploader(
                folder_id=effective_folder_id,
                credentials_file=self.config_manager.credentials_file,
                oauth_client_file=self.config_manager.oauth_client_file,
                oauth_token_file=self.config_manager.oauth_token_file,
            )

            subfolder_name = metadata.name.strip() or metadata.slug
            emit_log(f"Drive Subfolder:   {subfolder_name}")

            try:
                # Run blocking upload in thread pool to preserve async responsiveness
                upload_result = await asyncio.to_thread(
                    uploader.upload_apk,
                    apk_path=renamed_apk,
                    subfolder_name=subfolder_name,
                    progress_callback=progress_callback,
                    log_callback=emit_log,
                )
            except Exception as e:
                if self._cancelled:
                    set_status("cancelled", "Upload cancelled")
                    return PipelineResult(
                        success=False,
                        cancelled=True,
                        metadata=metadata,
                        renamed_apk_path=renamed_apk,
                        error_message="Upload cancelled",
                        duration_seconds=time.time() - start_time,
                    )
                err_msg = f"Failed to upload APK to Google Drive: {e}"
                emit_log(f"ERROR: {err_msg}")
                set_status("error", err_msg)
                return PipelineResult(
                    success=False,
                    metadata=metadata,
                    renamed_apk_path=renamed_apk,
                    error_message=err_msg,
                    duration_seconds=time.time() - start_time,
                )

            # Update last build time in project config if registered
            self.config_manager.add_project(
                path=str(self.project_dir),
                name=metadata.name,
                slug=metadata.slug,
                drive_folder_id=effective_folder_id,
            )
            config = self.config_manager.load_config()
            for p in config.projects:
                if p.path == str(self.project_dir):
                    p.last_build = datetime.now().isoformat()
            self.config_manager.save_config(config)

            total_duration = time.time() - start_time
            set_status("success", f"Build and upload complete in {total_duration:.1f}s!")
            emit_log(f"\n Pipeline completed successfully in {total_duration:.1f}s")
            if upload_result.web_view_link:
                emit_log(f" Download / View Link: {upload_result.web_view_link}")

            return PipelineResult(
                success=True,
                metadata=metadata,
                renamed_apk_path=renamed_apk,
                upload_result=upload_result,
                duration_seconds=total_duration,
            )

        except asyncio.CancelledError:
            self.abort()
            set_status("cancelled", "Build cancelled by user")
            return PipelineResult(
                success=False,
                cancelled=True,
                error_message="Build cancelled by user",
                duration_seconds=time.time() - start_time,
            )


class NativeUploadRunner:
    """Directly uploads pre-built native Android APK artifacts to Google Drive without renaming local files."""

    def __init__(
        self,
        config_manager: ConfigManager | None = None,
        drive_folder_id: str | None = None,
    ) -> None:
        self.config_manager = config_manager or ConfigManager()
        self.drive_folder_id = drive_folder_id
        self._cancelled: bool = False

    def abort(self) -> None:
        """Abort active upload execution."""
        self._cancelled = True

    async def upload(
        self,
        artifact,
        status_callback: Callable[[str, str], None] | None = None,
        log_callback: Callable[[str], None] | None = None,
        progress_callback: Callable[[float], None] | None = None,
    ) -> PipelineResult:
        """Upload a NativeVariantArtifact to Google Drive with target_name."""
        start_time = time.time()
        self._cancelled = False

        def set_status(stage: str, message: str) -> None:
            if status_callback is not None:
                status_callback(stage, message)

        def emit_log(line: str) -> None:
            if log_callback is not None:
                log_callback(line)

        try:
            if self._cancelled:
                return PipelineResult(success=False, cancelled=True, error_message="Upload cancelled by user")

            set_status("validating", "Validating configuration and credentials...")
            emit_log("=== Step 1: Validating Google Drive Configuration ===")

            is_valid, errors = self.config_manager.validate_environment(self.drive_folder_id)
            if not is_valid:
                error_details = "\n".join(errors)
                emit_log(f"Configuration Validation Failed:\n{error_details}")
                set_status("error", "Configuration validation failed")
                return PipelineResult(
                    success=False,
                    error_message=f"Configuration validation failed:\n{error_details}",
                    duration_seconds=time.time() - start_time,
                )

            if artifact.apk_path is None or not Path(artifact.apk_path).is_file():
                err_msg = f"APK file not found on disk: {artifact.output_file}"
                emit_log(f"ERROR: {err_msg}")
                set_status("error", err_msg)
                return PipelineResult(
                    success=False,
                    error_message=err_msg,
                    duration_seconds=time.time() - start_time,
                )

            config = self.config_manager.load_config()
            effective_folder_id = self.drive_folder_id or config.drive_folder_id

            target_drive_name = artifact.target_drive_name or artifact.output_file or Path(artifact.apk_path).name
            set_status("uploading", f"Uploading {artifact.variant_name} APK to Google Drive...")
            emit_log("\n=== Step 2: Uploading APK to Google Drive ===")
            emit_log(f"App Name:          {artifact.app_name}")
            emit_log(f"Variant:           {artifact.variant_name}")
            emit_log(f"Version:           {artifact.version_name}")
            emit_log(f"Local Source File: {artifact.apk_path}")
            subfolder_name = artifact.app_name
            emit_log(f"Drive Target Name: {target_drive_name}")
            if subfolder_name:
                emit_log(f"Drive Subfolder:   {subfolder_name}")

            uploader = GoogleDriveUploader(
                folder_id=effective_folder_id,
                credentials_file=self.config_manager.credentials_file,
                oauth_client_file=self.config_manager.oauth_client_file,
                oauth_token_file=self.config_manager.oauth_token_file,
            )

            upload_result = await asyncio.to_thread(
                uploader.upload_apk,
                apk_path=artifact.apk_path,
                target_name=target_drive_name,
                subfolder_name=subfolder_name,
                progress_callback=progress_callback,
                log_callback=emit_log,
            )

            total_duration = time.time() - start_time
            set_status("success", f"Upload complete in {total_duration:.1f}s!")
            emit_log(f"\n Artifact uploaded successfully in {total_duration:.1f}s")
            if upload_result.web_view_link:
                emit_log(f" Download / View Link: {upload_result.web_view_link}")

            return PipelineResult(
                success=True,
                upload_result=upload_result,
                duration_seconds=total_duration,
            )

        except asyncio.CancelledError:
            self.abort()
            set_status("cancelled", "Upload cancelled by user")
            return PipelineResult(
                success=False,
                cancelled=True,
                error_message="Upload cancelled by user",
                duration_seconds=time.time() - start_time,
            )
        except Exception as e:
            if self._cancelled:
                set_status("cancelled", "Upload cancelled")
                return PipelineResult(
                    success=False,
                    cancelled=True,
                    error_message="Upload cancelled",
                    duration_seconds=time.time() - start_time,
                )
            err_msg = f"Failed to upload APK to Google Drive: {e}"
            emit_log(f"ERROR: {err_msg}")
            set_status("error", err_msg)
            return PipelineResult(
                success=False,
                error_message=err_msg,
                duration_seconds=time.time() - start_time,
            )
