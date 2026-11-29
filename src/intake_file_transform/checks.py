"""Simple field and uniqueness checks for the fictional garden register."""

from __future__ import annotations

import re
from datetime import date, datetime
from typing import Any

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
DATE_FORMATS = ("%Y-%m-%d", "%d %B %Y", "%d %b %Y", "%Y/%m/%d", "%d/%m/%Y")


def _as_text(value: Any) -> str:
    if value is None or (isinstance(value, float) and value != value):
        return ""
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    text = str(value).strip()
    if text.lower() in {"", "nan", "none"}:
        return ""
    return text


def parse_date(value: Any) -> date | None:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = _as_text(value)
    if not text:
        return None
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None


def parse_hours(value: Any) -> int | None:
    text = _as_text(value)
    if not text:
        return None
    try:
        number = float(text)
    except ValueError:
        return None
    if not number.is_integer():
        return None
    return int(number)


def validate_row(canonical: dict[str, Any], rules: dict[str, Any]) -> list[dict[str, str]]:
    issues: list[dict[str, str]] = []

    name = _as_text(canonical.get("applicant_name"))
    if not name:
        issues.append(
            {"field": "applicant_name", "issue": "required", "raw_value": name}
        )

    email = _as_text(canonical.get("email")).lower()
    if not email:
        issues.append({"field": "email", "issue": "required", "raw_value": email})
    elif EMAIL_PATTERN.fullmatch(email) is None:
        issues.append(
            {"field": "email", "issue": "invalid format", "raw_value": email}
        )

    plot = _as_text(canonical.get("plot_code")).upper()
    allowed = {str(item).upper() for item in rules.get("allowed_plots") or []}
    if not plot:
        issues.append({"field": "plot_code", "issue": "required", "raw_value": plot})
    elif plot not in allowed:
        issues.append(
            {
                "field": "plot_code",
                "issue": "not in allowed list",
                "raw_value": plot,
            }
        )

    session = parse_date(canonical.get("session_date"))
    raw_date = _as_text(canonical.get("session_date"))
    if session is None:
        issues.append(
            {
                "field": "session_date",
                "issue": "required or unreadable",
                "raw_value": raw_date,
            }
        )
    else:
        season_start = date.fromisoformat(str(rules["season_start"]))
        season_end = date.fromisoformat(str(rules["season_end"]))
        if session < season_start or session > season_end:
            issues.append(
                {
                    "field": "session_date",
                    "issue": "outside booking season",
                    "raw_value": session.isoformat(),
                }
            )

    hours = parse_hours(canonical.get("hours"))
    raw_hours = _as_text(canonical.get("hours"))
    hours_min = int(rules["hours_min"])
    hours_max = int(rules["hours_max"])
    if hours is None:
        issues.append(
            {
                "field": "hours",
                "issue": "required or not a whole number",
                "raw_value": raw_hours,
            }
        )
    elif hours < hours_min or hours > hours_max:
        issues.append(
            {
                "field": "hours",
                "issue": f"must be between {hours_min} and {hours_max}",
                "raw_value": str(hours),
            }
        )

    return issues


def normalised_values(canonical: dict[str, Any]) -> dict[str, Any]:
    session = parse_date(canonical.get("session_date"))
    hours = parse_hours(canonical.get("hours"))
    return {
        "applicant_name": _as_text(canonical.get("applicant_name")),
        "email": _as_text(canonical.get("email")).lower(),
        "plot_code": _as_text(canonical.get("plot_code")).upper(),
        "session_date": session.isoformat() if session else "",
        "hours": hours if hours is not None else "",
        "notes": _as_text(canonical.get("notes")),
    }


def booking_key(values: dict[str, Any]) -> tuple[str, str]:
    return str(values["plot_code"]), str(values["session_date"])
