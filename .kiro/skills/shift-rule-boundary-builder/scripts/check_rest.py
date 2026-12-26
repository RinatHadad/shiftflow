"""Check a captured Skill verdict without importing or running ShiftFlow."""

import argparse
import re
import sys


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("hours", type=int, choices=range(25))
    parser.add_argument("seconds", nargs=3, type=int)
    args = parser.parse_args()
    gaps = args.seconds
    limit = args.hours * 3600
    if min(gaps) < 0 or not gaps[0] < gaps[1] < gaps[2] or gaps[1] != limit:
        parser.error("Supply non-negative gaps below, at and above a positive rest limit")
    lines = re.findall(r"^R3 verdicts:[ \t]*([^\n]*)$", sys.stdin.read(), re.MULTILINE)
    if len(lines) != 1:
        parser.error("Expected one plain line beginning with R3 verdicts:")
    actual = lines[0].replace(",", " ").split()
    expected = ["FAIL" if seconds < limit else "PASS" for seconds in gaps]
    if actual != expected:
        print(f"Mismatch. Expected {expected}, received {actual}", file=sys.stderr)
        return 1
    print("All three R3 decisions match the exact elapsed gaps.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
