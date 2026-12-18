# Pattern: Factory (biller selection)

**Author:** Youssef · **Module:** Biller Integration · **Folder:** `app/biller_integration/` · **Tests:** `tests/tests/biller_integration/test_factory.py`

## 1. The problem

Payment Processing needs "the adapter for this biller" without importing the ElectroCo, AquaCo or TopUpNet classes.
Without a factory, the code that needs an adapter has to know every concrete class and how to build its HTTP client.
Adding a biller would mean **editing that code**, which breaks hard case 8: a new biller must touch only a new adapter file, one registry entry and configuration.

There is a second reason. AquaCo and TopUpNet remember the account or phone from the last inquiry, so an adapter instance must never be shared between payments. A central place that always builds a new instance protects every caller from that mistake.

## 2. The code before

There was no earlier version of the factory: it was written test-first after the three adapters existed. The "before" is the construction code every caller would otherwise repeat:

```python
adapter = ElectroCoAdapter(electroco_client())
# ...and the same for AquaCoAdapter(aquaco_client()) and TopUpNetAdapter(topupnet_client()),
# chosen with an if/elif on the biller code in the payment code.
```

## 3. The AI refactoring prompt

Tool: Claude (sonnet5.5). Full prompt in the prompt log, entry 54 (P-BF1).

> You are a senior Python engineer on the PayLink bill-payment backend. I need the Factory for the Biller Integration module. Payment Processing must get an adapter by biller code without knowing any biller class.
> Constraints: `get_adapter(biller_code)` returns a NEW instance on every call; an unknown or disabled code raises `BillerError`; the enabled billers come from the environment variable `ENABLED_BILLERS` (default all three); a `register_biller(code, builder)` function proves hard case 8 with a dummy biller; plain dict registry and functions, no extra classes; do not change `base.py` or the adapters. Stage 1: tests. Stage 2: `factory.py`.

## 4. The AI's answer (summary)

- A plain dict `REGISTRY` mapping each biller code to a builder function.
- `register_biller(code, builder)` to add a biller without editing the existing code, rejecting an empty code and a duplicate.
- `get_adapter(code)` returns a new adapter on every call and raises `BillerError` for an unknown or disabled biller.
- The enabled billers are read from `ENABLED_BILLERS` (comma-separated, default `electroco,aquaco,topupnet`), with codes normalised to lowercase.
- Tests use fake builders and `monkeypatch` for the environment, and register a dummy biller to prove extensibility.

## 5. My critique

**What I checked:**
- A new instance is returned on every call, which protects the stateful AquaCo and TopUpNet adapters.
- An unknown or disabled biller raises `BillerError`; there is no silent fallback to a default adapter.
- Which billers are enabled is configuration (`ENABLED_BILLERS`), not code. The default lists all three.
- The tests make no real HTTP call (fake builders).
- 19 tests pass in CI, and `factory.py` has 100% coverage.

**Judging the design:**

| Point | My verdict | Reason |
|---|---|---|
| Plain dict and functions instead of classes | Accepted | The prompt asked for it; a class hierarchy or an abstract factory would be extra layers for three billers |
| `register_biller` must also be listed in `ENABLED_BILLERS` before `get_adapter` returns it | Accepted | A new biller is a new adapter file, one registry entry and configuration, exactly what hard case 8 describes |
| Duplicate or empty codes are rejected with `ValueError` | Accepted | Overwriting an existing biller silently would be dangerous |
| `ENABLED_BILLERS` is read on every call | Accepted | Lets tests change the configuration; the cost is negligible |

**Problems I found myself:**
- **HTTP clients are never closed.** Every `get_adapter` call builds a new `httpx.Client` and nothing closes it. For a mock-biller demo this is harmless, but under load (the 100 payments per second target) it would leak connections. A fix would be a shared client per biller with the stateful data moved out of the adapter. I deferred it, and it is listed as a limitation.
- **Global mutable registry.** `register_biller` changes a module-level dict, so a test that registers a dummy biller must clean up. The factory tests do this.

**What was wrong or unnecessary in the answer:** nothing unnecessary was added. The AI kept to the plain dict and functions that the constraints asked for.

## 6. The final code

```python
REGISTRY: dict[str, Callable[[], BillerAdapter]] = {
    "electroco": _build_electroco,
    "aquaco": _build_aquaco,
    "topupnet": _build_topupnet,
}


def register_biller(code: str, builder: Callable[[], BillerAdapter]) -> None:
    normalized = _normalize(code)
    if not normalized:
        raise ValueError("biller code must be a non-empty string")
    if normalized in REGISTRY:
        raise ValueError(f"biller already registered: {normalized}")
    REGISTRY[normalized] = builder


def get_adapter(biller_code: str) -> BillerAdapter:
    """Returns a new adapter for the biller. Instances are never shared, because
    some adapters remember the account or phone from an inquiry."""
    code = _normalize(biller_code)
    builder = REGISTRY.get(code)
    if builder is None or code not in _enabled_codes():
        raise BillerError(f"biller not available: {biller_code!r}")
    return builder()
```

Full file: `app/biller_integration/factory.py`.

## 7. Why Factory is the right pattern here

- **The caller does not care which biller it gets.** It asks for an adapter by code and uses the `BillerAdapter` contract.
- **A new biller means a new adapter file, one registry entry and configuration.** `test_factory.py` proves it by registering a dummy biller without editing the factory's existing code.
- **The ElectroCo v2 change did not touch `factory.py`.** It was one of the files that `git diff --stat` showed unchanged.
- **One place guarantees a fresh instance** for the adapters that keep state between inquiry and pay.

## 8. TDD evidence

[Paste the two commits here: the failing `test:` commit for `test_factory.py` and the `feat:` commit for `factory.py`. Find them with the command in the reply.]

## Limitations

- HTTP clients created by the factory are not closed (see section 5).
- [Update before submitting: say whether `POST /payments` gets its adapter from `get_adapter` at the time of the `final` tag.]
