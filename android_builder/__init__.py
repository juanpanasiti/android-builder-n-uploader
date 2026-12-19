"""Android Builder package."""

from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
import tomllib


def _load_version() -> str:
    """Read package version from pyproject.toml, falling back to installed metadata."""
    pyproject_path = Path(__file__).resolve().parent.parent / "pyproject.toml"
    if pyproject_path.is_file():
        with pyproject_path.open("rb") as f:
            data = tomllib.load(f)
        project_version = data.get("project", {}).get("version")
        if isinstance(project_version, str) and project_version.strip():
            return project_version.strip()

    try:
        return version("android-builder")
    except PackageNotFoundError:
        return "0.0.0"


__version__ = _load_version()
