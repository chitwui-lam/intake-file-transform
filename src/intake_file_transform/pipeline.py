"""Run intake files through mapping, checks, register, and exception lists."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd
import yaml

from .checks import booking_key, normalised_values, validate_row
from .mapping import LoadedFile, load_intake_file, to_canonical

REGISTER_COLUMNS = [
    "record_id",
    "applicant_name",
    "email",
    "plot_code",
    "session_date",
    "hours",
    "notes",
    "source_file",
    "source_layout",
]

EXCEPTION_COLUMNS = [
    "source_file",
    "source_layout",
    "row_number",
    "field",
    "issue",
    "raw_value",
    "applicant_name",
]


def load_rules(path: Path) -> dict[str, Any]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def discover_files(input_dir: Path) -> list[Path]:
    files = [
        path
        for path in sorted(input_dir.iterdir())
        if path.is_file() and not path.name.startswith(".")
    ]
    return files


def _exception_row(
    loaded: LoadedFile,
    *,
    row_number: str,
    field: str,
    issue: str,
    raw_value: str,
    applicant_name: str,
) -> dict[str, str]:
    return {
        "source_file": loaded.path.name,
        "source_layout": loaded.layout,
        "row_number": row_number,
        "field": field,
        "issue": issue,
        "raw_value": raw_value,
        "applicant_name": applicant_name,
    }


def transform(input_dir: Path, rules: dict[str, Any]) -> dict[str, Any]:
    files = discover_files(input_dir)
    accepted: list[dict[str, Any]] = []
    exceptions: list[dict[str, str]] = []
    seen_keys: set[tuple[str, str]] = set()
    rows_read = 0

    for path in files:
        loaded = load_intake_file(path)
        if loaded.file_issue:
            exceptions.append(
                _exception_row(
                    loaded,
                    row_number="",
                    field="layout",
                    issue=loaded.file_issue,
                    raw_value="",
                    applicant_name="",
                )
            )
            continue

        for index, raw in enumerate(loaded.rows, start=2):
            rows_read += 1
            canonical = to_canonical(raw, loaded.layout)
            values = normalised_values(canonical)
            issues = validate_row(canonical, rules)
            display_name = values["applicant_name"]

            if issues:
                for item in issues:
                    exceptions.append(
                        _exception_row(
                            loaded,
                            row_number=str(index),
                            field=item["field"],
                            issue=item["issue"],
                            raw_value=item["raw_value"],
                            applicant_name=display_name,
                        )
                    )
                continue

            key = booking_key(values)
            if key in seen_keys:
                exceptions.append(
                    _exception_row(
                        loaded,
                        row_number=str(index),
                        field="plot_code+session_date",
                        issue="duplicate plot and session date",
                        raw_value=f"{key[0]} {key[1]}",
                        applicant_name=display_name,
                    )
                )
                continue

            seen_keys.add(key)
            accepted.append(
                {
                    "record_id": f"R-{len(accepted) + 1:04d}",
                    **values,
                    "source_file": loaded.path.name,
                    "source_layout": loaded.layout,
                }
            )

    return {
        "files": len(files),
        "rows_read": rows_read,
        "accepted": accepted,
        "exceptions": exceptions,
    }


def write_outputs(result: dict[str, Any], output_dir: Path) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    register_path = output_dir / "register.csv"
    exceptions_path = output_dir / "exceptions.csv"
    pd.DataFrame(result["accepted"], columns=REGISTER_COLUMNS).to_csv(
        register_path, index=False
    )
    pd.DataFrame(result["exceptions"], columns=EXCEPTION_COLUMNS).to_csv(
        exceptions_path, index=False
    )
    return register_path, exceptions_path


def format_summary(result: dict[str, Any], register_path: Path, exceptions_path: Path) -> str:
    lines = [
        "Willowmere Community Garden — intake transform (fictional sample)",
        (
            f"Files: {result['files']}  Rows read: {result['rows_read']}  "
            f"Accepted: {len(result['accepted'])}  Exceptions: {len(result['exceptions'])}"
        ),
        "",
        f"Wrote {register_path}",
        f"Wrote {exceptions_path}",
    ]
    if result["exceptions"]:
        lines.append("")
        lines.append("Exceptions:")
        for item in result["exceptions"]:
            location = item["source_file"]
            if item["row_number"]:
                location = f"{location}:{item['row_number']}"
            lines.append(
                f"  {location}  [{item['field']}] {item['issue']}"
                + (f" ({item['raw_value']})" if item["raw_value"] else "")
            )
    return "\n".join(lines)
