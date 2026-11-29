from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .pipeline import format_summary, load_rules, transform, write_outputs


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Check and normalise fictional multi-format intake files, "
            "then write a register and an exception list."
        )
    )
    parser.add_argument(
        "--input-dir",
        default="samples",
        help="Directory of sample intake files (default: samples)",
    )
    parser.add_argument(
        "--rules",
        default="rules.yaml",
        help="YAML rules file (default: rules.yaml)",
    )
    parser.add_argument(
        "--output-dir",
        default="output",
        help="Directory for register.csv and exceptions.csv (default: output)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    input_dir = Path(args.input_dir)
    rules_path = Path(args.rules)
    output_dir = Path(args.output_dir)

    if not input_dir.is_dir():
        print(f"Input directory not found: {input_dir}", file=sys.stderr)
        return 2
    if not rules_path.is_file():
        print(f"Rules file not found: {rules_path}", file=sys.stderr)
        return 2

    result = transform(input_dir, load_rules(rules_path))
    register_path, exceptions_path = write_outputs(result, output_dir)
    print(format_summary(result, register_path, exceptions_path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
