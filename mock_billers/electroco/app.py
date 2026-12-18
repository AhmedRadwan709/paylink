import asyncio
import hashlib
import hmac
import os
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, StrictInt

app = FastAPI(title="ElectroCo mock")

# In-memory state only.
state = {"mode": "normal"}
payments: dict[str, dict] = {}
payments_v2: dict[str, dict] = {}  # v2 stores a different shape, so it has its own store
METERS = {"123456": Decimal("350.00")}


class InquiryIn(BaseModel):
    meter_number: str


class PayIn(BaseModel):
    reference: str
    amount: Decimal


class InquiryV2In(BaseModel):
    meterNumber: str


class PayV2In(BaseModel):
    paymentReference: str
    amountPiasters: StrictInt  # integer piasters only


class ModeIn(BaseModel):
    mode: Literal["normal", "slow", "error", "down", "refuse"]


def money(value: Decimal) -> str:
    return f"{value:.2f}"


def error_500() -> JSONResponse:
    return JSONResponse(
        status_code=500,
        content={"error_code": "E500", "message": "internal error"},
    )


def error_500_v2() -> JSONResponse:
    return JSONResponse(
        status_code=500,
        content={"errorCode": "E500", "errorMessage": "internal error"},
    )


async def apply_mode() -> None:
    """Applies to every /v1 and /v2 route: `down` fails fast, `slow` delays."""
    if state["mode"] == "down":
        raise HTTPException(status_code=503, detail="service unavailable")
    if state["mode"] == "slow":
        await asyncio.sleep(float(os.environ.get("SLOW_SECONDS", "12")))


async def verify_signature(request: Request) -> None:
    """v2 only: X-Signature = hex HMAC-SHA256 of the raw body (GET: of the raw path)."""
    secret = os.environ.get("ELECTROCO_SECRET")
    if not secret:
        raise HTTPException(status_code=500, detail="ELECTROCO_SECRET not configured")
    if request.method == "GET":
        signed = request.scope.get("raw_path") or request.url.path.encode()
    else:
        signed = await request.body()
    expected = hmac.new(secret.encode(), signed, hashlib.sha256).hexdigest()
    given = request.headers.get("X-Signature", "")
    if not given or not hmac.compare_digest(given.encode(), expected.encode()):
        raise HTTPException(status_code=401, detail="invalid signature")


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

# v2: integer piasters, camelCase, every request signed.
v2 = APIRouter(
    prefix="/v2", dependencies=[Depends(apply_mode), Depends(verify_signature)]
)


@v2.post("/inquiry")
def inquiry_v2(body: InquiryV2In):
    if state["mode"] == "error":
        return error_500_v2()
    amount_due = METERS.get(body.meterNumber)
    if amount_due is None:
        return JSONResponse(
            status_code=404,
            content={"errorCode": "E404", "errorMessage": "meter not found"},
        )
    return {
        "meterNumber": body.meterNumber,
        "amountDuePiasters": int(amount_due * 100),  # 350.00 EGP -> 35000
        "currencyCode": "EGP",
    }


@v2.post("/pay")
def pay_v2(body: PayV2In):
    if state["mode"] == "error":
        return error_500_v2()
    if body.paymentReference in payments_v2:  # duplicate: return the first stored result
        return payments_v2[body.paymentReference]
    if state["mode"] == "refuse":
        return {
            "paymentReference": body.paymentReference,
            "state": "REFUSED",
            "errorCode": "E100",
            "errorMessage": "payment refused",
        }
    payments_v2[body.paymentReference] = {
        "paymentReference": body.paymentReference,
        "state": "PAID",
    }
    return payments_v2[body.paymentReference]


@v2.get("/payments/{reference}")
def payment_status_v2(reference: str):
    if reference not in payments_v2:
        return JSONResponse(status_code=404, content={"state": "NOT_FOUND"})
    return payments_v2[reference]


app.include_router(v2)


@app.post("/admin/mode")
def set_mode(body: ModeIn):
    state["mode"] = body.mode
    return {"mode": state["mode"]}


@app.post("/admin/reset")
def reset():
    payments.clear()
    payments_v2.clear()
    state["mode"] = "normal"
    return {"mode": state["mode"]}