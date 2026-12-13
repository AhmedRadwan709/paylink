import asyncio
import os
import random
import xml.etree.ElementTree as ET
from decimal import Decimal, InvalidOperation
from typing import Literal

from fastapi import APIRouter, FastAPI, Request, Response
from pydantic import BaseModel

app = FastAPI(title="AquaCo mock")

# In-memory state only.
state = {"mode": "normal"}
payments: dict[str, dict] = {}
ACCOUNTS = {"987654": Decimal("120.00")}


class ModeIn(BaseModel):
    mode: Literal["normal", "slow", "error", "down"]


def money(value: Decimal) -> str:
    return f"{value:.2f}"


def xml_response(tag: str, fields: list[tuple[str, str]], status: int = 200) -> Response:
    root = ET.Element(tag)
    for name, text in fields:
        ET.SubElement(root, name).text = text
    return Response(content=ET.tostring(root), status_code=status, media_type="text/xml")


def fault(code: str, text: str, status: int = 200) -> Response:
    return xml_response("Fault", [("FaultCode", code), ("FaultText", text)], status)

def bad_request() -> Response:
    return fault("A400", "bad request")


def parse(body: bytes, *names: str) -> list[str] | None:
    """Returns the text of each required field, or None if the XML is
    invalid or any field is missing or blank."""
    try:
        root = ET.fromstring(body)
    except ET.ParseError:
        return None
    values = [root.findtext(name) for name in names]
    if any(v is None or not v.strip() for v in values):
        return None
    return [v.strip() for v in values]

async def gate(operation: str) -> Response | None:
    """Applies the current mode. Returns a response if the call must stop here."""
    mode = state["mode"]
    if mode == "down":
        return Response(status_code=503, media_type="text/xml")
    if mode == "error":
        if operation in ("GetBill", "PayBill"):
            return fault("A500", "internal error", status=500)
        return None
    if mode == "slow":
        await asyncio.sleep(float(os.environ.get("SLOW_SECONDS", "12")))
    else:  # normal
        low = float(os.environ.get("MIN_DELAY", "2"))
        high = float(os.environ.get("MAX_DELAY", "4"))
        await asyncio.sleep(random.uniform(low, high))
    return None


# All v1 routes live under /v1 so a v2 router can be added next to it.
v1 = APIRouter(prefix="/v1")


@v1.post("/soap/GetBill")
async def get_bill(request: Request):
    if (stop := await gate("GetBill")) is not None:
        return stop
    values = parse(await request.body(), "AccountNo")
    if values is None:
        return bad_request()
    (account,) = values
    if account not in ACCOUNTS:
        return fault("A404", "account not found")
    return xml_response(
        "GetBillResponse",
        [
            ("AccountNo", account),
            ("AmountDue", money(ACCOUNTS[account])),
            ("Currency", "EGP"),
        ],
    )


@v1.post("/soap/PayBill")
async def pay_bill(request: Request):
    if (stop := await gate("PayBill")) is not None:
        return stop
    values = parse(await request.body(), "TxnRef", "AccountNo", "Amount")
    if values is None:
        return bad_request()
    txn, account, raw_amount = values
    try:
        amount = Decimal(raw_amount)
    except InvalidOperation:
        return bad_request()
    if not amount.is_finite():  # rejects NaN and Infinity
        return bad_request()

    if txn in payments:  # duplicate: first stored result (always OK)
        return xml_response("PayBillResponse", [("TxnRef", txn), ("Result", "OK")])
    if account not in ACCOUNTS:
        return fault("A404", "account not found")
    if amount > ACCOUNTS[account]:  # refused payments are not stored
        return xml_response(
            "PayBillResponse",
            [
                ("TxnRef", txn),
                ("Result", "FAIL"),
                ("ErrCode", "A201"),
                ("ErrText", "amount exceeds bill"),
            ],
        )
    payments[txn] = {"AccountNo": account, "Amount": amount}
    return xml_response("PayBillResponse", [("TxnRef", txn), ("Result", "OK")])


@v1.post("/soap/QueryTxn")
async def query_txn(request: Request):
    if (stop := await gate("QueryTxn")) is not None:
        return stop
    values = parse(await request.body(), "TxnRef")
    if values is None:
        return bad_request()
    (txn,) = values
    result = "OK" if txn in payments else "NOTFOUND"
    return xml_response("QueryTxnResponse", [("TxnRef", txn), ("Result", result)])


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