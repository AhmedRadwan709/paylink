import os
from collections.abc import Callable

from app.biller_integration.aquaco import AquaCoAdapter, aquaco_client
from app.biller_integration.base import BillerAdapter, BillerError
from app.biller_integration.electroco import ElectroCoAdapter, electroco_client
from app.biller_integration.topupnet import TopUpNetAdapter, topupnet_client

DEFAULT_ENABLED_BILLERS = "electroco,aquaco,topupnet"


def _build_electroco() -> BillerAdapter:
    return ElectroCoAdapter(electroco_client())


def _build_aquaco() -> BillerAdapter:
    return AquaCoAdapter(aquaco_client())


def _build_topupnet() -> BillerAdapter:
    return TopUpNetAdapter(topupnet_client())


# One entry per biller: code -> builder that returns a NEW adapter on every call.
REGISTRY: dict[str, Callable[[], BillerAdapter]] = {
    "electroco": _build_electroco,
    "aquaco": _build_aquaco,
    "topupnet": _build_topupnet,
}


def _normalize(code: object) -> str:
    return code.strip().lower() if isinstance(code, str) else ""


def _enabled_codes() -> set[str]:
    raw = os.environ.get("ENABLED_BILLERS", DEFAULT_ENABLED_BILLERS)
    return {code for code in map(_normalize, raw.split(",")) if code}


def register_biller(code: str, builder: Callable[[], BillerAdapter]) -> None:
    """Adds a biller without touching the code above. It still has to be listed
    in ENABLED_BILLERS before get_adapter will return it."""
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