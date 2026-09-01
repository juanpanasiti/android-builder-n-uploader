"""Asynchronous build queue manager for coordinating sequential EAS builds."""

import asyncio
from collections.abc import Callable
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
import time

from android_builder.config.manager import ConfigManager
from android_builder.core.pipeline import BuildPipeline, PipelineResult


class ProjectState(str, Enum):
    """Execution states for a registered project."""

    IDLE = "idle"
    QUEUED = "queued"
    BUILDING = "building"
    UPLOADING = "uploading"
    SUCCESS = "success"
    ERROR = "error"
    CANCELLED = "cancelled"


@dataclass
class BuildJob:
    """Represents an enqueued or active build job."""

    project_path: str
    project_name: str = ""
    project_slug: str = ""
    drive_folder_id: str | None = None
    state: ProjectState = ProjectState.QUEUED
    stage_message: str = "Queued"
    progress: float = 0.0
    error_message: str | None = None
    result: PipelineResult | None = None
    pipeline: BuildPipeline | None = None
    enqueued_at: float = field(default_factory=time.time)
    started_at: float | None = None
    completed_at: float | None = None
    log_callback: Callable[[str], None] | None = None
    status_callback: Callable[[ProjectState, str], None] | None = None
    progress_callback: Callable[[float], None] | None = None
    completion_callback: Callable[[PipelineResult], None] | None = None


class BuildQueueManager:
    """Coordinates sequential FIFO builds with concurrency limit of 1 and cancellation support."""

    def __init__(self, config_manager: ConfigManager | None = None) -> None:
        self.config_manager = config_manager or ConfigManager()
        self.queue: list[BuildJob] = []
        self.active_job: BuildJob | None = None
        self.project_states: dict[str, ProjectState] = {}
        self.project_jobs: dict[str, BuildJob] = {}
        self.listeners: list[Callable[[], None]] = []
        self._worker_task: asyncio.Task | None = None
        self._lock = asyncio.Lock()

    def add_listener(self, callback: Callable[[], None]) -> None:
        """Register a callback to be notified when queue or job states change."""
        if callback not in self.listeners:
            self.listeners.append(callback)

    def remove_listener(self, callback: Callable[[], None]) -> None:
        """Unregister a previously registered listener callback."""
        if callback in self.listeners:
            self.listeners.remove(callback)

    def _notify_listeners(self) -> None:
        """Invoke all registered listener callbacks."""
        for cb in list(self.listeners):
            try:
                cb()
            except Exception:
                pass

    def normalize_path(self, path: str) -> str:
        """Normalize project path string."""
        return str(Path(path).expanduser().resolve())

    def get_state(self, project_path: str) -> ProjectState:
        """Retrieve current state for a project."""
        norm_path = self.normalize_path(project_path)
        return self.project_states.get(norm_path, ProjectState.IDLE)

    def get_job(self, project_path: str) -> BuildJob | None:
        """Retrieve latest job for a project."""
        norm_path = self.normalize_path(project_path)
        return self.project_jobs.get(norm_path)

    def get_queue_position(self, project_path: str) -> int | None:
        """Get 1-based queue index if project is in pending queue, else None."""
        norm_path = self.normalize_path(project_path)
        for idx, job in enumerate(self.queue):
            if job.project_path == norm_path:
                return idx + 1
        return None

    def is_busy(self, project_path: str) -> bool:
        """Check if project is currently queued, building, or uploading."""
        state = self.get_state(project_path)
        return state in (ProjectState.QUEUED, ProjectState.BUILDING, ProjectState.UPLOADING)

    def enqueue(
        self,
        project_path: str,
        project_name: str = "",
        project_slug: str = "",
        drive_folder_id: str | None = None,
        log_callback: Callable[[str], None] | None = None,
        status_callback: Callable[[ProjectState, str], None] | None = None,
        progress_callback: Callable[[float], None] | None = None,
        completion_callback: Callable[[PipelineResult], None] | None = None,
    ) -> BuildJob | None:
        """Enqueue a project for building. Returns None if already active/queued."""
        norm_path = self.normalize_path(project_path)
        if self.is_busy(norm_path):
            return None

        job = BuildJob(
            project_path=norm_path,
            project_name=project_name,
            project_slug=project_slug,
            drive_folder_id=drive_folder_id,
            state=ProjectState.QUEUED,
            stage_message="Queued",
            log_callback=log_callback,
            status_callback=status_callback,
            progress_callback=progress_callback,
            completion_callback=completion_callback,
        )

        self.queue.append(job)
        self.project_states[norm_path] = ProjectState.QUEUED
        self.project_jobs[norm_path] = job

        self._ensure_worker()
        self._notify_listeners()
        return job

    def cancel(self, project_path: str) -> bool:
        """Cancel a queued job or abort an active build."""
        norm_path = self.normalize_path(project_path)

        # Check if in pending queue
        for idx, job in enumerate(self.queue):
            if job.project_path == norm_path:
                self.queue.pop(idx)
                job.state = ProjectState.CANCELLED
                job.stage_message = "Cancelled"
                job.completed_at = time.time()
                self.project_states[norm_path] = ProjectState.CANCELLED
                if job.status_callback:
                    job.status_callback(ProjectState.CANCELLED, "Cancelled from queue")
                self._notify_listeners()
                return True

        # Check if currently active
        if self.active_job and self.active_job.project_path == norm_path:
            self.active_job.state = ProjectState.CANCELLED
            self.active_job.stage_message = "Cancelling..."
            if self.active_job.pipeline:
                self.active_job.pipeline.abort()
            self._notify_listeners()
            return True

        return False

    def _ensure_worker(self) -> None:
        """Ensure the background queue processing worker is active."""
        if self._worker_task is None or self._worker_task.done():
            self._worker_task = asyncio.create_task(self._process_queue())

    async def _process_queue(self) -> None:
        """Process enqueued build jobs in sequential FIFO order."""
        while True:
            async with self._lock:
                if not self.queue:
                    self.active_job = None
                    break
                self.active_job = self.queue.pop(0)

            job = self.active_job
            job.started_at = time.time()
            job.state = ProjectState.BUILDING
            job.stage_message = "Starting build..."
            self.project_states[job.project_path] = ProjectState.BUILDING
            self._notify_listeners()

            def emit_log(line: str) -> None:
                if job.log_callback:
                    job.log_callback(line)

            def emit_status(stage: str, msg: str) -> None:
                job.stage_message = msg
                if stage == "uploading":
                    job.state = ProjectState.UPLOADING
                    self.project_states[job.project_path] = ProjectState.UPLOADING
                elif stage == "error":
                    job.state = ProjectState.ERROR
                    self.project_states[job.project_path] = ProjectState.ERROR
                elif stage == "success":
                    job.state = ProjectState.SUCCESS
                    self.project_states[job.project_path] = ProjectState.SUCCESS
                elif stage == "cancelled":
                    job.state = ProjectState.CANCELLED
                    self.project_states[job.project_path] = ProjectState.CANCELLED
                else:
                    job.state = ProjectState.BUILDING
                    self.project_states[job.project_path] = ProjectState.BUILDING

                if job.status_callback:
                    job.status_callback(job.state, msg)
                self._notify_listeners()

            def emit_progress(val: float) -> None:
                job.progress = val
                if job.progress_callback:
                    job.progress_callback(val)

            pipeline = BuildPipeline(
                project_dir=job.project_path,
                config_manager=self.config_manager,
                drive_folder_id=job.drive_folder_id,
            )
            job.pipeline = pipeline

            try:
                result = await pipeline.execute(
                    status_callback=emit_status,
                    log_callback=emit_log,
                    progress_callback=emit_progress,
                )
                job.result = result
                job.completed_at = time.time()

                if result.cancelled:
                    job.state = ProjectState.CANCELLED
                    self.project_states[job.project_path] = ProjectState.CANCELLED
                elif result.success:
                    job.state = ProjectState.SUCCESS
                    self.project_states[job.project_path] = ProjectState.SUCCESS
                else:
                    job.state = ProjectState.ERROR
                    job.error_message = result.error_message
                    self.project_states[job.project_path] = ProjectState.ERROR

                if job.completion_callback:
                    job.completion_callback(result)

            except Exception as e:
                job.state = ProjectState.ERROR
                job.error_message = str(e)
                job.completed_at = time.time()
                self.project_states[job.project_path] = ProjectState.ERROR
                emit_log(f"Unhandled queue worker error: {e}")
            finally:
                self.active_job = None
                self._notify_listeners()
