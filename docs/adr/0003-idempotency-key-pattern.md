# ADR-003: Idempotency Key Pattern for Payment Mutations

- **Status:** Accepted
- **Context:** Retries from clients or network timeouts on payment operations (`hold`, `charge`, `release`) can trigger duplicate requests.
- **Decision:** Require and enforce an idempotency key on mutating payment endpoints so repeated requests with the same key return the original outcome without duplicating side effects.
- **Consequences:** Prevents duplicate charges or wallet state corruption on retries, while requiring storage and TTL/key-handling discipline.
