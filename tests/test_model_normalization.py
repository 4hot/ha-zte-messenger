"""Public normalization and compose contracts using only synthetic values."""

from copy import deepcopy
from datetime import UTC, datetime
from types import ModuleType
from typing import Any

import pytest


@pytest.mark.parametrize(
    ("number", "expected"),
    [
        (None, "Неизвестный"),
        ("", "Неизвестный"),
        ("   ", "Неизвестный"),
        (123456, "123456"),
        ("+48 (000) 000-001", "+48000000001"),
        ("0048 000.000/001", "+48000000001"),
        ("123 456", "123456"),
        ("  SYNTHETIC-SERVICE  ", "SYNTHETIC-SERVICE"),
        ("Lab Sender", "Lab Sender"),
    ],
)
def test_normalize_phone(sms_model: ModuleType, number: Any, expected: str) -> None:
    assert sms_model.normalize_phone(number) == expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("26,01,02,12,30,45,4", "2026-01-02T12:30:45+01:00"),
        ("26,01,02,12,30,00,-14", "2026-01-02T12:30:00-03:30"),
        ("26,01,02,12,30,00,56", "2026-01-02T12:30:00+14:00"),
        ("26,01,02,12,30,00,-56", "2026-01-02T12:30:00-14:00"),
        (" 24, 02, 29, 00, 00, 00, 0 ", "2024-02-29T00:00:00+00:00"),
        ("2026-01-02T11:30:00Z", "2026-01-02T11:30:00+00:00"),
        ("2026-01-02T12:30:00+05:45", "2026-01-02T12:30:00+05:45"),
        (datetime(2026, 1, 2, 11, 30, tzinfo=UTC), "2026-01-02T11:30:00+00:00"),
    ],
)
def test_parse_sms_date_valid_values(sms_model: ModuleType, value: Any, expected: str) -> None:
    assert sms_model.parse_sms_date(value) == expected


@pytest.mark.parametrize(
    "value",
    [
        None,
        "",
        "   ",
        "invalid-date",
        "2026-01-02T12:30:00",
        "26,02,30,12,30,00,4",
        "26,13,02,12,30,00,4",
        "26,01,02,24,30,00,4",
        "26,01,02,12,30,00,57",
        "26,01,02,12,30,00,-57",
        "xx,01,02,12,30,00,4",
        "26,01,02,12,30,00",
        "26,01,02,12,30,00,4,0",
    ],
)
def test_parse_sms_date_rejects_malformed_or_ambiguous_values(
    sms_model: ModuleType, value: Any
) -> None:
    assert sms_model.parse_sms_date(value) is None


def test_parse_sms_date_rejects_naive_datetime_objects(sms_model: ModuleType) -> None:
    """Datetime inputs must follow the same timezone contract as ISO strings."""
    assert sms_model.parse_sms_date(datetime(2026, 1, 2, 12, 30)) is None


@pytest.mark.parametrize("value", [None, "", "bad", "2026-01-02T12:30:00", 123])
def test_timestamp_key_uses_zero_for_unknown_dates(sms_model: ModuleType, value: Any) -> None:
    assert sms_model.timestamp_key(value) == 0


def test_timestamp_key_compares_instants_across_timezones(sms_model: ModuleType) -> None:
    expected = datetime(2026, 1, 2, 11, 30, tzinfo=UTC).timestamp()

    assert sms_model.timestamp_key("2026-01-02T12:30:00+01:00") == expected
    assert sms_model.timestamp_key("2026-01-02T06:00:00-05:30") == expected
    assert sms_model.timestamp_key("1970-01-01T00:00:00.500000+00:00") == 0.5


@pytest.mark.parametrize("number", ["123", "1" * 20, "+" + "1" * 20])
def test_validate_compose_accepts_phone_digit_boundaries(
    sms_model: ModuleType, number: str
) -> None:
    assert sms_model.validate_compose(number, "Synthetic message") == (
        number,
        "Synthetic message",
    )


@pytest.mark.parametrize(
    "number", ["", "12", "1" * 21, "+12", "1+23", "++123", "123,456", "PRIVATE-SENDER"]
)
def test_validate_compose_rejects_invalid_phone(sms_model: ModuleType, number: str) -> None:
    with pytest.raises(ValueError):
        sms_model.validate_compose(number, "Synthetic private text")


def test_validate_compose_normalizes_phone_and_newlines(sms_model: ModuleType) -> None:
    assert sms_model.validate_compose(
        "0048 (000) 000-001", "  First\r\nsecond\nthird\rfourth  "
    ) == ("+48000000001", "First second third fourth")


def test_validate_compose_preserves_message_commas_and_unicode(sms_model: ModuleType) -> None:
    text = "Test, zażółć, 中文, 🙂"

    assert sms_model.validate_compose("123", text) == ("123", text)


@pytest.mark.parametrize("text", ["", " \r\n\t ", "Synthetic\x00content"])
def test_validate_compose_rejects_empty_or_nul_text(sms_model: ModuleType, text: str) -> None:
    with pytest.raises(ValueError):
        sms_model.validate_compose("123", text)


@pytest.mark.parametrize("number", ["123", "+" + "1" * 20])
def test_validate_compose_accepts_exact_255_character_entity(
    sms_model: ModuleType, number: str
) -> None:
    text = "🙂" * (255 - len(number) - 1)

    result = sms_model.validate_compose(number, text)

    assert result == (number, text)
    assert len(",".join(result)) == 255


def test_validate_compose_rejects_256_character_entity(sms_model: ModuleType) -> None:
    with pytest.raises(ValueError):
        sms_model.validate_compose("123", "x" * 252)


def test_validation_error_does_not_repeat_private_inputs(sms_model: ModuleType) -> None:
    phone, text = "PRIVATE-SENDER", "Synthetic confidential message"

    with pytest.raises(ValueError) as caught:
        sms_model.validate_compose(phone, text)

    assert phone not in str(caught.value)
    assert text not in str(caught.value)


@pytest.mark.parametrize(
    ("tag", "direction", "status", "read"),
    [
        ("0", "in", "received_read_router", True),
        ("1", "in", "received_unread_router", False),
        ("2", "out", "sent_router", True),
        ("3", "out", "failed_router", True),
        ("4", "out", "draft_router", True),
    ],
)
def test_from_router_normalizes_status_and_does_not_mutate_input(
    sms_model: ModuleType,
    raw_sms: dict[str, Any],
    tag: str,
    direction: str,
    status: str,
    read: bool,
) -> None:
    raw = raw_sms | {"tag": tag}
    original = deepcopy(raw)

    record = sms_model.from_router(raw)

    assert record is not None
    assert record["number"] == "+48000000001"
    assert record["text"] == raw["content_decoded"]
    assert record["date"] == "2026-01-02T12:30:00+01:00"
    assert record["direction"] == direction
    assert record["status"] == status
    assert record["read"] is read
    assert record["tag"] == tag
    assert record["id"] == record["router_key"]
    assert raw == original


@pytest.mark.parametrize("tag", [None, "", "5", "invalid"])
def test_from_router_skips_unknown_tags(
    sms_model: ModuleType, raw_sms: dict[str, Any], tag: Any
) -> None:
    assert sms_model.from_router(raw_sms | {"tag": tag}) is None


def test_from_router_requires_id_but_accepts_zero(
    sms_model: ModuleType, raw_sms: dict[str, Any]
) -> None:
    without_id = {key: value for key, value in raw_sms.items() if key != "id"}

    assert sms_model.from_router(without_id) is None
    assert sms_model.from_router(raw_sms | {"id": None}) is None
    assert sms_model.from_router(raw_sms | {"id": 0})["router_key"].startswith("zte:1:0:")
    assert sms_model.from_router(raw_sms | {"tag": 1})["tag"] == "1"


@pytest.mark.parametrize("decoded", [None, b"DEADBEEF", 42])
def test_from_router_never_uses_ciphertext_as_display_text(
    sms_model: ModuleType, raw_sms: dict[str, Any], decoded: Any
) -> None:
    record = sms_model.from_router(raw_sms | {"content_decoded": decoded})

    assert record["text"] == ""
    assert raw_sms["content"] not in record["text"]


def test_from_router_handles_missing_optional_fields(
    sms_model: ModuleType, raw_sms: dict[str, Any]
) -> None:
    record = sms_model.from_router({"id": "minimal", "tag": "1"})

    assert record["number"] == "Неизвестный"
    assert record["text"] == ""
    assert record["date"] is None
    assert record["router_key"] == "zte:1:minimal:"

    original_key = sms_model.from_router(raw_sms)["router_key"]
    other_store = sms_model.from_router(raw_sms | {"mem_store": "2"})["router_key"]
    reused_slot = sms_model.from_router(raw_sms | {"date": "26,01,03,12,30,00,4"})["router_key"]
    assert len({original_key, other_store, reused_slot}) == 3
