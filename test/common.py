"""Shared helpers for the IREM tests. Nothing here is fake: the tests use the real classes, the real YOLO model
and the real camera / Arduino. Only the DATABASE is temporary, so irem.db (the real data) is never touched."""
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))      # the IREM_System folder
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import config                                   # noqa: E402
from irem_system import IREM_System             # noqa: E402


def temp_db_file():
    """Path of a new empty database file."""
    return os.path.join(tempfile.mkdtemp(), "test.db")


def make_irem(test_case):
    """A real IREM_System on a temporary database (config.DB_FILE is restored after the test).
    Nothing is opened until a method needs it (the camera, Arduino and YOLO start only when used)."""
    old_db = config.DB_FILE
    config.DB_FILE = temp_db_file()
    test_case.addCleanup(setattr, config, "DB_FILE", old_db)
    return IREM_System()
