"""Unit tests for BuildQueueManager."""

import asyncio
from pathlib import Path
from unittest.mock import AsyncMock, patch

from android_builder.config.manager import ConfigManager
from android_builder.core.pipeline import PipelineResult
from android_builder.core.queue import BuildQueueManager, ProjectState


async def test_queue_enqueue_and_fifo_order(tmp_path: Path) -> None:
    proj1 = tmp_path / "proj1"
    proj2 = tmp_path / "proj2"
    proj1.mkdir()
    proj2.mkdir()

    cfg_mgr = ConfigManager(config_dir=tmp_path / "config")
    queue_mgr = BuildQueueManager(config_manager=cfg_mgr)

    # Disable auto worker processing for manual inspection
    with patch.object(queue_mgr, "_ensure_worker"):
        job1 = queue_mgr.enqueue(str(proj1), project_name="Proj 1", project_slug="proj-1")
        job2 = queue_mgr.enqueue(str(proj2), project_name="Proj 2", project_slug="proj-2")

        assert job1 is not None
        assert job2 is not None
        assert queue_mgr.get_state(str(proj1)) == ProjectState.QUEUED
        assert queue_mgr.get_state(str(proj2)) == ProjectState.QUEUED
        assert queue_mgr.get_queue_position(str(proj1)) == 1
        assert queue_mgr.get_queue_position(str(proj2)) == 2

        # Prevent duplicate enqueue
        assert queue_mgr.enqueue(str(proj1)) is None


async def test_queue_cancel_pending_job(tmp_path: Path) -> None:
    proj1 = tmp_path / "proj1"
    proj1.mkdir()

    cfg_mgr = ConfigManager(config_dir=tmp_path / "config")
    queue_mgr = BuildQueueManager(config_manager=cfg_mgr)

    with patch.object(queue_mgr, "_ensure_worker"):
        queue_mgr.enqueue(str(proj1), project_name="Proj 1")
        assert queue_mgr.get_state(str(proj1)) == ProjectState.QUEUED

        cancelled = queue_mgr.cancel(str(proj1))
        assert cancelled is True
        assert queue_mgr.get_state(str(proj1)) == ProjectState.CANCELLED
        assert len(queue_mgr.queue) == 0


async def test_queue_cancel_active_job(tmp_path: Path) -> None:
    proj1 = tmp_path / "proj1"
    proj1.mkdir()

    cfg_mgr = ConfigManager(config_dir=tmp_path / "config")
    queue_mgr = BuildQueueManager(config_manager=cfg_mgr)

    mock_pipeline = MagicMock()
    mock_pipeline.abort = MagicMock()

    job = queue_mgr.enqueue(str(proj1), project_name="Proj 1")
    queue_mgr.queue.clear()
    queue_mgr.active_job = job
    job.pipeline = mock_pipeline
    job.state = ProjectState.BUILDING
    queue_mgr.project_states[queue_mgr.normalize_path(str(proj1))] = ProjectState.BUILDING

    cancelled = queue_mgr.cancel(str(proj1))
    assert cancelled is True
    mock_pipeline.abort.assert_called_once()


from unittest.mock import MagicMock
