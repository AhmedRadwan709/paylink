| Pattern / Module | Role | Folder / Path in Repo |
| :--- | :--- | :--- |
| State | Payment lifecycle, idempotency, retries (`CONFIRMED`, `REFUSED`, `ACCEPTED_PENDING`, `TIMEOUT`) | `app/payments/` |
| Chain of Responsibility | Fraud checks pipeline, short-circuiting, failure events | `app/fraud/` |
| Strategy | Fee calculation | `app/fees/` |
| Pub-Sub / Message Broker | Asynchronous events, notifications, reconciliation | `app/broker/` (`app/notifications/`, reconciliation module) |
| Factory | Biller integration instantiation | `app/biller_integration/` |
| Adapter | External biller protocol normalization & mock billers | `app/biller_integration/` (`mock_billers/`) |

## Notes
- `app/broker/` is currently tracked as a coverage/branch gap on CI until its module and unit tests are merged into the measured branch.
- Verify exact module filenames against the repository tree before final submission.
