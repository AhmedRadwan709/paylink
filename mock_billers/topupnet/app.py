import json
from decimal import Decimal, InvalidOperation
from typing import Literal

import httpx
from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

app = FastAPI(title="TopUpNet mock")

# In-memory state only.
state = {"mode": "normal", "outcome": "success", "duplicate": False}
topups: dict[str, dict] = {}
pending: list[str] = []  # references whose callback has not been sent yet


class ModeIn(BaseModel):
    mode: Literal["normal", "error", "down"]


class OutcomeIn(BaseModel):
    outcome: Literal["success", "failed"]


class DuplicateIn(BaseModel):
    enabled: bool


def send_callback(url: str, payload: dict) -> None:
    """The only place that touches the network. Tests replace it with a fake."""
    httpx.post(url, json=payload, timeout=5.0)


def bad_request() -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content={"error_code": "T400", "message": "bad request"},
    )


def parse_topup(data) -> dict | None:
    """Returns the validated fields, or None if the body is not acceptable."""
    if not isinstance(data, dict):
        return None
    for key in ("reference", "phone", "callback_url"):
        value = data.get(key)
        if not isinstance(value, str) or not value.strip():
            return None
    raw = data.get("amount")
    if not isinstance(raw, str):  # a JSON number would be a float
        return None
    try:
        amount = Decimal(raw.strip())
    except InvalidOperation:
        return None
    if not amount.is_finite() or amount <= 0:
        return None
    return {
        "reference": data["reference"],
        "phone": data["phone"],
        "amount": amount,
        "callback_url": data["callback_url"],
    }


def check_down() -> None:
    if state["mode"] == "down":
        raise HTTPException(status_code=503, detail="service unavailable")


# All v1 routes live under /v1 so a v2 router can be added next to it.
v1 = APIRouter(prefix="/v1", dependencies=[Depends(check_down)])


@v1.post("/topup")
async def topup(request: Request):
    if state["mode"] == "error":
        return JSONResponse(
            status_code=500,
            content={"error_code": "T500", "message": "internal error"},
        )
    try:
        data = json.loads(await request.body())
    except ValueError:
        return bad_request()
    parsed = parse_topup(data)
    if parsed is None:
        return bad_request()

    reference = parsed["reference"]
    if reference not in topups:  # a repeated reference queues nothing
        topups[reference] = {
            **parsed,
            "status": "ACCEPTED",
            "outcome": state["outcome"],  # captured now, applies to this top-up
        }
        pending.append(reference)
    return JSONResponse(
        status_code=202,
        content={"reference": reference, "status": "ACCEPTED"},
    )


@v1.get("/topup/{reference}")
def topup_status(reference: str):
    entry = topups.get(reference)
    if entry is None:
        return JSONResponse(status_code=404, content={"status": "NOT_FOUND"})
    return {"reference": reference, "status": entry["status"]}


app.include_router(v1)


@app.post("/admin/mode")
def set_mode(body: ModeIn):
    state["mode"] = body.mode
    return {"mode": state["mode"]}


@app.post("/admin/outcome")
def set_outcome(body: OutcomeIn):
    state["outcome"] = body.outcome
    return {"outcome": state["outcome"]}


@app.post("/admin/duplicate")
def set_duplicate(body: DuplicateIn):
    state["duplicate"] = body.enabled
    return {"enabled": state["duplicate"]}


@app.post("/admin/flush")
def flush():
    sent = 0
    while pending:
        entry = topups[pending.pop(0)]
        entry["status"] = entry["outcome"].upper()
        payload = {"reference": entry["reference"], "status": entry["outcome"]}
        send_callback(entry["callback_url"], dict(payload))
        sent += 1
        if state["duplicate"]:
            send_callback(entry["callback_url"], dict(payload))
            sent += 1
    return {"callbacks_sent": sent}


@app.post("/admin/reset")
def reset():
    topups.clear()
    pending.clear()
    state.update(mode="normal", outcome="success", duplicate=False)
    return dict(state)