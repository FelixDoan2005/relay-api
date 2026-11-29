from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.api.v1.jobs import router as jobs_router
from app.db import init_db


@asynccontextmanager
async def startup(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="Relay", version="0.1.0", lifespan=startup)
app.include_router(jobs_router, prefix="/v1")


@app.exception_handler(HTTPException)
def http_error(request: Request, exc: HTTPException) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": {"code": exc.status_code, "message": exc.detail}},
    )


@app.exception_handler(RequestValidationError)
def validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content={"error": {"code": 422, "message": "Invalid request"}},
    )


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
