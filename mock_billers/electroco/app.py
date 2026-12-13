import asyncio
import os
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel

app = FastAPI(title="ElectroCo mock")

# In-memory state only.
state = {"mode": "normal"}
payments: dict[str, dict] = {}
METERS = {"123456": Decimal("350.00")}


class InquiryIn(BaseModel):
    meter_number: str


class PayIn(BaseModel):
    reference: str
    amount: Decimal


class ModeIn(BaseModel):
    mode: Literal["normal", "slow", "error", "down", "refuse"]


def money(value: Decimal) -> str:
    return f"{value:.2f}"


def error_500() -> JSONResponse:
    return JSONResponse(
        status_code=500,
        content={"error_code": "E500", "message": "internal error"},
    )


async def apply_mode() -> None:
    """Applies to every /v1 route: `down` fails fast, `slow` delays."""
    if state["mode"] == "down":
        raise HTTPException(status_code=503, detail="service unavailable")
    if state["mode"] == "slow":
        await asyncio.sleep(float(os.environ.get("SLOW_SECONDS", "12")))


# All v1 routes live under /v1 so a v2 router can be added next to it.
v1 = APIRouter(prefix="/v1", dependencies=[Depends(apply_mode)])


@v1.post("/inquiry")
def inquiry(body: InquiryIn):
    if state["mode"] == "error":
        return error_500()
    amount_due = METERS.get(body.meter_number)
    if amount_due is None:
        return JSONResponse(
            status_code=404,
            content={"error_code": "E404", "message": "meter not found"},
        )
    return {
        "meter_number": body.meter_number,
        "amount_due": money(amount_due),
        "currency": "EGP",
    }


@v1.post("/pay")
def pay(body: PayIn):
    if state["mode"] == "error":
        return error_500()
    if body.reference in payments:  # duplicate: return the first stored result
        return payments[body.reference]
    if state["mode"] == "refuse":
        return {
            "reference": body.reference,
            "status": "REFUSED",
            "error_code": "E100",
            "message": "payment refused",
        }
    payments[body.reference] = {"reference": body.reference, "status": "PAID"}
    return payments[body.reference]


@v1.get("/payments/{reference}")
def payment_status(reference: str):
    if reference not in payments:
        return JSONResponse(status_code=404, content={"status": "NOT_FOUND"})
    return payments[reference]


app.include_router(v1)


@app.post("/admin/mode")
def set_mode(body: ModeIn):
    state["mode"] = body.mode
    return {"mode": state["mode"]}


@app.post("/admin/reset")
def reset():
    payments.clear()
    state["mode"] = "normal"
    return {"mode": state["mode"]}