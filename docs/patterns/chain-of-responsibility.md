# Design Pattern Note: Chain of Responsibility (`app/fraud`)

## Context & Folder Mapping
- **Folder:** `app/fraud/` (ordered fraud/risk handlers and evaluation pipeline)
- **Role:** Evaluates incoming payment requests through an ordered chain of independent checks where each handler can pass to the next or short-circuit with a rejection reason.

## Chain Behavior
- **Ordering:** Deterministic handler order (e.g., velocity/limits, account/risk rules, sanctions/blacklist checks).
- **Short-circuiting:** On failure, stop evaluating downstream handlers immediately and return a structured rejection outcome so `PaymentService` can map it cleanly to `Rejected` without holding/settling funds.
- **Events & Auditability:** Emit failure/decision events with handler name and reason for traceability.
