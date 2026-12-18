# Pattern: Adapter (biller integration)

**Author:** Youssef · **Module:** Biller Integration · **Folder:** `app/biller_integration/` · **Tests:** `tests/tests/biller_integration/test_electroco_adapter.py`, `test_aquaco_adapter.py`, `test_topupnet_adapter.py` and the mock tests in `tests/tests/mock_billers/`

## 1. The problem

PayLink pays bills through three billers that speak three different protocols (brief, section 2.4):
ElectroCo uses fast REST/JSON, AquaCo uses SOAP-style XML and is slow (2 to 4 seconds) with its own field names and error codes, and TopUpNet answers "accepted" first and calls back minutes later.

If Payment Processing handled each protocol itself, every new biller, or a new API version of one biller, would mean **opening and editing the payment code**.
This breaks hard case 8: a new biller must add only an integration and configuration, and the existing modules must stay unchanged.

## 2. The code before

There was no earlier version to refactor: the contract came first. The "before" is what the payment code would have had to do without it, for each biller:

```python
# Payment code knowing ElectroCo's JSON and AquaCo's XML directly (the design we avoided)
if biller == "electroco":
    response = client.post("/v1/pay", json={"reference": ref, "amount": f"{amount:.2f}"})
    paid = response.json()["status"] == "PAID"
elif biller == "aquaco":
    response = client.post("/v1/soap/PayBill", content=build_paybill_xml(ref, account, amount))
    paid = parse_xml(response).find("Result").text == "OK"
```

Each adapter was written test-first: the failing tests were committed before the code (see section 8).

## 3. The AI refactoring prompt

Tool: Claude (sonnet5.5). Full prompts in the prompt log: entry 46 (P-EA1, ElectroCo), entry 47 (P-AA1, AquaCo) and entry 53 (P-TA1, TopUpNet).

> You are a senior Python engineer on a FastAPI modular monolith for a bill-payment backend (PayLink). The Biller Integration module has one adapter per biller. Adapters hide the biller's protocol and NEVER decide the payment state: they only report what the biller said.
> Constraints: Decimal never float; `httpx.Client` passed to the constructor; base URL and timeout from environment variables; no payment-state names, no database code, no extra classes; do not change `base.py`. Stage 1: tests. Stage 2: the adapter.

(The AquaCo and TopUpNet prompts reused the finished previous adapter and its tests as the pattern to follow.)

## 4. The AI's answer (summary)

- **ElectroCo:** tests first (in-process transport and stub transports), then `ElectroCoAdapter`: PAID gives `CONFIRMED`, REFUSED carries code and reason, timeouts and 5xx give `TIMEOUT`, a failed inquiry raises `BillerError`.
- **AquaCo:** XML requests with `xml.etree.ElementTree`; error A201 and Faults on HTTP 200 give `REFUSED`; timeouts, 5xx and unreadable XML give `TIMEOUT`. `PayBill` needs an account number that `pay()` does not receive, so the AI remembered the account from the last inquiry.
- **TopUpNet:** no live inquiry (validation only); `pay` returns `ACCEPTED_PENDING`, never `CONFIRMED`; `handle_callback` maps "success" and "failed" and keeps no state; `query_status` maps SUCCESS, FAILED and 404.

## 5. My critique

**What I checked:**
- Adapters only report what the biller said. No payment-state names (Unknown, Failed) appear anywhere in `app/biller_integration/`.
- Money is `Decimal` everywhere; no float was introduced.
- A timeout on `pay` is `TIMEOUT` (outcome unknown), never a failure, so Payment Processing can move the payment to Unknown and keep the money held (hard case 2).
- Configuration (base URL, timeout, secret) comes from environment variables, nothing is hard-coded.
- In every case the tests failed first (module not found), then passed unchanged. The CI run shows 100% coverage for `aquaco.py`, `topupnet.py` and `base.py`.

**Judging the AI's answers:**

| AI's point | My verdict | Reason |
|---|---|---|
| ElectroCo: tests first, then adapter with the mapping above | Accepted | 33 tests failed first, then all passed unchanged; mapping matches the contract |
| AquaCo: remember the account from the last inquiry because

## 6. The final code

The contract is the only thing Payment Processing may depend on (`app/biller_integration/base.py`):

```python
class BillerAdapter(Protocol):
    def inquiry(self, service_code: str, inputs: dict[str, object]) -> BillInquiry: ...
    def pay(self, biller_reference: str, amount: Decimal) -> PayResult: ...
    def query_status(self, biller_reference: str) -> BillerQueryStatus: ...
    def handle_callback(self, payload: dict[str, object]) -> tuple[str, BillerOutcome]: ...
```

Each adapter hides one protocol and reports only what the biller said. Example: the ElectroCo adapter after the v2 change keeps returning `Decimal` EGP although the wire format is integer piasters (`app/biller_integration/electroco.py`):

```python
def _egp_to_piasters(amount: Decimal) -> int:
    if not amount.is_finite():
        raise BillerError("amount must be a finite number")
    numerator, denominator = amount.as_integer_ratio()
    piasters, remainder = divmod(numerator * 100, denominator)
    if remainder:
        raise BillerError("amount is not a whole number of piasters")
    return piasters
```

Full files: `app/biller_integration/base.py`, `electroco.py`, `aquaco.py`, `topupnet.py`.
