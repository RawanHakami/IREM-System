"""REAL HARDWARE TESTS - real Arduino + servo, real camera, real YOLO (nothing is faked).

Run:  python -m unittest discover -s test/integration -v        (from the IREM_System folder)
The servo moves on every run.
Before you run:  plug in the Arduino (barrier_controller.ino uploaded) and the camera, close the Streamlit app
and the Arduino Serial Monitor (the camera and the COM port can be used by one program only).
WARNING: the servo moves for real (OPEN / CLOSE) - keep the barrier free.
If a device is not connected, its tests are skipped and the reason is printed.
A temporary database is used, so irem.db is not changed.
"""
import os
import sys
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import ROOT, make_irem                          # noqa: E402
import config                                               # noqa: E402
from barrier import Barrier                                 # noqa: E402

os.chdir(ROOT)                                              # config.YOLO_MODEL is a relative path
RESPONSE_BUDGET = 3.0                                       # seconds: command -> servo moved -> confirmation


# ---- Abrar: FR5, FR6, FR7: real Arduino + servo ----
class TestRealArduino(unittest.TestCase):
    """Real Arduino Uno + servo through the real Barrier class."""

    @classmethod
    def setUpClass(cls):
        cls.barrier = Barrier(config.BARRIER_ID, config.SERIAL_PORT, config.BAUD_RATE)
        if not cls.barrier.connect():
            raise unittest.SkipTest(f"Arduino not connected: {cls.barrier.lastConfirmation}")

    @classmethod
    def tearDownClass(cls):
        if cls.barrier.isConnected():
            cls.barrier.openBarrier()                       # leave the exit open
            cls.barrier.close()

    def test_ping(self):
        """PING | real Arduino | answers OK:OPEN or OK:CLOSED"""
        self.assertTrue(self.barrier.sendConfirmation("PING"))
        self.assertIn(self.barrier.lastConfirmation, ("OK:OPEN", "OK:CLOSED"))

    def test_close_then_open(self):
        """closeBarrier / openBarrier | real servo | confirmed OK:CLOSED then OK:OPEN, status follows"""
        self.assertTrue(self.barrier.closeBarrier())
        self.assertEqual((self.barrier.lastConfirmation, self.barrier.currentStatus), ("OK:CLOSED", "CLOSED"))
        self.assertTrue(self.barrier.openBarrier())
        self.assertEqual((self.barrier.lastConfirmation, self.barrier.currentStatus), ("OK:OPEN", "OPEN"))

    def test_ten_commands_all_confirmed_in_time(self):
        """CLOSE / OPEN x5 | real servo | all 10 commands confirmed, each under the response budget"""
        for command, status in (("CLOSE", "CLOSED"), ("OPEN", "OPEN")) * 5:
            start = time.perf_counter()
            self.assertTrue(self.barrier.sendConfirmation(command), command)
            elapsed = time.perf_counter() - start
            self.assertEqual(self.barrier.currentStatus, status)
            self.assertLess(elapsed, RESPONSE_BUDGET, f"{command} took {elapsed:.2f} s")

    def test_unknown_command_is_rejected(self):
        """HELLO | real Arduino | answers ERROR:UNKNOWN_COMMAND and the barrier does not move"""
        before = self.barrier.currentStatus
        self.barrier.ser.reset_input_buffer()
        self.barrier.ser.write(b"HELLO\n")
        self.assertEqual(self.barrier.ser.readline().decode().strip(), "ERROR:UNKNOWN_COMMAND")
        self.barrier.sendConfirmation("PING")
        self.assertEqual(self.barrier.currentStatus, before)

    def test_lowercase_command_is_accepted(self):
        """'  open ' (lowercase, spaces) | real Arduino | accepted: the Arduino trims and upper-cases it, answers OK:OPEN"""
        self.assertTrue(self.barrier.sendConfirmation("  open "))
        self.assertEqual((self.barrier.lastConfirmation, self.barrier.currentStatus), ("OK:OPEN", "OPEN"))


# ---- Rawan: FR1: real camera ----
class TestRealCamera(unittest.TestCase):
    """Real USB camera through the real CameraSystem class (FR1)."""

    def test_capture_real_images(self):
        """captureImage x2 | real camera | HD-size colour images, status Connected, timestamp set"""
        irem = make_irem(self)
        self.addCleanup(irem.stop)
        first = irem.camera.captureImage()
        if first is None:
            self.skipTest("camera not connected")
        second = irem.camera.captureImage()
        self.assertIsNotNone(second)
        self.assertEqual(first.shape, second.shape)
        self.assertEqual(first.ndim, 3)
        self.assertEqual(irem.camera.status, "Connected")
        self.assertRegex(irem.camera.timestamp, r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$")


# ---- Rawan: FR2: real YOLO ----
class TestRealYoloAccuracy(unittest.TestCase):
    """Real YOLO26 on the real captured images in evaluation/images (the true count is in the file name: n7_... = 7 cars).
    Full precision / recall / mAP is calculated by evaluate.py; this is a quick pass / fail check of the counting."""
    MAX_MEAN_ERROR = 1.0            # vehicles (evaluate.py measured 0.53)
    MIN_CONGESTION_ACCURACY = 0.85  # (evaluate.py measured 92.5 %)

    @classmethod
    def setUpClass(cls):
        try:
            import cv2
            import glob
            import ultralytics                              # noqa: F401
        except ImportError as e:
            raise unittest.SkipTest(f"missing package: {e}")
        paths = sorted(glob.glob(os.path.join(ROOT, "evaluation", "images", "n*_*.jpg")))
        if not paths or not os.path.exists(os.path.join(ROOT, config.YOLO_MODEL)):
            raise unittest.SkipTest("no images in evaluation/images or yolo26n.pt is missing")
        cls.cv2, cls.paths = cv2, paths

    def test_counting_and_congestion_accuracy(self):
        """analyzeTraffic | all captured images | mean count error <= 1 vehicle, Congested / Not Congested accuracy >= 85 %"""
        irem = make_irem(self)
        errors, correct = [], 0
        for path in self.paths:
            true_count = int(os.path.basename(path)[1:].split("_")[0])
            count = irem.analyzeTraffic(self.cv2.imread(path))
            errors.append(abs(count - true_count))
            correct += (count >= config.CONGESTION_THRESHOLD) == (true_count >= config.CONGESTION_THRESHOLD)
        mean_error, accuracy = sum(errors) / len(errors), correct / len(errors)
        print(f"\n[REAL YOLO] {len(errors)} images: mean count error {mean_error:.2f}, congestion accuracy {accuracy:.1%}",
              file=sys.stderr)
        self.assertLessEqual(mean_error, self.MAX_MEAN_ERROR)
        self.assertGreaterEqual(accuracy, self.MIN_CONGESTION_ACCURACY)

    def test_missing_model_is_reported(self):
        """run | YOLO model file missing (real camera) | False, lastError 'AI model could not be loaded', no decision saved"""
        old_model = config.YOLO_MODEL
        config.YOLO_MODEL = "missing_model_for_test.pt"
        self.addCleanup(setattr, config, "YOLO_MODEL", old_model)
        irem = make_irem(self)
        self.addCleanup(irem.stop)
        if irem.receiveRequestedImage() is None:
            self.skipTest("camera not connected")
        self.assertFalse(irem.run())
        self.assertIn("AI model could not be loaded", irem.lastError or "")
        self.assertEqual(irem.db.getDecisions(10), [])      # no analysis -> no automatic decision


# ---- Refaa: FR4: the whole system ----
class TestRealSystem(unittest.TestCase):
    """The whole system with everything real: camera -> YOLO -> decision -> Arduino servo -> database."""

    def test_three_real_cycles(self):
        """run x3 | real camera + YOLO + Arduino | readings stored, and the barrier matches the stable decision"""
        irem = make_irem(self)
        self.addCleanup(irem.stop)
        if irem.receiveRequestedImage() is None:
            self.skipTest("camera not connected")
        if not irem.barrier.connect():
            self.skipTest(f"Arduino not connected: {irem.barrier.lastConfirmation}")
        self.addCleanup(irem.barrier.openBarrier)           # leave the exit open
        for _ in range(config.STABLE_FRAMES):
            self.assertTrue(irem.run(), irem.lastError)
            time.sleep(config.ANALYSIS_INTERVAL)
        self.assertEqual(irem.camera.status, "Connected")
        self.assertEqual(len(irem.db.retrieveData(10)), config.STABLE_FRAMES)
        wanted = "CLOSED" if irem.currentTrafficLevel == "Congested" else "OPEN"
        self.assertIn(irem.currentTrafficLevel, ("Congested", "Not Congested"))
        self.assertEqual(irem.barrier.currentStatus, wanted)

    # ---- Refaa: FR11: the officer opens / closes the barrier manually ----
    def test_officer_close_then_open(self):
        """sendCommand CLOSE then OPEN, source OFFICER | real Arduino + servo | both confirmed, status follows,
        2 rows saved with Source = OFFICER and Confirmed = Yes"""
        irem = make_irem(self)
        self.addCleanup(irem.stop)
        if not irem.barrier.connect():
            self.skipTest(f"Arduino not connected: {irem.barrier.lastConfirmation}")
        self.addCleanup(irem.barrier.openBarrier)           # leave the exit open
        self.assertTrue(irem.sendCommand("CLOSE", source="OFFICER"))
        self.assertEqual(irem.barrier.currentStatus, "CLOSED")
        self.assertTrue(irem.sendCommand("OPEN", source="OFFICER"))
        self.assertEqual(irem.barrier.currentStatus, "OPEN")
        saved = irem.db.getDecisions(10)
        self.assertEqual([(d["Decision"], d["Source"], d["Confirmed"]) for d in reversed(saved)],
                         [("CLOSE", "OFFICER", "Yes"), ("OPEN", "OFFICER", "Yes")])

    def test_ai_does_not_move_the_barrier_in_manual_mode(self):
        """run x3 in MANUAL mode | real camera + YOLO + Arduino | no AUTO decision saved and the barrier does not move"""
        irem = make_irem(self)
        self.addCleanup(irem.stop)
        if irem.receiveRequestedImage() is None:
            self.skipTest("camera not connected")
        if not irem.barrier.connect():
            self.skipTest(f"Arduino not connected: {irem.barrier.lastConfirmation}")
        self.addCleanup(irem.barrier.openBarrier)           # leave the exit open
        irem.mode = "MANUAL"                                # the officer has the control (Manual override switch on)
        before = irem.barrier.currentStatus
        for _ in range(config.STABLE_FRAMES):
            self.assertTrue(irem.run(), irem.lastError)
            time.sleep(config.ANALYSIS_INTERVAL)
        self.assertEqual(irem.db.getDecisions(10), [])      # the AI sent nothing
        self.assertEqual(irem.barrier.currentStatus, before)

    # ---- Abrar: FR5: the command is sent to the barrier ----
    def test_send_close_then_open(self):
        """sendCommand CLOSE then OPEN, source AUTO | real Arduino | both True, status follows, barrier row updated,
        2 decisions saved with Confirmed = Yes"""
        irem = make_irem(self)
        self.addCleanup(irem.stop)
        if not irem.barrier.connect():
            self.skipTest(f"Arduino not connected: {irem.barrier.lastConfirmation}")
        self.addCleanup(irem.barrier.openBarrier)           # leave the exit open
        for command, status in (("CLOSE", "CLOSED"), ("OPEN", "OPEN")):
            self.assertTrue(irem.sendCommand(command, source="AUTO"), command)
            self.assertEqual(irem.barrier.currentStatus, status)
            saved = irem.db.query("SELECT currentStatus FROM Barrier WHERE barrierID = ?", (config.BARRIER_ID,))
            self.assertEqual(saved[0]["currentStatus"], status)
        decisions = irem.db.getDecisions(10)
        self.assertEqual([(d["Decision"], d["Source"], d["Confirmed"]) for d in reversed(decisions)],
                         [("CLOSE", "AUTO", "Yes"), ("OPEN", "AUTO", "Yes")])

    def test_command_without_arduino(self):
        """sendCommand CLOSE | Arduino on COM99 (does not exist), no Arduino needed | False, not connected,
        decision saved with Confirmed = No, no crash"""
        irem = make_irem(self)
        irem.barrier = Barrier(config.BARRIER_ID, "COM99", config.BAUD_RATE)
        self.assertFalse(irem.sendCommand("CLOSE", source="AUTO"))
        self.assertFalse(irem.barrier.isConnected())
        self.assertIn("Cannot open", irem.barrier.lastConfirmation)
        saved = irem.db.getDecisions(10)
        self.assertEqual([(d["Decision"], d["Source"], d["Confirmed"]) for d in saved], [("CLOSE", "AUTO", "No")])

if __name__ == "__main__":
    unittest.main(verbosity=2)
