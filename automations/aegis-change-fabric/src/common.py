"""Shared, deterministic primitives for the AEGIS change fabric."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from typing import Any


def canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def calculate_plan_hash(plan: dict[str, Any]) -> str:
    immutable_plan = {key: value for key, value in plan.items() if key != "planHash"}
    return hashlib.sha256(canonical_json(immutable_plan).encode("utf-8")).hexdigest()


def assert_plan_integrity(plan: dict[str, Any]) -> None:
    expected = plan.get("planHash", "")
    actual = calculate_plan_hash(plan)
    if not expected or expected != actual:
        raise ValueError("Plan integrity check failed")


def utc_now() -> datetime:
    return datetime.now(UTC)


def isoformat(value: datetime) -> str:
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def parse_time(value: str) -> datetime:
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        raise ValueError("Timestamp must include a timezone")
    return parsed.astimezone(UTC)


def response(status_code: int, body: dict[str, Any]) -> dict[str, Any]:
    return {
        "statusCode": status_code,
        "headers": {"content-type": "application/json"},
        "body": canonical_json(body),
    }
