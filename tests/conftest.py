"""Load only the pure model and provide entirely synthetic SMS records."""

import sys
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest


@pytest.fixture(scope="session")
def sms_model() -> ModuleType:
    """Avoid importing the integration package or any Home Assistant modules."""
    path = (
        Path(__file__).resolve().parents[1] / "custom_components" / "zte_sms_messenger" / "model.py"
    )
    spec = spec_from_file_location("zte_sms_model", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Cannot load the SMS model for tests")
    module = module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def raw_sms() -> dict[str, Any]:
    """Return modem-shaped data with no real sender, message or credentials."""
    return {
        "id": "101",
        "tag": "1",
        "number": "+48 000 000 001",
        "date": "26,01,02,12,30,00,4",
        "mem_store": "1",
        "content_decoded": "Synthetic SMS, punctuation is intentional.",
        "content": "DEADBEEF",
    }


@pytest.fixture
def local_send(sms_model: ModuleType, raw_sms: dict[str, Any]) -> dict[str, Any]:
    """Create a local archive row, without importing or calling a sender."""
    record: dict[str, Any] = sms_model.new_outgoing(
        sms_model.normalize_phone(raw_sms["number"]), raw_sms["content_decoded"]
    )
    record["id"] = "local:synthetic-send"
    record["date"] = sms_model.parse_sms_date(raw_sms["date"])
    return record
