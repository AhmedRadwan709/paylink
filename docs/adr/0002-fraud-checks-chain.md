# ADR-002: Chain of Responsibility for Fraud Checks

- **Status:** Accepted
- **Context:** Payment requests pass through sequential fraud and risk checks (`app/fraud/`) sharing evaluation data via `FraudContext`.
- **Decision:** Structure fraud evaluations as a **Chain of Responsibility** pipeline where each check inspects/updates `FraudContext` and passes control or short-circuits on failure.
- **Consequences:** Individual fraud rules can be ordered, added, or removed cleanly, though execution order must be carefully configured and tested.
