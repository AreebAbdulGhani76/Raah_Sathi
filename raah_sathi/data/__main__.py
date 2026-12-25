"""Validate the canonical CSV and print the report: python -m raah_sathi.data"""

import sys

from raah_sathi.data import DataError, load_karachi_dataset


def main() -> int:
    # Some Windows consoles cannot print every character in a stop name.
    sys.stdout.reconfigure(errors="backslashreplace")
    try:
        report = load_karachi_dataset().report
    except DataError as error:
        report = error.report
    print(report.to_text())
    return 0 if report.ok else 1


if __name__ == "__main__":
    sys.exit(main())
