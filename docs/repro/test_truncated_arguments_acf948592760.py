"""Regression test for StreamCheck's diagnosis. Run with python -m unittest discover."""
import unittest
from pathlib import Path

from streamcheck import Case, analyze


class TestReplay(unittest.TestCase):
    def test_recorded_diagnosis(self):
        case = Case.read(Path(__file__).with_name("truncated_arguments_acf948592760.case.json"))
        result = analyze(case, ignore_ids=False, require_baseline=False)
        self.assertEqual(result.signature, (('INVALID_ARGUMENTS', 0, 0, None),))


if __name__ == "__main__":
    unittest.main()
