"""UNIT TESTS - Database class and sign-up validation (FR8 store data, FR9 officer login).

Run:  python -m unittest discover -s test/unit -v
Each test = one test case: input -> expected result -> PASS / FAIL.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import temp_db_file                          # noqa: E402
from database import Database, hash_password, validate_sign_up   # noqa: E402


class TestStoringData(unittest.TestCase):
    def setUp(self):
        self.db = Database(temp_db_file())

    # ---- Refaa: FR11: the officer's manual open / close is logged ----
    def test_officer_action_logged(self):
        """logAction | officer 1 presses CLOSE, then OPEN | 2 rows saved in the Dashboard table (CLOSE, OPEN)"""
        officer_id = self.db.checkLogin("officer", "irem-demo")["officerID"]
        self.db.logAction(officer_id, "CLOSE")
        self.db.logAction(officer_id, "OPEN")
        rows = self.db.query("SELECT control FROM Dashboard WHERE officerID = ? ORDER BY viewID", (officer_id,))
        self.assertEqual([r["control"] for r in rows], ["CLOSE", "OPEN"])

if __name__ == "__main__":
    unittest.main(verbosity=2)
