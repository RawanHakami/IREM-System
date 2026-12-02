"""UNIT TESTS - IREM_System decision logic (FR3 congestion status, FR4 automatic decision).

Run:  python -m unittest discover -s test/unit -v
No YOLO, camera or Arduino is opened: only predictCongestion() and makeDecision() are tested.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import make_irem                              # noqa: E402
import config                                             # noqa: E402


class TestCongestionAndDecision(unittest.TestCase):
    def setUp(self):
        self.irem = make_irem(self)                       # threshold = 5, stable frames = 3

    def readings(self, counts):
        level = None
        for count in counts:
            level = self.irem.predictCongestion(count)
        return level

    def test_congested(self):
        """predictCongestion | 7, 7, 7 vehicles | Congested"""
        self.assertEqual(self.readings([7, 7, 7]), "Congested")

    def test_not_congested(self):
        """predictCongestion | 2, 2, 2 vehicles | Not Congested"""
        self.assertEqual(self.readings([2, 2, 2]), "Not Congested")

    def test_boundary_equal_threshold(self):
        """predictCongestion | 5, 5, 5 vehicles (= threshold) | Congested"""
        self.assertEqual(self.readings([5, 5, 5]), "Congested")

    def test_boundary_below_threshold(self):
        """predictCongestion | 4, 4, 4 vehicles (threshold - 1) | Not Congested"""
        self.assertEqual(self.readings([4, 4, 4]), "Not Congested")

    def test_not_stable_yet(self):
        """predictCongestion | one reading of 7 only | Waiting (not stable yet)"""
        self.assertEqual(self.readings([7]), "Waiting")

    def test_flicker_ignored(self):
        """predictCongestion | 2,2,2 then 7,2,7 | stays Not Congested (no flicker)"""
        self.assertEqual(self.readings([2, 2, 2, 7, 2, 7]), "Not Congested")

    def test_status_changes_after_stable_readings(self):
        """predictCongestion | 0,0,0 then 9,9,9 | Not Congested first, then Congested after 3 stable readings"""
        self.assertEqual(self.readings([0, 0, 0]), "Not Congested")
        self.assertEqual(self.readings([9, 9]), "Not Congested")          # only 2 readings of the new result
        self.assertEqual(self.readings([9]), "Congested")                  # the 3rd one changes the status

    def test_decision_close(self):
        """makeDecision | Congested | CLOSE"""
        self.assertEqual(self.irem.makeDecision("Congested"), "CLOSE")

    def test_decision_open(self):
        """makeDecision | Not Congested | OPEN"""
        self.assertEqual(self.irem.makeDecision("Not Congested"), "OPEN")

    def test_decision_waiting_keeps_open(self):
        """makeDecision | Waiting (status not stable yet) | OPEN (the exit is never closed before the status is stable)"""
        self.assertEqual(self.irem.makeDecision("Waiting"), "OPEN")

if __name__ == "__main__":
    unittest.main(verbosity=2)
