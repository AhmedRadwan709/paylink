# ADR-0003: Data Ownership — Domain-Scoped State and Idempotent Mutations

- **Status:** Accepted
- **Context:** Payments, wallets, fraud evaluations, and biller callbacks can retry or arrive out of order, risking double charges or conflicting writes.
- **Options Considered:**
  1. **Shared mutable state across modules:** Modules directly mutate each other's balances and records. Fast to prototype, but causes race conditions and unclear auditability.
  2. **Domain-scoped ownership with idempotency keys:** Each module owns its state transitions and ledger entries; mutating operations require an idempotency key and `Decimal` money representation.
- **Decision:** Adopt **Option 2 (Domain-scoped ownership with idempotency keys)**.
- **Consequences:**
  - **Pros:** Prevents duplicate charges on retries, clarifies accountability per domain, and avoids floating-point rounding bugs.
  - **Cons:** Requires consistent key storage/TTL and wiring API routes (`POST /payments`, `GET /payments/{id}`) to persistent storage instead of in-memory maps.
