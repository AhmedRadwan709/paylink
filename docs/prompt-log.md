# PayLink — Prompt Log

| # | Date | Author | Stage | Tool and model | Prompt | Summary of answer | Verdict and why |
|---|---|---|---|---|---|---|---|
| 1 | 2026-11-23 | Amr | Requirements | Claude (Opus) | See P1 below | Generated a table of 11 stakeholders with roles, concerns and linked FRs. 2 of them (card payment provider, development team) were marked as inferred | Fixed: Removed the 2 inferred rows because the brief does not mention them. Added email to the notification provider because section 3.1 lists SMS, email and push. Checked every remaining row against a sentence or FR in the brief. |
| 2 | 2026-11-23 | Amr | Requirements | Claude (Opus) | See P2a and P2b below | **v1:** 5 stories with Given/When/Then and failure cases, but general limits, an invented top-up limit and an actor not in the brief. **v2:** the same 5 stories with the real limits (5,000 / 30,000 EGP), only Customer and Agent, and 10 open questions. | Fixed. The first answer used general limits like "higher limits" instead of real numbers, added a top-up limit that is not in the brief, and used a "finance officer" actor that is not one of our stakeholders. The AI also said the limits were not given, so the problem was my prompt: I did not include the business rules. In v2 I added the rules table from 2.6 and told it not to invent rules and to list open questions instead. I forgot to add the stakeholder list, but v2 only used Customer and Agent, which are already in our table. v2 fixed the numbers but dropped some good criteria from v1, so I merged both: kept v2's numbers and added back the duplicate mobile check, the newest-first history, the invalid top-up amount and the reversing ledger entries from v1. I moved the agent commission criterion to FR-17 because it belongs to Fees and Commissions. I also added the payment reference to US-03 so customers can give it to support (FR-20), and changed the US-05 actor to PayLink management because the ledger is mainly for the business to prove its money is correct. I added 3 of the AI's open questions to our ambiguity table and rejected 1 (Unknown holding funds) because the brief already answers it in 2.5 and hard case 2. |
| 3 | 2026-11-23 | Amr | Requirements | Claude (Opus) | See P3 below | Wrote 5 user stories (US-06 to US-10): 3 for FR-6 (add, edit, disable) and 2 for FR-7 (see billers, see input fields), and listed 13 open questions. | Fixed: removed the duplicate disabled-biller rule from US-09 and changed the US-06 benefit because redeploying belongs to FR-24, not FR-6. Kept 5 questions for the ambiguity table, rejected 3 that the brief already answers (fees are in Fees and Commissions and FR-24, integration is in Biller Integration, admin actions are audited by FR-25) and left 5 small design details to the design stage. |
| 4 | 2026-11-23 | Amr | Requirements | Claude (Opus) | See P4a below | Wrote 10 user stories (US-11 to US-20) for FR-8 to FR-13 and FR-18, tagged hard cases 1, 2, 3, 4 and 6, and listed 15 open questions. | Wrong in parts, improved the prompt (see entry 5): US-18 let an Unknown payment become Failed when the biller "did not receive it", which is not in the 2.5 table and could refund money the biller received; it put hard case 6 in US-18 although it belongs to FR-14; one criterion had no When; US-14 used the support employee with a benefit from FR-20. I also removed a duplicate rule (US-15 c3) and moved hard case 4 to US-15. Kept 6 questions, rejected 6 that the brief answers (FR-17, FR-19, FR-21, FR-22, FR-23, FR-26, FR-27, section 2.6). |
| 5 | 2026-11-23 | Amr | Requirements | Claude (Opus) | See P4b below | Rewrote US-14 with PayLink management as the actor and US-18 following the 2.5 table, with hard case 6 removed. | Accepted: checked both stories against the 2.5 table line by line; all transitions match and every criterion has Given, When and Then. |
| 6 | 2026-11-23 | Amr | Requirements | Claude (Opus) | See P5 below | Wrote 7 user stories (US-21 to US-27) for FR-14 and FR-15: callbacks, duplicates, one per biller, an adapter story and an optional NetCo story; listed 11 open questions. | Fixed: removed a 10-second timeout for TopUpNet's "accepted" reply because the brief gives the timeout only for live billers and the AI asked the same thing in its own questions; merged the TopUpNet story into US-21 because it repeated the callback criteria; removed a repeated timeout criterion from AquaCo; tagged hard case 2 in US-23; changed NetCo to Could because FR-15 says it is optional. Kept 2 questions, rejected 3 that the brief answers (FR-15, FR-6, row 16) and skipped 5 design details. |
| 7 | 2026-11-23 | Amr | Requirements | Claude (Opus) | See P6 below | Wrote 6 user stories for FR-16 and FR-17 with worked fee and commission examples, including the minimum top-up fee and the 200 EGP internet tier, and listed 10 open questions. | Fixed: recalculated every example and all were correct. Renumbered to US-27–US-32 because the AI counted the NetCo story as US-27. Changed the promotion story actor to the customer and removed the admin and "without redeploying" parts because they belong to FR-24. Changed the internet fee priority to Must because FR-16 is Must even if NetCo is not built. Kept 4 questions, rejected 5 that the brief answers (2.2 step 3, FR-16, 2.6 commission rule, 2.5, FR-24), 1 was already in the table. |
| 8 | 2026-11-23 | Amr | Requirements | Claude (Opus) | See P7 below | Wrote 8 user stories for FR-19, FR-21, FR-22 and FR-23 in two sections (Notifications and Fraud Checks), with velocity examples at the limit and listed 10 open questions. | Fixed: checked channels, numbers and priorities against the brief and they were correct. Renumbered to US-33–US-40 because the AI continued from its own numbering. Changed "Confirmed" to lowercase because it is not one of the 8 states. Changed US-33 c3 to a push failure because the SMS-down case was already hard case 5 in US-36. Kept 4 questions, rejected 1 that 2.6 answers ("retried 3 times") and skipped 4 design details. |
| 9 | 2026-11-23 | Amr | Requirements | Claude (Opus) | See P8 below | Wrote 11 user stories for FR-20 and FR-24 to FR-28, spotted the contradiction between FR-27 and the 2.5 life cycle without resolving it, and listed 9 open questions. | Fixed: checked priorities, state histories and the daily totals example against the brief and they were correct. The new constraint about contradictions worked: the AI flagged FR-27 instead of inventing a transition. Renumbered to US-41–US-50. Deleted the story about settlement files resolving Unknown payments because it repeated US-14, US-16 and US-18 and FR-26 asks only for a report. Kept 6 questions, rejected 2 that the brief answers (FR-24 and 2.6, 2.2 step 6) and skipped the rest as design details. |
| 10 | 2026-11-24 | Amr | Requirements | Claude (Opus) | Produce priority count table | Counted the 50 stories by priority and module into a MoSCoW table, corrected my four summary sentences. | Fixed: I counted the stories in each section of requirements.md myself to check the table (34 Must, 12 Should, 4 Could) and checked every priority against the FR table in section 3.2. My sentence 2 had the meaning of Should reversed; I accepted the corrected version. |
| 11 | 2026-11-24 | Amr | Requirements | Claude (Opus) | See P10 below | Wrote 6 measurable NFRs from section 3.3 with a test, tool and pass condition for each, linked to hard cases, and listed 9 open questions. | Fixed: checked every number against 3.3 and they were exact. NFR-04 said a CI job would add a dummy biller by itself, which is not possible, so I changed it to the team adding it in a pull request. NFR-03 mixed a biller outage with the slow-biller hard case 2, so I changed it to switching ElectroCo off and checking AquaCo payments. Simplified NFR-01 so I can explain it. Kept 1 question, rejected 3 that the brief answers (3.3, FR-6, FR-5) and skipped 5 test-setup details. |
| 12 | 2026-11-24 | Ahmed | DevOps & Setup | Gemini (2.5 Pro) | See P11a and P11b below | v1: Generated Dockerfile, docker-compose.yml and a basic /health endpoint without database integration or PYTHONPATH handling. v2: Added PostgreSQL service (`db`), healthcheck dependency, and fixed module imports for pytest. | Wrong in parts, improved the prompt (see P11b): The first answer created a standalone FastAPI container without a PostgreSQL service or healthcheck, and running pytest inside CI failed with ModuleNotFoundError because PYTHONPATH was not set. In v2 I specified the PostgreSQL 16 service, healthcheck conditions, and PYTHONPATH=. so both Docker Compose and CI run cleanly. |
| 13 | 2026-11-24 | Ahmed | CI & Quality | Gemini (2.5 Pro) | See P12a and P12b below | v1: Created a GitHub Actions workflow running pytest only, missing the required linting step and failing on ruff import sorting rules. v2: Updated ci.yml to run ruff check, import verification, and pytest on every push and PR. | Wrong in parts, improved the prompt (see P12b): The initial CI workflow skipped linting and did not match ruff's strict import-order rules (I001) or YAML formatting, causing the pipeline to fail. I refined the prompt to explicitly enforce ruff lint checks, clean import ordering, and test execution in ci.yml, resulting in a green build-and-test pipeline. |
| 14 | 2026-11-24 | Ahmed | Quality Review | Gemini (2.5 Pro) | See P13 below | Reviewed acceptance criteria in docs/requirements.md against testability rules; flagged 4 ambiguous criteria lacking concrete thresholds or verifiable system outputs. | Fixed: Accepted 3 testability suggestions (adding explicit HTTP status codes, exact EGP boundary values, and observable ledger state checks) and rejected 1 suggestion that introduced implementation-level database schema constraints into the requirements document. |
| 15 | 2026-11-24 | Youssef | Design: use case | Claude (model) | See P-UC1 below | PlantUML use case diagram with 30 use cases in the 8 module rectangles, plus a table and open questions | Fixed: comments were on the same line as the code, which can break PlantUML, and story IDs were ranges because the AI did not have the story list. All 19 Must FRs were covered and FR-27 was left open. |
| 16 | 2026-11-24 | Youssef | Design: use case | Claude (model) | See P-UC2 below | Same diagram with comments moved above each line | Accepted for the syntax fix. IDs still needed to be exact. |
| 17 | 2026-11-25 | Youssef | Design: use case | Claude (model) | See P-UC3 below | Same diagram with exact story IDs for all 50 stories, plus a table | Fixed: the table's actor column did not match the arrows, and 6 actor links disagreed with the stories (for example US-47 names the support employee). I corrected the arrows by hand. |
| 18 | 2026-11-25 | Youssef | Design: domain class | Claude (model) | See P-DC1 below | Mermaid class diagram with the 14 requested classes, 7 enumerations, derived wallet balances, a class table, assumptions and 6 open questions | Fixed: Wallet multiplicities required every wallet to have both a customer and an agent, so I changed both owner sides to 0..1 and let a wallet belong to PayLink itself. The AI left open which balance each entry type moves and where FEE_INCOME goes, so I wrote the balance rule and the system wallet into the LedgerEntry and Wallet notes by hand. Correct: no Hold or Commission class, the 8 payment states, Decimal money, no Manager/Service classes. The assumptions text miscounted the enumerations (said eight, then seven). |
| 19 | 2026-11-25 | Youssef | Design: sequence | Claude (model) | See P-SQ1 below | Mermaid sequence diagram for "pay a bill" with the 10 participants, alt fragments for repeated key, fraud rejected, insufficient funds, biller refusal and timeout, a step table, assumptions and 6 open questions | Fixed (minor): FEE_INCOME was appended on the customer's Wallet although our class diagram sends it to the PayLink system wallet, so I added that to the message. Removed the code fence. Checked against section 2.5: hold before the biller call, timeout ends in Unknown with money held and no refund, only valid transitions, all 8 state names correct. |
| 20 | 2026-11-25 | Youssef | Design: sequence | Claude (model) | See P-SQ2 below | Mermaid sequence diagram for "refund a failed payment" with 8 participants, two ways into Failed (biller refuses, Unknown settled later), HOLD_RELEASE with audit, notification, and a note that Refunded is final | Accepted: checked against section 2.5. Only valid transitions are used, there is no refund from Unknown, the refund is a HOLD_RELEASE ledger entry of 352.50 EGP with an audit record, and FR-27 is left out of scope. Names match the class diagram and the "pay a bill" diagram. |
| 21 | 2026-11-25 | Youssef | Design: state | Claude (Sonnet 5.5) | See P-ST1 below | Mermaid state diagram with the 8 states, the 9 transitions from section 2.5, a start arrow to Initiated, end arrows for Completed, Rejected and Refunded, a note that Unknown is never refunded automatically, a note that FR-27 is not decided, and a transition table | Accepted: checked against section 2.5. Only the 9 allowed transitions are used, there is no Unknown to Refunded, and the retries are not drawn as extra transitions. The 8 names and their casing match the PaymentState enum in the class diagram, and both sequence diagrams use only these transitions. Added a note on Refunded (HOLD_RELEASE, final) to match the refund diagram. 
| 22 | 2026-11-25 | Youssef | Design: ER | Claude (Sonnet 5.5) | See P-ER1 below | Mermaid erDiagram with 15 tables, primary and foreign keys, money columns as DECIMAL, a unique `idempotency_key` and a unique `biller_reference` on `payments`, a comment marking `ledger_entries` as append-only, and relationships between all tables | Fixed: the AI followed my prompt, but my class list did not match our class diagram. It added `holds` and `commissions` as tables although a hold is a pair of ledger entries and COMMISSION is an entry type. It used `payment_status_histories` and `settlement_files` while the class diagram says `PaymentStateHistory` and `SettlementRecord`. I renamed them to `payment_state_histories` and `settlement_records`. I removed `holds` and `commissions` and stored them as `HOLD` and `COMMISSION` ledger entries linked by `payment_id` and `reference`, so no balance or status column is updated. Mermaid does not accept `DECIMAL(12,2)`, so the precision is in comments and goes into the migration. Append-only cannot be drawn, so it is enforced in the migration. |
| 23 | 2026-11-25 | Amr | Requirements | Claude (Opus) | Asked it to check the diagrams and suggest a decision and reason for each ambiguity row that matches our diagrams | Checked the 6 diagrams against the brief and suggested a decision and reason for all 35 ambiguity rows, chosen to match the diagrams so they would not need changes. | Fixed: the first suggestions for rows 2, 4, 23 and 29 would have required diagram changes, so I asked for decisions that match the existing diagrams. Row 28 (FR-27) and row 31 were deferred to Phase 2 so the diagrams' "not decided" notes stay correct. I checked each reason against the brief section in the Source column and against the diagrams. |
| 24 | 2026-11-25 | Amr | Requirements | Claude (Opus) | "Youssef asked to add rows 36–39 (fee income wallet, ledger entry balance rules, Refunded timing, idempotency key scope); write them for the ambiguity table" | Wrote rows 36–39 with source, options, decision and reason, matching the class, ER and sequence diagrams. | Accepted: each decision matches what the diagrams already show; for row 39 the team chose system-wide because the ER marks idempotency_key as unique. |
| 25 | 2026-12-12 | Amr | Code: Fees (tests) | Claude (Opus) | See P25 below | Wrote pytest tests for calculate_fee and calculate_commission with all story values, half-up rounding cases and a check for exactly 2 decimal places. | Fixed: deleted the last test because its comments contradicted themselves and it could not tell rounding the fee first from rounding the raw value (the AI admitted this). Changed an amount of 1.00 EGP to 5.00 because the minimum single payment is 5 EGP (2.6). Checked every expected value by hand. |
| 26 | 2026-12-12 | Amr | Code: Fees (implementation) | Claude (Opus) | See P26 below | Wrote calculate_fee and calculate_commission with named constants, Decimal and ROUND_HALF_UP; suggested moving the test file from tests/tests/ to tests/. | Accepted the code: all fee tests pass and ruff is clean; I checked the minimum-fee order (max first, then round) and the <= for 200.00. Rejected the suggestion to move the test file: tests/tests/ is the team's existing structure set by the architecture lead, and moving only my file would make the tests inconsistent. |
| 27 | 2026-12-12 | Amr | Code: Fees (refactor) | Claude (Opus) | See P27 below | Refactored calculate_fee from an if/elif chain into the Strategy pattern (FeeStrategy base, FixedFee, PercentageFeeWithMinimum, TieredFee and a service-to-strategy table) and listed 6 risks of its own answer. | Accepted the refactor: all 33 tests pass unchanged and ruff is clean; rounding stays in one place. Of its 6 risks I accepted 4 (the table edit is normal, two tiers match the brief, runtime changes to the table matter only for FR-24 later, unrounded strategy results are deliberate) and rejected 2 (a TypeError for a list input cannot happen with str input, and a Protocol instead of ABC is not clearer). My mistake: I left the paste placeholder in the prompt; the AI used the identical earlier version. |
| 28 | 2026-12-12 | Amr | Code: Fees promotion (tests) | Claude (Opus) | See P28 below | Wrote 9 pytest tests for the promotion rule with fixed dates (inside, start and end inclusive, day before and after, other biller, no promotion, commission 0, 2 decimals) and listed open assumptions. | Fixed: added a test that a promotion needs both the biller and the date, otherwise the normal fee applies (the safe default the AI left open). Rejected three of its suggestions: case-insensitive biller names (names come from the Biller Catalog), an immutability test (that tests Python, not our rule) and start-after-end validation (that belongs to admin editing, FR-24). |
| 29 | 2026-12-12 | Amr | Code: Fees promotion (implementation) | Claude (Opus) | See P29 below | Added a frozen Promotion dataclass, a PROMOTION_FEE constant, a _promotion_applies helper and three optional keyword-only parameters to calculate_fee; listed 6 risks of its answer. | Accepted the code: all 46 tests pass and ruff is clean; I checked the inclusive dates, the safe default when biller or date is missing, and that the Strategy table is unchanged. Of its 6 risks I accepted 4 (validation order, promotion covers the whole biller, caller converts to a Cairo date, one if/else is enough for the single override in the brief) and rejected 2 (start-after-end validation belongs to FR-24; the helper is useful, not unnecessary). |
| 30 | 2026-12-12 | Amr | Code: DB connection + Accounts/Wallet models | Claude (Opus) | See P30 below | Wrote app/db/base.py (Base with a constraint naming convention), app/db/session.py (DATABASE_URL via pydantic-settings, engine, SessionLocal, get_db) and app/accounts/models.py (Customer, Agent, Wallet, Hold, LedgerEntry with Numeric(12,2), text enums with CHECK, unique payment_reference on holds, at-most-one-owner CHECK); listed 10 risks of its answer. | Fixed, after review with a second Claude chat used as a checker: added CHECK (amount > 0) on holds and comments explaining reference vs payment_reference. Accepted the naming convention, text enums and extra indexes. Deferred 3 suggestions: ledger amount sign CHECK (to be decided in Wallet TDD), append-only trigger, one-system-wallet index. Testing found that SQLAlchemy 2.1 defaults to psycopg 3, so I fixed DATABASE_URL to postgresql+psycopg2://. Checked with ruff, pytest (47 passed) and the CREATE TABLE SQL for all 5 tables. |
| 31 | 2026-12-12 | Amr | DevOps: Alembic migrations + container start | Claude (Opus) | See P31 below | Wrote migrations/env.py (URL from settings, Base.metadata, compare_type=True), the alembic.ini changes, a Dockerfile that runs "alembic upgrade head && exec uvicorn", the commands to autogenerate and apply the first migration, a checklist for reviewing the generated file, and 9 risks. | Fixed, after review with a second Claude chat used as a checker: its commands ran pip install before alembic was added to requirements.txt, so I added the line first; added pre-checks for .dockerignore and port 5432. Reviewed the autogenerated migration (5 tables, CHECKs, unique constraints, indexes, downgrade order) before applying it. Ruff with our project rules found 6 style issues in the generated migration (old typing imports, unsorted imports), which I fixed with ruff --fix; I also added an Alembic post-write hook so every future migration is fixed by ruff automatically. Verified: alembic check found no differences, psql showed the tables and the enum CHECK, downgrade base and upgrade head worked (rollback), and docker compose down -v + up --build created the tables from an empty database. |
| 32 | 2026-12-13 | Youssef | Code: ElectroCo mock | Claude (model) | See P-EM1 below | Tests first, then a FastAPI mock with 5 modes (normal, slow, error, down, refuse), routes under /v1, 5 assumptions and a requirement-to-test table | Accepted: 11 tests failed first (module not found), then all 11 passed unchanged. Checked against the contract: money is a 2-decimal string and Decimal, no float, all routes under /v1, duplicate pay stores one payment. The only change I made was deleting a wrong __init__.py in my own test folder. |
| 33 | 2026-12-13 | Amr | Testing: test database fixtures + CI Postgres | Claude (Opus) | See P33 below | Wrote tests/conftest.py (TEST_DATABASE_URL, skip if missing, "_test" name guard, Alembic upgrade head once per session, one rolled-back transaction with savepoints per test), tests/tests/test_db_schema.py (12 tests: save and read back, duplicate mobile number, duplicate hold payment_reference, hold of 0, wallet with two owners, session usable after an error, empty tables per test) and a CI workflow with a postgres:16-alpine service; listed 8 risks. | Fixed, after review with a second Claude chat used as a checker: its own risk list said CI would stay green with 0 database tests if the variable were removed, so I made the tests fail instead of skip when CI is set; tightened the holds check to the exact constraint name ck_holds_amount_positive; added DATABASE_URL to the CI job so the import step keeps working once app code imports app.db.session. Verified: 59 passed with the test database, 47 passed and 12 skipped without it, ruff clean. |
| 34 | 2026-12-13 | Amr | Code: Wallet slice 1 tests (TDD red) | Claude (Opus) | See P34 below | Wrote 11 pytest tests for register_customer, top_up and get_balance (empty wallet, duplicate mobile number, top-ups add up, one TOP_UP entry per top-up, zero/negative and 3-decimal amounts rejected with nothing written, unknown wallet, 2-decimal balances) and a schema test for the ledger amount CHECK; listed 11 assumptions. | Fixed: accepted all 11 tests and added 2 from its own assumptions list: a float amount must be rejected (brief: never floating point) and get_balance for an unknown wallet must raise WalletNotFound. Ruff flagged the import order because app/accounts/service.py did not exist yet, so I created it with only a docstring; CI then failed at "Run tests" (cannot import Balance), not at lint, which is the correct red step. |
| 35 | 2026-12-13 | Amr | Code: Wallet slice 1 implementation (TDD green) | Claude (Opus) | See P35 below | Wrote app/accounts/service.py (exceptions, frozen Balance, ENTRY_EFFECTS table, amount validation, register_customer with a savepoint, top_up, get_balance from the ledger), the CHECK on LedgerEntry and a hand-written migration 7c1e4a9d2f58; listed 9 risks. | Accepted, after review with a second Claude chat used as a checker: kept its extra MAX_AMOUNT (technical limit of Numeric(12,2), avoids a database overflow) and catching the unique-constraint error instead of checking first (race-safe). Ruff (FURB157) asked for Decimal(0); fixed with --fix. Cleanup step from the review: moved the duplicated rounding into a shared app/money.py used by fees and wallet, and added a guard test that every EntryType has an ENTRY_EFFECTS line (its own risk list mentioned it). Deferred locking (slice 3), blocked-customer checks and unique top-up references. Verified: 74 passed locally, CI red then green then green. |
| 36 | 2026-12-13 | Youssef | Code: AquaCo mock | Claude (sonnet5.5) | See P-AM1 below | Tests first, then a FastAPI XML mock (GetBill, PayBill, QueryTxn, modes normal/slow/error/down), 5 assumptions and a requirement-to-test table | Fixed (see next row): all 15 tests passed, but malformed XML or a missing field would crash with a plain 500, because the AI listed "no input hardening" as an assumption. Failing tests (752fc5f) were committed before the app (efa88cd). |
| 37 | 2026-12-13 | Youssef | Code: AquaCo mock | Claude (sonnet5.5) | See P-AM2 below | Input handling: malformed XML, missing fields and non-numeric amounts return an A400 fault, with 8 new test cases | Accepted: checked that down and error still take priority and that Infinity and NaN are rejected. The tests and the fix were applied together, so the failing step for this fix is not in the history. |
| 38 | 2026-12-13 | Youssef | Code: TopUpNet mock | Claude (sonnet5.5) | See P-TM1 below | Tests first, then a FastAPI JSON mock for TopUpNet: 202 accepted reply, admin flush that sends the callbacks, duplicate-callback switch, outcome switch, error and down modes, Decimal money, send_callback replaced by a fake in tests, 5 assumptions and a requirement-to-test table | Accepted: the tests failed first (module not found), then all passed once app.py was added. Checked that every callback goes through send_callback, tests make no network calls, amounts are Decimal and JSON numbers are rejected, and duplicate mode really sends two identical callbacks (hard case 6). No changes needed. |
| 39 | 2026-12-14 | Amr | Code: Wallet slice 2 tests (TDD red) | Claude (Opus) | See P39 below | Wrote 27 pytest tests for hold, charge, release and get_system_wallet (Sara's 1000.00 / 352.50 example, insufficient funds, exact balance, same reference replay, reference conflict on another amount or wallet, invalid amounts, charge with and without agent, zero fee during a promotion, idempotent charge and release, wrong-state errors, unknown references) and the change to test_db_schema.py for the seeded system wallet; listed 10 assumptions. | Fixed: accepted all its tests and added 3 from its own assumptions list: replaying a hold of the whole balance must return the same hold (forces the idempotency check before the funds check, hard case #1), a negative fee raises InvalidAmount, and an unknown agent wallet raises WalletNotFound with nothing written (all-or-nothing). CI failed at "Run tests" (cannot import HoldNotFound): correct red step. |
| 40 | 2026-12-14 | Amr | Code: Wallet slice 2 implementation (TDD green) | Claude (Opus) | See P40 below | Wrote hold (validate, wallet, existing reference, funds, then write in a savepoint so a same-reference race is decided by the unique constraint), charge (fee 0 allowed, commission via calculate_commission, FEE_INCOME = fee - commission, zero amounts skipped), release, get_system_wallet, a shared _validate_money(allow_zero) and a hand-written data migration 9e4b7d1a3c60 that inserts the system wallet only if missing; listed 9 risks. | Accepted, after review with a second Claude chat used as a checker, with one docstring shortened for line length. Deferred to slice 3, each with a failing test first: locking for two different payments on one wallet (hard case #4), checking that the commission wallet belongs to an agent (brief: "credited to the agent's wallet"), and rejecting a fee larger than the held total. Verified: 165 passed locally (including teammates' mock biller tests), alembic upgrade head applied the data migration. |
| 41 | 2026-12-14 | Amr | Code: Wallet slice 3 tests, hard case #4 (TDD red) | Claude (Opus) | See P41 below | Wrote a concurrency test file: two threads, each with its own Session, released by a Barrier, really committing (a new committed_session_factory fixture that cleans up but keeps the system wallet), with a 0.5 s pause inside the critical window so the race happens every time, 5 repetitions, lock and thread timeouts; plus two charge tests (non-agent wallet, fee larger than the hold). | Accepted after checking that each thread has its own Session and really commits (otherwise the test proves nothing). Fixed one ruff BLE001 (blind except) with a line-level noqa and a written reason, because the worker thread must report any error. Red result: 13 failed, the two parallel 800.00 holds on 1000.00 both succeeded (available -600.00) and parallel charges wrote two CHARGE entries: the test proved the real race condition. |
| 42 | 2026-12-14 | Amr | Code: Wallet slice 3 locking (TDD green) | Claude (Opus) | See P42 below | Locked the wallet row in hold and the hold row in charge/release with SELECT ... FOR NO KEY UPDATE and populate_existing, added the agent-only commission check and fee <= hold amount, and explained why FOR NO KEY UPDATE (does not block foreign-key inserts such as top-ups) and when deadlocks are possible (only in composed transactions locking wallets in opposite orders). | Accepted after review with a second Claude chat used as a checker: confirmed the lock is taken before the balance is read (otherwise the race remains). Restored a docstring fix the AI had lost by rewriting from its old copy. Noted rules for Payment Processing: commit before calling the biller (locks last until commit) and lock several wallets in id order. Verified: 178 passed, the race tests now wait for the lock. |
| 43 | 2026-12-15 | Amr | DevOps: coverage in CI | Claude (Opus) | See P43 below | Suggested pytest-cov measured on app/ only (not tests or mock billers), measuring locally before choosing the gate, enforcing --cov-fail-under=70 in CI only, and writing the coverage table to the GitHub job summary with a step that always runs. | Accepted, after measuring locally first: without TEST_DATABASE_URL, 70 database tests were skipped and the wallet service showed 25%; with the test database it was 93% and the total 77%. This is why the gate runs only in CI, where database tests cannot be skipped (brief NFR: "measured in CI"). Fixed one YAML indentation error before pushing. Verified in CI: 178 passed, 77.42%, "Required test coverage of 70% reached", and the table on the run's Summary page. |
| 44 | 2026-12-15 | Amr | Code: Wallet slice 4 API tests (TDD red) | Claude (Opus) | See P44 below | Wrote tests/tests/test_wallet_api.py with FastAPI TestClient (register 201 and duplicate 409; top-up 201 with the entry and the balance as strings, two top-ups give "150.25"; 422 with nothing written for a JSON number, "0.00", "-10.00" and "10.005"; 404 for an unknown wallet on top-up, balance and transactions; empty balance and history for a new wallet; history newest first using explicit created_at values; spy tests for one commit on success and a rollback on errors; an OpenAPI test that lists the four paths and no hold, charge or release path), a conftest change that sets DATABASE_URL from TEST_DATABASE_URL or a placeholder that never connects, a client fixture that overrides get_db with db_session, and 2 get_history service tests; listed 8 assumptions. | Fixed, after review with a second Claude chat used as a checker: the client fixture imported TestClient only under TYPE_CHECKING so a missing httpx would not break other tests, but httpx is already in requirements.txt, so I imported it normally at the top to keep it simple. Accepted the explicit created_at values in the newest-first test: inside one transaction now() is the same for every row, and inserting the newer entry first proves the order comes from the date, not the id. Accepted the OpenAPI test because it fails automatically if anyone adds a public charge route. CI failed at "Run tests" (cannot import name 'get_history'): correct red step; the coverage summary step also failed because no tests ran. |
| 45 | 2026-12-15 | Amr | Code: Wallet slice 4 API implementation (TDD green) | Claude (Opus) | See P45 below | Wrote get_history (newest first by created_at, then id), app/accounts/api.py (APIRouter, Pydantic models with money as strings, InvalidAmount 422, WalletNotFound 404, MobileNumberAlreadyRegistered 409, a write block that commits once or rolls back, length limits matching the columns, wallet_id limited to the integer range) and app/main.py including the router; explained the request flow and listed 12 risks. | Fixed, after review with a second Claude chat used as a checker: its own risk list said Decimal() also accepts " 100 ", "1e2" and "1_000", so I replaced its validator with a strict pattern (^\d{1,10}(\.\d{1,2})?$) that rejects them with 422. Its 409 message repeated the mobile number back to the client, so I changed it to "This mobile number is already registered.". It could not see our /health route and wrote {"status": "ok"} as a stand-in, so I kept ours ({"status": "healthy", "service": "paylink"}) because the Docker and deploy health checks use it. Of its other risks I accepted 2 (the length and id limits turn bad input into 422 instead of a database 500; the wallet id query in the route keeps the service unchanged) and deferred 3 (top-up idempotency, history pagination, authentication). Verified: CI 200 passed (178 before), coverage 79.98% with api.py at 100%, and live in Swagger /docs (top-up "100.00" gives 201, a second top-up adds up, the JSON number 1000 gives 422 "Input should be a valid string"). |
| 46 | 2026-12-17 | Youssef | Code: ElectroCo adapter | Claude (sonnet5.5) | See P-EA1 below | Tests first (in-process transport, stub transports), then ElectroCoAdapter with timeout mapped to TIMEOUT, failed inquiry raising BillerError, Decimal-only money and config from environment variables | Accepted: 33 tests failed first (module not found), then all passed unchanged. Checked the mapping against the contract: PAID gives CONFIRMED, REFUSED carries code and reason, 5xx and timeouts give TIMEOUT, failed inquiries raise BillerError, no float, no payment-state names. The only thing I changed was where I first put the test folder. |
| 47 | 2026-12-17 | Youssef | Code: AquaCo adapter | Claude (sonnet5.5) | See P-AA1 below | Tests first, then AquaCoAdapter using the ElectroCo adapter as the pattern: XML requests, A201 and Faults on HTTP 200 mapped to REFUSED, timeouts, 5xx and unreadable XML mapped to TIMEOUT, failed inquiries raising BillerError, Decimal-only money, config from environment variables | Fixed: the tests failed first (module not found), then all passed. The AI noticed that pay(biller_reference, amount) has no account parameter although PayBill needs AccountNo, and worked around it by remembering the account from the last inquiry. I kept that workaround because changing the BillerAdapter Protocol would break processor.py. Known limitation: one adapter instance per payment is required, so the Factory must create a new instance each time. |
| 48 | 2026-12-17 | Amr | DevOps: pinned dependencies | Claude (Opus) | See P48 below | Suggested pinning the 10 direct dependencies in requirements.txt to the exact versions from my working .venv (pip freeze), not the whole freeze list, and adding --default-timeout=120 --retries 10 to the pip install line in the Dockerfile. | Accepted, after checking: pinning the full pip freeze would have broken the Docker build, because it contains Windows-only packages (colorama) and misses Linux-only extras that uvicorn[standard] installs in the container, so only direct dependencies are pinned. Verified: pip install -r requirements.txt reported every package as already satisfied (nothing changed), docker compose build --no-cache installed the same versions with no backtracking (about 4 minutes on a slow network, where the old 15-second timeout had failed), /health returned healthy, and CI passed. Known limitation: indirect dependencies are still not pinned; a lock file (for example pip-tools) would fix that and is deferred. |
| 49 | 2026-12-17 | Amr | DevOps: restore CI checks and deploy job | Claude (Opus) | See P49 below | Found that a ci.yml change (39d9f13) had removed ruff, the 70% coverage gate and the coverage summary. Wrote a new ci.yml: Postgres 16 service and Python 3.11 matching docker-compose and the Dockerfile, ruff, pytest with --cov-fail-under=70, the coverage table in the job summary, docker compose build, and a deploy job (only on push to main, after the tests, on the self-hosted runner) that runs docker compose up -d --build --wait and a curl health check on /health. | Fixed, after checking locally before pushing: restoring ruff found 5 lint errors in teammates' code; 4 were fixed automatically (import style and sorting, Decimal(120) instead of Decimal("120")) and for TRY004 I rejected ruff's suggestion to raise TypeError, because the value is bad data from the biller and changing the exception type could change how the adapter handles it, so I kept ValueError with a noqa and a reason. Coverage ignored app/broker because it had no __init__.py; adding it made the total honest: 76.84% instead of 82.93%, with the broker at 0%. Used curl.exe in the deploy job because curl in Windows PowerShell is a different command. Kept the teammate's workflow_dispatch and docs/phase2-adr triggers. Verified: ruff clean, 280 passed. The deploy job runs once the runner is registered. |
| 50 | 2026-12-17 | Amr | Quality: hard-case tracker | Claude (Opus) | See P50 below | Wrote docs/hard-cases.md: the 8 hard cases from brief section 2.7 with their required outcome, automated test, owner and status, filling in only what was known (#1 and #4 have tests; #2, #3 and #6 are covered only at adapter or mock level) and marking the rest "to confirm". | Accepted, after checking that every test file named in the table exists in the test run (test_duplicate_payment_hard_case_1.py, test_wallet_concurrency.py, both adapter test files, test_topupnet_mock.py). Owners come from our task split. The table showed that 5 of the 8 cases still need an end-to-end test, so I asked the teammates in the pull request to update their rows. |
| 51 | 2026-12-17 | Amr | DevOps: README run, tests, CI/CD and rollback | Claude (Opus) | See P51 below | Rewrote README.md: run with two commands (git clone and docker compose -f paylink/docker-compose.yml up --build), what to open, a short wallet example, how to run tests, what the pipeline does, rollback for the app (revert the pull request, the pipeline redeploys) and the database (back up, then alembic downgrade -1 before reverting the code), and the project layout. | Fixed, after testing the two commands on a fresh clone in a separate folder: the first try failed because my own database container already used port 5432, so I added a troubleshooting tip for "port is already allocated". Kept -f instead of cd so it stays two commands and works in PowerShell and bash. Checked the rollback order: the downgrade must run before the revert, because the revert removes the migration file the downgrade needs. Noticed that docker-compose.yml does not start the mock billers the brief asks for and flagged it to Youssef instead of claiming it in the README. Verified: new database, all 3 migrations applied, /health returned 200. |
| 52 | 2026-12-17 | Amr | DevOps: deployment comparison | Claude (Opus) | See P52 below | Wrote docs/deployment-comparison.md comparing local (self-hosted runner), AWS Lightsail and DigitalOcean App Platform on monthly cost, scaling, availability, backups and risks, using current official pricing pages (Lightsail container from $7 and managed PostgreSQL from $15; DigitalOcean container from $5, managed PostgreSQL from $15, autoscaling only on dedicated plans), with the decision: local for the course, Lightsail for a real pilot. | Accepted, after checking that every price has an official source link and adding the date the prices were checked, because cloud prices change. Azure was considered first, but its pricing pages showed no prices without the calculator, so DigitalOcean was used as the second cloud. Added the risk that customer financial data would be stored outside Egypt, which matters for a payment system. |
| 53 | 2026-12-18 | Youssef | Code: TopUpNet adapter | Claude (sonnet5.5) | See P-TA1 below | Tests first, then TopUpNetAdapter: no live inquiry (validation only), pay returns ACCEPTED_PENDING, handle_callback maps success and failed, query_status maps SUCCESS, FAILED and 404, Decimal-only money, config from environment variables | Accepted: the tests failed first (module not found), then all passed unchanged. Checked that pay never returns CONFIRMED, callbacks are stateless so the caller must ignore duplicates, and no float or state names are used. Known limitation: one adapter instance per payment is required, because the phone is remembered from inquiry. |
| 54 | 2026-12-18 | Youssef | Code: Biller Integration Factory | Claude (model) | See P-BF1 below | Tests first, then factory.py: plain dict registry, register_biller(code, builder), get_adapter() returns a new instance per call, rejects unknown or disabled billers, and loads enabled billers from ENABLED_BILLERS environment configuration. Tests use fake builders, monkeypatch environment variables, and register a dummy biller to prove extensibility without modifying the factory. | Pending: implementation and tests must be executed. Acceptance criteria include independent adapter instances, configuration-based enablement, BillerError handling, no real HTTP clients, and the ability to add a biller through one registry entry without changing existing factory code. |
| 55 | 2026-12-18 | Ahmed | Architecture & Integration | Gemini | See P55 below | Updated payment processing logic to invoke BillerAdapter and map standardized outcomes (CONFIRMED, REFUSED, ACCEPTED_PENDING, TIMEOUT) while preserving idempotent event handling via InMemoryBroker. | Fixed: The initial AI-generated flow did not invoke BillerAdapter directly; manually wired outcome mapping and verified idempotency. |
| 56 | 2026-12-18 | Ahmed | Architecture Docs | Gemini | See P56 below | Created and organized `docs/patterns/patterns-to-folders.md` mapping State (`app/payments/`), Chain of Responsibility (`app/fraud/`), Pub-Sub (`app/broker/`), and Adapter (`app/biller_integration/`) with payment flow summary. | Accepted: Verified file presence under `docs/patterns/` on `main` and alignment with codebase structure. |
| 57 | 2026-12-18 | Ahmed | Code Review | Gemini | See P57 below | Verified `app/payments/` outcome/idempotency logic and `app/fraud/` Chain of Responsibility ordering, short-circuiting, and failure event emission. | Accepted: Confirmed valid state transitions and handler invariants prior to PR #56 merge. |
| 58 | 2026-12-18 | Ahmed | Testing: Broker | Gemini | See P58 below | Created `tests/tests/test_broker.py` covering `InMemoryBroker` publish/subscribe, unknown topics, and idempotency in `NotificationService` and `ReconciliationService`. | Accepted (pending push/verify): Addresses 0% coverage gap on `app/broker/` flagged in review. |
| 59 | 2026-12-18 | Ahmed | PR & Coordination | Gemini | See P59 below | Finalized PR #56 description/checklist, updated `docs/prompt-log.md`, and coordinated with Youssef and Amr on remaining E2E hard cases (#2, #3, #5, #6, #7, #8). | Accepted: PR #56 CI checks passed green; cross-team E2E follow-ups tracked. |
| 60 | 2026-12-18 | Ahmed | Defense Prep | Gemini | See P60 below | Prepared 20-minute architecture defense notes covering ADRs 0001–0003, `InMemoryBroker`, `ReconciliationService`, and `NotificationService`. | Accepted: Ready for oral review and architecture Q&A. |
| 61 | 2026-12-18 | Amr | DevOps: update GitHub Actions to Node 24 | Claude (Opus) | See P61 below | Suggested updating actions/checkout from v4 to v5 and actions/setup-python from v5 to v6, the versions that run on Node 24, after GitHub warned that Node.js 20 is deprecated; noted from the release notes that self-hosted runners need version 2.327.1 or later. | Accepted, after checking: our runner is version 2.338.2, the change is three lines in ci.yml, and CI passed on PR #60 with the deploy job skipped as designed for pull requests. Kept for the demo video, where merging it shows the pipeline deploying. |
| 62 | 2026-12-18 | Amr | Quality: commit the ruff configuration | Claude (Opus) | See P62 below | Found that no ruff config was committed, so CI ran ruff's default rules only while we used stricter rules locally; wrote ruff.toml with E4, E7, E9, F, UP, I, FURB and BLE, Python 3.11 as in the Dockerfile, and our packages as first-party for import sorting. | Fixed: a first check without a Python version passed only because ruff assumed an older Python; with 3.11 it flagged UP042 twice in app/biller_integration/base.py. Rejected changing those enums from (str, Enum) to StrEnum, because that changes what str() returns in another member's module, so UP042 is ignored with the reason written in the file. Verified: ruff check . passes with ruff 0.17.7. |
| 63 | 2026-12-18 | Amr | Report: my sections | Claude (Opus) | See P63 below | Drafted my report sections: pipeline and local deployment with a flow diagram, test and coverage results with a TDD table, the deployment comparison, the Strategy pattern entry, and lessons about AI with counts from the prompt log. | Fixed: corrected the TDD table from my own screenshots (slice 1 passed 84 tests in CI, not 74 from a local run; added the commit ids for the red, green and cleanup steps), removed the author line, and picked 10 of my 20 screenshots so the team report stays within 15 pages. Checked the prompt-log counts: 52 entries, 20 accepted, 29 fixed, 3 where the first answer was wrong. |
| 64 | 2026-12-18 | Youssef | Code: ElectroCo API v2 change | Claude (sonnet5.5) | See P-EV1 below | Added /v2 routes to the ElectroCo mock next to the untouched /v1 routes (new field names, integer piasters, HMAC-SHA256 X-Signature header) and updated electroco.py to talk v2 with exact Decimal conversion between EGP and piasters | Accepted: the new tests failed first, then all passed. Checked that the amount conversion uses Decimal only, a fractional piaster raises BillerError, the secret comes from ELECTROCO_SECRET, and git diff --stat shows only ElectroCo files changed (base.py, factory.py, the other adapters and processor.py untouched). |
| 65 | 2026-12-18 | Youssef | Docs: Adapter and Factory pattern notes | Claude (sonnet5.5) | See P-PN1 below | Two pattern notes (adapter.md, factory.md) in the same eight sections as the Strategy note, with every fact I could not know left as a [bracket] | Fixed: the first draft was in docs/design-patterns/ and was not in the structure of the existing Strategy note, so I pasted that note and asked for the same structure. The AI also left the real prompts, verdicts and commit hashes as brackets instead of inventing them, which was correct. |
| 66 | 2026-12-18 | Youssef | Docs: Adapter and Factory pattern notes (fill the brackets) | Claude (sonnet5.5) | See P-PN2 below | Both notes completed from my real factory.py, adapter heads, prompt-log entries and git history, with a critique table per pattern | Fixed: I checked each statement against my code and log before committing. I corrected the folder to docs/patterns/ and set the entry 54 verdict. Two critique points (unclosed HTTP clients, stateful adapters) come from reading my own code, and I kept them because I can explain them at the discussion. Section 6 of adapter.md was cut off when pasted, so I asked for it again. |
| 67 | 2026-12-18 | Amr | Quality: hard-case tracker update | Claude (Opus) | See P67 below | Checked every hard case against the tests and code on main and updated docs/hard-cases.md: 6 of 8 have a passing automated test (#1, #2, #3, #4, #6, #8); #5 and #7 have code but no test. | Fixed: the first update marked #2, #3 and #6 as adapter-only; after the team merged test_hard_cases_2_3_6.py I re-checked the tests and changed them to passing, noting that the customer message (#2) and the SMS (#3) are not asserted. Marked #5 and #7 as code without a test instead of passing, because no test exercises them. |

## Full prompts

### P1 — Stakeholders

**Role:** You are a requirements analyst for a fintech bill-payment system.

**Context:** Section 2 of the PayLink brief (pasted).

**Task:** List every stakeholder of the PayLink backend.

**Constraints:** Include internal and external stakeholders. Use only what the text supports, and mark any stakeholder you inferred with (inferred).

**Output:** A Markdown table with columns: Stakeholder, Role, Main concerns, Related FRs.

---

### P2a — Accounts and Wallet user stories (v1)

**Context pasted before the prompt:** FR-1 to FR-5 from section 3.2 of the brief.

**Role:** You are a business analyst writing agile user stories for a fintech bill-payment and wallet backend.

**Context:** PayLink is a bill-payment and wallet system in Egypt. The requirements above belong to the Accounts and Wallet module.

**Task:** Write one user story for each requirement above.

**Constraints:** Use the format "As a [role], I want [goal] so that [benefit]". Give each story 2–3 acceptance criteria in Given / When / Then format. Keep each story's priority (Must / Should / Could) from the requirement.

**Output:** Markdown, with for each story: ID (US-xx), linked FR, priority, the story, and its acceptance criteria.

---

### P2b — Accounts and Wallet user stories (v2, improved)

**Context pasted before the prompt:** The business rules table from section 2.6. Forgot to include the stakeholder list.

**Role:** You are a business analyst writing agile user stories for a fintech bill-payment and wallet backend.

**Context:** The requirements are FR-1 to FR-5 from my previous message. The business rules and the list of stakeholders are above.

**Task:** Rewrite the user stories for FR-1 to FR-5.

**Constraints:** Use the exact numbers from the business rules (EGP amounts, limits). Use only actors from the stakeholder list. Do not invent rules that are not in the requirements or business rules; if something is not specified, list it as an open question at the end instead of guessing. Keep the format "As a [role], I want [goal] so that [benefit]", 2–3 Given / When / Then criteria each, at least one failure case, and the original priority.

**Output:** Markdown, with for each story: ID, linked FR, priority, story, criteria; then a list of open questions.

---

### P3: Biller Catalog user stories

**Context pasted before the prompt:** FR-6 and FR-7, the Biller Catalog row from section 3.1, the billers table from section 2.4, and our stakeholder list.

**Role:** You are a business analyst writing agile user stories for a fintech bill-payment and wallet backend.

**Context:** PayLink is a bill-payment and wallet system in Egypt. Above are the requirements for the Biller Catalog module, the module description, the list of billers, and our approved stakeholder list.

**Task:** Write user stories for FR-6 and FR-7. You may split a requirement into more than one story if it covers several actions (for example add, edit and disable).

**Constraints:**
- Use the format "As a [role], I want [goal] so that [benefit]".
- Use only actors from the stakeholder list.
- Give each story 2–3 acceptance criteria in Given / When / Then format, with at least one failure case.
- Use the exact biller names and input fields from the text. Do not invent rules or numbers that are not in the text.
- Keep the priority from the requirement.
- After the stories, list any questions where the text is unclear.

**Output:** Markdown, with for each story: ID (starting from US-06), linked FR, priority, the story, and its acceptance criteria. Then a section "Open questions".

---

### P4a: Payment Processing user stories (first answer had mistakes)

**Context pasted before the prompt:** FR-8 to FR-13 and FR-18, the Payment Processing row from section 3.1, section 2.2 (the payment flow), section 2.5 (payment life cycle), section 2.6 (business rules), section 2.7 (hard cases), and our stakeholder list.

**Role:** You are a business analyst writing agile user stories for a fintech bill-payment and wallet backend.

**Context:** PayLink is a bill-payment and wallet system in Egypt. Above are the requirements for the Payment Processing module, the module description, the payment flow, the payment life cycle, the business rules, the hard cases, and our approved stakeholder list.

**Task:** Write user stories for FR-8, FR-9, FR-10, FR-11, FR-12, FR-13 and FR-18. You may split a requirement into more than one story if it covers several actions.

**Constraints:**
- Use the format "As a [role], I want [goal] so that [benefit]".
- Use only actors from the stakeholder list.
- Give each story 2–4 acceptance criteria in Given / When / Then format, with at least one failure case.
- Use the exact numbers, state names and rules from the text. Do not invent rules, states or numbers that are not in the text.
- Where a hard case from section 2.7 matches a story, turn it into one of its acceptance criteria and write the hard case number next to it.
- Keep the priority from the requirement.
- After the stories, list any questions where the text is unclear.

**Output:** Markdown, with for each story: ID (starting from US-11), linked FR, priority, the story, and its acceptance criteria. Then a section "Open questions".

---

### P4b: Payment Processing, improved prompt for US-14 and US-18

**Context pasted before the prompt:** Same chat as P4a, so the brief sections and the first answer were already there.

**Role:** You are a business analyst writing agile user stories for a fintech bill-payment and wallet backend.

**Context:** I checked your stories against the brief above and US-14 and US-18 have mistakes.

**Task:** Rewrite only US-14 and US-18.

**Constraints:**
- An Unknown payment becomes Failed only when the biller later refuses or reconciliation finds no payment, exactly as in the life cycle table in section 2.5. Do not add other conditions.
- Remove hard case #6 from US-18. It belongs to FR-14 (TopUpNet callbacks), which is in another module.
- In US-14, do not use the support employee. Searching a payment by reference is FR-20. Choose an actor from the stakeholder list whose concern matches FR-11.
- Every acceptance criterion must have Given, When and Then.

**Output:** Only the two rewritten stories, in the same Markdown format as before.

---

### P5: Biller Integration user stories

**Context pasted before the prompt:** FR-14 and FR-15, the Biller Integration row from section 3.1, the billers table from section 2.4, the Biller timeout and Retries rows from section 2.6, hard cases 6 and 8 from section 2.7, and our stakeholder list.

**Role:** You are a business analyst writing agile user stories for a fintech bill-payment and wallet backend.

**Context:** PayLink is a bill-payment and wallet system in Egypt. Above are the requirements for the Biller Integration module, the module description, the list of billers with their protocols and behaviour, the timeout and retry rules, two hard cases, and our approved stakeholder list.

**Task:** Write user stories for FR-14 and FR-15. You may split a requirement into more than one story if it covers several billers or actions.

**Constraints:**
- Use the format "As a [role], I want [goal] so that [benefit]".
- Use only actors from the stakeholder list.
- Give each story 2–4 acceptance criteria in Given / When / Then format, with at least one failure case.
- Use the exact biller names, protocols, behaviours and numbers from the text. Do not invent rules or numbers that are not in the text.
- Where a hard case matches a story, turn it into one of its acceptance criteria and write the hard case number next to it.
- Keep the priority from the requirement. NetCo is optional in FR-15, so mark anything about NetCo as optional.
- After the stories, list any questions where the text is unclear.

**Output:** Markdown, with for each story: ID (starting from US-21), linked FR, priority, the story, and its acceptance criteria. Then a section "Open questions".

---

### P6: Fees and Commissions user stories

**Context pasted before the prompt:** FR-16 and FR-17, the Fees and Commissions row from section 3.1, the fee, promotion, agent commission and rounding rows from section 2.6, steps 3 and 7 from section 2.2, and our stakeholder list.

**Role:** You are a business analyst writing agile user stories for a fintech bill-payment and wallet backend.

**Context:** PayLink is a bill-payment and wallet system in Egypt. Above are the requirements for the Fees and Commissions module, the module description, the fee, promotion, commission and rounding rules, two steps from the payment flow, and our approved stakeholder list.

**Task:** Write user stories for FR-16 and FR-17. You may split a requirement into more than one story if it covers several fee types or actions.

**Constraints:**
- Use the format "As a [role], I want [goal] so that [benefit]".
- Use only actors from the stakeholder list.
- Give each story 2–4 acceptance criteria in Given / When / Then format, with at least one failure case.
- Use the exact numbers from the text. In the acceptance criteria, use worked examples with real amounts and show the calculation, including at least one example at a boundary (for example where the minimum fee applies or at the edge of a tier).
- Do not invent rules or numbers that are not in the text.
- Keep the priority from the requirement.
- After the stories, list any questions where the text is unclear.

**Output:** Markdown, with for each story: ID (starting from US-27), linked FR, priority, the story, and its acceptance criteria. Then a section "Open questions".

---

### P7: Notifications and Fraud Checks user stories

**Context pasted before the prompt:** FR-19, FR-21, FR-22 and FR-23, the Notifications and Fraud Checks rows from section 3.1, the daily limit, velocity and notification retry rows from section 2.6, steps 4 and 8 from section 2.2, hard cases 3 and 5 from section 2.7, and our stakeholder list.

**Role:** You are a business analyst writing agile user stories for a fintech bill-payment and wallet backend.

**Context:** PayLink is a bill-payment and wallet system in Egypt. Above are the requirements for two modules, Notifications and Fraud Checks, with their module descriptions, the related business rules, two steps from the payment flow, two hard cases, and our approved stakeholder list.

**Task:** Write user stories for FR-19, FR-21, FR-22 and FR-23. You may split a requirement into more than one story if it covers several actions.

**Constraints:**
- Use the format "As a [role], I want [goal] so that [benefit]".
- Use only actors from the stakeholder list.
- Give each story 2–4 acceptance criteria in Given / When / Then format, with at least one failure case.
- Use the exact numbers, channels and rules from the text. Include boundary examples where a number is involved (for example exactly at the limit and just above it). Do not invent rules or numbers that are not in the text.
- The daily limit already has its own stories under FR-18, so do not write a separate daily limit story. Only mention it where it is needed.
- Where a hard case matches a story, turn it into one of its acceptance criteria and write the hard case number next to it.
- Keep the priority from the requirement.
- After the stories, list any questions where the text is unclear.

**Output:** Markdown with two sections, "Notifications" (FR-22, FR-23) and "Fraud Checks" (FR-19, FR-21). For each story: ID (starting from US-33), linked FR, priority, the story, and its acceptance criteria. Then a section "Open questions".

---

### P8: Support, Admin, Audit and Reconciliation user stories

**Context pasted before the prompt:** FR-20 and FR-24 to FR-28, the Reconciliation row from section 3.1, step 9 from section 2.2, section 2.5 (life cycle and the sentence about final states), the business rules table from section 2.6, hard case 7 from section 2.7, and our stakeholder list.

**Role:** You are a business analyst writing agile user stories for a fintech bill-payment and wallet backend.

**Context:** PayLink is a bill-payment and wallet system in Egypt. Above are the requirements for support, admin, audit and reconciliation, the Reconciliation module description, the reconciliation step from the payment flow, the payment life cycle, the business rules, one hard case, and our approved stakeholder list.

**Task:** Write user stories for FR-20, FR-24, FR-25, FR-26, FR-27 and FR-28. You may split a requirement into more than one story if it covers several actions.

**Constraints:**
- Use the format "As a [role], I want [goal] so that [benefit]".
- Use only actors from the stakeholder list.
- Give each story 2–4 acceptance criteria in Given / When / Then format, with at least one failure case.
- Use the exact numbers, state names and rules from the text. Do not invent rules, states or numbers that are not in the text.
- Where a hard case matches a story, turn it into one of its acceptance criteria and write the hard case number next to it.
- If two parts of the text contradict each other, do not choose an answer yourself. Write the story without deciding it and list the contradiction as an open question.
- Keep the priority from the requirement.
- After the stories, list any questions where the text is unclear.

**Output:** Markdown, with for each story: ID (starting from US-41), linked FR, priority, the story, and its acceptance criteria. Then a section "Open questions".

---

### P10: Non-functional requirements

**Context pasted before the prompt:** The NFR table from section 3.3, the hard cases table from section 2.7, and our stack: Python FastAPI, PostgreSQL, pytest, GitHub Actions CI, Docker Compose.

**Role:** You are a QA engineer writing measurable non-functional requirements for a fintech bill-payment and wallet backend.

**Context:** PayLink is a bill-payment and wallet system in Egypt. Above are the expected non-functional requirements and targets from the brief, the hard cases, and our technology stack.

**Task:** Write one non-functional requirement for each of the 6 qualities in the table, and for each one describe how it will be measured.

**Constraints:**
- Use the exact targets and numbers from the text. Do not invent new targets or numbers.
- For each requirement, say which test, tool or report will measure it, when it runs (for example in CI or as a separate load test), and the exact pass condition.
- Use tools that fit our stack.
- Where a hard case is used to measure a requirement, write the hard case number.
- Keep each "How measured" to one or two sentences.
- After the table, list any questions where the text is unclear.

**Output:** A Markdown table with the columns ID (NFR-01 to NFR-06), Quality, Requirement, How measured. Then a section "Open questions".

---

### P11a: Docker and FastAPI health endpoint (v1, incomplete)

**Role:** You are a DevOps engineer setting up a Python FastAPI backend.

**Context:** PayLink is a backend project that needs a containerized setup and a basic health check endpoint.

**Task:** Write a `Dockerfile`, `docker-compose.yml`, and a FastAPI `/health` endpoint.

**Constraints:** Keep the setup minimal so we can verify the service runs locally.

**Output:** Code blocks for `Dockerfile`, `docker-compose.yml`, and `app/main.py`.

---

### P11b: Docker Compose with PostgreSQL and test path (v2, improved)

**Role:** You are a DevOps engineer configuring a containerized FastAPI + PostgreSQL environment.

**Context:** The previous setup lacked a database container and caused `ModuleNotFoundError` when running `pytest` from the project root.

**Task:** Update `docker-compose.yml` and the project layout so the API container (`api`) depends on a healthy PostgreSQL 16 container (`db`), and tests import `app` cleanly.

**Constraints:**
- Include a `db` service using `postgres:16-alpine` with a `pg_isready` healthcheck.
- Expose the API on port `8000` with `GET /health` returning HTTP `200`.
- Ensure `PYTHONPATH=.` is configured so `pytest` discovers `app` without import errors.

**Output:** Updated `docker-compose.yml` and verification commands.

---

### P12a: GitHub Actions CI workflow (v1, failed lint)

**Role:** You are a DevOps engineer configuring CI for a Python repository.

**Context:** We need a GitHub Actions workflow triggered on pushes and pull requests to `main`.

**Task:** Write `.github/workflows/ci.yml` to install dependencies and run our test suite.

**Constraints:** Use Python 3.11 and run `pytest`.

**Output:** A YAML workflow file.

---

### P12b: CI workflow with ruff linting and import verification (v2, improved)

**Role:** You are a DevOps engineer fixing a failing GitHub Actions pipeline.

**Context:** Our CI pipeline failed due to missing lint checks, `ruff` import-sorting violations (`I001`), and `PYTHONPATH` resolution issues during test discovery.

**Task:** Update `.github/workflows/ci.yml` so the `build-and-test` job enforces code quality and runs tests reliably.

**Constraints:**
- Trigger on `push` and `pull_request` to `main`.
- Run `ruff check .` before running tests.
- Verify `app` imports cleanly with `PYTHONPATH=.` and execute `pytest`.
- Ensure valid YAML indentation and formatting.

**Output:** Complete `.github/workflows/ci.yml` file.

---

### P13: Acceptance criteria testability review

**Role:** You are a QA lead reviewing functional requirements and user stories before development begins.

**Context:** Draft user stories and Given/When/Then acceptance criteria from `docs/requirements.md` (pasted).

**Task:** Audit the acceptance criteria to verify that every criterion is objectively testable in automated API or integration tests.

**Constraints:**
- Flag any criterion that uses vague terms (e.g., "fast", "valid", "properly") without measurable thresholds or observable outputs.
- Do not prescribe internal database schemas or implementation details.
- Output a concise bullet list of findings with suggested test-verifiable phrasing.

**Output:** Markdown review checklist.
---

### P-UC1: Use case diagram

**Context pasted before the prompt:** the stakeholder table, the 50 user stories (ID, linked FR, priority, story line), the FR-1 to FR-28 table, and the module table from section 3.1.

**Role:** You are a software architect producing the design pack for a fintech bill-payment and wallet backend.

**Context:** PayLink is a bill-payment and wallet system in Egypt. Above are our approved stakeholders, our user stories, the functional requirements and the modules. This diagram is part of the Phase 1 design pack and must stay consistent with the requirements pack and with our other diagrams (domain class, state, sequence, ER).

**Task:** Draw one use case diagram for the whole PayLink backend. Group the user stories and functional requirements into use cases: several related stories can become one use case (for example add, edit and disable a biller become "Manage Billers"), and no use case may exist without at least one user story.

**Constraints:**
- Use only actors from the stakeholder list. Show human actors on the left and external systems (the billers and the notification providers) on the right.
- Use the exact biller names from the text (ElectroCo, AquaCo, TopUpNet, NetCo). Mark NetCo as optional.
- Group use cases by module using packages or rectangles named exactly as in section 3.1: Accounts and Wallet, Biller Catalog, Payment Processing, Biller Integration, Fees and Commissions, Notifications, Fraud Checks, Reconciliation.
- Use include and extend only where the text supports it (for example Pay Bill includes Run Bill Inquiry; fraud checks are part of paying a bill).
- Every Must requirement (FR) must be covered by at least one use case.
- Do not invent use cases, actors, states, rules or numbers that are not in the text.
- Do not decide the contradiction between FR-27 (refund of a completed payment) and the life cycle in section 2.5, where Completed is final. Draw the use case "Request Refund" as a Could, add a comment in the source, and list the contradiction under open questions.
- Put the linked US and FR IDs of each use case in a comment next to it in the source.
- Keep the diagram readable: aim for 20 to 30 use cases.

**Output:**
1. PlantUML source only, in one code block (the use case diagram).
2. A table: Use case | Actor(s) | Module | Linked US IDs | Linked FRs.
3. A list of the Must FRs that are not covered (should be empty).
4. Assumptions you made and open questions.

---

### P-UC2: Use case diagram, comments above the code

**Context pasted before the prompt:** none, same chat as P-UC1.

**Task:** Return the same PlantUML diagram again. Put every comment on its own line above the line it describes, never after code on the same line, because PlantUML can reject trailing comments.

**Constraints:** Do not add or remove use cases, actors or arrows. Change only where the comments sit.

**Output:** The full updated PlantUML source.

---

### P-UC3: Use case diagram, exact story IDs

**Context pasted before the prompt:** our final list of 50 user stories (ID, linked FR, priority, story line).

**Role:** Same as before.

**Context:** Your use case diagram used ID ranges because you did not have the story list. It is above now.

**Task:** Replace every US range with the exact US IDs each use case covers.

**Constraints:** Do not add or remove use cases, actors or arrows. Keep every comment on its own line above the use case. If a story fits no use case, list it at the end instead of forcing it in.

**Output:** The full PlantUML source with no code fence, then the table Use case | Actor(s) | Module | Exact US IDs | Linked FRs.
---

### P-DC1: Domain class diagram

**Context pasted before the prompt:** the stakeholder table, the 50 user stories (ID, linked FR, priority, story line), sections 2.4, 2.5, 2.6 and 3.1 of the brief, and the design decisions from our team guide.

**Role:** You are a software architect producing the design pack for a fintech bill-payment and wallet backend.

**Context:** PayLink is a bill-payment and wallet system in Egypt. Above are our stakeholders, user stories, billers, payment life cycle, business rules, modules and design decisions. This diagram is part of the Phase 1 design pack and must use the same names as our use case diagram, and later our sequence and ER diagrams.

**Task:** Draw one domain class diagram for the whole PayLink backend. It models the real-world concepts of the problem, not the software that implements it.

**Constraints:**
- Use only these classes: Customer, Agent, Wallet, LedgerEntry, Biller, BillerService, Payment, PaymentStateHistory, IdempotencyKey, FeeRule, Notification, AuditLog, SettlementRecord, ReconciliationItem. Add a class only if a user story needs it, and tell me why in the assumptions.
- Show attributes and associations with multiplicities. No methods, no controllers, services or repositories, no database or UI classes.
- Wallet has an available balance and a held balance, but they are NOT stored columns: they are computed from LedgerEntry. Show them as derived attributes (name them with a leading "/"), and never as stored fields.
- A hold is a pair of ledger entries, not a class. LedgerEntry has an entry type enumeration: TOP_UP, HOLD, HOLD_RELEASE, CHARGE, FEE_INCOME, COMMISSION, REFUND. LedgerEntry is append-only (never updated or deleted).
- Payment has a state enumeration with exactly these 8 values: Initiated, FundsHeld, SentToBiller, Completed, Failed, Unknown, Rejected, Refunded. Payment also has a unique idempotency key, a unique biller reference, amount, fee and total.
- Customer has a verification level (basic or verified) and a blocked status. A payment may be made by an agent on behalf of a customer.
- BillerService has its required input fields, minimum and maximum amount, and active or disabled. Biller has a protocol type (REST JSON, SOAP XML, async REST, daily CSV batch). Mark NetCo as optional in a note.
- FeeRule supports fixed, percentage with minimum, tiered, and promotion (start and end dates, one chosen biller). Business rule values are configuration, so do not hard-code numbers in attribute names.
- All money attributes use the type Decimal, never float or double.
- AuditLog records who, when, why and what, for every money movement and admin action.
- Do not invent classes, attributes, states, rules or numbers that are not in the text.
- Do not decide the contradiction between FR-27 (refund of a completed payment) and section 2.5, where Completed is final. Add a note on the diagram and list it under open questions.

**Output:**
1. Mermaid classDiagram source only, in one code block.
2. A table: Class | Responsibility | Linked FRs.
3. Assumptions you made and open questions.

---

### P-SQ1: Sequence diagram, pay a bill

**Context pasted before the prompt:** the stakeholder table, the 50 user stories (ID, linked FR, priority, story line), sections 2.2, 2.4, 2.5 and 2.6 of the brief, our domain class diagram source, and the design decisions from our team guide.

**Role:** You are a software architect producing the design pack for a fintech bill-payment and wallet backend.

**Context:** PayLink is a bill-payment and wallet system in Egypt. Above are our stakeholders, user stories, the payment flow, the billers, the payment life cycle, the business rules, our domain class diagram and our design decisions. This diagram is part of the Phase 1 design pack and must use the same names as our domain class diagram, use case diagram, and later our ER diagram.

**Task:** Draw one sequence diagram for the use case "Pay a bill", following the 8 steps of section 2.2 (login and limits, bill inquiry, fee and total, fraud checks, hold the money, call the biller, confirmation, receipt). The main flow is a customer paying an electricity bill with ElectroCo. Night reconciliation (step 9) is not part of this diagram.

**Constraints:**
- Use only these participants: Customer, API, PaymentService, FraudChecks, FeeService, Wallet, BillerAdapter, ElectroCo, NotificationService, AuditLog. Add a participant only if a step needs it, and tell me why in the assumptions.
- Use the exact payment states from the text (Initiated, FundsHeld, SentToBiller, Completed, Failed, Unknown, Rejected, Refunded). Show each state change as a note or message, and allow only the transitions in section 2.5.
- Include the idempotency key: a repeated request with the same key returns the original result (alt fragment).
- Money moves only through ledger entries. The hold is a HOLD ledger entry on the Wallet. On success a CHARGE entry, then FEE_INCOME. Never overwrite a balance.
- The hold happens BEFORE the biller is called.
- Include alt fragments for: fraud check fails or funds insufficient (Initiated to Rejected), biller refuses (Failed, HOLD_RELEASE entry, SMS with a clear reason, as in section 2.7 case 3), and timeout after 10 seconds (Unknown, money stays held, customer is told it is being processed, NO refund).
- Show the notification (SMS and push) after completion and after failure. Show a failed SMS being retried 3 times as a note, not a full flow.
- Write an AuditLog entry for every money movement.
- Use the exact numbers from the text in the example messages (350.00 EGP bill, 2.50 EGP fee, 352.50 EGP total). Do not invent rules, states, numbers or participants that are not in the text.
- Do not show the agent flow or commission here. It belongs to FR-17 and a separate use case.

**Output:**
1. Mermaid sequenceDiagram source only, in one code block marked as text, not mermaid.
2. A table: Step of section 2.2 | Messages in the diagram | Linked FRs.
3. Assumptions you made and open questions.

---

### P-SQ2: Sequence diagram, refund a failed payment

**Context pasted before the prompt:** the stakeholder table, the 50 user stories (ID, linked FR, priority, story line), sections 2.2, 2.5, 2.6 and 2.7 of the brief, our domain class diagram source, our "pay a bill" sequence diagram source, and the design decisions from our team guide.

**Role:** You are a software architect producing the design pack for a fintech bill-payment and wallet backend.

**Context:** PayLink is a bill-payment and wallet system in Egypt. Above are our stakeholders, user stories, the payment flow, the payment life cycle, the business rules, the hard cases, our domain class diagram, our "pay a bill" sequence diagram and our design decisions. This diagram is part of the Phase 1 design pack and must use the same participant names, state names, ledger entry types and messages as the "pay a bill" diagram.

**Task:** Draw one sequence diagram for the use case "Refund a failed payment". It starts from a payment that is already in the state Failed and ends with the payment in the state Refunded and the hold released to the wallet.

**Constraints:**
- Use only these participants: Customer, API, PaymentService, Wallet, BillerAdapter, ElectroCo, NotificationService, AuditLog. Add a participant only if a step needs it, and tell me why in the assumptions.
- Show how a payment becomes Failed, as the starting point, in two alternatives from section 2.5: (a) the biller refuses while the payment is SentToBiller, and (b) a payment that was Unknown becomes Failed because the biller later refuses or reconciliation finds no payment. Show only the point where the payment is Failed, not the full pay flow.
- A payment in Unknown is NEVER refunded automatically. Money is returned only after the payment is Failed, that is, once the system is sure the biller did not receive it. Show this as a note.
- The refund is the transition Failed to Refunded (section 2.5): the hold is released to the wallet with a HOLD_RELEASE ledger entry. Never overwrite a balance.
- Write an AuditLog entry for the HOLD_RELEASE (who, when, why, what).
- Notify the customer with an SMS and a push message that has a clear reason (section 2.7 case 3). Show a failed SMS being retried 3 times as a note, not a full flow.
- Refunded is final. Show a note that no further transition is allowed, and that a second refund request for the same payment changes nothing (no second HOLD_RELEASE).
- Use the exact payment states, ledger entry types, participant names and amounts (350.00 EGP bill, 2.50 EGP fee, 352.50 EGP total)

---

### P-ST1: Payment state diagram

**Context pasted before the prompt:** Section 2.5 of the brief (payment life cycle table and the sentence about final states), our domain class diagram source, and our two sequence diagram sources ("pay a bill" and "refund a failed payment").

**Role:** You are a software architect producing the design pack for a fintech bill-payment and wallet backend.

**Context:** PayLink is a bill-payment and wallet system in Egypt. Above are the payment life cycle, our domain class diagram and our two sequence diagrams. This diagram is part of the Phase 1 design pack and will be the basis of the State pattern in Phase 2. It must use exactly the same state names as the PaymentState enumeration in our class diagram.

**Task:** Draw one state diagram of a Payment.

**Constraints:**
- Use exactly these 8 states: Initiated, FundsHeld, SentToBiller, Completed, Failed, Unknown, Rejected, Refunded.
- Allow ONLY these 9 transitions, each labelled with its event:
  1. Initiated -> FundsHeld: fraud checks pass and wallet has enough funds
  2. Initiated -> Rejected: fraud check fails or funds are insufficient
  3. FundsHeld -> SentToBiller: request sent to biller
  4. SentToBiller -> Completed: biller confirms
  5. SentToBiller -> Failed: biller refuses
  6. SentToBiller -> Unknown: no answer within the timeout
  7. Unknown -> Completed: biller later confirms (callback, retry or settlement file)
  8. Unknown -> Failed: biller later refuses, or reconciliation finds no payment
  9. Failed -> Refunded: hold released to the wallet
- Mark Completed, Rejected and Refunded as final states (arrow to the end state).
- Add a note: a payment in Unknown is never refunded automatically; money is returned only once the system is sure the biller did not receive it. Unknown must never go directly to Refunded.
- Add a note that FR-27 (refund of a completed payment) contradicts the final state Completed and is not decided here.
- Do not add states, transitions, guards or numbers that are not in the text. Do not use names like Pending, Confirmed, Cancelled or Processing.

**Output:**
1. Mermaid stateDiagram-v2 source only, in one code block marked as text, not mermaid.
2. A table: From | Event | To, listing every transition in your diagram.
3. Assumptions and open questions.

---

### P-ER1: ER diagram of the database

**Context pasted before the prompt:** The student brief and all our earlier diagrams: the domain class diagram, the two sequence diagrams ("pay a bill" and "refund a failed payment") and the payment state diagram. The class list typed in the prompt did not match the pasted class diagram.

**Role:** You are a database designer.

**Context:** Use the classes: Customer, Agent, Wallet, LedgerEntry, Hold, Biller, BillerService, Payment, PaymentStatusHistory, FeeRule, Commission, Notification, AuditLog, SettlementFile, ReconciliationItem.

**Constraints:** At least 10 tables, primary and foreign keys, money as DECIMAL(12,2), Payment has a unique idempotency_key, ledger entries are append-only, table names match the class names in snake_case plural.

**Output:** Mermaid erDiagram source only.

---

### P25: Fees and Commissions tests (TDD, red step)

**Context pasted before the prompt:** Project context (stack, Decimal rule, TDD), the fee, promotion, commission and rounding rules, and the worked examples from US-27 to US-32.

**Role:** You are a Python developer who practises test-driven development.

**Context:** The project context and fee rules are in my previous message. We are starting the Fees and Commissions module, and we write the tests before any code exists.

**Task:** Write pytest unit tests for two functions that do not exist yet: calculate_fee(service_type, amount) and calculate_commission(fee), both imported from app.fees.calculator.

**Constraints:**
- Write only the tests. Do not write the implementation.
- service_type is one of "electricity", "water", "mobile_topup", "internet".
- Use decimal.Decimal for every amount, never float.
- Use the exact values from the worked examples, including the boundary cases (the 1 EGP minimum and exactly 200.00 for internet).
- Add one test that an unknown service type raises ValueError.
- Leave the promotion rule out for now; it will be a separate step.
- Give each test a clear name that says what it checks.

**Output:** One code block with the full file tests/test_fees.py, then a short list of any assumptions you made.

---

### P26: Fees and Commissions implementation (TDD, green step)

**Context:** Same chat as the fee tests; the AI already had the project context and the test file.

**Role:** You are a Python developer who practises test-driven development.

**Context:** The tests you wrote in tests/tests/test_fees.py are now in the repository and failing, because app/fees/calculator.py does not exist yet. I removed the last test (the one that could not tell the two rounding paths apart) and changed the amount 1.00 to 5.00 in the parametrized test, because the minimum single payment is 5 EGP.

**Task:** Write the simplest implementation of calculate_fee(service_type, amount) and calculate_commission(fee) in app/fees/calculator.py that makes all the tests pass.

**Constraints:**
- Keep it simple: plain functions with if/elif. Do not use classes or design patterns yet; we will refactor later.
- Use decimal.Decimal and ROUND_HALF_UP, and return values quantized to 2 decimal places. Never use float.
- Put every business number (2.50, 1.5%, the 1 EGP minimum, 200, 2.00, 4.00, 40%) in named constants at the top of the file, not inside the logic.
- Raise ValueError for an unknown service type.
- Use type hints, and make sure the code passes ruff with default rules.

**Output:** One code block with the full file app/fees/calculator.py, then explain each part of the code in 1–2 simple sentences.

---

### P27: Fees refactor into the Strategy pattern (TDD, refactor step)

**Context:** Same chat as the fee tests and implementation. I forgot to replace the placeholder with the code, so the AI used the calculator.py it had written earlier in the chat, which was identical to the committed file.

**Role:** You are a senior Python developer reviewing and refactoring code.

**Context:** Below is our current app/fees/calculator.py. All 32 tests in tests/tests/test_fees.py pass. The function calculate_fee uses an if/elif chain, so every new fee rule means editing this function.

[paste the full current calculator.py here]

**Task:** Refactor the fee calculation into the Strategy pattern, so that a new fee rule can be added by writing a new class and registering it, without editing existing code.

**Constraints:**
- Do not change the tests. The public functions calculate_fee(service_type, amount) and calculate_commission(fee) must keep the same names, parameters and results, and must stay importable from app.fees.calculator.
- One small strategy class per rule: a fixed fee, a percentage fee with a minimum, and a tiered fee. Give them a common base with a calculate(amount) method.
- Keep a simple mapping from service type to strategy. An unknown service type must still raise ValueError.
- Keep using Decimal and ROUND_HALF_UP, round to 2 decimals in one place only, and never use float.
- Keep every business number in named constants, not inside the classes.
- Do not add the promotion rule yet.
- Keep it simple: no factories, registries with decorators, dependency injection frameworks or extra layers.
- The code must pass ruff with default rules.

**Output:** The full new app/fees/calculator.py in one code block, then a short explanation of what changed and why, then anything you think could be risky or unnecessary in your own answer.

---

### P28: Promotion fee tests (TDD, red step)

**Context:** Same chat as the earlier fee work; the AI already had the project context and the fee rules.

**Role:** You are a Python developer who practises test-driven development.

**Context:** Our fee module app/fees/calculator.py now uses the Strategy pattern (FeeStrategy, FixedFee, PercentageFeeWithMinimum, TieredFee and a FEE_STRATEGIES table), and calculate_fee(service_type, amount) passes 33 tests. We now add the promotion rule from section 2.6: during a promotion period the fee is 0 for one chosen biller, with configurable start and end dates. Our team decided that the dates are inclusive and that the fee at payment time applies.

**Task:** Write new pytest tests only, in a new file tests/tests/test_fees_promotion.py, for this behaviour. Do not write the implementation.

**Constraints:**
- calculate_fee gets three new optional keyword-only parameters: biller (str or None), on_date (datetime.date or None) and promotion (a Promotion or None). Existing calls without them must behave exactly as before.
- Promotion is a small immutable dataclass in app.fees.calculator with the fields biller, start and end (both datetime.date).
- Test these cases, using a promotion for "ElectroCo" from 2026-12-01 to 2026-12-31:
  1. ElectroCo electricity bill of 350.00 inside the period: fee 0.00 and total 350.00.
  2. The start date and the end date themselves: fee 0.00 (inclusive).
  3. The day before the start and the day after the end: normal fee 2.50.
  4. An AquaCo water bill of 120.00 inside the period: normal fee 2.50.
  5. No promotion given: normal fee 2.50 for ElectroCo.
  6. The commission on the promotion fee is 0.00.
  7. The returned fee still has exactly 2 decimal places.
- Use decimal.Decimal for all money and datetime.date for dates. Never use float or today's real date.
- Give each test a clear name that says what it checks.

**Output:** One code block with the full file tests/tests/test_fees_promotion.py, then a short list of any assumptions you made.

---

### P29: Promotion fee implementation (TDD, green step)

**Context:** Same chat as the promotion tests. The full current calculator.py was pasted into the prompt.

**Role:** You are a Python developer who practises test-driven development.

**Context:** The promotion tests you wrote are now in tests/tests/test_fees_promotion.py and failing. I added one more test: if a promotion is given but the biller or the date is missing (None), the normal fee applies, because we cannot prove the promotion is valid. Below is our current app/fees/calculator.py, which uses the Strategy pattern and passes the 33 existing tests.

[the full calculator.py was pasted here]

**Task:** Change app/fees/calculator.py so that all existing tests and all new promotion tests pass.

**Constraints:**
- Add Promotion as a small frozen dataclass with the fields biller (str), start and end (datetime.date).
- Add three optional keyword-only parameters to calculate_fee: biller, on_date and promotion, all defaulting to None. Existing calls without them must behave exactly as before.
- The fee is 0.00 only when a promotion, a biller and a date are all given, the biller matches the promotion's biller exactly, and the date is between start and end, both inclusive. In every other case the normal strategy fee applies.
- Keep the Strategy pattern and the FEE_STRATEGIES table as they are; do not turn the promotion into a new fee strategy class.
- Keep a named constant for the promotion fee, keep Decimal and ROUND_HALF_UP, round in one place only, and never use float.
- Do not change any test.
- The code must pass ruff with default rules.

**Output:** The full new app/fees/calculator.py in one code block, then a short explanation of what changed, then anything you think could be risky or unnecessary in your own answer.

---

### P30: Database connection and Accounts/Wallet models

**Context:** Same chat as the fee work. Before the structured prompt I gave extra context: the database libraries in requirements.txt, the local-development DATABASE_URL from docker-compose.yml, the five Accounts and Wallet tables from our ER diagram, the seven ledger entry types, that balances are calculated from the ledger, and the team decision to use payment_reference (unique on holds) instead of a payment_id foreign key because the payments table does not exist yet.

**Role:** You are a Python backend developer who uses SQLAlchemy 2.0.

**Context:** The project context is above. We are adding the database layer for the Accounts and Wallet module. Tables will be created later with Alembic migrations, not in this step.

**Task:** Write the database connection and the SQLAlchemy models for customers, agents, wallets, ledger_entries and holds.

**Constraints:**
- app/db/base.py: a DeclarativeBase class named Base.
- app/db/session.py: read DATABASE_URL with pydantic-settings, create the engine and a sessionmaker named SessionLocal, plus a FastAPI dependency get_db() that yields a session and closes it.
- app/accounts/models.py: the five models, using SQLAlchemy 2.0 style (Mapped, mapped_column) and type hints.
- Money columns use Numeric(12, 2) and Python Decimal, never float.
- Use Python enums for verification level, entry type and hold status.
- Add the unique constraints from the context (mobile_number, wallet customer_id and agent_id, hold payment_reference) and a CHECK constraint that a wallet has at most one owner.
- Add a timezone-aware created_at with a server default on every table.
- Do not add any business logic, API routes or table creation (no Base.metadata.create_all).
- The code must pass ruff with default rules.

**Output:** One code block per file (app/db/__init__.py, app/db/base.py, app/db/session.py, app/accounts/__init__.py, app/accounts/models.py), then a short explanation of each file, then anything risky or unnecessary in your answer.

---

### P31: Alembic migrations and running them at container start

**Context:** Same chat as the DB models. Before the structured prompt I gave extra context: where Base, the models and settings.database_url live, the postgresql+psycopg2 URL, the docker-compose services (db with healthcheck and published port 5432, api depending on db), the full Dockerfile, and that I use Windows PowerShell and CI runs ruff.

**Role:** You are a Python backend developer who uses Alembic with SQLAlchemy 2.0 and Docker.

**Context:** The project context is above. We want database migrations so the tables are created by Alembic, not by Base.metadata.create_all.

**Task:** Set up Alembic in a folder named migrations (alembic init migrations) and make the app container run migrations before it starts.

**Constraints:**
- migrations/env.py must take the URL from settings.database_url (no URL or password in alembic.ini) and use Base.metadata as target_metadata, importing app.accounts.models so the models are registered.
- Turn on compare_type=True so column type changes are detected.
- alembic.ini must allow "import app" when alembic is run from the repo root.
- Change the Dockerfile so it copies alembic.ini and migrations/ and runs "alembic upgrade head" before uvicorn starts.
- Do not write the first migration by hand: give me the PowerShell commands to start only the db service, set DATABASE_URL to localhost, autogenerate the migration and apply it.
- Give me a command to list the created tables inside the db container with psql.
- All Python files must pass ruff with default rules.

**Output:** The full final migrations/env.py, only the lines of alembic.ini that I must change, the full new Dockerfile, the line to add to requirements.txt, then the commands in order, then what I should check in the autogenerated migration file, then anything risky in your answer.

---

### P-EM1: ElectroCo mock server

**Context pasted before the prompt:** none (new chat). The prompt already contains the contract.

**1. Context / Role:** You are a senior Python engineer working on a FastAPI project tested with pytest. The project is PayLink, a bill-payment backend in Egypt. It pays bills through billers (electricity, water, mobile). I am building a MOCK server for the biller ElectroCo (REST + JSON, fast, inquiry by meter number, payment confirmed immediately). The mock exists so I can test my adapter later, so it must be able to fail on purpose. In a later phase ElectroCo releases an API v2 (new field names, amounts in piasters, signed requests), so every v1 route must live under the prefix /v1, letting v2 be added next to it without touching v1.

**2. Task:** Work in two stages and keep them separate. Stage 1: write the pytest tests for the mock. Stage 2: write the mock server that makes those tests pass. Before the code, list the assumptions you made because the input is incomplete.

**3. Input:**
Contract (all business routes under /v1):
- POST /v1/inquiry body {"meter_number": "123456"} -> 200 {"meter_number": "123456", "amount_due": "350.00", "currency": "EGP"}
- POST /v1/pay body {"reference": "R1", "amount": "350.00"} -> 200 {"reference": "R1", "status": "PAID"}
- GET /v1/payments/{reference} -> 200 {"reference": "R1", "status": "PAID"} or 404 {"status": "NOT_FOUND"}
- POST /admin/mode body {"mode": "normal" | "slow" | "error" | "down" | "refuse"} changes the behaviour of all later calls
- POST /admin/reset clears stored payments and sets the mode back to normal (test helper)

Behaviour per mode:
- normal: answers immediately.
- slow: waits SLOW_SECONDS before answering. Default 12 (hard case: "ElectroCo takes 12 seconds"). Read it from an environment variable so tests can set 0.2.
- error: inquiry and pay return HTTP 500 {"error_code": "E500", "message": "internal error"}.
- down: every /v1 route returns HTTP 503.
- refuse: pay returns 200 {"reference": "R1", "status": "REFUSED", "error_code": "E100", "message": "payment refused"}.

Other rules:
- Paying the same reference twice returns the first stored result and never creates a second payment.
- The known meter is "123456" with amount_due "350.00". Any other meter returns 404 {"error_code": "E404", "message": "meter not found"}.

**4. Constraints:**
- Money is ALWAYS a string with 2 decimals in JSON and Decimal in Python. Never float.
- Files: mock_billers/electroco/app.py (the FastAPI app) and tests/mock_billers/test_electroco_mock.py. Add __init__.py files where needed.
- Tests use FastAPI TestClient and cover: normal inquiry, unknown meter, normal pay, duplicate pay returns the same result and stores only one payment, status query found and not found, each of the modes slow/error/down/refuse, and reset.
- In-memory state only. No database, no authentication, no extra endpoints, no extra features.
- Do not add classes, layers or libraries that the list above does not need.

**5. Expected output:** In this order: (1) Assumptions (bullet list, at most 5). (2) The TEST file in one code block. (3) The APP file in one code block. (4) The single command to run the tests. Then, for self-checking, a short table: Requirement | Test that covers it.

---

### P33: Test database fixtures and Postgres in CI

**Context:** Same chat as the Alembic work. Before the structured prompt I gave extra context: how env.py reads the URL, the models and their database constraints, that tests live in tests/tests/ with no conftest.py yet and the 47 existing tests need no database, that our ruff config enables UP and I rules, the local docker-compose database, and the full current ci.yml.

**Role:** You are a Python developer who writes pytest fixtures for PostgreSQL with SQLAlchemy 2.0 and Alembic.

**Context:** The project context is above. We need a test database setup before we write the Wallet module with TDD.

**Task:** Write tests/conftest.py with database fixtures, a small test file that proves the setup and the main database constraints work, and the CI changes so these tests run on every pull request.

**Constraints:**
- Read the test database URL from an environment variable TEST_DATABASE_URL. If it is not set, tests that use the database fixture are skipped with a clear message, and all other tests still run.
- Safety guard: refuse to run (fail with a clear message) if the database name in TEST_DATABASE_URL does not end with "_test".
- Create the tables once per test session by running Alembic "upgrade head" from Python against the test database, not with Base.metadata.create_all. env.py reads DATABASE_URL, so explain how you make Alembic use the test URL.
- Give each test a Session in a transaction that is rolled back after the test, so every test starts with empty tables. A test must be able to expect an IntegrityError on flush and the rollback must still work.
- The test file tests/tests/test_db_schema.py checks: a customer with a wallet can be saved and read back; a duplicate mobile_number is rejected; a duplicate hold payment_reference is rejected; a hold with amount 0 is rejected; a wallet with both a customer and an agent is rejected. Use Decimal for money.
- CI: add a postgres:16-alpine service with a health check, database name paylink_test, and set TEST_DATABASE_URL for the test step. Test-only credentials in the workflow are fine.
- Give the PowerShell command to create the paylink_test database in the local docker-compose db container, and the commands to run the tests locally.
- All Python files must pass ruff, including UP and I rules.

**Output:** The full tests/conftest.py, the full tests/tests/test_db_schema.py, the full new .github/workflows/ci.yml, then the local commands, then a short explanation of how the rollback per test works, then anything risky or unnecessary in your answer.

---

### P34: Wallet slice 1 tests (TDD, red step)

**Context:** Same chat as the test database. Before the structured prompt I gave extra context: the models and enums, the db_session fixture, our ledger design (positive amounts, entry type decides the effect on available and held, balances calculated from the ledger), and that ruff also enables UP and I rules.

**Role:** You are a Python developer who practises test-driven development.

**Context:** The project context is above. We start the Wallet service (first slice: registration, top-up and balance). The code does not exist yet; we write the tests first.

**Task:** Write pytest tests only, for functions that do not exist yet in app/accounts/service.py. Do not write the implementation.

**Constraints:**
- The service will provide register_customer(session, name, mobile_number) -> Customer (creates the customer and their wallet), top_up(session, wallet_id, amount, reference) -> LedgerEntry, get_balance(session, wallet_id) -> Balance (a frozen dataclass with available and held, both Decimal), and the exceptions InvalidAmount, WalletNotFound and MobileNumberAlreadyRegistered.
- The service functions only flush, never commit. Tests use the db_session fixture.
- Write tests in a new file tests/tests/test_wallet_service.py for: 1. registering gives a BASIC customer with a wallet whose balance is available 0.00, held 0.00; 2. registering the same mobile number twice raises MobileNumberAlreadyRegistered; 3. a top-up of 100.00 gives available 100.00 and held 0.00; 4. two top-ups add up (100.00 + 50.25 = 150.25); 5. a top-up creates exactly one TOP_UP ledger entry with that amount and reference; 6. a top-up of 0.00 or -10.00 raises InvalidAmount and creates no ledger entry; 7. a top-up of 10.005 raises InvalidAmount; 8. a top-up for a wallet id that does not exist raises WalletNotFound; 9. the balance values are Decimal with exactly 2 decimal places.
- Also add one test to tests/tests/test_db_schema.py: a ledger entry with amount 0.00 is rejected by the database with an IntegrityError on the CHECK constraint ck_ledger_entries_amount_positive (this constraint does not exist yet).
- Use decimal.Decimal for all money, never float. Do not assert specific database ids.
- Give each test a clear name that says what it checks.

**Output:** The full file tests/tests/test_wallet_service.py, then only the new test function for test_db_schema.py, then a short list of any assumptions you made.

---

### P35: Wallet slice 1 implementation (TDD, green step)

**Context:** Same chat as P33. I told it the tests were in the repo and failing, that I had added two tests (float amount rejected; get_balance for an unknown wallet raises WalletNotFound), and that app/accounts/service.py contained only a docstring.

**Role:** You are a Python developer who practises test-driven development, using SQLAlchemy 2.0 and Alembic.

**Context:** The tests are in tests/tests/test_wallet_service.py and in a new test in tests/tests/test_db_schema.py (ledger entry with amount 0 rejected by ck_ledger_entries_amount_positive). Our Base has a naming convention where "ck" = "ck_%(table_name)s_%(constraint_name)s". The only migration so far is a3d2b43b0151. Alembic autogenerate does not detect new CHECK constraints.

**Task:** Write the code that makes all the new tests pass.

**Constraints:**
- app/accounts/service.py: the exceptions InvalidAmount, WalletNotFound and MobileNumberAlreadyRegistered; a frozen dataclass Balance(available, held); one dictionary ENTRY_EFFECTS mapping every EntryType to its effect on (available, held) as +1, -1 or 0, following our ledger design; register_customer, top_up and get_balance with the signatures from the tests.
- Validate amounts in one helper: the amount must be a Decimal (reject float and anything else), finite, greater than 0, with at most 2 decimal places. Validate before writing anything.
- get_balance must calculate both balances from the ledger entries using ENTRY_EFFECTS (sum per entry type in the database, then apply the effects), and return values rounded to 2 decimal places with ROUND_HALF_UP. Never store a balance.
- register_customer creates the customer and their wallet. A duplicate mobile number raises MobileNumberAlreadyRegistered and must leave the session usable, also if two requests race.
- The functions only flush, never commit.
- app/accounts/models.py: add CheckConstraint("amount > 0", name="amount_positive") to LedgerEntry.
- Write a new Alembic migration by hand (down_revision a3d2b43b0151) that adds the CHECK constraint in upgrade() and drops it in downgrade(), using the final name ck_ledger_entries_amount_positive.
- Do not change any test. All code must pass ruff, including UP and I rules.

**Output:** The full app/accounts/service.py, the change to models.py, the full migration file with the command to create it, then a short explanation of each part, then anything risky or unnecessary in your answer.

---

### P-AM1: AquaCo mock server

**Context pasted before the prompt:** none (new chat). The prompt already contains the contract.

**1. Context / Role:** You are a senior Python engineer working on a FastAPI project tested with pytest. The project is PayLink, a bill-payment backend in Egypt. It pays bills through billers (electricity, water, mobile). I am building a MOCK server for the biller AquaCo (water bills). AquaCo uses a SOAP-style XML protocol over HTTP, is slow (2 to 4 seconds), uses different field names and error codes from our other billers, and refuses payments above the bill amount. The mock exists so I can test my adapter later, so it must be able to fail on purpose.

**2. Task:** Work in two stages and keep them separate. Stage 1: write the pytest tests for the mock. Stage 2: write the mock server that makes those tests pass. Before the code, list the assumptions you made because the input is incomplete.

**3. Input:**
Contract. Requests and responses are XML (Content-Type: text/xml). Every route is under /v1.
- POST /v1/soap/GetBill
  request: `<GetBillRequest><AccountNo>987654</AccountNo></GetBillRequest>`
  response: `<GetBillResponse><AccountNo>987654</AccountNo><AmountDue>120.00</AmountDue><Currency>EGP</Currency></GetBillResponse>`
- POST /v1/soap/PayBill
  request: `<PayBillRequest><TxnRef>T1</TxnRef><AccountNo>987654</AccountNo><Amount>120.00</Amount></PayBillRequest>`
  success: `<PayBillResponse><TxnRef>T1</TxnRef><Result>OK</Result></PayBillResponse>`
  refusal: `<PayBillResponse><TxnRef>T1</TxnRef><Result>FAIL</Result><ErrCode>A201</ErrCode><ErrText>amount exceeds bill</ErrText></PayBillResponse>`
- POST /v1/soap/QueryTxn
  request: `<QueryTxnRequest><TxnRef>T1</TxnRef></QueryTxnRequest>`
  found: `<QueryTxnResponse><TxnRef>T1</TxnRef><Result>OK</Result></QueryTxnResponse>`
  missing: `<QueryTxnResponse><TxnRef>T1</TxnRef><Result>NOTFOUND</Result></QueryTxnResponse>`
- Admin helpers (JSON, not XML): POST /admin/mode body {"mode": "normal" | "slow" | "error" | "down"} and POST /admin/reset (clears stored payments, mode back to normal).

Behaviour:
- The known account is "987654" with AmountDue 120.00. Any other account returns an XML fault: `<Fault><FaultCode>A404</FaultCode><FaultText>account not found</FaultText></Fault>` with HTTP 200 (SOAP-style faults).
- PayBill with Amount greater than the bill amount (120.00) is refused with ErrCode A201 and ErrText "amount exceeds bill". Amount equal to or lower than the bill is accepted. A refused payment is not stored.
- Paying the same TxnRef twice returns the first stored result and never creates a second payment.
- normal mode: answers after a delay between MIN_DELAY and MAX_DELAY seconds, read from environment variables (defaults 2 and 4) so tests can set both to 0.
- slow mode: waits SLOW_SECONDS (default 12, environment variable, tests set 0.2).
- error mode: GetBill and PayBill return HTTP 500 with `<Fault><FaultCode>A500</FaultCode><FaultText>internal error</FaultText></Fault>`.
- down mode: every /v1 route returns HTTP 503.

**4. Constraints:**
- Money is ALWAYS handled as Decimal in Python and written with 2 decimals in the XML. Never float.
- Parse XML with the standard library (xml.etree.ElementTree). Do not add new dependencies. Return responses with media type text/xml.
- Files: mock_billers/aquaco/app.py (the FastAPI app) and tests/tests/mock_billers/test_aquaco_mock.py. Add mock_billers/aquaco/__init__.py. Do not add an __init__.py inside the tests folder.
- Tests use FastAPI TestClient, set the delay environment variables to 0 so they run fast, and cover: normal GetBill, unknown account fault, PayBill success, PayBill above the bill amount refused with A201, PayBill equal to the bill amount accepted, duplicate TxnRef stores one payment, QueryTxn found and missing, each of slow/error/down, normal-mode delay read from the environment (set to 0.2, check it is at least 0.2), and reset.
- In-memory state only. No database, no authentication, no extra endpoints or features.
- Do not add classes, layers or libraries that the list above does not need.

**5. Expected output:** In this order: (1) Assumptions (bullet list, at most 5). (2) The TEST file in one code block. (3) The APP file in one code block. (4) The single command to run the tests. Then a short table: Requirement | Test that covers it.

---

### P-AM2: AquaCo mock, input handling (follow-up)

**Context pasted before the prompt:** none. Sent in the same chat as P-AM1, after the first answer.

Do not rewrite everything. Change only input handling. If the request body is not valid XML, or a required field is missing, or Amount is not a valid decimal, return HTTP 200 with `<Fault><FaultCode>A400</FaultCode><FaultText>bad request</FaultText></Fault>` and store nothing. Add tests for: malformed XML, a missing AccountNo on GetBill, a missing Amount on PayBill, and a non-numeric Amount. Output only the changed parts of the test file and the app file.

---

### P-TM1: TopUpNet mock server

**Context pasted before the prompt:** none (new chat). The prompt already contains the contract.

**1. Context / Role:** You are a senior Python engineer working on a FastAPI project tested with pytest. The project is PayLink, a bill-payment backend in Egypt. I am building a MOCK server for the biller TopUpNet (mobile top-up, REST + JSON, asynchronous). TopUpNet first replies "accepted", then calls our callback URL minutes later with "success" or "failed", and sometimes calls the callback twice. The mock exists so I can test my adapter later, so it must be able to fail on purpose.

**2. Task:** Work in two stages and keep them separate. Stage 1: write the pytest tests for the mock. Stage 2: write the mock server that makes those tests pass. Before the code, list the assumptions you made because the input is incomplete.

**3. Input:**
Contract. All business routes are under /v1, JSON.
- POST /v1/topup body {"reference": "R1", "phone": "01012345678", "amount": "50.00", "callback_url": "http://host/callback"} -> 202 {"reference": "R1", "status": "ACCEPTED"}
- GET /v1/topup/{reference} -> 200 {"reference": "R1", "status": "ACCEPTED" | "SUCCESS" | "FAILED"} or 404 {"status": "NOT_FOUND"}
- Admin helpers:
  - POST /admin/mode body {"mode": "normal" | "error" | "down"}
  - POST /admin/outcome body {"outcome": "success" | "failed"} sets the final result for later top-ups (default success)
  - POST /admin/duplicate body {"enabled": true | false} when true, the callback is sent twice (default false)
  - POST /admin/flush sends the pending callbacks NOW (test helper, replaces the real delay of minutes)
  - POST /admin/reset clears everything and restores defaults

Behaviour:
- A valid top-up is stored with status ACCEPTED and a callback is queued. The reply never waits for the callback.
- The callback is an HTTP POST to the request's callback_url with JSON {"reference": "R1", "status": "success"} or {"reference": "R1", "status": "failed"}. When /admin/flush is called, each queued callback is sent, the stored status becomes SUCCESS or FAILED, and with duplicate enabled the same callback is sent a second time.
- Sending the callback must be done through one small function, send_callback(url, payload), so tests can replace it with a fake and record the calls. Do not make real network calls in tests.
- Paying the same reference twice returns the first stored result and queues no second callback.
- Amount must be a valid positive Decimal and phone must not be empty. Otherwise return 422 {"error_code": "T400", "message": "bad request"} and store nothing.
- error mode: POST /v1/topup returns 500 {"error_code": "T500", "message": "internal error"}. down mode: every /v1 route returns 503.

**4. Constraints:**
- Money is ALWAYS Decimal in Python and a string with 2 decimals in JSON. Never float.
- Files: mock_billers/topupnet/app.py and tests/tests/mock_billers/test_topupnet_mock.py. Add mock_billers/topupnet/__init__.py. Do not add an __init__.py inside the tests folder.
- Tests use FastAPI TestClient, replace send_callback with a recording fake (monkeypatch), and cover: accepted reply, status query ACCEPTED then SUCCESS after flush, outcome failed, one callback after flush, two identical callbacks with duplicate enabled, duplicate reference queues one callback, invalid amount and empty phone, error and down modes, unknown reference 404, reset.
- In-memory state only. Use the standard library plus the packages already in the project (fastapi, httpx). No new dependencies, no background threads or timers.
- No extra endpoints or features.

**5. Expected output:** In this order: (1) Assumptions (bullet list, at most 5). (2) The TEST file in one code block. (3) The APP file in one code block. (4) The single command to run the tests. Then a short table: Requirement | Test that covers it.

---

### P39: Wallet slice 2 tests (TDD, red step)

**Context:** Same chat as P34. Before the structured prompt I gave the context since the last slice (existing service functions, app/money.py, calculate_commission, the ledger CHECK amount > 0, the system wallet to be created by a data migration, ruff UP/I/FURB rules) and our team decisions for hold, idempotency by payment_reference, charge with fee income and commission (zero amounts write nothing), release, idempotent charge/release, InvalidHoldState and HoldNotFound, get_system_wallet, and no locking in this slice.

**Role:** You are a Python developer who practises test-driven development.

**Context:** The project context and team decisions are above. The new functions and exceptions do not exist yet; we write the tests first.

**Task:** Write pytest tests only, in a new file tests/tests/test_wallet_holds.py. Do not write the implementation.

**Constraints:** Import the new functions and exceptions from app.accounts.service; use Sara's example (top up 1000.00, hold 352.50 = bill 350.00 + fee 2.50, reference "PAY-1"); cover hold, insufficient funds, exact balance, same reference twice, reference conflict, invalid amount and unknown wallet, charge without and with an agent (fee 2.50: commission 1.00, fee income 1.50), charge with fee 0.00, charging and releasing twice, wrong-state errors, unknown references, and get_system_wallet; create agent wallets with Agent and Wallet(agent_id=...); compare the system wallet before and after instead of assuming it starts at 0; give the change to test_db_schema.py for the seeded system wallet; Decimal only, no specific ids.

**Output:** The full file tests/tests/test_wallet_holds.py, then the changes for test_db_schema.py, then a short list of assumptions.

---

### P40: Wallet slice 2 implementation (TDD, green step)

**Context:** Same chat as P35. I told it the tests were failing and that I had added three tests (replay of a hold of the whole balance, negative fee, unknown agent wallet) and replaced the last test in test_db_schema.py.

**Role:** You are a Python developer who practises test-driven development, using SQLAlchemy 2.0 and Alembic.

**Context:** The existing service functions and helpers, app/money.py, calculate_commission, the latest migration 7c1e4a9d2f58, and ruff UP, I and FURB rules.

**Task:** Write the code that makes all the new tests pass.

**Constraints:** Add InsufficientFunds, PaymentReferenceConflict, InvalidHoldState, HoldNotFound, get_system_wallet, hold, charge and release, keeping existing functions unchanged; hold checks in order: amount, wallet, existing reference (replay or conflict), funds, then writes, with a same-reference race decided by the unique constraint inside a savepoint; charge finds the hold, validates the fee (0 allowed), checks the agent wallet, handles CHARGED/RELEASED, then writes CHARGE, COMMISSION and FEE_INCOME = fee - commission, never an entry of 0; release mirrors it with HOLD_RELEASE; get_system_wallet with a clear error if missing; a hand-written data migration (down_revision 7c1e4a9d2f58) that inserts the system wallet and deletes it on downgrade; all writes only after all checks; flush only; do not change tests; ruff UP, I and FURB.

**Output:** The full new app/accounts/service.py, the full migration file with the command to create it, a short explanation of the order of checks in hold and charge, then anything risky or unnecessary.

---

### P41: Wallet slice 3 tests, hard case #4 (TDD, red step)

**Context:** Same chat as P36. Before the structured prompt I gave the current state of hold, charge and release (no locking), the db_engine and db_session fixtures, hard case #4 from the brief, our ruff rules, and the team decisions: lock the wallet row in hold and the hold row in charge/release with FOR NO KEY UPDATE, the commission wallet must belong to an agent, and a fee larger than the hold amount is invalid.

**Role:** You are a Python developer who practises test-driven development and knows PostgreSQL locking.

**Task:** Write pytest tests only. Do not change app code.

**Constraints:** A new tests/tests/test_wallet_concurrency.py: a customer with 1000.00 committed for real, two threads with their own Session from db_engine started together by a threading.Barrier, each holding 800.00 with a different reference and committing; exactly one succeeds, the other raises InsufficientFunds, available 200.00 and held 800.00, never negative; repeat so it fails reliably without locking; two parallel charges of one hold write one CHARGE entry. A conftest fixture yielding a session factory that cleans up every created row but keeps the system wallet; no shared Sessions; timeouts so a deadlock fails instead of hanging. Two db_session tests: a customer's wallet as agent_wallet_id raises WalletNotFound, a fee larger than the hold amount raises InvalidAmount, both writing nothing. Decimal only, no specific ids.

**Output:** The full test file, the conftest fixture, the two new tests, why the race test fails without locking, and the flakiness risks and how they were reduced.

---

### P42: Wallet slice 3 locking (TDD, green step)

**Context:** Same chat as P37. I told it the red results (both parallel holds succeeded, available -600.00; two CHARGE entries) and that I added a noqa for BLE001 with a reason.

**Role:** You are a Python developer who practises test-driven development and knows PostgreSQL locking.

**Task:** Change app/accounts/service.py so all tests pass, including the 13 new ones.

**Constraints:** hold locks the wallet row (FOR NO KEY UPDATE, WalletNotFound if missing) before the reference and funds checks; charge and release load the hold with the same lock before checking status; the agent wallet must belong to an agent; fee larger than the hold raises InvalidAmount; keep the order of checks and write nothing on failure; keep calling get_balance and get_system_wallet by name (the tests slow them down); explain FOR NO KEY UPDATE vs FOR UPDATE and whether deadlocks are possible; flush only; do not change tests; ruff UP, I, FURB, BLE.

**Output:** The full new service.py, the locking and deadlock explanation, then anything risky or unnecessary.

---

### P43: Coverage in CI

**Context:** Asked in a conversation with Claude, not as a structured prompt, so the request below is a summary. I gave the brief's requirements ("Coverage above 70% on domain logic, reported by the pipeline" in section 3 and "at least 70% line coverage on domain logic, measured in CI" in the NFR table), our current ci.yml, that database tests skip when TEST_DATABASE_URL is not set, and that the repo also contains the mock billers.

**Request (summarised):** How should we measure coverage, which code should count as domain logic, where should the 70% minimum be enforced (locally, in CI or both), and how can the pipeline report the result so a reviewer can see it without reading the log?

**Output asked for:** The CI step changes, the requirements.txt line, and the reasons for each choice.

---

### P44: Wallet slice 4 API tests (TDD, red step)

**Context:** Same chat as P42. Before the structured prompt I gave the context (app/main.py has only GET /health and no module has routes yet; get_db in app/db/session.py, whose settings need DATABASE_URL at import time, which CI sets but local test runs do not; the db_session and committed_session_factory fixtures; the existing wallet service functions and exceptions; service functions only flush; ruff UP, I, FURB and BLE) and the team decisions: only four public routes (POST /customers, POST /wallets/{wallet_id}/top-ups, GET /wallets/{wallet_id}/balance, GET /wallets/{wallet_id}/transactions) and no public route for hold, charge or release because only the payment flow may move money; money in JSON is always a string with 2 decimals and a JSON number is rejected with 422; InvalidAmount 422, WalletNotFound 404, MobileNumberAlreadyRegistered 409, 201 for create and 200 for read; the route commits once after the service call and rolls back on any error; the fields returned by register, top-up (entry and balance) and transactions; a new get_history newest first; routes in app/accounts/api.py as an APIRouter; no authentication yet.

**Role:** You are a Python developer who practises test-driven development with FastAPI and SQLAlchemy 2.0.

**Task:** Write the tests only. Do not write the router or get_history.

**Constraints:** In tests/conftest.py, make local runs work when DATABASE_URL is not set (from TEST_DATABASE_URL or a harmless placeholder, before the app is imported) and add a client fixture whose get_db is overridden to yield db_session, removing the override afterwards. A new tests/tests/test_wallet_api.py for: register 201 with BASIC and a wallet_id; duplicate mobile 409; top-up of "100.00" gives 201 with the entry and the balance as strings; two top-ups give "150.25"; a JSON number, "0.00", "-10.00" and "10.005" each give 422 and write nothing; 404 for an unknown wallet on top-up, balance and transactions; a new wallet has balance "0.00" / "0.00" and an empty history; transactions newest first with the expected fields; /openapi.json lists the four paths and no hold, charge or release path. Two get_history tests in test_wallet_service.py (newest first; WalletNotFound). Decimal when checking the database directly, no specific ids.

**Output:** The changes to tests/conftest.py, the full tests/tests/test_wallet_api.py, the new tests for test_wallet_service.py, then a short list of assumptions.

---

### P45: Wallet slice 4 API implementation (TDD, green step)

**Context:** Same chat as P44. I told it the tests were in the repo and failing (cannot import get_history), and that I had simplified conftest.py to import TestClient normally because httpx is already in requirements.txt.

**Role:** You are a Python developer who practises test-driven development with FastAPI (Pydantic v2) and SQLAlchemy 2.0.

**Task:** Write the code that makes all the tests pass.

**Constraints:** In service.py add only get_history(session, wallet_id) -> list[LedgerEntry], ordered by created_at DESC then id DESC, raising WalletNotFound, and keep everything else unchanged. A new app/accounts/api.py with an APIRouter (tags=["Accounts and Wallet"]) and Pydantic v2 models: request amounts are JSON strings only (a JSON number or an invalid decimal string gives 422), response amounts are strings with exactly 2 decimals. The four routes with 201 for the two POSTs and 200 for the two GETs, and no route for hold, charge or release. Map InvalidAmount 422, WalletNotFound 404, MobileNumberAlreadyRegistered 409 with a short detail message. Write routes commit once after the service call and roll back on any exception; read routes do not commit. Include the router in app/main.py and keep GET /health unchanged. Short summaries and descriptions for the /docs page. Do not change tests; ruff UP, I, FURB and BLE.

**Output:** The new get_history function, the full app/accounts/api.py, the full new app/main.py, then a short explanation of how a request flows through a route, then anything risky or unnecessary.

---

### P-EA1: ElectroCo adapter

**Context pasted before the prompt:** app/biller_integration/base.py (BillerOutcome, BillerQueryStatus, BillInquiry, PayResult, BillerError, BillerAdapter Protocol).

**1. Context / Role:** You are a senior Python engineer on a FastAPI modular monolith for a bill-payment backend (PayLink). The Biller Integration module has one adapter per biller. Adapters hide the biller's protocol and NEVER decide the payment state: they only report what the biller said.

**2. Task:** Work in two stages and keep them separate. Stage 1: write pytest tests for the ElectroCo adapter, running against the ElectroCo mock app in-process. Stage 2: write app/biller_integration/electroco.py so the tests pass. List your assumptions first. Do not change base.py.

**3. Input:**
- base.py is pasted above. Keep every name exactly as it is.
- ElectroCo mock (mock_billers/electroco/app.py, FastAPI), routes under /v1: POST /v1/inquiry {"meter_number"} -> {"meter_number","amount_due":"350.00","currency":"EGP"} or 404 {"error_code":"E404"}; POST /v1/pay {"reference","amount"} -> {"reference","status":"PAID"} or {"status":"REFUSED","error_code":"E100","message":"payment refused"}; GET /v1/payments/{reference} -> PAID or 404 {"status":"NOT_FOUND"}. Error mode gives 500, down mode 503, slow mode waits SLOW_SECONDS. Admin helpers: POST /admin/mode, POST /admin/reset.
- Mapping rules:
  - inquiry(service_code, inputs): send inputs["meter_number"]; return BillInquiry(amount=Decimal). Any HTTP error, 404, timeout or connection failure raises BillerError.
  - pay(biller_reference, amount): CONFIRMED when PAID; REFUSED with code and reason when REFUSED; TIMEOUT on a timeout or connection error; HTTP 500 or 503 also gives TIMEOUT. Send the amount as a string with 2 decimals.
  - query_status(biller_reference): CONFIRMED for PAID, NOT_FOUND for 404; timeout or 5xx raises BillerError.
  - handle_callback(payload): ElectroCo has no callbacks, so raise NotImplementedError.
- The timeout (10 seconds) and base URL come from configuration (environment variables ELECTROCO_BASE_URL and BILLER_TIMEOUT_SECONDS), not hard-coded.

**4. Constraints:**
- Money is Decimal, never float. Parse amounts from strings.
- Use httpx. The adapter takes an httpx.Client as a constructor argument. In tests, wire the client to the mock app with a transport that calls the FastAPI app in-process (no real network). For the timeout test use a 0.2 s client timeout and the mock's SLOW_SECONDS=1.
- Files: app/biller_integration/electroco.py and tests/tests/biller_integration/test_electroco_adapter.py. No __init__.py inside tests.
- No payment-state names (Unknown, Failed...) in biller_integration. No database code. No extra classes or methods.

**5. Expected output:** (1) Assumptions (max 5). (2) The TEST file. (3) electroco.py. (4) The command to run the tests. Then a table: Requirement | Test that covers it.

---

### P-AA1: AquaCo adapter

**Context pasted before the prompt:** base.py, electroco.py (the finished ElectroCo adapter) and its test file, as the pattern to follow.

**1. Context / Role:** You are a senior Python engineer on the PayLink bill-payment backend. The ElectroCo adapter above is the pattern. I now need the AquaCo adapter. Adapters hide the biller's protocol and NEVER decide the payment state.

**2. Task:** Stage 1: write pytest tests for the AquaCo adapter against the AquaCo mock app in-process. Stage 2: write app/biller_integration/aquaco.py so they pass. List assumptions first. Do not change base.py or electroco.py.

**3. Input:**
AquaCo mock (mock_billers/aquaco/app.py), XML over HTTP, routes under /v1/soap:
- POST GetBill `<GetBillRequest><AccountNo/></GetBillRequest>` -> `<GetBillResponse><AccountNo/><AmountDue>120.00</AmountDue><Currency/></GetBillResponse>`
- POST PayBill `<PayBillRequest><TxnRef/><AccountNo/><Amount/></PayBillRequest>` -> `<PayBillResponse><TxnRef/><Result>OK</Result></PayBillResponse>`, or Result FAIL with ErrCode and ErrText (A201 "amount exceeds bill")
- POST QueryTxn `<QueryTxnRequest><TxnRef/></QueryTxnRequest>` -> Result OK or NOTFOUND
- Faults come back as HTTP 200 `<Fault><FaultCode/><FaultText/></Fault>` (A404 account not found, A400 bad request). Error mode gives HTTP 500 with a Fault A500, down mode 503. Normal responses take 2 to 4 s (MIN_DELAY and MAX_DELAY environment variables, tests set 0), slow mode waits SLOW_SECONDS.

Mapping rules:
- inquiry(service_code, inputs): send inputs["account_number"]; return BillInquiry(amount). Any Fault, HTTP error, timeout, connection failure or unusable XML raises BillerError.
- pay(biller_reference, amount): CONFIRMED when Result is OK; REFUSED with ErrCode and ErrText when Result is FAIL; a Fault (A404, A400) is also REFUSED with FaultCode and FaultText (the biller clearly did not take the payment); timeout, connection error, HTTP 5xx or unreadable XML gives TIMEOUT. Send the amount with 2 decimals.
- query_status(biller_reference): CONFIRMED for OK, NOT_FOUND for NOTFOUND; Fault, timeout, 5xx or unusable XML raises BillerError.
- handle_callback: raise NotImplementedError.
- Timeout 10 s and base URL from AQUACO_BASE_URL and BILLER_TIMEOUT_SECONDS, plus an aquaco_client() function like electroco_client().

**4. Constraints:**
- Decimal only, never float. Parse XML with xml.etree.ElementTree, no new dependencies.
- Same test approach as the ElectroCo tests (reuse the in-process transport idea and MockTransport stubs).
- Files: app/biller_integration/aquaco.py and tests/tests/biller_integration/test_aquaco_adapter.py. No __init__.py in tests.
- No payment-state names, no database code, no extra classes.

**5. Expected output:** (1) Assumptions (max 5). (2) The TEST file. (3) aquaco.py. (4) The run command. Then a table: Requirement | Test that covers it.

---

### P48: Pinned dependencies for reproducible builds

**Context:** Asked in a conversation with Claude, not as a structured prompt, so the request below is a summary. I gave the Docker build log where pip backtracked to old packages (pydantic-settings 0.2.5 and PyYAML 5.4.1, which failed to build) on a slow network, our unpinned requirements.txt, the Dockerfile, and the brief's requirement that a stranger can run the system with two commands.

**Request (summarised):** Why did the build pick such old packages, and how can we make local, CI and Docker builds install the same versions every time?

**Output asked for:** The changed requirements.txt and Dockerfile line, with the reason for each change.

---

### P49: Restore CI checks and add the deploy job

**Context:** Asked in a conversation with Claude, not as a structured prompt, so the request below is a summary. I gave the current ci.yml, docker-compose.yml and Dockerfile from main, and the brief's requirements: a GitHub Actions workflow that "builds, lints, tests, reports coverage, builds the images", "on main it deploys the full stack locally (self-hosted runner)" with a health check, and coverage above 70% on domain logic.

**Request (summarised):** Write the deploy job for the self-hosted runner on my Windows laptop. When the current ci.yml turned out to be missing lint and coverage, I also asked how to restore them without losing my teammate's changes.

**Output asked for:** The full ci.yml, with the reason for each step.


---

### P50: Hard-case tracker

**Context:** Asked in a conversation with Claude, not as a structured prompt, so the request below is a summary. I gave section 2.7 of the brief (the 8 hard cases), the list of test files from our latest test run, and who owns which module.

**Request (summarised):** Make a tracker that shows, for each hard case, which automated test covers it, who owns it and its status, without claiming tests that do not exist.

**Output asked for:** A Markdown table for docs/hard-cases.md with a status legend.

---

### P51: README with two-command run and rollback

**Context:** Asked in a conversation with Claude, not as a structured prompt, so the request below is a summary. I gave the current README, docker-compose.yml, the Dockerfile, the CI workflow, and the brief's requirements: "The README lets a stranger run the system with two commands" and rollback steps.

**Request (summarised):** Rewrite the README so a stranger can run PayLink with two commands, and document how to run the tests, what the pipeline does, and how to roll back the app and the database.

**Output asked for:** The full README.md.

---

### P52: Deployment comparison

**Context:** Asked in a conversation with Claude, not as a structured prompt, so the request below is a summary. I gave the brief's requirement to compare a local deployment with two clouds on cost, scaling and risk, and our stack (one FastAPI container and PostgreSQL 16).

**Request (summarised):** Compare our local deployment with two cloud options that fit a small container and a managed PostgreSQL, using current prices, and recommend one.

**Output asked for:** A comparison table for docs/deployment-comparison.md with a decision and sources.

---

### P-TA1: TopUpNet adapter

**Context pasted before the prompt:** base.py, aquaco.py (the finished AquaCo adapter) and its test file, as the pattern to follow.

**1. Context / Role:** You are a senior Python engineer on the PayLink bill-payment backend. I now need the TopUpNet adapter (mobile top-up, REST + JSON, asynchronous). Adapters hide the biller's protocol and NEVER decide the payment state.

**2. Task:** Stage 1: write pytest tests for the TopUpNet adapter against the TopUpNet mock app in-process. Stage 2: write app/biller_integration/topupnet.py so they pass. List assumptions first. Do not change base.py or other adapters.

**3. Input:**
TopUpNet mock (mock_billers/topupnet/app.py), routes under /v1:
- POST /v1/topup {"reference","phone","amount","callback_url"} -> 202 {"reference","status":"ACCEPTED"}; 422 T400 for bad input; 500 T500 in error mode; 503 in down mode.
- GET /v1/topup/{reference} -> 200 {"reference","status":"ACCEPTED"|"SUCCESS"|"FAILED"} or 404 {"status":"NOT_FOUND"}.
- Admin helpers: /admin/mode, /admin/outcome, /admin/duplicate, /admin/flush, /admin/reset. The mock sends the callback JSON {"reference","status":"success"|"failed"}.

Mapping rules:
- inquiry(service_code, inputs): TopUpNet has no live inquiry. Validate inputs["phone"] (non-empty) and inputs["amount"] (a string, finite Decimal > 0), remember the phone, return BillInquiry(amount). Invalid input raises BillerError. No HTTP call.
- pay(biller_reference, amount): needs the remembered phone (else BillerError, nothing sent). POST /v1/topup with the amount as a string with 2 decimals and callback_url from the TOPUPNET_CALLBACK_URL environment variable. 202 ACCEPTED gives ACCEPTED_PENDING (never CONFIRMED). 422 gives REFUSED with error_code and message. Timeout, connection error, 5xx or unusable body gives TIMEOUT.
- query_status(biller_reference): SUCCESS gives CONFIRMED, FAILED gives REFUSED, 404 gives NOT_FOUND. ACCEPTED (still pending), timeout, 5xx or unusable body raises BillerError.
- handle_callback(payload): {"reference","status":"success"|"failed"} returns (reference, CONFIRMED or REFUSED). Anything else raises BillerError. It makes no HTTP call and keeps no state, so duplicates are handled by the caller.
- Config: TOPUPNET_BASE_URL, BILLER_TIMEOUT_SECONDS (default 10), TOPUPNET_CALLBACK_URL, plus a topupnet_client() function like aquaco_client().

**4. Constraints:**
- Decimal only, never float. Same test approach as the AquaCo tests (in-process transport and MockTransport stubs). Tests use the mock's /admin/flush with a fake send_callback so no real network is used.
- Files: app/biller_integration/topupnet.py and tests/tests/biller_integration/test_topupnet_adapter.py. No __init__.py in tests.
- No payment-state names, no database code, no extra classes.

**5. Expected output:** (1) Assumptions (max 5). (2) The TEST file. (3) topupnet.py. (4) The run command. Then a table: Requirement | Test that covers it.

---

### P-BF1: Biller Integration Factory

**Context pasted before the prompt:** base.py, electroco.py, aquaco.py and topupnet.py.

**1. Context / Role:**
You are a senior Python engineer on the PayLink bill-payment backend. I need the Factory for the Biller Integration module. Payment Processing must get an adapter by biller code without knowing any biller class.

**2. Task:**
Stage 1: write pytest tests. Stage 2: write app/biller_integration/factory.py. List assumptions first. Do not change base.py or the adapters.

**3. Input:**
- Billers are registered by code: "electroco", "aquaco", "topupnet". Each has a builder function (electroco_client + ElectroCoAdapter, and so on).
- get_adapter(biller_code) returns a NEW adapter instance on every call, because AquaCo and TopUpNet remember the account or phone from inquiry, so instances must not be shared between payments.
- An unknown or disabled code raises BillerError.
- The set of enabled billers comes from configuration (environment variable ENABLED_BILLERS, comma-separated, default all three), not from code.
- Hard case 8: adding a new biller must touch only a new adapter file plus one registry entry and configuration. Prove it with a test that registers a dummy biller (a fake adapter class) through a register_biller(code, builder) function without editing the factory module's existing code.

**4. Constraints:**
- No payment-state names, no database code, no extra classes. Use a plain dict registry and functions.
- Tests set the environment variables with monkeypatch and never build real HTTP clients (builders are replaced by fakes).
- Files: app/biller_integration/factory.py and tests/tests/biller_integration/test_factory.py. No __init__.py in tests.

**5. Expected Output:**
(1) Assumptions (max 5). (2) The TEST file. (3) factory.py. (4) The run command. Then a table: Requirement | Test that covers it.

---

### P55: Payment process BillerAdapter integration fix

**Context:** Payment processing flow in `app/payments/` and event-driven broker handling (`InMemoryBroker` in `app/broker/`).

**Task:** Ensure the payment process invokes `BillerAdapter`, maps outcomes (`CONFIRMED`, `REFUSED`, `ACCEPTED_PENDING`, `TIMEOUT`) accurately to payment states, and preserves idempotent event handling.

**Outcome:** Manually reviewed and updated the integration after catching that the earlier AI-generated flow did not invoke `BillerAdapter` directly.

---

### P56: Architecture patterns-to-folders mapping

**Context:** PayLink Phase 2 architecture deliverables for Member C (`docs/patterns/patterns-to-folders.md`).

**Task:** Write a concise mapping document linking every implemented design pattern (`State`, `Chain of Responsibility`, `Pub-Sub`, `Adapter`) to its codebase folders/files and summarize the end-to-end payment execution flow.

**Outcome:** Added and committed `docs/patterns/patterns-to-folders.md` to `main`.

---

### P57: Payments and fraud chain verification

**Context:** Pre-submission code review for `app/payments/` and `app/fraud/`.

**Task:** Verify `CONFIRMED`, `REFUSED`, `ACCEPTED_PENDING`, and `TIMEOUT` handling plus idempotency in `app/payments/`, and confirm handler order, short-circuiting, and failure events in `app/fraud/`.

**Outcome:** Verified logic against architecture constraints prior to finalization.

---

### P58: Broker module unit tests (0% coverage fix)

**Context:** Teammate review flagged that `app/broker/` had 0% test coverage in the CI report.

**Task:** Write pytest unit tests in `tests/tests/test_broker.py` covering `InMemoryBroker` (`subscribe`, `publish`, unknown topics) and idempotency in `NotificationService` and `ReconciliationService`.

**Outcome:** Drafted the test suite to raise `app/broker/` coverage.

---

### P59: Prompt log finalization, PR #56, and hard-case coordination

**Context:** Closing out Member C documentation on GitHub (`docs/prompt-log.md` and Pull Request #56) and addressing teammate review gaps.

**Task:** Audit the prompt log, fill out the PR template, verify CI status, and coordinate with Youssef and Amr on remaining end-to-end hard cases (`#2`, `#3`, `#5`, `#6`, `#7`, `#8`).

**Outcome:** Updated `docs/prompt-log.md` via PR #56 with green CI and documented remaining shared E2E follow-ups.

---

### P60: 20-minute architecture defense preparation

**Context:** Final Member C readiness for the PayLink architecture defense.

**Task:** Summarize concise defense talking points and trade-offs for ADRs 0001–0003, `InMemoryBroker`, `ReconciliationService`, and `NotificationService`.

**Outcome:** Prepared defense notes covering design rationale, failure modes, and idempotency guarantees.

---

### P61: Update GitHub Actions to Node 24

**Context:** Asked in a conversation with Claude, not as a structured prompt, so the request below is a summary. I gave the warning from our CI runs ("Node.js 20 is deprecated … actions/checkout@v4, actions/setup-python@v5") and our ci.yml.

**Request (summarised):** Is this warning a problem, and what is the smallest change that fixes it without breaking the self-hosted runner?

**Output asked for:** The exact lines to change in ci.yml.

---

### P62: Commit the ruff configuration

**Context:** Asked in a conversation with Claude, not as a structured prompt, so the request below is a summary. I gave a copy of main, our ci.yml (which runs `ruff check .`) and the rule sets we use locally.

**Request (summarised):** Make CI use the same lint rules as our local runs, without breaking the build on deadline day.

**Output asked for:** A ruff.toml file, with the reason for each setting.

---

### P63: My report sections

**Context:** Asked in a conversation with Claude, not as a structured prompt, so the request below is a summary. I gave the brief's report requirements (pipeline description, test and coverage results, pattern catalogue, lessons about AI with numbers from the prompt log), our prompt log, the deployment comparison and my evidence screenshots.

**Request (summarised):** Draft the report sections for my role and modules, with the screenshots placed as figures.

**Output asked for:** One document with my sections, ready to export into the team report.

---

### P-EV1: ElectroCo API v2 change

**Context pasted before the prompt:** base.py, electroco.py, test_electroco_adapter.py and mock_billers/electroco/app.py.

**1. Context / Role:** You are a senior Python engineer on the PayLink bill-payment backend. ElectroCo announces API v2. The architecture must absorb it by changing ONLY the ElectroCo integration (electroco.py, its tests, the ElectroCo mock). base.py, the factory, the other adapters and Payment Processing must not change.

**2. Task:** Stage 1: update the mock with /v2 routes next to the untouched /v1 routes, and update the adapter tests for v2. Stage 2: update electroco.py to talk v2 so the tests pass. List assumptions first.

**3. Input:**
v2 contract (JSON, under /v2):
- POST /v2/inquiry {"meterNumber"} -> {"meterNumber","amountDuePiasters":35000,"currencyCode":"EGP"} (35000 piasters = 350.00 EGP)
- POST /v2/pay {"paymentReference","amountPiasters":35000} -> {"paymentReference","state":"PAID"} or {"state":"REFUSED","errorCode":"E100","errorMessage":"payment refused"}
- GET /v2/payments/{reference} -> {"paymentReference","state":"PAID"} or 404 {"state":"NOT_FOUND"}
- Amounts are INTEGER piasters (100 piasters = 1 EGP).
- Every request must be signed: header X-Signature = hex HMAC-SHA256 of the raw request body (for GET, of the request path) with the secret from ELECTROCO_SECRET. A missing or wrong signature returns 401.
- Same modes as v1 (normal, slow, error, down, refuse) and the same /admin helpers.
- The adapter keeps the same class, constructor and BillerAdapter behaviour and mapping rules as today. Only wire format, units and signing change. It still returns Decimal EGP.

**4. Constraints:**
- Convert EGP and piasters with Decimal only, exactly (no float). Reject an amount that is not a whole number of piasters with BillerError.
- hmac and hashlib from the standard library only. The secret comes from configuration, never hard-coded.
- v1 routes and tests of the mock stay as they are. Only these files change: mock_billers/electroco/app.py, app/biller_integration/electroco.py, tests/tests/mock_billers/test_electroco_mock.py (v2 additions) and tests/tests/biller_integration/test_electroco_adapter.py.
- No new classes beyond what v2 needs.

**5. Expected output:** (1) Assumptions (max 5). (2) The changed or added TEST parts. (3) The full changed app files. (4) The run command. Then a table: Requirement | Test that covers it.

---

### P-PN1: Adapter and Factory pattern notes

**Context pasted before the prompt:** the Strategy pattern note written by Amr (`docs/patterns/strategy.md`), as the structure to follow.

**1. Context / Role:** You are a senior engineer helping a student write design-pattern notes for the PayLink year-work project. The brief asks, for each pattern: the problem, the code before, the AI refactoring prompt and answer, my critique of the answer (what was wrong, unnecessary or risky), the final code, and a table mapping the pattern to folders. My module is Biller Integration (`app/biller_integration/`): the Adapter pattern (`base.py`, `electroco.py`, `aquaco.py`, `topupnet.py`) and the Factory pattern (`factory.py`).

**2. Task:** Write one Markdown file per pattern, `adapter.md` and `factory.md`, as text I can paste into GitHub. Use exactly the same sections as the pasted Strategy note.

**3. Input:** The Strategy note is pasted above. My work so far: three adapters written test-first against mock billers, a factory with `get_adapter` and `register_biller`, and the ElectroCo v2 change that touched only four files.

**4. Constraints:**
- Do not invent prompts, verdicts, commit hashes or test numbers. Anything you cannot know stays as a [bracket] I will fill in.
- No float for money in any code shown. Keep code excerpts short.
- Do not claim the payment route already uses the adapters unless I say so.

**5. Expected output:** Two Markdown blocks, one per file, each with the eight sections of the Strategy note. After them, a short list of what I must fill in.

---

### P-PN2: Adapter and Factory pattern notes, fill the brackets

**Context pasted before the prompt:** none new in the chat. Sent after P-PN1, with my real material pasted: `factory.py`, the top of `aquaco.py` and `topupnet.py`, my prompt-log entries for the adapters and the factory, and `git log --oneline --reverse` for `app/biller_integration`.

Fill the brackets in both notes using only the code, prompt-log entries and git history I pasted. Keep a [bracket] for anything those do not show. Put the notes in `docs/patterns/` next to the other pattern notes. Write the critique tables from my real verdicts, and add problems you can see in my code, such as resources that are never closed or adapters that keep state between calls.


---

### P67: Hard-case tracker update

**Context:** Asked in a conversation with Claude, not as a structured prompt, so the request below is a summary. I gave section 2.7 of the brief and copies of main before and after the team's hard-case tests were merged.

**Request (summarised):** Check each hard case against the exact outcome in the brief and the tests and code on main, and give the honest status for each.

**Output asked for:** The updated tracker table.