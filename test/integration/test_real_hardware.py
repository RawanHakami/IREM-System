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


if __name__ == "__main__":
    unittest.main(verbosity=2)
