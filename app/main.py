from decimal import Decimal, InvalidOperation
from typing import Any
from uuid import uuid4

from fastapi import APIRouter, FastAPI, HTTPException
from pydantic import BaseModel, field_validator

from app.accounts.api import router as accounts_router
from app.biller_integration.base import BillerError
from app.biller_integration.factory import get_adapter
from app.payments.processor import PaymentService

app = FastAPI(title="PayLink API")
app.include_router(accounts_router)

payments_router = APIRouter(prefix="/payments", tags=["payments"])
payment_service = PaymentService()


class CreatePaymentRequest(BaseModel):
    wallet_id: str
    biller_code: str
    amount: str
    idempotency_key: str
    payment_reference: str | None = None
    biller_reference: str | None = None

    @field_validator("amount")
    @classmethod
    def validate_amount(cls, value: str) -> str:
        try:
            parsed = Decimal(str(value))
        except InvalidOperation as exc:
            raise ValueError("Invalid decimal amount") from exc
        if parsed <= Decimal(0):
            raise ValueError("Amount must be positive")
        return format(parsed.quantize(Decimal("0.01")), "f")


def _serialize_record(record: Any) -> dict[str, Any]:
    return {
        "payment_id": record.payment_id,
        "wallet_id": record.wallet_id,
        "service_code": record.service_code,
        "amount": str(record.amount),
        "idempotency_key": record.idempotency_key,
        "status": record.state.value if hasattr(record.state, "value") else str(record.state),
        "biller_reference": record.biller_reference,
        "payment_reference": record.payment_reference,
        "hold_id": record.hold_id,
    }


def _build_service_for_biller(biller_code: str) -> PaymentService:
    normalized = biller_code.strip().lower()
    try:
        adapter = get_adapter(normalized)
    except BillerError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    # Reuse the shared payment/wallet/idempotency stores while injecting the resolved adapter.
    return PaymentService(
        payments=payment_service.payments,
        wallets=payment_service.wallets,
        idempotency=payment_service.idempotency,
        fraud=payment_service.fraud,
        adapters={normalized: adapter, "default": adapter},
    )


@payments_router.post("", status_code=201)
def create_payment(payload: CreatePaymentRequest) -> dict[str, Any]:
    service_code = payload.biller_code.strip().lower()
    service = _build_service_for_biller(service_code)
    payment_id = str(uuid4())
    try:
        record = service.process_payment(
            payment_id=payment_id,
            wallet_id=payload.wallet_id,
            amount=Decimal(payload.amount),
            idempotency_key=payload.idempotency_key,
            payment_reference=payload.payment_reference,
            biller_reference=payload.biller_reference,
            service_code=service_code,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return _serialize_record(record)


@payments_router.get("/{payment_id}")
def get_payment(payment_id: str) -> dict[str, Any]:
    record = payment_service.get_payment(payment_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Payment not found")
    return _serialize_record(record)


app.include_router(payments_router)


@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "paylink"}
