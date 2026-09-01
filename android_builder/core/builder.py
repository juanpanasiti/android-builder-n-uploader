"""EAS Build runner for local Android preview builds."""

import asyncio
from collections.abc import Callable
from dataclasses import dataclass
import os
from pathlib import Path
import signal
import sys

from android_builder.core.env import get_execution_env, resolve_executable


@dataclass
class BuildResult:
    """Outcome of EAS build execution."""

    success: bool
    exit_code: int
    command: list[str]
    error_message: str | None = None
    cancelled: bool = False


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
        self.env = get_execution_env()
        self._process: asyncio.subprocess.Process | None = None
        self._aborted: bool = False

    def build_command(self) -> list[str]:
        """Construct the EAS build command, locating npx if needed."""
        npx_bin = resolve_executable("npx", self.env) or "npx"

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

    def abort(self) -> None:
        """Terminate the active EAS build process group."""
        self._aborted = True
        if self._process is not None and self._process.returncode is None:
            pid = self._process.pid
            try:
                if sys.platform != "win32":
                    pgid = os.getpgid(pid)
                    os.killpg(pgid, signal.SIGTERM)
                else:
                    self._process.terminate()
            except Exception:
                try:
                    self._process.kill()
                except Exception:
                    pass

    async def run(
        self,
        log_callback: Callable[[str], None] | None = None,
    ) -> BuildResult:
        """Execute EAS build subprocess and stream lines to log_callback."""
        cmd = self.build_command()
        self._aborted = False

        def emit(line: str) -> None:
            if log_callback is not None:
                log_callback(line)

        emit(f"Starting EAS build: {' '.join(cmd)}")
        emit(f"Working Directory: {self.project_dir}")

        kwargs: dict = {
            "cwd": str(self.project_dir),
            "env": self.env,
            "stdout": asyncio.subprocess.PIPE,
            "stderr": asyncio.subprocess.STDOUT,
        }
        if sys.platform != "win32":
            kwargs["preexec_fn"] = os.setsid

        try:
            self._process = await asyncio.create_subprocess_exec(
                *cmd,
                **kwargs,
            )

            if self._process.stdout is not None:
                while True:
                    if self._aborted:
                        break
                    line_bytes = await self._process.stdout.readline()
                    if not line_bytes:
                        break
                    line_str = line_bytes.decode("utf-8", errors="replace").rstrip()
                    emit(line_str)

            if self._aborted:
                emit("Build cancelled by user.")
                return BuildResult(
                    success=False,
                    exit_code=-1,
                    command=cmd,
                    error_message="Build cancelled by user",
                    cancelled=True,
                )

            exit_code = await self._process.wait()
            success = (exit_code == 0)

            if not success:
                err_msg = f"EAS build failed with exit code {exit_code}"
                emit(f"ERROR: {err_msg}")
                return BuildResult(success=False, exit_code=exit_code, command=cmd, error_message=err_msg)

            emit("EAS build completed successfully.")
            return BuildResult(success=True, exit_code=0, command=cmd)

        except asyncio.CancelledError:
            self.abort()
            emit("Build cancelled.")
            return BuildResult(
                success=False,
                exit_code=-1,
                command=cmd,
                error_message="Build cancelled",
                cancelled=True,
            )
        except FileNotFoundError as e:
            err_msg = f"Command execution failed (executable not found): {e}"
            emit(f"ERROR: {err_msg}")
            return BuildResult(success=False, exit_code=127, command=cmd, error_message=err_msg)
        except Exception as e:
            if self._aborted:
                emit("Build process terminated.")
                return BuildResult(
                    success=False,
                    exit_code=-1,
                    command=cmd,
                    error_message="Build cancelled by user",
                    cancelled=True,
                )
            err_msg = f"Unexpected build error: {e}"
            emit(f"ERROR: {err_msg}")
            return BuildResult(success=False, exit_code=1, command=cmd, error_message=err_msg)
        finally:
            self._process = None
