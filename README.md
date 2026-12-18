# PayLink

Bill-payment and wallet backend (FastAPI, PostgreSQL, SQLAlchemy, Alembic), built for the
CS325/CS352 year work project.

## Run it (two commands)

You need **Git** and **Docker Desktop** (running).

```
git clone https://github.com/AhmedRadwan709/paylink.git
docker compose -f paylink/docker-compose.yml up --build
```

The first start takes a few minutes. The API container applies all database migrations
(`alembic upgrade head`) before it starts.

| Open | What you get |
|---|---|
| http://localhost:8000/health | `{"status": "healthy", "service": "paylink"}` |
| http://localhost:8000/docs | Interactive API documentation (OpenAPI / Swagger) |

Stop with `Ctrl+C`. To also delete the database data: `docker compose -f paylink/docker-compose.yml down -v`.

**Port already in use?** If you see `Bind for 0.0.0.0:5432 failed: port is already allocated`
(or 8000), another PostgreSQL or PayLink copy is running. Stop it (`docker compose down` in its
folder, or stop the local PostgreSQL service) and run the command again.

### Try the wallet API in /docs
1. `POST /customers` with `{"name": "Sara Ahmed", "mobile_number": "01012345678"}` → note the `wallet_id`
2. `POST /wallets/{wallet_id}/top-ups` with `{"amount": "1000.00", "reference": "TOPUP-1"}`
3. `GET /wallets/{wallet_id}/balance` → `{"available": "1000.00", "held": "0.00"}`

Money is always sent as a JSON **string** with at most 2 decimals. A JSON number is rejected with 422.

## Run the tests (developers)

Needs Python 3.11 and the database container. Run these inside the `paylink` folder.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt

docker compose up -d db
docker compose exec db psql -U paylink_user -d paylink_db -c "CREATE DATABASE paylink_test;"

$env:TEST_DATABASE_URL = "postgresql+psycopg2://paylink_user:paylink_password@localhost:5432/paylink_test"
python -m ruff check .
python -m pytest -rs --cov=app
```

On Linux or macOS, activate with `source .venv/bin/activate` and set the variable with
`export TEST_DATABASE_URL=...`. The `CREATE DATABASE` command is needed only once.

Without `TEST_DATABASE_URL`, database tests are **skipped** locally. In CI they can never be skipped.
The test database name must end in `_test`; the tests refuse to run against any other database.

## Biller integration

Every biller sits behind one contract, `BillerAdapter` in `app/biller_integration/base.py`
(`inquiry`, `pay`, `query_status`, `handle_callback`). Payment Processing only knows this
contract, so a new biller or a new biller API version touches only `app/biller_integration`
and configuration, never `base.py`, the factory or Payment Processing.

| Biller | Style | Notes |
|---|---|---|
| ElectroCo | JSON over HTTP, v2 | Integer piasters, HMAC-signed requests, no callbacks |
| AquaCo | XML over HTTP | Slow responses, refusals |
| TopUpNet | Asynchronous | Callbacks, duplicate callbacks handled |

### ElectroCo v2
- The adapter keeps the same class and behaviour. Only the wire format changed.
- Amounts: the adapter returns `Decimal` EGP. On the wire they are integer piasters
  (100 piasters = 1 EGP). An amount that is not a whole number of piasters raises `BillerError`.
- Signing: every request carries `X-Signature`, the hex HMAC-SHA256 of the raw body
  (for GET, of the request path). A missing or wrong signature gets a 401 from the biller.
- A timeout on `pay` is reported as `TIMEOUT` (outcome unknown), never as a failure.

| Variable | Meaning |
|---|---|
| `ELECTROCO_BASE_URL` | Host of ElectroCo, without `/v2` (the adapter adds the path) |
| `ELECTROCO_SECRET` | HMAC signing secret issued by ElectroCo. Never commit it. |
| `BILLER_TIMEOUT_SECONDS` | HTTP timeout, default `10` |

### Run a mock biller by hand
```powershell
$env:ELECTROCO_SECRET = "dev-secret"
python -m uvicorn mock_billers.electroco.app:app --port 8001
```
Switch behaviour with `POST /admin/mode` and a body such as `{"mode": "refuse"}`.
Modes: `normal`, `slow`, `error`, `down`, `refuse`. `POST /admin/reset` clears everything.
`SLOW_SECONDS` sets the delay used by `slow` mode.

### Run the biller tests
```powershell
python -m pytest tests/tests/biller_integration tests/tests/mock_billers -v
```

## CI/CD

GitHub Actions (`.github/workflows/ci.yml`) runs on every pull request and every push to `main`:

1. **Lint:** `ruff check .`
2. **Test:** pytest against a PostgreSQL 16 service container, with a **70% coverage minimum**;
   the coverage table is shown on the run's Summary page
3. **Build:** `docker compose build`
4. **Deploy (only on `main`):** on the team's self-hosted runner, `docker compose up -d --build --wait`,
   then a health check on `/health`. A failed health check turns the run red.

Pull requests need a teammate's review before merge, and `main` deploys only after all checks pass.

## Rollback

### App: go back to the previous version
1. On GitHub, open the merged pull request that caused the problem and click **Revert**.
2. Merge the revert pull request. The pipeline tests it and redeploys the previous version.

Emergency (pipeline unavailable), on the runner machine:
```
git log --oneline -5                 # find the last good commit
git checkout <last-good-commit>
docker compose up -d --build
```

### Database: undo the last migration
Do this **before** reverting the code, while the current version (which still has the migration
file) is running:
```
docker compose exec db pg_dump -U paylink_user paylink_db > backup.sql   # back up first
docker compose exec api alembic downgrade -1
docker compose exec api alembic current                                  # check the version
```
Some downgrades refuse to run on purpose. For example, the system-wallet migration cannot be
undone once ledger entries exist, because financial records must never be deleted. Restore from
the backup instead.

## Project layout

| Folder | Contents |
|---|---|
| `app/accounts` | Customers, wallets, ledger, holds, and the wallet HTTP API |
| `app/fees` | Fee rules (Strategy pattern), promotions, commissions |
| `app/payments` | Payment processing (State pattern) |
| `app/fraud` | Fraud checks (Chain of Responsibility) |
| `app/biller_integration` | Adapter contract (`base.py`), biller catalog, factory, and the ElectroCo, AquaCo and TopUpNet adapters |
| `app/broker` | Event bus, notifications, reconciliation |
| `mock_billers/` | Mock ElectroCo (v1 and v2), AquaCo and TopUpNet servers for testing |
| `migrations/` | Alembic database migrations |
| `docs/` | Requirements, ADRs, design patterns, hard-case tracker, deployment comparison, prompt log |
