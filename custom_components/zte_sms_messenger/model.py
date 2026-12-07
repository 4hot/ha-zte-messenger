"""Pure, testable SMS record normalization and synchronization.

No dependency on Home Assistant. Values returned by the router may contain
personal data. Never print or log records from these functions.
"""

from __future__ import annotations

import re
from datetime import UTC, datetime, timedelta, timezone
from typing import Any
from uuid import uuid4

INBOUND = frozenset({"0", "1"})
OUTBOUND = frozenset({"2", "3"})


def normalize_phone(number: Any) -> str:
    """Normalize common separators; do not infer a national dialing prefix."""
    value = str(number or "").strip()
    if re.fullmatch(r"[+0-9\s().\-/]+", value):
        value = re.sub(r"[\s().\-/]", "", value)
        if value.startswith("00"):
            value = "+" + value[2:]
    return value or "Неизвестный"


def parse_sms_date(value: Any) -> str | None:
    """Convert ZTE yy,mm,dd,HH,MM,SS,quarters to ISO 8601."""
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return (
            value.isoformat()
            if value.tzinfo is not None and value.utcoffset() is not None
            else None
        )
    raw = str(value).strip()
    parts = [part.strip() for part in raw.split(",")]
    if len(parts) == 7:
        try:
            year = int(parts[0]) + 2000
            tz_quarters = int(parts[6])
            if not -56 <= tz_quarters <= 56:
                raise ValueError("SMS timezone out of range")
            month, day, hour, minute, second = (int(part) for part in parts[1:6])
            local_time = datetime(
                year,
                month,
                day,
                hour,
                minute,
                second,
                tzinfo=timezone(timedelta(minutes=tz_quarters * 15)),
            )
            return local_time.isoformat()
        except (ValueError, TypeError):
            return None
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        return parsed.isoformat() if parsed.tzinfo else None
    except ValueError:
        return None


def timestamp_key(timestamp: str | None) -> float:
    if not timestamp:
        return 0
    try:
        dt = datetime.fromisoformat(timestamp)
        return dt.timestamp() if dt.tzinfo else 0
    except (ValueError, TypeError, OverflowError):
        return 0


def validate_compose(number: str, message: str) -> tuple[str, str]:
    """Validate the public text+button contract and prevent comma splitting."""
    phone = normalize_phone(number)
    if not re.fullmatch(r"\+?[0-9]{3,20}", phone):
        raise ValueError("Номер должен содержать 3–20 цифр, допускается + в начале")
    # ZTE NG Router text entity regex does not support newline characters.
    # Normalize as visible single-line SMS instead of a rejected service call.
    message = message.strip().replace("\r\n", " ").replace("\n", " ").replace("\r", " ")
    if not message:
        raise ValueError("Текст SMS не может быть пустым")
    if "\x00" in message:
        raise ValueError("SMS содержит недопустимые управляющие символы")
    if len(f"{phone},{message}") > 255:
        raise ValueError("Текст и номер превышают лимит 255 символов сущности ZTE")
    return phone, message


def _status_from_tag(tag: str) -> str:
    return {
        "0": "received_read_router",
        "1": "received_unread_router",
        "2": "sent_router",
        "3": "failed_router",
        "4": "draft_router",
    }.get(tag, "unknown_router")


def from_router(message: dict[str, Any]) -> dict[str, Any] | None:
    """Return normalized safe-to-persist record or None for malformed data."""
    message_id = message.get("id")
    if message_id is None:
        return None
    tag = str(message.get("tag", ""))
    if tag not in INBOUND | OUTBOUND | {"4"}:
        return None
    number = normalize_phone(message.get("number"))
    raw_date = str(message.get("date") or "")
    store = str(message.get("mem_store") or "1")
    key = f"zte:{store}:{message_id}:{raw_date}"
    text = message.get("content_decoded")
    # Do not publish unreadable ciphertext or hex when decoding failed.
    if not isinstance(text, str):
        text = ""
    return {
        "id": key,
        "router_key": key,
        "number": number,
        "text": text,
        "date": parse_sms_date(raw_date),
        "direction": "in" if tag in INBOUND else "out",
        "status": _status_from_tag(tag),
        "read": tag == "0" if tag in INBOUND else True,
        "tag": tag,
    }


def _matching_local(records: dict[str, dict[str, Any]], incoming: dict[str, Any]) -> str | None:
    """Match one local send to router's sent mailbox without ambiguous replays."""
    date = timestamp_key(incoming.get("date"))
    if not date or not incoming.get("text"):
        return None
    candidates = []
    for key, record in records.items():
        if not key.startswith("local:") or record.get("router_key"):
            continue
        if record.get("direction") != "out":
            continue
        if record.get("number") != incoming.get("number") or record.get("text") != incoming.get(
            "text"
        ):
            continue
        delta = abs(timestamp_key(record.get("date")) - date)
        if delta <= 600:
            candidates.append((delta, key))
    candidates.sort()
    return candidates[0][1] if candidates else None


def merge_messages(
    records: dict[str, dict[str, Any]],
    messages: list[dict[str, Any]],
    max_records: int = 10000,
    deleted_ids: set[str] | None = None,
) -> bool:
    """Idempotently merge router snapshots and promote local sends."""
    # Existing rows are replaced, so a shallow copy captures the prior state.
    before = records.copy()
    deleted_ids = deleted_ids or set()
    existing_router_keys = {
        r.get("router_key"): k for k, r in records.items() if r.get("router_key")
    }
    for raw in messages:
        if not isinstance(raw, dict):
            continue
        record = from_router(raw)
        if record is None or record["id"] in deleted_ids:
            continue
        if record["id"] in records:
            target = record["id"]
        elif record["id"] in existing_router_keys:
            target = existing_router_keys[record["id"]]
        else:
            target = _matching_local(records, record) if record["direction"] == "out" else None
        if target is None:
            records[record["id"]] = record
            existing_router_keys[record["id"]] = record["id"]
            continue
        previous = records[target]
        # Never turn locally read messages unread again on a later router poll.
        record["read"] = bool(previous.get("read", False)) or bool(record["read"])
        record["id"] = target
        # Keep the local send time if modem date isn't available.
        if not record["date"]:
            record["date"] = previous.get("date")
        if record != previous:
            records[target] = record
        existing_router_keys[record["router_key"]] = target

    if len(records) > max_records:
        # Cap local archive size; oldest records removed first.
        excess = len(records) - max_records
        keys = sorted(records, key=lambda k: timestamp_key(records[k].get("date")))[:excess]
        for key in keys:
            del records[key]
    return records != before


def new_outgoing(number: str, message: str) -> dict[str, Any]:
    return {
        "id": f"local:{uuid4().hex}",
        "router_key": None,
        "number": number,
        "text": message,
        "date": datetime.now(UTC).isoformat(),
        "direction": "out",
        "status": "sending",
        "read": True,
        "tag": None,
    }


# A modem may report the send command successful before storing an outgoing SMS.
# Only a matching sent item (router tag 2) is positive confirmation. An absent
# item after a grace period is merely "not confirmed", never proof of non-delivery.
CONFIRMATION_GRACE_SECONDS = 600
CONFIRMATION_POLL_GAP_SECONDS = 30
CONFIRMATION_MISSED_POLLS = 2


def mark_unconfirmed_outgoing(
    records: dict[str, dict[str, Any]], *, now: datetime | None = None
) -> bool:
    """Flag local sends missing from two spaced, successful post-grace SMS snapshots.

    Caller invokes this only after a successful ZTE inbox read (never on errors),
    and skips the initial cached snapshot at integration startup. Once a matching
    modem record arrives, merge_messages() replaces this uncertainty with tag 2/3.
    """
    now = now or datetime.now(UTC)
    if now.tzinfo is None or now.utcoffset() is None:
        return False
    current = now.timestamp()
    changed = False
    for key, record in records.items():
        if (
            not key.startswith("local:")
            or record.get("router_key")
            or record.get("status") != "sent_to_modem"
        ):
            continue
        sent_at = timestamp_key(record.get("date"))
        if sent_at <= 0 or current - sent_at < CONFIRMATION_GRACE_SECONDS:
            continue
        last_check = timestamp_key(record.get("confirmation_checked_at"))
        if last_check and current - last_check < CONFIRMATION_POLL_GAP_SECONDS:
            continue
        checks = record.get("confirmation_misses", 0)
        if not isinstance(checks, int) or checks < 0:
            checks = 0
        checks = min(CONFIRMATION_MISSED_POLLS, checks + 1)
        record["confirmation_misses"] = checks
        record["confirmation_checked_at"] = now.isoformat()
        if checks >= CONFIRMATION_MISSED_POLLS:
            record["status"] = "unconfirmed_router"
        changed = True
    return changed


def new_incoming_records(
    known_ids: set[str], records: dict[str, dict[str, Any]]
) -> list[dict[str, Any]]:
    """Newly imported inbound messages; changes to existing rows never alert."""
    return sorted(
        (
            record
            for record_id, record in records.items()
            if record_id not in known_ids and record.get("direction") == "in"
        ),
        key=lambda item: timestamp_key(item.get("date")),
    )
