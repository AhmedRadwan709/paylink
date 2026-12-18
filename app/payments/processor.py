def _build_fraud_context(payment_id: str, wallet_id: str, amount: Decimal) -> Any:
    fallback = SimpleNamespace(
        payment_id=payment_id,
        wallet_id=wallet_id,
        amount=amount,
        service_code=None,
        metadata={},
    )
    try:
        chain_mod = importlib.import_module("app.fraud.chain")
        ctx_cls = getattr(chain_mod, "FraudContext", None)
        if callable(ctx_cls):
            for kwargs in (
                {
                    "payment_id": payment_id,
                    "wallet_id": wallet_id,
                    "amount": amount,
                    "metadata": {},
                },
                {
                    "payment_id": payment_id,
                    "wallet_id": wallet_id,
                    "amount": amount,
                },
                {
                    "wallet_id": wallet_id,
                    "amount": amount,
                    "metadata": {},
                },
                {"wallet_id": wallet_id, "amount": amount},
            ):
                try:
                    return ctx_cls(**kwargs)
                except TypeError:
                    continue
    except (ImportError, AttributeError, TypeError):
        return fallback
    return fallback
