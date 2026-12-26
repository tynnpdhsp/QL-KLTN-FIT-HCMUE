from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.api import (
    auth,
    ballots,
    catalogs,
    changes,
    councils,
    extensions,
    forms,
    home,
    lecturers,
    meetings,
    outlines,
    periods,
    profile,
    progress,
    registrations,
    regulations,
    remuneration,
    signings,
    theses,
    topics,
    users,
)
from app.business.errors import BusinessError

ROUTERS = (
    auth,
    profile,
    home,
    users,
    lecturers,
    catalogs,
    regulations,
    periods,
    topics,
    registrations,
    forms,
    signings,
    outlines,
    progress,
    changes,
    extensions,
    councils,
    meetings,
    theses,
    ballots,
    remuneration,
)


def explain(request: Request, error: BusinessError) -> JSONResponse:
    return JSONResponse({"detail": error.message}, error.status)


def explain_input(request: Request, error: RequestValidationError) -> JSONResponse:
    return JSONResponse({"detail": "Dữ liệu nhập vào không hợp lệ."}, 422)


def create_app() -> FastAPI:
    app = FastAPI(title="Quản lý khóa luận tốt nghiệp")
    for module in ROUTERS:
        app.include_router(module.router, prefix="/api")
    app.add_exception_handler(BusinessError, explain)
    app.add_exception_handler(RequestValidationError, explain_input)
    return app


app = create_app()
