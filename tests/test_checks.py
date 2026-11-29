from intake_file_transform.checks import normalised_values, parse_date, validate_row


RULES = {
    "season_start": "2026-04-01",
    "season_end": "2026-10-31",
    "hours_min": 1,
    "hours_max": 4,
    "allowed_plots": ["A1", "B1", "C1"],
}


def _row(**overrides):
    base = {
        "applicant_name": "Mira Chen",
        "email": "mira.chen@example.com",
        "plot_code": "A1",
        "session_date": "2026-05-12",
        "hours": 2,
        "notes": "",
    }
    base.update(overrides)
    return base


def test_parse_date_accepts_several_office_formats():
    assert parse_date("2026-05-12").isoformat() == "2026-05-12"
    assert parse_date("18 May 2026").isoformat() == "2026-05-18"
    assert parse_date("2026/05/18").isoformat() == "2026-05-18"


def test_valid_row_has_no_issues():
    assert validate_row(_row(), RULES) == []


def test_required_fields_and_simple_rules():
    issues = {
        item["field"]: item["issue"]
        for item in validate_row(
            _row(
                applicant_name=" ",
                email="not-an-email",
                plot_code="Z9",
                session_date="2026-12-01",
                hours=9,
            ),
            RULES,
        )
    }
    assert issues["applicant_name"] == "required"
    assert issues["email"] == "invalid format"
    assert issues["plot_code"] == "not in allowed list"
    assert issues["session_date"] == "outside booking season"
    assert "must be between" in issues["hours"]


def test_normalised_values_trim_and_case():
    values = normalised_values(
        _row(
            applicant_name="  Mira Chen ",
            email="Mira.Chen@example.com",
            plot_code="a1",
            session_date="12 May 2026",
            hours="2",
        )
    )
    assert values["email"] == "mira.chen@example.com"
    assert values["plot_code"] == "A1"
    assert values["session_date"] == "2026-05-12"
    assert values["hours"] == 2
