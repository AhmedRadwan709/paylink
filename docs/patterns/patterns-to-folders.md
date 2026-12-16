# Patterns to Folders Mapping

| Pattern | Responsibility in PayLink | Folder / Reference |
| :--- | :--- | :--- |
| **State** | Payment lifecycle states (`PENDING`, `CAPTURED`, `FAILED`, `UNKNOWN`, etc.) and transitions | `app/payments/` |
| **Chain of Responsibility** | Sequential fraud validation checks using `FraudContext` | `app/fraud/` |
| **Strategy** | Fee and commission calculation rules | `app/fees/` (`docs/patterns/strategy.md`) |
| **Adapter** | Adapting external/mock biller interfaces to the internal contract | `app/` (biller integration) & `mock_billers/` |
| **Factory** | Instantiating biller adapter instances based on biller identifier/config | `app/` (biller integration) |
