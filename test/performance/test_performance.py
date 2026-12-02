"""PERFORMANCE TESTS - speed of the real IREM System (real database, real YOLO, real camera and Arduino).

Run:  python -m unittest discover -s test/performance -v
Every test prints [PERF] name: time and checks it against a budget (written at the top, change them if needed).
Main requirement: one monitoring cycle must finish inside config.ANALYSIS_INTERVAL (2 seconds).
Tests that need YOLO / the camera / the Arduino are skipped (with the reason) if it is not available.
"""
import glob
import importlib.util
import os
import sqlite3
import statistics
import sys
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import ROOT, make_irem, temp_db_file           # noqa: E402
import config                                              # noqa: E402
from database import Database                              # noqa: E402

# ---------------- budgets (seconds) ----------------
SAVE_READING_BUDGET = 0.1                  # average time to save one reading
QUERY_BUDGET = 0.2                         # one dashboard query on a database with 5000 readings
YOLO_BUDGET = config.ANALYSIS_INTERVAL     # YOLO must analyze one image faster than the analysis interval
CYCLE_BUDGET = config.ANALYSIS_INTERVAL    # a full real cycle (camera + YOLO + database + barrier)


def report(name, value, unit="ms"):
    print(f"\n[PERF] {name}: {value:.2f} {unit}", file=sys.stderr)


def timed(function, repeat=1):
    times = []
    for _ in range(repeat):
        start = time.perf_counter()
        function()
        times.append(time.perf_counter() - start)
    return times


class TestDatabasePerformance(unittest.TestCase):
    def setUp(self):
        self.path = temp_db_file()
        self.db = Database(self.path)

    # ---- Rawan: FR10: dashboard queries ----
    def test_dashboard_queries_on_big_database(self):
        """retrieveData / getStats / getReport / getDecisions | 5000 readings | each query under the budget"""
        stamp = time.strftime("%Y-%m-%d %H:%M:%S")
        with sqlite3.connect(self.path) as conn:                         # fast fill, only to prepare the load
            conn.execute("INSERT OR REPLACE INTO CameraSystem VALUES (1, 'Main Road', 'Connected', ?)", (stamp,))
            conn.executemany("INSERT INTO TrafficData (cameraID, vehicleCount, congestionLevel, location, timestamp) "
                             "VALUES (1, ?, ?, 'Main Road', ?)",
                             [(i % 9, "Congested" if i % 9 >= 5 else "Not Congested", stamp) for i in range(5000)])
            conn.executemany("INSERT INTO IREMSystem (dataID, barrierID, analysisResult, decision, source, confirmed, timestamp) "
                             "VALUES (?, 1, 'Congested', 'CLOSE', 'AUTO', 1, ?)", [(i + 1, stamp) for i in range(500)])
        queries = {"retrieveData(100)": lambda: self.db.retrieveData(100), "getStats": self.db.getStats,
                   "getReport(5)": lambda: self.db.getReport(5), "getDecisions(10)": lambda: self.db.getDecisions(10)}
        for name, query in queries.items():
            average = statistics.mean(timed(query, repeat=20))
            report(name, average * 1000)
            self.assertLess(average, QUERY_BUDGET, name)
        self.assertEqual(self.db.getStats()["total"], 5000)


IMAGES = sorted(glob.glob(os.path.join(ROOT, "evaluation", "images", "*.jpg")))[:10]


@unittest.skipUnless(importlib.util.find_spec("ultralytics"), "ultralytics is not installed")
@unittest.skipUnless(os.path.exists(os.path.join(ROOT, config.YOLO_MODEL)), f"{config.YOLO_MODEL} not found")
@unittest.skipUnless(IMAGES, "no images in evaluation/images")
class TestYoloPerformance(unittest.TestCase):
    def test_yolo_speed(self):
        """analyzeTraffic | real YOLO, 10 saved camera images (after 1 warm-up) | average under ANALYSIS_INTERVAL"""
        import cv2
        old_dir = os.getcwd()
        os.chdir(ROOT)
        self.addCleanup(os.chdir, old_dir)
        irem = make_irem(self)
        frames = [cv2.imread(p) for p in IMAGES]
        start = time.perf_counter()
        irem.analyzeTraffic(frames[0])                                   # loads the model + warm-up
        report("YOLO load + first image", (time.perf_counter() - start) * 1000)
        times = [t for frame in frames for t in timed(lambda f=frame: irem.analyzeTraffic(f))]
        report("YOLO average per image", statistics.mean(times) * 1000)
        report("YOLO slowest image", max(times) * 1000)
        self.assertLess(statistics.mean(times), YOLO_BUDGET)


class TestRealCyclePerformance(unittest.TestCase):
    def test_real_monitoring_cycle(self):
        """run x5 | real camera + YOLO + database + Arduino | average cycle time under ANALYSIS_INTERVAL"""
        if not importlib.util.find_spec("ultralytics"):
            self.skipTest("ultralytics is not installed")
        old_dir = os.getcwd()
        os.chdir(ROOT)
        self.addCleanup(os.chdir, old_dir)
        irem = make_irem(self)
        self.addCleanup(irem.stop)
        if irem.receiveRequestedImage() is None:
            self.skipTest("camera not connected")
        if not irem.barrier.connect():
            self.skipTest(f"Arduino not connected: {irem.barrier.lastConfirmation}")
        self.addCleanup(irem.barrier.openBarrier)                        # leave the exit open
        irem.run()                                                       # first cycle loads YOLO: not measured
        times = timed(irem.run, repeat=5)
        report("real monitoring cycle average", statistics.mean(times) * 1000)
        report("real monitoring cycle slowest", max(times) * 1000)
        self.assertLess(statistics.mean(times), CYCLE_BUDGET)

    def test_capture_speed(self):
        """captureImage x20 | real camera | every image is returned, the slowest one under ANALYSIS_INTERVAL (FR1)"""
        irem = make_irem(self)
        self.addCleanup(irem.stop)
        if irem.camera.captureImage() is None:
            self.skipTest("camera not connected")
        times, frames = [], []
        for _ in range(20):
            start = time.perf_counter()
            frames.append(irem.camera.captureImage())
            times.append(time.perf_counter() - start)
        report("captureImage average", statistics.mean(times) * 1000)
        report("captureImage slowest", max(times) * 1000)
        self.assertTrue(all(frame is not None for frame in frames))
        self.assertLess(max(times), CYCLE_BUDGET)


if __name__ == "__main__":
    unittest.main(verbosity=2)
