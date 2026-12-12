# Pattern: Strategy (fee calculation)

**Author:** Amr Khaled · **Module:** Fees and Commissions · **Folder:** `app/fees/` · **Tests:** `tests/tests/test_fees.py`

## 1. The problem

PayLink charges a different service fee per service type (section 2.6):
electricity and water have a fixed fee, mobile top-up a percentage with a minimum, and internet a tiered fee.
The first, simplest version put all rules in one function with an if/elif chain.

Every new fee rule (for example a new biller with its own fee) meant **opening and editing that function**.
The function grows with every rule, and a change to one rule risks breaking the others.
This breaks the Open/Closed principle: the code should be open for extension but closed for modification.

## 2. The code before

```python
def calculate_fee(service_type: str, amount: Decimal) -> Decimal:
    """Return the service fee for a bill payment, rounded to 2 decimals."""
    if service_type in ("electricity", "water"):
        fee = ELECTRICITY_WATER_FEE
    elif service_type == "mobile_topup":
        fee = max(amount * MOBILE_TOPUP_RATE, MOBILE_TOPUP_MIN_FEE)
    elif service_type == "internet":
        if amount <= INTERNET_THRESHOLD:
            fee = INTERNET_LOW_FEE
        else:
            fee = INTERNET_HIGH_FEE
    else:
        raise ValueError(f"Unknown service type: {service_type!r}")
    return _to_cents(fee)
```

This version was written test-first (commits `test:` then `feat:`) and passed all 33 tests.

## 3. The AI refactoring prompt

Tool: Claude (Opus). Full prompt in the prompt log, entry 27.

> Refactor the fee calculation into the Strategy pattern, so that a new fee rule can be added by writing a new class and registering it, without editing existing code.
> Constraints: do not change the tests or the public functions; one small strategy class per rule with a common base and a `calculate(amount)` method; a simple mapping from service type to strategy; unknown service type still raises ValueError; Decimal and ROUND_HALF_UP, rounding in one place only, never float; business numbers in named constants; no promotion rule yet; no factories, decorator registries or extra layers; must pass ruff.

## 4. The AI's answer (summary)

- A `FeeStrategy` abstract base class with one method, `calculate(amount)`, returning the raw (unrounded) fee.
- Three strategies: `FixedFee`, `PercentageFeeWithMinimum`, `TieredFee`. Each receives its numbers from the named constants.
- A `FEE_STRATEGIES` dictionary mapping each service type to its strategy; electricity and water share one rule.
- `calculate_fee` looks up the strategy, raises ValueError if there is none, and rounds once with `_to_cents`.
- The AI also listed six risks of its own answer.

## 5. My critique

**What I checked:**
- The public functions keep the same names, parameters and results, so the tests did not need any change.
- No float was introduced; all values stay Decimal.
- Rounding still happens in one place, so 103.00 still gives 1.545 → 1.55.
- The 1 EGP minimum is still applied before rounding, and `<=` still makes exactly 200.00 cost 2.00.
- All 33 tests pass unchanged and ruff is clean: the behaviour did not change.

**Judging the AI's six risks:**

| AI's point | My verdict | Reason |
|---|---|---|
| A new rule still edits the mapping table | Accepted, fine | Adding one line to a table is normal; the logic of existing rules is not touched |
| A list as `service_type` would raise TypeError instead of ValueError | Rejected | `service_type` is always a string (type hint, and the API validates input); extra code would be unnecessary |
| `TieredFee` supports only two tiers | Accepted | The brief has exactly two tiers; a general version would be over-engineering |
| An ABC may be more than needed; a Protocol would also work | Rejected | The ABC makes the shared interface explicit and is clearer to read and explain |
| The mapping can be changed at runtime | Accepted, later | Only relevant when admins edit fees without redeploying (FR-24); not needed now |
| Calling a strategy directly returns an unrounded value | Accepted, deliberate | Rounding once in `calculate_fee` is safer than rounding in every class |

**My own mistake:** I left the paste placeholder in the prompt instead of the code. The AI used the identical version from earlier in the chat, so the result was correct, but I logged it as a lesson.

**Nothing in the answer was wrong**, but two of its suggestions were unnecessary (the TypeError concern and the Protocol alternative), and two risks (the runtime-changeable table and unrounded direct calls) are noted for later.

## 6. The final code

```python
class FeeStrategy(ABC):
    """Common base: every fee rule turns an amount into a raw (unrounded) fee."""

    @abstractmethod
    def calculate(self, amount: Decimal) -> Decimal:
        """Return the fee for this amount, before rounding."""


class FixedFee(FeeStrategy):
    def __init__(self, fee: Decimal) -> None:
        self.fee = fee

    def calculate(self, amount: Decimal) -> Decimal:
        return self.fee


class PercentageFeeWithMinimum(FeeStrategy):
    def __init__(self, rate: Decimal, minimum: Decimal) -> None:
        self.rate = rate
        self.minimum = minimum

    def calculate(self, amount: Decimal) -> Decimal:
        return max(amount * self.rate, self.minimum)


class TieredFee(FeeStrategy):
    def __init__(self, threshold: Decimal, low_fee: Decimal, high_fee: Decimal) -> None:
        self.threshold = threshold
        self.low_fee = low_fee
        self.high_fee = high_fee

    def calculate(self, amount: Decimal) -> Decimal:
        if amount <= self.threshold:
            return self.low_fee
        return self.high_fee


FEE_STRATEGIES: dict[str, FeeStrategy] = {
    "electricity": FixedFee(ELECTRICITY_WATER_FEE),
    "water": FixedFee(ELECTRICITY_WATER_FEE),
    "mobile_topup": PercentageFeeWithMinimum(MOBILE_TOPUP_RATE, MOBILE_TOPUP_MIN_FEE),
    "internet": TieredFee(INTERNET_THRESHOLD, INTERNET_LOW_FEE, INTERNET_HIGH_FEE),
}


def calculate_fee(service_type: str, amount: Decimal) -> Decimal:
    strategy = FEE_STRATEGIES.get(service_type)
    if strategy is None:
        raise ValueError(f"Unknown service type: {service_type!r}")
    return _to_cents(strategy.calculate(amount))
```

Full file: `app/fees/calculator.py`.

## 7. Why Strategy is the right pattern here

- **Each fee rule is its own small class**, easy to read and test on its own.
- **A new rule = a new class + one line in the table.** For example, a gas bill with a fixed 3.00 fee needs only `GAS_FEE = Decimal("3.00")` and `"gas": FixedFee(GAS_FEE)`, plus a test. No existing rule changes.
- **The caller does not care which rule it uses**: Payment Processing just calls `calculate_fee(service_type, amount)`.

## 8. TDD evidence (commits in PR #22)

1. `test:` fee and commission tests (failing)
2. `feat:` fee and commission calculation (if/elif version, all tests pass)
3. `refactor:` fee calculation with the Strategy pattern (tests unchanged, all pass)