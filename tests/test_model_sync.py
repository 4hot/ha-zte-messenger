"""Archive synchronization and notifications without transports or HA imports."""

from copy import deepcopy
from datetime import UTC, datetime, timedelta
from types import ModuleType
from typing import Any
from uuid import UUID

import pytest


def test_merge_is_idempotent_and_retains_missing_router_rows(
    sms_model: ModuleType, raw_sms: dict[str, Any]
) -> None:
    records: dict[str, dict[str, Any]] = {}

    assert sms_model.merge_messages(records, [raw_sms]) is True
    original = deepcopy(records)
    assert sms_model.merge_messages(records, [raw_sms, raw_sms]) is False
    assert records == original
    assert sms_model.merge_messages(records, []) is False
    assert records == original


def test_merge_skips_malformed_items_in_snapshot(
    sms_model: ModuleType, raw_sms: dict[str, Any]
) -> None:
    records: dict[str, dict[str, Any]] = {}
    snapshot = [None, "not-a-record", {}, raw_sms | {"tag": "9"}, raw_sms]

    assert sms_model.merge_messages(records, snapshot) is True
    assert len(records) == 1
    assert next(iter(records.values()))["text"] == raw_sms["content_decoded"]


def test_merge_never_marks_locally_read_messages_unread(
    sms_model: ModuleType, raw_sms: dict[str, Any]
) -> None:
    records: dict[str, dict[str, Any]] = {}
    sms_model.merge_messages(records, [raw_sms])
    record_id = next(iter(records))
    records[record_id]["read"] = True

    assert sms_model.merge_messages(records, [raw_sms]) is False
    assert records[record_id]["read"] is True


def test_merge_accepts_router_read_status_update(
    sms_model: ModuleType, raw_sms: dict[str, Any]
) -> None:
    records: dict[str, dict[str, Any]] = {}
    sms_model.merge_messages(records, [raw_sms])
    record_id = next(iter(records))

    assert sms_model.merge_messages(records, [raw_sms | {"tag": "0"}]) is True
    assert list(records) == [record_id]
    assert records[record_id]["read"] is True
    assert records[record_id]["status"] == "received_read_router"


def test_deleted_tombstones_prevent_reimport_and_are_not_modified(
    sms_model: ModuleType, raw_sms: dict[str, Any]
) -> None:
    record_id = sms_model.from_router(raw_sms)["id"]
    deleted_ids = {record_id}
    records: dict[str, dict[str, Any]] = {}

    assert sms_model.merge_messages(records, [raw_sms], deleted_ids=deleted_ids) is False
    assert records == {}
    assert deleted_ids == {record_id}


@pytest.mark.parametrize("offset_seconds", [-600, 0, 600])
def test_local_send_promotes_within_inclusive_ten_minute_window(
    sms_model: ModuleType,
    raw_sms: dict[str, Any],
    local_send: dict[str, Any],
    offset_seconds: int,
) -> None:
    timestamp = datetime.fromisoformat(local_send["date"])
    local_send["date"] = (timestamp + timedelta(seconds=offset_seconds)).isoformat()
    local_id = local_send["id"]
    records = {local_id: local_send}
    sent_sms = raw_sms | {"tag": "2"}

    assert sms_model.merge_messages(records, [sent_sms]) is True
    assert list(records) == [local_id]
    assert records[local_id]["id"] == local_id
    assert records[local_id]["router_key"] == sms_model.from_router(sent_sms)["router_key"]
    assert records[local_id]["status"] == "sent_router"
    assert records[local_id]["read"] is True
    assert sms_model.merge_messages(records, [sent_sms]) is False


@pytest.mark.parametrize("offset_seconds", [-601, 601])
def test_old_or_far_future_router_row_does_not_replace_local_send(
    sms_model: ModuleType,
    raw_sms: dict[str, Any],
    local_send: dict[str, Any],
    offset_seconds: int,
) -> None:
    timestamp = datetime.fromisoformat(local_send["date"])
    local_send["date"] = (timestamp + timedelta(seconds=offset_seconds)).isoformat()
    original = deepcopy(local_send)
    records = {local_send["id"]: local_send}

    assert sms_model.merge_messages(records, [raw_sms | {"tag": "2"}]) is True
    assert len(records) == 2
    assert records[local_send["id"]] == original


def test_local_matching_chooses_nearest_send_and_does_not_replay_other_candidates(
    sms_model: ModuleType, raw_sms: dict[str, Any], local_send: dict[str, Any]
) -> None:
    timestamp = datetime.fromisoformat(local_send["date"])
    farther = local_send | {
        "id": "local:farther",
        "date": (timestamp - timedelta(seconds=100)).isoformat(),
    }
    nearest = local_send | {
        "id": "local:nearest",
        "date": (timestamp - timedelta(seconds=10)).isoformat(),
    }
    records = {farther["id"]: farther, nearest["id"]: nearest}
    sent_sms = raw_sms | {"tag": "2"}

    assert sms_model.merge_messages(records, [sent_sms]) is True
    assert records[nearest["id"]]["status"] == "sent_router"
    assert records[farther["id"]]["status"] == "sending"
    assert sms_model.merge_messages(records, [sent_sms]) is False
    assert len(records) == 2
    assert records[farther["id"]]["router_key"] is None


@pytest.mark.parametrize(
    "local_changes",
    [
        {"id": "archived:synthetic"},
        {"router_key": "zte:already-bound"},
        {"direction": "in"},
        {"number": "+48000000002"},
        {"text": "A different synthetic text"},
    ],
)
def test_local_matching_ignores_unrelated_or_bound_records(
    sms_model: ModuleType,
    raw_sms: dict[str, Any],
    local_send: dict[str, Any],
    local_changes: dict[str, Any],
) -> None:
    local_send.update(local_changes)
    original = deepcopy(local_send)
    records = {local_send["id"]: local_send}

    assert sms_model.merge_messages(records, [raw_sms | {"tag": "2"}]) is True
    assert len(records) == 2
    assert records[local_send["id"]] == original


@pytest.mark.parametrize(
    "router_changes",
    [{"date": "bad-date"}, {"content_decoded": ""}, {"tag": "1"}],
)
def test_local_matching_requires_usable_outbound_router_data(
    sms_model: ModuleType,
    raw_sms: dict[str, Any],
    local_send: dict[str, Any],
    router_changes: dict[str, Any],
) -> None:
    records = {local_send["id"]: deepcopy(local_send)}

    assert sms_model.merge_messages(records, [raw_sms | {"tag": "2"} | router_changes]) is True
    assert len(records) == 2
    assert records[local_send["id"]] == local_send


def test_bound_local_id_and_timestamp_survive_poll_without_modem_date(
    sms_model: ModuleType, raw_sms: dict[str, Any]
) -> None:
    raw = raw_sms | {"tag": "2", "date": ""}
    record = sms_model.from_router(raw)
    record.update({"id": "local:bound", "date": "2026-01-02T11:30:00+00:00"})
    records = {record["id"]: record}

    assert sms_model.merge_messages(records, [raw]) is False
    assert list(records) == ["local:bound"]
    assert records["local:bound"]["date"] == "2026-01-02T11:30:00+00:00"


def test_archive_cap_discards_oldest_dates_not_insertion_order(
    sms_model: ModuleType, raw_sms: dict[str, Any]
) -> None:
    oldest = raw_sms | {"id": "old", "date": "26,01,01,12,30,00,4"}
    newest = raw_sms | {"id": "new", "date": "26,01,03,12,30,00,4"}
    middle = raw_sms | {"id": "middle"}
    records: dict[str, dict[str, Any]] = {}

    assert sms_model.merge_messages(records, [newest, oldest, middle], max_records=2) is True
    assert set(records) == {
        sms_model.from_router(newest)["id"],
        sms_model.from_router(middle)["id"],
    }


def test_repeated_oversized_snapshot_is_idempotent_after_archive_cap(
    sms_model: ModuleType, raw_sms: dict[str, Any]
) -> None:
    """Discarded historical rows must not force a write on every modem poll."""
    snapshot = [
        raw_sms | {"id": "old", "date": "26,01,01,12,30,00,4"},
        raw_sms | {"id": "middle"},
        raw_sms | {"id": "new", "date": "26,01,03,12,30,00,4"},
    ]
    records: dict[str, dict[str, Any]] = {}
    sms_model.merge_messages(records, snapshot, max_records=2)
    previous = deepcopy(records)

    changed = sms_model.merge_messages(records, snapshot, max_records=2)

    assert records == previous
    assert changed is False


def test_outgoing_remains_pending_until_actual_router_tag_two(sms_model: ModuleType) -> None:
    sent_at = datetime(2026, 12, 2, 10, 0, tzinfo=UTC)
    local = {
        "id": "local:pending",
        "router_key": None,
        "direction": "out",
        "status": "sent_to_modem",
        "date": sent_at.isoformat(),
        "number": "+48111111111",
        "text": "Test",
    }
    records = {local["id"]: local}
    assert (
        sms_model.mark_unconfirmed_outgoing(records, now=sent_at + timedelta(minutes=9, seconds=59))
        is False
    )
    assert local["status"] == "sent_to_modem"
    assert sms_model.mark_unconfirmed_outgoing(records, now=sent_at + timedelta(minutes=10))
    assert local["confirmation_misses"] == 1
    assert local["status"] == "sent_to_modem"
    assert (
        sms_model.mark_unconfirmed_outgoing(records, now=sent_at + timedelta(minutes=10, seconds=5))
        is False
    )
    assert sms_model.mark_unconfirmed_outgoing(records, now=sent_at + timedelta(minutes=11))
    assert local["status"] == "unconfirmed_router"
    assert local["confirmation_misses"] == 2
    assert (
        sms_model.mark_unconfirmed_outgoing(records, now=sent_at + timedelta(minutes=12)) is False
    )


@pytest.mark.parametrize("status", ["sending", "unknown", "unconfirmed_router", "failed_router"])
def test_failed_or_unfinished_status_not_reclassified(sms_model: ModuleType, status: str) -> None:
    sent_at = datetime(2026, 12, 2, 10, 0, tzinfo=UTC)
    record = {
        "id": "local:test",
        "direction": "out",
        "status": status,
        "router_key": None,
        "date": sent_at.isoformat(),
    }
    original = deepcopy(record)
    assert (
        sms_model.mark_unconfirmed_outgoing(
            {record["id"]: record}, now=sent_at + timedelta(minutes=30)
        )
        is False
    )
    assert record == original


def test_confirmation_guard_rejects_non_local_or_invalid_clock(sms_model: ModuleType) -> None:
    sent_at = datetime(2026, 12, 2, 10, 0, tzinfo=UTC)
    sample = {
        "id": "local:one",
        "direction": "out",
        "status": "sent_to_modem",
        "date": sent_at.isoformat(),
        "router_key": None,
    }
    for changes in [
        {"id": "zte:router:1"},
        {"router_key": "zte:bound"},
        {"status": "sent_router"},
        {"date": "invalid"},
    ]:
        record = sample | changes
        original = deepcopy(record)
        assert not sms_model.mark_unconfirmed_outgoing(
            {record["id"]: record}, now=sent_at + timedelta(minutes=20)
        )
        assert record == original
    assert not sms_model.mark_unconfirmed_outgoing(
        {"local:one": sample}, now=datetime(2026, 12, 2, 11, 0)
    )


def test_stale_poll_counter_is_repaired_and_late_router_match_confirms(
    sms_model: ModuleType, raw_sms: dict[str, Any], local_send: dict[str, Any]
) -> None:
    record = local_send | {
        "status": "sent_to_modem",
        "confirmation_misses": "corrupt",
    }
    original_time = datetime.fromisoformat(record["date"])
    records = {record["id"]: record}
    assert sms_model.mark_unconfirmed_outgoing(records, now=original_time + timedelta(minutes=11))
    assert record["confirmation_misses"] == 1
    assert sms_model.mark_unconfirmed_outgoing(records, now=original_time + timedelta(minutes=12))
    assert record["status"] == "unconfirmed_router"
    sent_sms = raw_sms | {"tag": "2"}
    assert sms_model.merge_messages(records, [sent_sms]) is True
    assert len(records) == 1
    assert record["id"] in records
    assert records[record["id"]]["status"] == "sent_router"
    assert records[record["id"]]["router_key"]
    assert "confirmation_misses" not in records[record["id"]]


def test_zte_tag_three_is_warning_and_two_is_success(
    sms_model: ModuleType, raw_sms: dict[str, Any]
) -> None:
    assert sms_model.from_router(raw_sms | {"tag": "2"})["status"] == "sent_router"
    assert sms_model.from_router(raw_sms | {"tag": "3"})["status"] == "failed_router"


def test_new_outgoing_creates_local_record_without_sending(sms_model: ModuleType) -> None:
    number, text = "+48000000001", "Synthetic outgoing SMS"
    before = datetime.now(UTC)

    record = sms_model.new_outgoing(number, text)
    other = sms_model.new_outgoing(number, text)

    after = datetime.now(UTC)
    assert record["id"].startswith("local:")
    assert UUID(record["id"].removeprefix("local:")).version == 4
    assert record["id"] != other["id"]
    assert record["router_key"] is None
    assert record["number"] == number
    assert record["text"] == text
    assert before <= datetime.fromisoformat(record["date"]) <= after
    assert datetime.fromisoformat(record["date"]).utcoffset() == timedelta(0)
    assert record["direction"] == "out"
    assert record["status"] == "sending"
    assert record["read"] is True
    assert record["tag"] is None


def test_only_new_inbound_records_alert_in_chronological_order(
    sms_model: ModuleType, raw_sms: dict[str, Any]
) -> None:
    known = sms_model.from_router(raw_sms | {"id": "known"})
    known["read"] = True
    known["text"] = "Updated content in an already archived row"
    earlier = sms_model.from_router(raw_sms | {"id": "early", "date": "26,01,02,08,00,00,0"})
    later = sms_model.from_router(raw_sms | {"id": "late", "date": "26,01,02,09,00,00,0"})
    sent = sms_model.from_router(raw_sms | {"id": "sent", "tag": "2"})
    records = {record["id"]: record for record in [later, known, sent, earlier]}
    original = deepcopy(records)
    known_ids = {known["id"]}

    result = sms_model.new_incoming_records(known_ids, records)

    assert result == [earlier, later]
    assert records == original
    assert known_ids == {known["id"]}


def test_new_incoming_records_empty_archive_has_no_alerts(sms_model: ModuleType) -> None:
    assert sms_model.new_incoming_records(set(), {}) == []
