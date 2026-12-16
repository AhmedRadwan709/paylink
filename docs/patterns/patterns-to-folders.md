| Pattern / Module | Role | Folder / Path in Repo |
| :--- | :--- | :--- |
| State | Payment lifecycle, idempotency, retries | `app/` (payment processing module) |
| Chain of Responsibility | Fraud checks pipeline | `app/` (fraud checks module) |
| Strategy | Fee calculation | `app/` (fees module) |
| Message Broker | Notifications & Reconciliation | `app/` (notifications, reconciliation, broker) |
