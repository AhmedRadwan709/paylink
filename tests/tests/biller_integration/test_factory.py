from decimal import Decimal

import pytest

from app.biller_integration import factory
from app.biller_integration.aquaco import AquaCoAdapter
from app.biller_integration.base import BillerError, BillInquiry
from app.biller_integration.electroco import ElectroCoAdapter
from app.biller_integration.factory import get_adapter, register_biller
from app.biller_integration.topupnet import TopUpNetAdapter

ALL_CODES = ("electroco", "aquaco", "topupnet")


class FakeAdapter:
    def __init__(self, code):
        self.code = code


class DummyAdapter:
    """A new biller that the factory module has never heard of."""

    def inquiry(self, service_code, inputs):
        return BillInquiry(amount=Decimal("1.00"))


@pytest.fixture(autouse=True)
def no_real_clients(monkeypatch):
    def refuse():
        raise AssertionError("a real HTTP client must not be built in these tests")

    for name in ("electroco_client", "aquaco_client", "topupnet_client"):
        monkeypatch.setattr(factory, name, refuse)


@pytest.fixture(autouse=True)
def default_config(monkeypatch):
    monkeypatch.delenv("ENABLED_BILLERS", raising=False)


@pytest.fixture
def built(monkeypatch):
    """Replaces the registry with a fresh dict of fake builders and returns the
    list of codes built so far. Registering in a test cannot leak into the real
    registry, because this dict is thrown away after each test."""
    log = []

    def make(code):
        def builder():
            log.append(code)
            return FakeAdapter(code)

        return builder

    monkeypatch.setattr(factory, "REGISTRY", {code: make(code) for code in ALL_CODES})
    return log


# ---------- lookup ----------

def test_default_registry_has_the_three_billers():
    assert set(ALL_CODES) <= set(factory.REGISTRY)


def test_default_registry_wires_each_biller_to_its_adapter(monkeypatch):
    clients_built = []
    for name in ALL_CODES:
        monkeypatch.setattr(
            factory,
            f"{name}_client",
            lambda name=name: clients_built.append(name) or object(),
        )
    expected = {
        "electroco": ElectroCoAdapter,
        "aquaco": AquaCoAdapter,
        "topupnet": TopUpNetAdapter,
    }
    for code, adapter_class in expected.items():
        assert isinstance(get_adapter(code), adapter_class)
    assert clients_built == ["electroco", "aquaco", "topupnet"]


def test_default_configuration_enables_all_three_billers(built):
    for code in ALL_CODES:
        adapter = get_adapter(code)
        assert isinstance(adapter, FakeAdapter)
        assert adapter.code == code


def test_every_call_returns_a_new_instance(built):
    first = get_adapter("aquaco")
    second = get_adapter("aquaco")
    assert first is not second
    assert built == ["aquaco", "aquaco"]  # the builder ran once per call


def test_code_is_trimmed_and_case_insensitive(built):
    assert get_adapter("  AquaCo ").code == "aquaco"


@pytest.mark.parametrize("code", ["nope", "", "   ", None, 123])
def test_code_that_is_not_registered_raises(built, code):
    with pytest.raises(BillerError):
        get_adapter(code)
    assert built == []  # no builder was called


# ---------- configuration ----------

def test_disabled_biller_raises(built, monkeypatch):
    monkeypatch.setenv("ENABLED_BILLERS", "electroco")
    assert get_adapter("electroco").code == "electroco"
    with pytest.raises(BillerError):
        get_adapter("aquaco")  # registered, but not enabled
    with pytest.raises(BillerError):
        get_adapter("topupnet")
    assert built == ["electroco"]


def test_enabled_list_is_trimmed_lowercased_and_ignores_empty_items(built, monkeypatch):
    monkeypatch.setenv("ENABLED_BILLERS", " ElectroCo , aquaco ,,")
    assert get_adapter("electroco").code == "electroco"
    assert get_adapter("aquaco").code == "aquaco"
    with pytest.raises(BillerError):
        get_adapter("topupnet")


def test_empty_enabled_list_enables_nothing(built, monkeypatch):
    monkeypatch.setenv("ENABLED_BILLERS", "")
    for code in ALL_CODES:
        with pytest.raises(BillerError):
            get_adapter(code)


def test_enabled_but_not_registered_raises(built, monkeypatch):
    monkeypatch.setenv("ENABLED_BILLERS", "electroco,ghost")
    with pytest.raises(BillerError):
        get_adapter("ghost")
    assert get_adapter("electroco").code == "electroco"


def test_enabled_list_is_read_on_every_call(built, monkeypatch):
    monkeypatch.setenv("ENABLED_BILLERS", "electroco")
    with pytest.raises(BillerError):
        get_adapter("aquaco")
    monkeypatch.setenv("ENABLED_BILLERS", "electroco,aquaco")
    assert get_adapter("aquaco").code == "aquaco"


def test_builder_errors_are_not_hidden(built, monkeypatch):
    def broken():
        raise KeyError("AQUACO_BASE_URL")

    register_biller("broken", broken)
    monkeypatch.setenv("ENABLED_BILLERS", "broken")
    with pytest.raises(KeyError):
        get_adapter("broken")


# ---------- hard case 8: a new biller without editing the factory ----------

def test_new_biller_needs_one_registration_and_configuration(built, monkeypatch):
    register_biller("dummy", DummyAdapter)

    # Registered, but enabling is configuration: it is not in the default list.
    with pytest.raises(BillerError):
        get_adapter("dummy")

    monkeypatch.setenv("ENABLED_BILLERS", "electroco,aquaco,topupnet,dummy")
    first = get_adapter("dummy")
    second = get_adapter("dummy")
    assert isinstance(first, DummyAdapter)
    assert first is not second  # a new instance on every call
    assert first.inquiry("any", {}) == BillInquiry(amount=Decimal("1.00"))

    # The existing billers are untouched.
    for code in ALL_CODES:
        assert get_adapter(code).code == code


def test_register_biller_normalizes_the_code(built, monkeypatch):
    register_biller("  Dummy ", DummyAdapter)
    monkeypatch.setenv("ENABLED_BILLERS", "dummy")
    assert isinstance(get_adapter("DUMMY"), DummyAdapter)


def test_register_biller_rejects_duplicate_and_empty_codes(built):
    with pytest.raises(ValueError):
        register_biller("electroco", DummyAdapter)
    with pytest.raises(ValueError):
        register_biller("ElectroCo", DummyAdapter)  # same code, different case
    with pytest.raises(ValueError):
        register_biller("   ", DummyAdapter)
    assert get_adapter("electroco").code == "electroco"  # not replaced