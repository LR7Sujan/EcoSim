import hmac
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import Response
from starlette.concurrency import run_in_threadpool

from .config import IS_SERVERLESS
from .datasets import Baseline, DatasetError, DatasetStore, MAX_BYTES, Region, export_csv


def data_router(store: DatasetStore, admin_token: str | None = None) -> APIRouter:
    router = APIRouter(prefix="/api", tags=["Environmental data"])

    def get_baseline(region: str) -> Baseline:
        try:
            return store.baseline(region)
        except KeyError as exc:
            raise HTTPException(404, "Region not found.") from exc
        except (OSError, ValueError) as exc:
            raise HTTPException(503, "The dataset could not be loaded.") from exc

    @router.get("/regions")
    def regions() -> list[Region]:
        try:
            return list(store.regions().values())
        except (OSError, ValueError) as exc:
            raise HTTPException(503, "The region catalog could not be loaded.") from exc

    @router.get("/regions/{region}/baseline")
    def baseline(region: str) -> Baseline:
        return get_baseline(region)

    @router.get("/regions/{region}/baseline.csv")
    def download(region: str) -> Response:
        data = get_baseline(region)
        return Response(export_csv(data.records), media_type="text/csv",
                        headers={"Content-Disposition": 'attachment; filename="ecosim-baseline.csv"'})

    @router.post("/datasets/import", openapi_extra={
        "requestBody": {"required": True, "content": {"text/csv": {"schema": {"type": "string"}}}}
    })
    async def submit(request: Request) -> dict[str, int]:
        if IS_SERVERLESS and not admin_token:
            raise HTTPException(503, "Dataset imports are disabled in serverless mode unless ECOSIM_ADMIN_TOKEN is configured.")
        if admin_token:
            auth_header = request.headers.get("authorization", "")
            bearer = auth_header[7:].strip() if auth_header.lower().startswith("bearer ") else ""
            provided = request.headers.get("x-admin-token", "").strip() or bearer
            if not provided or not hmac.compare_digest(provided, admin_token):
                raise HTTPException(401, "Admin authorization required for dataset imports.")
        media_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
        if media_type != "text/csv":
            raise HTTPException(415, "Send a UTF-8 CSV with Content-Type: text/csv.")
        declared_length = request.headers.get("content-length", "").lstrip("0")
        limit = str(MAX_BYTES)
        if declared_length.isascii() and declared_length.isdecimal() and (
            len(declared_length) > len(limit)
            or (len(declared_length) == len(limit) and declared_length > limit)
        ):
            raise HTTPException(413, "CSV exceeds the 1 MiB limit.")
        payload = bytearray()
        async for chunk in request.stream():
            if len(payload) + len(chunk) > MAX_BYTES:
                raise HTTPException(413, "CSV exceeds the 1 MiB limit.")
            payload.extend(chunk)
        try:
            count = await run_in_threadpool(store.import_csv, bytes(payload))
        except DatasetError as exc:
            raise HTTPException(422, str(exc)) from exc
        except (OSError, ValueError) as exc:
            raise HTTPException(503, "The import store could not be accessed.") from exc
        return {"changed": count}

    return router
