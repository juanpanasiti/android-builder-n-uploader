"""EAS Build runner for local Android preview builds."""

import asyncio
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
import shutil


@dataclass
class BuildResult:
    """Outcome of EAS build execution."""

    success: bool
    exit_code: int
    command: list[str]
    error_message: str | None = None


class EasBuildRunner:
    """Runs EAS CLI local build asynchronously with real-time output streaming."""

    def __init__(
        self,
        project_dir: Path | str,
        profile: str = "preview",
        platform: str = "android",
    ) -> None:
        self.project_dir = Path(project_dir).expanduser().resolve()
        self.profile = profile
        self.platform = platform

    def build_command(self) -> list[str]:
        """Construct the EAS build command, locating npx if needed."""
        npx_bin = "npx"
        if not shutil.which("npx"):
            nvm_dir = Path.home() / ".nvm" / "versions" / "node"
            if nvm_dir.is_dir():
                for node_ver in sorted(nvm_dir.glob("*"), reverse=True):
                    candidate = node_ver / "bin" / "npx"
                    if candidate.is_file():
                        npx_bin = str(candidate)
                        break

        return [
            npx_bin,
            "-y",
            "eas-cli",
            "build",
            "--platform",
            self.platform,
            "--profile",
            self.profile,
            "--local",
        ]


    async def run(
        self,
        log_callback: Callable[[str], None] | None = None,
    ) -> BuildResult:
        """Execute EAS build subprocess and stream lines to log_callback."""
        cmd = self.build_command()

        def emit(line: str) -> None:
            if log_callback is not None:
                log_callback(line)

        emit(f"Starting EAS build: {' '.join(cmd)}")
        emit(f"Working Directory: {self.project_dir}")

        try:
            process = await asyncio.create_subprocess_exec(
                *cmd,
                cwd=str(self.project_dir),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.STDOUT,
            )

            if process.stdout is not None:
                while True:
                    line_bytes = await process.stdout.readline()
                    if not line_bytes:
                        break
                    line_str = line_bytes.decode("utf-8", errors="replace").rstrip()
                    emit(line_str)

            exit_code = await process.wait()
            success = (exit_code == 0)

            if not success:
                err_msg = f"EAS build failed with exit code {exit_code}"
                emit(f"ERROR: {err_msg}")
                return BuildResult(success=False, exit_code=exit_code, command=cmd, error_message=err_msg)

            emit("EAS build completed successfully.")
            return BuildResult(success=True, exit_code=0, command=cmd)

        except FileNotFoundError as e:
            err_msg = f"Command execution failed (executable not found): {e}"
            emit(f"ERROR: {err_msg}")
            return BuildResult(success=False, exit_code=127, command=cmd, error_message=err_msg)
        except Exception as e:
            err_msg = f"Unexpected build error: {e}"
            emit(f"ERROR: {err_msg}")
            return BuildResult(success=False, exit_code=1, command=cmd, error_message=err_msg)
