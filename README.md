# Intake File Transform

A small, runnable demo of a fictional intake path: messy office files in, a checked register out, and a list of exceptions for anything that fails.

Synthetic only. All names, plots, dates, and desk layouts are invented for this repository.

## What it shows

- Read three fictional intake layouts: CSV, XLSX, and JSON
- Map different column names onto one shared row shape
- Check required fields and simple rules (email, plot list, season dates, hours, uniqueness)
- Write accepted rows to a register
- List row-level and file-level exceptions

The bundled samples are intentionally messy, so the exception list is part of the expected result.

## Quick start

```bash
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pip install -e .
python -m intake_file_transform
pytest
```

Expected: `output/register.csv` and `output/exceptions.csv`, plus a short console summary. The sample set is meant to produce both accepted rows and exceptions.

```text
Willowmere Community Garden — intake transform (fictional sample)
Files: 4  Rows read: 20  Accepted: 9  Exceptions: 12

Wrote output/register.csv
Wrote output/exceptions.csv
```

## Fictional case

Willowmere Community Garden collects plot-session bookings from three volunteer desks. Each desk exports a different office file:

| Sample | Layout | Format |
|--------|--------|--------|
| `samples/plot_desk.csv` | Plot desk sheet | CSV |
| `samples/volunteer_desk.xlsx` | Volunteer desk sheet | XLSX |
| `samples/kiosk_export.json` | Kiosk export | JSON |
| `samples/notice_board.csv` | Not an intake sheet | CSV (rejected as a file) |

Rules live in `rules.yaml`: allowed plot codes, booking season, and hour limits.

## Layout

```text
samples/                 # fictional intake files
rules.yaml               # editable checks
src/intake_file_transform/
tests/
output/                  # written by the CLI (gitignored)
```

## Why this exists

Portfolio piece for roles that turn mixed spreadsheet intake into a repeatable check: one register, a visible exception list, and no manual copy-paste between layouts.

## Contact

Ray Lam (Chit Wui Lam)

- GitHub: [github.com/chitwui-lam](https://github.com/chitwui-lam)
- LinkedIn: [linkedin.com/in/ray-lam-0231a04b](https://www.linkedin.com/in/ray-lam-0231a04b)
- Email: [chitwui.lam@gmail.com](mailto:chitwui.lam@gmail.com)

## License

This repository is available under the [MIT License](LICENSE).
