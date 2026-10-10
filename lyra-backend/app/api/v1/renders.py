from typing import Annotated

from fastapi import Depends, Request, Response
from fastapi.responses import FileResponse

from app.api.v1.assets import SettingsDep, StoreDep
from app.core.errors import AppError
from app.models.render import RenderJobResponse, RenderRequest
from app.services import renders
from app.services.jobs import Job, JobManager
from app.utils.helpers import create_router

router = create_router("renders")


def get_job_manager(request: Request, settings: SettingsDep) -> JobManager:
    """One manager per app, created on first use with the active settings."""
    manager: JobManager | None = getattr(request.app.state, "job_manager", None)
    if manager is None:
        manager = JobManager(settings)
        request.app.state.job_manager = manager
    return manager


ManagerDep = Annotated[JobManager, Depends(get_job_manager)]


def get_job(job_id: str, manager: ManagerDep) -> Job:
    job = manager.get(job_id)
    if job is None:
        raise AppError(404, "render_not_found", "Render not found or expired")
    return job


JobDep = Annotated[Job, Depends(get_job)]


# Async: the job manager schedules its monitor task on the event loop.
@router.post("", status_code=202, response_model=RenderJobResponse)
async def create_render(
    body: RenderRequest, store: StoreDep, manager: ManagerDep, settings: SettingsDep
) -> RenderJobResponse:
    """Validate the project and queue an MP4 export."""
    return renders.job_response(renders.submit_render(body, store, manager, settings))


@router.get("/{job_id}", response_model=RenderJobResponse)
async def get_render(job: JobDep) -> RenderJobResponse:
    """Status and progress (0-100). Poll every 1-2 s."""
    return renders.job_response(job)


@router.get("/{job_id}/download", response_class=FileResponse)
async def download_render(job: JobDep) -> FileResponse:
    """The finished MP4, served as an attachment."""
    if job.status != "completed" or not job.output_path.is_file():
        raise AppError(409, "render_not_ready", "The render has not completed")
    return FileResponse(job.output_path, media_type="video/mp4", filename=job.download_name)


@router.delete("/{job_id}", status_code=204)
async def delete_render(job: JobDep, manager: ManagerDep) -> Response:
    """Cancel a queued or running render, or delete a finished one."""
    await manager.cancel(job)
    return Response(status_code=204)
