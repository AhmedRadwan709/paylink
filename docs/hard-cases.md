# Hard-case tracker (brief section 2.7)

Each hard case needs at least one automated test (brief section 3). Status is updated by the owner.

| # | Situation | Required outcome | Automated test | Owner | Status |
|---|---|---|---|---|---|
| 1 | Same payment sent twice (slow network) | One payment, one charge; second request returns the first result | `tests/tests/test_duplicate_payment_hard_case_1.py` | Ahmed | ✅ Test passes, to confirm |
| 2 | ElectroCo takes 12 s to answer | Unknown; customer told "being processed"; money stays held | Adapter: timeout → TIMEOUT in `test_electroco_adapter.py`; end-to-end test to confirm | Youssef + Ahmed | 🟡 Partly |
| 3 | AquaCo refuses with an error code | Failed; hold released; SMS with clear reason | Adapter: A201 → REFUSED in `test_aquaco_adapter.py`; end-to-end test to confirm | Youssef + Ahmed | 🟡 Partly |
| 4 | Two payments from one wallet at the same moment | One succeeds, the other Rejected; balance never negative | `tests/tests/test_wallet_concurrency.py` | Amr | ✅ Done |
| 5 | SMS provider down when a payment completes | Payment completes; SMS retried, then marked undelivered | To confirm | Ahmed | ⬜ To confirm |
| 6 | TopUpNet calls back twice with "success" | Completes once; second callback ignored and logged | Mock sends duplicates (`test_topupnet_mock.py`); adapter/processor test to confirm | Youssef | 🟡 Partly |
| 7 | Settlement file lists a payment we have as Failed | Difference flagged in the reconciliation report | To confirm (`app/broker/reconciliation.py` has no tests yet) | Ahmed | ⬜ To confirm |
| 8 | A new biller must be added | Only a new integration and configuration; existing modules unchanged | To confirm (Adapter + Factory) | Youssef | ⬜ To confirm |

Legend: ✅ automated test passes in CI · 🟡 part of the outcome is tested · ⬜ no test yet