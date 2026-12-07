from http import HTTPStatus
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.openapi.utils import get_openapi
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError
from starlette.exceptions import HTTPException as StarletteHTTPException

from ticket_api import services
from ticket_api.routes import router
from ticket_api.schemas import ProblemDetails

app = FastAPI(
    title="Ticket API with Persistence",
    version="1.0.0",
    description=(
        "API for managing users, support tickets, and ticket comments. "
        "No authentication is defined by this contract."
    ),
    openapi_tags=[
        {"name": "Users", "description": "User management"},
        {"name": "Tickets", "description": "Ticket management"},
        {"name": "Comments", "description": "Comments associated with tickets"},
    ],
    servers=[
        {
            "url": "http://localhost:8000",
            "description": "Local development server",
        }
    ],
)
app.include_router(router)


def _custom_openapi() -> dict[str, Any]:
    if app.openapi_schema is not None:
        return app.openapi_schema

    openapi_schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
        tags=app.openapi_tags,
        servers=app.servers,
        openapi_version=app.openapi_version,
    )
    for path_item in openapi_schema["paths"].values():
        for operation in path_item.values():
            if not isinstance(operation, dict) or "responses" not in operation:
                continue
            for status_code in ("400", "404", "422"):
                response = operation["responses"].get(status_code)
                if response is not None:
                    content = response.setdefault("content", {})
                    content.pop("application/json", None)
                    content["application/problem+json"] = {
                        "schema": {
                            "$ref": "#/components/schemas/ProblemDetails"
                        }
                    }

    app.openapi_schema = openapi_schema
    return app.openapi_schema


app.openapi = _custom_openapi


def _problem_response(
    request: Request,
    *,
    status_code: int,
    title: str,
    detail: str,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    problem = ProblemDetails(
        title=title,
        status=status_code,
        detail=detail,
        instance=request.url.path,
    )
    return JSONResponse(
        status_code=status_code,
        content=problem.model_dump(exclude_none=True),
        media_type="application/problem+json",
        headers=headers,
    )


@app.exception_handler(services.ResourceNotFoundError)
async def resource_not_found_handler(
    request: Request,
    exc: services.ResourceNotFoundError,
) -> JSONResponse:
    return _problem_response(
        request,
        status_code=404,
        title="Not Found",
        detail=str(exc),
    )


@app.exception_handler(services.RelatedResourceNotFoundError)
async def related_resource_not_found_handler(
    request: Request,
    exc: services.RelatedResourceNotFoundError,
) -> JSONResponse:
    return _problem_response(
        request,
        status_code=400,
        title="Bad Request",
        detail=str(exc),
    )


@app.exception_handler(IntegrityError)
async def integrity_error_handler(
    request: Request,
    exc: IntegrityError,
) -> JSONResponse:
    return _problem_response(
        request,
        status_code=400,
        title="Bad Request",
        detail="The request conflicts with an existing resource or reference.",
    )


@app.exception_handler(RequestValidationError)
async def request_validation_error_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    return _problem_response(
        request,
        status_code=422,
        title="Unprocessable Content",
        detail="The request failed validation.",
    )


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(
    request: Request,
    exc: StarletteHTTPException,
) -> JSONResponse:
    try:
        title = HTTPStatus(exc.status_code).phrase
    except ValueError:
        title = "HTTP Error"
    detail = exc.detail if isinstance(exc.detail, str) else "The request could not be completed."
    return _problem_response(
        request,
        status_code=exc.status_code,
        title=title,
        detail=detail,
        headers=exc.headers,
    )
