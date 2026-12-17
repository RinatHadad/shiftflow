"""Synthetic checker tests. These do not invoke an IDE or use employee data."""

import subprocess
import sys
import unittest
from pathlib import Path

CHECK = Path(__file__).with_name("check_rest.py")
VALID = "R3 verdicts: FAIL PASS PASS\n"


class CheckRestTest(unittest.TestCase):
    def check(self, text, exit_status, gaps=(28799, 28800, 28801)):
        result = subprocess.run(
            [sys.executable, str(CHECK), "8", *map(str, gaps)],
            input=text,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, exit_status, result.stderr)

    def test_exact_decisions_in_longer_response(self):
        self.check("Case table\n" + VALID + "Trace lines\n", 0)

    def test_rounded_hours_used_by_mistake(self):
        self.check("R3 verdicts: PASS PASS PASS\n", 1)

    def test_no_verdict(self):
        self.check("No test results here", 2)

    def test_contradictory_verdicts(self):
        self.check(VALID + "R3 verdicts: PASS PASS PASS\n", 2)

    def test_invalid_threshold_or_order(self):
        for gaps in [(-1, 28800, 28801), (28799, 28800, 28800), (28799, 28801, 28802)]:
            with self.subTest(gaps=gaps):
                self.check(VALID, 2, gaps)


if __name__ == "__main__":
    unittest.main()
