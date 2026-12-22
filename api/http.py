"""FastAPI adapter. Only POST /events/post can commit an event."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from . import service, tools
from .errors import APIError

app = FastAPI(title="Fund I calculation API")


@app.exception_handler(APIError)
def handle_error(request: Request, error: APIError):
    if error.code.startswith("UNKNOWN_"):
        status = 404
    elif error.code in {"NOT_PREVIEWED", "TIEOUT_FAILED", "STALE_PREVIEW", "ALREADY_POSTED"}:
        status = 409
    else:
        status = 422
    return JSONResponse({"code": error.code, "message": error.message}, status_code=status)


@app.exception_handler(RequestValidationError)
def handle_validation(request: Request, error: RequestValidationError):
    return handle_error(request, tools.validation_error(error.errors()[0]))


@app.get("/funds/{fund_id}/terms")
def get_fund_terms(fund_id: str):
    return service.get_fund_terms(fund_id)


@app.get("/funds/{fund_id}/partners")
def list_partners(fund_id: str, as_of: tools.Day):
    return service.list_partners(fund_id, as_of)


@app.post("/previews/capital-call")
def preview_capital_call(request: tools.CapitalCall):
    return service.preview_capital_call(**request.model_dump())


@app.post("/previews/closing")
def preview_closing(request: tools.Closing):
    return service.preview_closing(**request.model_dump())


@app.post("/previews/distribution")
def preview_distribution(request: tools.Distribution):
    return service.preview_distribution(**request.model_dump())


@app.post("/events/post")
def post_event(request: tools.PostEvent):
    return service.post_event(**request.model_dump())


@app.get("/partners/{partner_id}/capital-account")
def get_capital_account(partner_id: str, as_of: tools.Day):
    return service.get_capital_account(partner_id, as_of)


@app.get("/funds/{fund_id}/tieouts")
def run_tieouts(fund_id: str, as_of: tools.Day, preview_id: str | None = None):
    return service.run_tieouts(fund_id, as_of, preview_id=preview_id)


@app.get("/lines/{line_id}/explain")
def explain(line_id: str):
    return service.explain(line_id)
