"""The application: routes, CORS, size limit, headers and error shape.

Run from backend/:  uvicorn app.main:app --host 127.0.0.1 --port 8000
"""

import logging
import traceback
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.core import updater
from app.core.db import public_settings
from app.features.chat.errors import ApiError
from app.features.chat.route import router
from app.features.speech.route import router as speech_router
from app.features.voice.audio import MAX_AUDIO_BYTES
from app.features.voice.route import TRANSCRIBE_PATH
from app.features.voice.route import router as voice_router

MAX_BODY_BYTES = 16 * 1024  # 500 characters in any script fit well inside this
HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
}

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
logger = logging.getLogger(__name__)


def error_response(code: str, message: str, status: int) -> JSONResponse:
    return JSONResponse({"error": {"code": code, "message": message}}, status)


def where(error: BaseException) -> str:
    """File, line and function of each step. The message is left out, because it can
    repeat the question."""
    steps = traceback.extract_tb(error.__traceback__)[-8:]
    return " > ".join(f"{Path(s.filename).name}:{s.lineno} {s.name}" for s in steps)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    stop = updater.start(public_settings().auto_update)
    yield
    if stop:
        stop.set()


app = FastAPI(
    title="Sindhu", docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan
)
app.include_router(router)
app.include_router(voice_router)
app.include_router(speech_router)


@app.middleware("http")
async def guard(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    """Refuse large bodies, hide unexpected errors and add headers."""
    length = request.headers.get("content-length")
    chunked = "transfer-encoding" in request.headers
    # A recording is the one request allowed to be large.
    path = request.url.path
    limit = MAX_AUDIO_BYTES if path == TRANSCRIBE_PATH else MAX_BODY_BYTES
    if chunked or (length and int(length) > limit):
        response = error_response("VALIDATION_ERROR", "The request is too large.", 422)
    else:
        try:
            response = await call_next(request)
        except Exception as error:  # noqa: BLE001 - the last line of defence
            logger.error(
                "Unhandled %s on %s at %s",
                type(error).__name__,
                request.url.path,
                where(error),
            )
            response = error_response("INTERNAL_ERROR", "Something went wrong.", 500)
    response.headers.update(HEADERS)
    return response


# Added last so it wraps everything above, and error replies carry CORS headers too.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[public_settings().frontend_origin],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


@app.exception_handler(ApiError)
def on_api_error(_request: Request, error: ApiError) -> JSONResponse:
    return error_response(error.code, error.message, error.status)


@app.exception_handler(RequestValidationError)
def on_bad_request(_request: Request, _error: RequestValidationError) -> JSONResponse:
    message = (
        "Send session_id (a UUID), a message of 1 to 500 characters, and language."
    )
    return error_response("VALIDATION_ERROR", message, 422)


@app.exception_handler(HTTPException)
def on_http_error(_request: Request, error: HTTPException) -> JSONResponse:
    code = "NOT_FOUND" if error.status_code in (404, 405) else "VALIDATION_ERROR"
    return error_response(code, str(error.detail), error.status_code)
