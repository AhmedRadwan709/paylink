# Hard-case tracker (brief section 2.7)

Each hard case needs at least one automated test (brief section 3). Status checked against `main` on 18 December 2026.

| # | Situation | Required outcome | Automated test | Owner | Status |
|---|---|---|---|---|---|
| 1 | Same payment sent twice (slow network) | One payment, one charge; second request returns the first result | `tests/tests/test_duplicate_payment_hard_case_1.py` | Ahmed | ✅ Passes |
| 2 | ElectroCo takes 12 s to answer | Unknown; customer told "being processed"; money stays held | `test_case2_timeout_makes_payment_unknown_and_keeps_money_held` in `tests/tests/test_hard_cases_2_3_6.py` | Ahmed + Youssef | ✅ Passes (the customer message is not checked) |
| 3 | AquaCo refuses with an error code | Failed; hold released; SMS with clear reason | `test_case3_refusal_fails_payment_and_releases_hold` in `tests/tests/test_hard_cases_2_3_6.py` | Ahmed + Youssef | ✅ Passes (the SMS is not checked) |
| 4 | Two payments from one wallet at the same moment | One succeeds, the other Rejected; balance never negative | `tests/tests/test_wallet_concurrency.py` | Amr | ✅ Passes |
| 5 | SMS provider down when a payment completes | Payment completes; SMS retried, then marked undelivered | Retry and "undelivered" status added in `app/broker/notifications.py`; no automated test yet | Ahmed | 🟡 Code, no test |
| 6 | TopUpNet calls back twice with "success" | Completes once; second callback ignored and logged | `test_case6_duplicate_success_callback_completes_once_and_is_logged` in `tests/tests/test_hard_cases_2_3_6.py` | Ahmed + Youssef | ✅ Passes |
| 7 | Settlement file lists a payment PayLink has as Failed | Difference flagged in the reconciliation report | `reconcile_settlement_csv` added in `app/broker/reconciliation.py`; no automated test yet | Ahmed | 🟡 Code, no test |
| 8 | A new biller must be added | Only a new integration and configuration; existing modules unchanged | `test_new_biller_needs_one_registration_and_configuration` in `tests/tests/biller_integration/test_factory.py` | Youssef | ✅ Passes |

Legend: ✅ automated test passes in CI · 🟡 code exists, no automated test · ⬜ no code or test