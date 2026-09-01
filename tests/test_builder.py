"""Unit tests for EasBuildRunner process group and cancellation."""

import asyncio
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

from android_builder.core.builder import EasBuildRunner


def test_build_command_construction(tmp_path: Path) -> None:
    runner = EasBuildRunner(project_dir=tmp_path, profile="preview", platform="android")
    cmd = runner.build_command()

    assert "eas-cli" in cmd
    assert "build" in cmd
    assert "--platform" in cmd
    assert "android" in cmd
    assert "--profile" in cmd
    assert "preview" in cmd
    assert "--local" in cmd


async def test_builder_abort_terminates_process(tmp_path: Path) -> None:
    runner = EasBuildRunner(project_dir=tmp_path)
    mock_process = AsyncMock()
    mock_process.pid = 99999
    mock_process.returncode = None

    runner._process = mock_process
    with patch("os.killpg") as mock_killpg, patch("os.getpgid", return_value=99999):
        runner.abort()
        assert runner._aborted is True
        mock_killpg.assert_called_once()
