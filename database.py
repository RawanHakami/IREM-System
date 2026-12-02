"""Database class - saveData() / retrieveData() for the IREM System (SQLite)."""
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


class Database:
    def __init__(self, db_file):
        self.path = os.path.join(BASE_DIR, db_file)
        with open(os.path.join(BASE_DIR, "database", "schema.sql"), encoding="utf-8") as f:
            self.execute_script(f.read())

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
