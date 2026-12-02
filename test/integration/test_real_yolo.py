"""INTEGRATION TEST - real YOLO model + real saved camera images + decision logic (no fake counting).

Run:  python -m unittest discover -s test/integration -v
Skipped automatically if ultralytics, yolo26n.pt or the images in evaluation/images are not available.
Accuracy (precision / recall / mAP) is NOT checked here: that is the job of evaluate.py and evaluate_dataset.py.
This test only checks that image -> YOLO -> count -> Congested / Not Congested -> OPEN / CLOSE works end to end.
"""
import glob
import importlib.util
import os
import sys
import unittest

import cv2

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import ROOT, make_irem                          # noqa: E402
import config                                               # noqa: E402

MODEL = os.path.join(ROOT, config.YOLO_MODEL)
IMAGES = sorted(glob.glob(os.path.join(ROOT, "evaluation", "images", "*.jpg")))


@unittest.skipUnless(importlib.util.find_spec("ultralytics"), "ultralytics is not installed")
@unittest.skipUnless(os.path.exists(MODEL), f"{config.YOLO_MODEL} not found")
@unittest.skipUnless(IMAGES, "no images in evaluation/images")
class TestRealYolo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old_dir = os.getcwd()
        os.chdir(ROOT)                                      # config.YOLO_MODEL is a relative path

    @classmethod
    def tearDownClass(cls):
        os.chdir(cls.old_dir)

    def setUp(self):
        self.irem = make_irem(self)

    def test_decision_follows_the_detected_count(self):
        """analyzeTraffic + predictCongestion + makeDecision | first 3 saved images, each read 3 times | the decision
        always matches the YOLO count: count >= threshold -> Congested -> CLOSE, otherwise Not Congested -> OPEN"""
        for path in IMAGES[:3]:
            irem = make_irem(self)
            frame = cv2.imread(path)
            for _ in range(config.STABLE_FRAMES):
                count = irem.analyzeTraffic(frame)
                level = irem.predictCongestion(count)
            expected = ("Congested", "CLOSE") if count >= config.CONGESTION_THRESHOLD else ("Not Congested", "OPEN")
            self.assertEqual((level, irem.makeDecision(level)), expected, os.path.basename(path))


if __name__ == "__main__":
    unittest.main(verbosity=2)
