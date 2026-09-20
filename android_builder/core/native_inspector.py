"""Project inspector and artifact detector for native Android Studio / Gradle projects."""

import base64
from dataclasses import dataclass, field
import json
import mimetypes
from pathlib import Path


@dataclass
class NativeVariantArtifact:
    """Artifact information parsed from output-metadata.json."""

    variant_name: str
    version_name: str
    version_code: int | None = None
    application_id: str = ""
    app_name: str = ""
    output_file: str = ""
    apk_path: Path | None = None
    target_drive_name: str = ""
    metadata_json_path: Path | None = None
    is_signed: bool = False


@dataclass
class NativeProjectMetadata:
    """Extracted metadata for a native Android Gradle project."""

    name: str
    project_dir: Path
    icon_path: Path | None = None
    icon_data_uri: str | None = None
    variants: list[NativeVariantArtifact] = field(default_factory=list)


class NativeProjectInspector:
    """Inspects native Android Gradle projects and locates compiled APK artifacts."""

    GRADLE_MARKERS = (
        "settings.gradle.kts",
        "settings.gradle",
        "build.gradle.kts",
        "build.gradle",
        "gradlew",
        "gradlew.bat",
    )

    MIPMAP_ICON_CANDIDATES = (
        "app/src/main/res/mipmap-xxxhdpi/ic_launcher.webp",
        "app/src/main/res/mipmap-xxhdpi/ic_launcher.webp",
        "app/src/main/res/mipmap-xhdpi/ic_launcher.webp",
        "app/src/main/res/mipmap-hdpi/ic_launcher.webp",
        "app/src/main/res/mipmap-mdpi/ic_launcher.webp",
        "app/src/main/res/mipmap-xxxhdpi/ic_launcher.png",
        "app/src/main/res/mipmap-xxhdpi/ic_launcher.png",
        "app/src/main/res/mipmap-xhdpi/ic_launcher.png",
        "app/src/main/res/mipmap-hdpi/ic_launcher.png",
        "app/src/main/res/mipmap-mdpi/ic_launcher.png",
        "app/src/main/res/mipmap-xxxhdpi/ic_launcher_round.webp",
        "app/src/main/res/mipmap-xxhdpi/ic_launcher_round.webp",
        "app/src/main/res/mipmap-xxxhdpi/ic_launcher_round.png",
    )

    def __init__(self, project_dir: Path | str) -> None:
        self.project_dir = Path(project_dir).expanduser().resolve()

    @classmethod
    def is_native_android_project(cls, candidate_dir: Path | str) -> bool:
        """Check if a directory is a pure native Android project.

        Must have:
        1. An 'app' directory.
        2. At least one Gradle marker file.
        3. No Expo 'app.json' file (to avoid confusing with Expo projects).
        """
        path = Path(candidate_dir).expanduser().resolve()
        if not path.is_dir():
            return False

        # Exclude Expo React Native projects
        if (path / "app.json").is_file() or (path / "app.config.json").is_file():
            return False

        # Must have an app subdirectory
        app_dir = path / "app"
        if not app_dir.is_dir():
            return False

        # Must contain at least one Gradle indicator in root or in app
        has_gradle = any((path / marker).is_file() for marker in cls.GRADLE_MARKERS)
        if not has_gradle:
            has_app_gradle = (app_dir / "build.gradle").is_file() or (app_dir / "build.gradle.kts").is_file()
            if not has_app_gradle:
                return False

        return True

    def get_icon_path(self) -> Path | None:
        """Locate launcher icon file, prioritizing mipmap-xxxhdpi/ic_launcher.webp."""
        for rel_candidate in self.MIPMAP_ICON_CANDIDATES:
            cand = (self.project_dir / rel_candidate).resolve()
            if cand.is_file() and cand.stat().st_size > 0:
                if cand.stat().st_size < 5 * 1024 * 1024:
                    return cand
        return None

    def get_icon_data_uri(self) -> str | None:
        """Encode the launcher icon as a Base64 data URI for UI rendering."""
        icon_path = self.get_icon_path()
        if icon_path is None:
            return None

        try:
            mime_type, _ = mimetypes.guess_type(str(icon_path))
            if not mime_type:
                if icon_path.suffix.lower() == ".webp":
                    mime_type = "image/webp"
                else:
                    mime_type = "image/png"

            raw_bytes = icon_path.read_bytes()
            encoded = base64.b64encode(raw_bytes).decode("utf-8")
            return f"data:{mime_type};base64,{encoded}"
        except Exception:
            return None

    def detect_artifacts(self) -> list[NativeVariantArtifact]:
        """Discover and parse output-metadata.json files in app/<variant>/ and build outputs."""
        artifacts: list[NativeVariantArtifact] = []
        app_dir = self.project_dir / "app"
        if not app_dir.is_dir():
            return artifacts

        metadata_files: list[tuple[Path, bool]] = []

        # 1. Check signed/direct app/<variant>/output-metadata.json (is_signed=True)
        for child in app_dir.iterdir():
            if child.is_dir() and child.name not in ("build", "src", ".gradle", ".cxx"):
                meta_candidate = child / "output-metadata.json"
                if meta_candidate.is_file():
                    metadata_files.append((meta_candidate, True))

        # 2. Check standard Gradle build outputs app/build/outputs/apk/<variant>/output-metadata.json (is_signed=False)
        gradle_outputs_dir = app_dir / "build" / "outputs" / "apk"
        if gradle_outputs_dir.is_dir():
            for meta_candidate in gradle_outputs_dir.glob("**/output-metadata.json"):
                if not any(meta_candidate == mf[0] for mf in metadata_files):
                    metadata_files.append((meta_candidate, False))

        # Parse each output-metadata.json
        for meta_file, is_signed in metadata_files:
            artifact = self._parse_output_metadata(meta_file, is_signed=is_signed)
            if artifact is not None:
                artifacts.append(artifact)

        # Sort variants so release appears first, signed variants prioritized
        artifacts.sort(
            key=lambda a: (
                0 if a.variant_name.lower() == "release" else 1,
                0 if a.is_signed else 1,
                a.variant_name,
            )
        )
        return artifacts

    def _parse_output_metadata(self, meta_file: Path, is_signed: bool = False) -> NativeVariantArtifact | None:
        """Parse an output-metadata.json file and construct a NativeVariantArtifact."""
        try:
            with open(meta_file, encoding="utf-8") as f:
                data = json.load(f)

            application_id = str(data.get("applicationId", "")).strip()
            variant_name = str(data.get("variantName", "")).strip()
            if not variant_name:
                variant_name = meta_file.parent.name

            # Last component of applicationId gives app name
            if application_id:
                app_name = application_id.split(".")[-1].strip().lower()
            else:
                app_name = self.project_dir.name.lower().replace(" ", "-")

            elements = data.get("elements", [])
            version_name = ""
            version_code: int | None = None
            output_file_name = ""

            if elements and isinstance(elements, list) and isinstance(elements[0], dict):
                first_elem = elements[0]
                version_name = str(first_elem.get("versionName", "")).strip()
                v_code = first_elem.get("versionCode")
                if v_code is not None:
                    try:
                        version_code = int(v_code)
                    except (ValueError, TypeError):
                        version_code = None
                output_file_name = str(first_elem.get("outputFile", "")).strip()

            if not version_name:
                version_name = "1.0.0"

            # Locate local APK file
            apk_path: Path | None = None
            if output_file_name:
                cand_apk = meta_file.parent / output_file_name
                if cand_apk.is_file():
                    apk_path = cand_apk.resolve()

            # If not found via outputFile, search for any .apk in same directory
            if apk_path is None:
                found_apks = list(meta_file.parent.glob("*.apk"))
                if found_apks:
                    apk_path = found_apks[0].resolve()
                    output_file_name = apk_path.name

            clean_app_name = app_name.replace(" ", "-")
            # If signed, standard name; if unsigned and from build outputs, append -unsigned
            sign_suffix = "" if is_signed else "-unsigned"
            target_drive_name = f"{clean_app_name}-v{version_name}-{variant_name}{sign_suffix}.apk"

            return NativeVariantArtifact(
                variant_name=variant_name,
                version_name=version_name,
                version_code=version_code,
                application_id=application_id,
                app_name=app_name,
                output_file=output_file_name,
                apk_path=apk_path,
                target_drive_name=target_drive_name,
                metadata_json_path=meta_file.resolve(),
                is_signed=is_signed,
            )
        except Exception:
            return None

    def inspect(self) -> NativeProjectMetadata:
        """Inspect the project directory and build NativeProjectMetadata."""
        name = self.project_dir.name
        icon_path = self.get_icon_path()
        icon_data_uri = self.get_icon_data_uri()
        variants = self.detect_artifacts()

        return NativeProjectMetadata(
            name=name,
            project_dir=self.project_dir,
            icon_path=icon_path,
            icon_data_uri=icon_data_uri,
            variants=variants,
        )

    @classmethod
    def scan_directory(cls, root_dir: Path | str) -> list[NativeProjectMetadata]:
        """Scan child subdirectories in root_dir and return metadata for all native Android projects."""
        root = Path(root_dir).expanduser().resolve()
        if not root.is_dir():
            return []

        projects: list[NativeProjectMetadata] = []
        try:
            for child in sorted(root.iterdir()):
                if child.is_dir() and not child.name.startswith("."):
                    if cls.is_native_android_project(child):
                        inspector = cls(child)
                        projects.append(inspector.inspect())
        except Exception:
            pass

        return projects
