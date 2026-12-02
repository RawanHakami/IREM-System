"""Database class - saveData() / retrieveData() for the IREM System (SQLite)."""
import os
import hmac
import re
import hashlib
import sqlite3
from contextlib import contextmanager
from datetime import datetime

import config

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def hash_password(password, salt=None):
    """Passwords are stored hashed, never as plain text (FR9 secure credentials)."""
    salt = salt or os.urandom(16).hex()
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 100_000)
    return f"{salt}${digest.hex()}"


def validate_sign_up(username, email, password, confirm):
    """Invalid input checks for a new account. Returns the error message, or None if the input is valid."""
    if not username or not email or not password:
        return "Please fill in all the fields."
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return "Please enter a valid email."
    if len(password) < 6:
        return "The password must be at least 6 characters."
    if password != confirm:
        return "The passwords do not match."
    return None


class Database:
    def __init__(self, db_file):
        self.path = os.path.join(BASE_DIR, db_file)
        with open(os.path.join(BASE_DIR, "database", "schema.sql"), encoding="utf-8") as f:
            self.execute_script(f.read())
        if not self.query("SELECT 1 FROM TrafficOfficer"):          # first run -> default officer
            self.addOfficer(*config.DEFAULT_OFFICER)

    # ---------- helpers ----------
    @contextmanager
    def connect(self):
        conn = sqlite3.connect(self.path, timeout=10)
        conn.row_factory = sqlite3.Row            # rows behave like dictionaries
        try:
            with conn:                            # commit automatically
                yield conn
        finally:
            conn.close()

    def execute(self, sql, params=()):
        with self.connect() as conn:
            return conn.execute(sql, params).lastrowid

    def execute_script(self, sql):
        with self.connect() as conn:
            conn.executescript(sql)

    def query(self, sql, params=()):
        with self.connect() as conn:
            return [dict(row) for row in conn.execute(sql, params).fetchall()]

    # ---------- FR8: store traffic data for report generation ----------
    def saveData(self, camera_id, vehicle_count, level, location, camera_status):
        self.execute("INSERT OR REPLACE INTO CameraSystem VALUES (?, ?, ?, ?)",
                     (camera_id, location, camera_status, now()))
        return self.execute("""INSERT INTO TrafficData (cameraID, vehicleCount, congestionLevel, location, timestamp)
                               VALUES (?, ?, ?, ?, ?)""", (camera_id, vehicle_count, level, location, now()))

    def saveDecision(self, data_id, barrier_id, level, decision, source, confirmed):
        self.execute("""INSERT INTO IREMSystem (dataID, barrierID, analysisResult, decision, source, confirmed, timestamp)
                        VALUES (?, ?, ?, ?, ?, ?, ?)""", (data_id, barrier_id, level, decision, source, int(confirmed), now()))

    def updateBarrier(self, barrier_id, location, status):
        self.execute("INSERT OR REPLACE INTO Barrier VALUES (?, ?, ?)", (barrier_id, location, status))

    # ---------- FR8: retrieve the stored data for reports ----------
    def retrieveData(self, limit=100):
        return self.query("""SELECT timestamp, location, vehicleCount, congestionLevel
                             FROM TrafficData ORDER BY dataID DESC LIMIT ?""", (limit,))

    def getDecisions(self, limit=10):
        return self.query("""SELECT timestamp AS Time, analysisResult AS Traffic, decision AS Decision, source AS Source,
                                    CASE confirmed WHEN 1 THEN 'Yes' ELSE 'No' END AS Confirmed
                             FROM IREMSystem ORDER BY logID DESC LIMIT ?""", (limit,))

    # ---------- FR10: data for the dashboard ----------
    def getReport(self, limit=5):
        """Decisions with the vehicle count - for the Reports & History table."""
        return self.query("""SELECT i.barrierID, t.vehicleCount, i.analysisResult, i.decision, i.source, i.timestamp
                             FROM IREMSystem i LEFT JOIN TrafficData t ON t.dataID = i.dataID
                             ORDER BY i.logID DESC LIMIT ?""", (limit,))

    def getStats(self):
        """Today's totals for the top cards."""
        return self.query("""SELECT COUNT(*) AS total,
                                    SUM(congestionLevel = 'Congested') AS congested,
                                    SUM(congestionLevel = 'Not Congested') AS normal
                             FROM TrafficData WHERE substr(timestamp, 1, 10) = ?""", (now()[:10],))[0]

    # ---------- FR9: officer login ----------
    def checkLogin(self, username, password):
        rows = self.query("SELECT * FROM TrafficOfficer WHERE username = ?", (username,))
        if rows:
            salt = rows[0]["password"].split("$")[0]
            if hmac.compare_digest(hash_password(password, salt), rows[0]["password"]):
                return rows[0]
        return None

    def addOfficer(self, username, password, email):
        """Create a new officer account. Returns False if the user ID is already taken."""
        try:
            self.execute("INSERT INTO TrafficOfficer (username, password, email) VALUES (?, ?, ?)",
                         (username, hash_password(password), email))
            return True
        except sqlite3.IntegrityError:
            # SPECIFIC: username is UNIQUE in the table -> this user ID already exists
            return False

    def logAction(self, officer_id, control):
        self.execute("INSERT INTO Dashboard (officerID, control, timestamp) VALUES (?, ?, ?)",
                     (officer_id, control, now()))
