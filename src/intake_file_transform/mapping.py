"""Detect fictional intake layouts and map them onto a shared row shape."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd

CANONICAL_FIELDS = (
    "applicant_name",
    "email",
    "plot_code",
    "session_date",
    "hours",
    "notes",
)

# Each layout is a volunteer-desk export invented for this demo.
LAYOUTS: dict[str, dict[str, str]] = {
    "plot_desk_csv": {
        "PlotCode": "plot_code",
        "ApplicantName": "applicant_name",
        "Email": "email",
        "SessionDate": "session_date",
        "HoursRequested": "hours",
        "Notes": "notes",
    },
    "volunteer_desk_xlsx": {
        "Name": "applicant_name",
        "Contact": "email",
        "When": "session_date",
        "Slot Hours": "hours",
        "Plot": "plot_code",
        "Comment": "notes",
    },
}


@dataclass(frozen=True)
class LoadedFile:
    path: Path
    layout: str
    rows: list[dict[str, Any]]
    file_issue: str | None = None


def _normalise_headers(columns: list[str]) -> list[str]:
    return [str(col).strip() for col in columns]


def detect_tabular_layout(columns: list[str]) -> str | None:
    headers = set(_normalise_headers(columns))
    for layout, mapping in LAYOUTS.items():
        if set(mapping).issubset(headers):
            return layout
    return None


def _frame_to_rows(frame: pd.DataFrame) -> list[dict[str, Any]]:
    frame = frame.copy()
    frame.columns = _normalise_headers([str(col) for col in frame.columns])
    frame = frame.where(frame.notna(), None)
    return frame.to_dict(orient="records")


def load_intake_file(path: Path) -> LoadedFile:
    suffix = path.suffix.lower()
    try:
        if suffix == ".json":
            return _load_kiosk_json(path)
        if suffix == ".csv":
            frame = pd.read_csv(path, dtype=object, encoding="utf-8-sig")
        elif suffix in {".xlsx", ".xls"}:
            frame = pd.read_excel(path, dtype=object, engine="openpyxl")
        else:
            return LoadedFile(path, "unknown", [], "unsupported file type")
    except Exception as exc:  # noqa: BLE001 — surface read failures as exceptions
        return LoadedFile(path, "unknown", [], f"could not read file: {exc}")

    layout = detect_tabular_layout(list(frame.columns))
    if layout is None:
        return LoadedFile(path, "unknown", [], "unknown layout")
    return LoadedFile(path, layout, _frame_to_rows(frame))


def _load_kiosk_json(path: Path) -> LoadedFile:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        return LoadedFile(path, "unknown", [], f"could not read file: {exc}")

    submissions = payload.get("submissions") if isinstance(payload, dict) else None
    if not isinstance(submissions, list):
        return LoadedFile(path, "unknown", [], "unknown layout")

    rows: list[dict[str, Any]] = []
    for item in submissions:
        if not isinstance(item, dict):
            rows.append({})
            continue
        person = item.get("person") or {}
        booking = item.get("booking") or {}
        rows.append(
            {
                "applicant_name": person.get("full_name"),
                "email": person.get("mail"),
                "plot_code": booking.get("plot"),
                "session_date": booking.get("date"),
                "hours": booking.get("hours"),
                "notes": item.get("note"),
            }
        )
    return LoadedFile(path, "kiosk_json", rows)


def to_canonical(row: dict[str, Any], layout: str) -> dict[str, Any]:
    if layout == "kiosk_json":
        mapping = {field: field for field in CANONICAL_FIELDS}
    else:
        mapping = LAYOUTS[layout]

    canonical = {field: "" for field in CANONICAL_FIELDS}
    for source_key, target in mapping.items():
        value = row.get(source_key)
        if value is None or (isinstance(value, float) and pd.isna(value)):
            canonical[target] = ""
        else:
            canonical[target] = value
    return canonical
