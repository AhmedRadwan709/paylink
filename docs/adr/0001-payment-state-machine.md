# ADR-001: State Pattern for Payment Lifecycle

- **Status:** Accepted
- **Context:** Payment processing (`app/payments/`) involves multiple states (`PENDING`, `CAPTURED`, `FAILED`, `UNKNOWN`, etc.), idempotency guards, and retry flows where conditional branching across states becomes hard to maintain.
- **Decision:** Model payment state transitions using the **State** design pattern so each state encapsulates valid transitions and behavior.
- **Consequences:** Adding or modifying payment state rules is isolated and easier to test, at the cost of maintaining separate state classes/handlers.
