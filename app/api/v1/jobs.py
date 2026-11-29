from fastapi import APIRouter, Depends, HTTPException, Query, Response

from app.api.deps import require_api_key
from app.db import get_job, insert_job, list_jobs
from app.schemas.job import JobCreate, JobResponse

router = APIRouter(
    prefix="/jobs", tags=["jobs"], dependencies=[Depends(require_api_key)]
)


@router.post("", response_model=JobResponse, status_code=201)
def create_job(job: JobCreate, response: Response):
    new_job_id = insert_job(job.payload)
    response.headers["Location"] = f"/v1/jobs/{new_job_id}"
    return get_job(new_job_id)


@router.get("/{job_id}", response_model=JobResponse)
def read_job(job_id: str):
    job = get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@router.get("", response_model=list[JobResponse])
def read_jobs(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    status: str | None = None,
):
    return list_jobs(limit, offset, status)
