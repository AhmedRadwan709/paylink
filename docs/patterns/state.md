# Design Pattern Note: State (`app/payments`)

## Context & Folder Mapping
- **Folder:** `app/payments/` (`processor.py`, state transitions, payment service orchestration)
- **Role:** Models the 8-state payment lifecycle so transition rules and side effects are explicit instead of scattered `if/else` flags.

## States & Transitions
- Core states: `Initiated`, `FundsHeld`, `SentToBiller`, `Completed`, `Failed`, `Unknown`, `Rejected`, `Refunded`.
- **Early rejection:** Fraud/validation/balance failures from `Initiated` transition to `Rejected` (not `Failed`).
- **Biller dispatch:** After DB-backed idempotency and wallet hold (`FundsHeld`), `PaymentService` transitions to `SentToBiller` and invokes `BillerAdapter` (`inquiry` -> `Decimal`, `pay` -> `CONFIRMED` / `REFUSED` / `ACCEPTED_PENDING` / `TIMEOUT`).
- **Recovery:** `Unknown` / timeouts feed `query_status` retries and `handle_callback` before converging to `Completed`, `Failed`, or `Refunded`.

## Guardrails & Invariants
- Monetary values use `Decimal` (no `float` rounding drift).
- Idempotency keys are persisted in the database, not in-memory dicts.
