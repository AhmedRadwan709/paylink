# ADR-0001: Architecture Style — Modular Monolith with Internal Event Bus

- **Status:** Accepted
- **Context:** PayLink needs payment processing, fraud checks, wallet operations, and biller integrations running reliably with a lightweight local Docker Compose setup and clear module boundaries.
- **Options Considered:**
  1. **Microservices per domain:** Separate deployable services for payments, fraud, wallets, and billers. High network/operational overhead and complex local orchestration for a small team.
  2. **Big ball of mud / single script:** Fast initial coding, but tight coupling makes testing, isolation, and safe changes difficult.
  3. **Modular monolith with internal event bus:** Clear domain packages (`app/payments`, `app/fraud`, `app/broker`) inside one deployable service with an internal broker for side effects.
- **Decision:** Adopt **Option 3 (Modular monolith with internal event bus)**.
- **Consequences:**
  - **Pros:** Simple deployment and Compose setup, clear boundaries, and easier refactoring than a monolith script.
  - **Cons:** Shared process blast radius and in-memory broker limits until extracted to an external broker.
