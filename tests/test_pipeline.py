import json
from pathlib import Path

import pandas as pd
from openpyxl import Workbook

from intake_file_transform.cli import main
from intake_file_transform.pipeline import load_rules, transform

RULES = {
    "season_start": "2026-04-01",
    "season_end": "2026-10-31",
    "hours_min": 1,
    "hours_max": 4,
    "allowed_plots": ["A1", "B1", "C3"],
}


def _write_xlsx(path: Path, rows: list[list[object]]) -> None:
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(["Name", "Contact", "When", "Slot Hours", "Plot", "Comment"])
    for row in rows:
        sheet.append(row)
    workbook.save(path)


def test_csv_xlsx_and_json_are_normalised_into_one_register(tmp_path: Path):
    input_dir = tmp_path / "in"
    input_dir.mkdir()
    (input_dir / "plot_desk.csv").write_text(
        "PlotCode,ApplicantName,Email,SessionDate,HoursRequested,Notes\n"
        "A1,Mira Chen,mira.chen@example.com,2026-05-12,2,Water round\n",
        encoding="utf-8",
    )
    _write_xlsx(
        input_dir / "volunteer_desk.xlsx",
        [["Anika Shah", "anika.shah@example.com", "18 May 2026", 2, "B1", "Path mulch"]],
    )
    (input_dir / "kiosk_export.json").write_text(
        json.dumps(
            {
                "desk": "kiosk",
                "submissions": [
                    {
                        "person": {
                            "full_name": "Priya Nair",
                            "mail": "priya.nair@example.com",
                        },
                        "booking": {"plot": "C3", "date": "2026-06-02", "hours": 2},
                        "note": "Seed swap",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    result = transform(input_dir, RULES)
    plots = {row["plot_code"] for row in result["accepted"]}
    layouts = {row["source_layout"] for row in result["accepted"]}
    assert plots == {"A1", "B1", "C3"}
    assert layouts == {"plot_desk_csv", "volunteer_desk_xlsx", "kiosk_json"}
    assert result["exceptions"] == []


def test_unknown_layout_is_a_file_exception(tmp_path: Path):
    input_dir = tmp_path / "in"
    input_dir.mkdir()
    (input_dir / "notice_board.csv").write_text(
        "PostedBy,Message,Date\nHelper,Please book at the plot desk,2026-05-01\n",
        encoding="utf-8",
    )
    result = transform(input_dir, RULES)
    assert result["accepted"] == []
    assert result["exceptions"][0]["issue"] == "unknown layout"
    assert result["exceptions"][0]["source_file"] == "notice_board.csv"


def test_duplicates_and_failed_rows_go_to_exceptions(tmp_path: Path):
    input_dir = tmp_path / "in"
    input_dir.mkdir()
    (input_dir / "plot_desk.csv").write_text(
        "PlotCode,ApplicantName,Email,SessionDate,HoursRequested,Notes\n"
        "A1,Mira Chen,mira.chen@example.com,2026-05-12,2,First\n"
        "A1,Tomas Reed,tomas.reed@example.com,2026-05-12,2,Duplicate\n"
        "Z9,Anika Shah,anika.shah@example.com,2026-05-13,2,Unknown plot\n",
        encoding="utf-8",
    )
    result = transform(input_dir, RULES)
    assert len(result["accepted"]) == 1
    assert result["accepted"][0]["record_id"] == "R-0001"
    issues = {(item["field"], item["issue"]) for item in result["exceptions"]}
    assert ("plot_code+session_date", "duplicate plot and session date") in issues
    assert ("plot_code", "not in allowed list") in issues


def test_cli_writes_register_and_exceptions(tmp_path: Path):
    input_dir = tmp_path / "in"
    output_dir = tmp_path / "out"
    input_dir.mkdir()
    (input_dir / "plot_desk.csv").write_text(
        "PlotCode,ApplicantName,Email,SessionDate,HoursRequested,Notes\n"
        "A1,Mira Chen,mira.chen@example.com,2026-05-12,2,Ok\n"
        ",Luca Ortega,luca.ortega@example.com,2026-05-14,2,Missing plot\n",
        encoding="utf-8",
    )
    rules_path = tmp_path / "rules.yaml"
    rules_path.write_text(
        "season_start: '2026-04-01'\n"
        "season_end: '2026-10-31'\n"
        "hours_min: 1\n"
        "hours_max: 4\n"
        "allowed_plots:\n  - A1\n",
        encoding="utf-8",
    )

    code = main(
        [
            "--input-dir",
            str(input_dir),
            "--rules",
            str(rules_path),
            "--output-dir",
            str(output_dir),
        ]
    )
    assert code == 0
    register = pd.read_csv(output_dir / "register.csv")
    exceptions = pd.read_csv(output_dir / "exceptions.csv")
    assert list(register["plot_code"]) == ["A1"]
    assert list(exceptions["field"]) == ["plot_code"]


def test_bundled_samples_split_accepted_and_exceptions():
    root = Path(__file__).resolve().parents[1]
    result = transform(root / "samples", load_rules(root / "rules.yaml"))

    assert result["files"] == 4
    assert len(result["accepted"]) >= 8
    assert len(result["exceptions"]) >= 8
    layouts = {row["source_layout"] for row in result["accepted"]}
    assert "plot_desk_csv" in layouts
    assert "volunteer_desk_xlsx" in layouts
    assert "kiosk_json" in layouts
    assert any(item["source_file"] == "notice_board.csv" for item in result["exceptions"])
