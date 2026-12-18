# ADR-0002: Module Communication — Synchronous Core with Async Event Bus

- **Status:** Accepted
- **Context:** Payment requests require immediate validation, fraud screening, and biller execution, while notifications and reconciliation should not block or fail the core response path.
- **Options Considered:**
  1. **Synchronous calls everywhere:** Direct RPC/function calls into notifications and reconciliation during payment execution. Simple, but couples latency and availability to downstream failures.
  2. **External message broker (Kafka/RabbitMQ):** Strong durability and cross-process delivery, but adds heavy infrastructure and operational setup for the current scope.
  3. **Synchronous core + internal pub-sub (`InMemoryBroker`):** Direct calls for payment/adapter execution; `event_id`-deduplicated events for notifications and reconciliation.
- **Decision:** Adopt **Option 3 (Synchronous core + internal pub-sub)**.
- **Consequences:**
  - **Pros:** Low latency on the main flow, decoupled consumers, and idempotent event handling via `event_id`.
  - **Cons:** No cross-restart persistence on the in-memory bus; requires explicit retry/dead-letter handling for undelivered cases.
