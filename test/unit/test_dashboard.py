"""UNIT TESTS - Dashboard alerts and status cards (FR10 view and monitor the traffic status).

Run:  python -m unittest discover -s test/unit -v
No camera, Arduino or YOLO is needed: Dashboard.showAlerts() and showStatusCards() only build text from their inputs.
(The full dashboard page is checked by hand with screenshots, see the test plan.)
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import common                                              # noqa: F401,E402  (puts the IREM_System folder in sys.path)
from dashboard import Dashboard                            # noqa: E402

NO_CAMERA = "Camera is not connected."
NO_ARDUINO = "Arduino not found - check the USB cable"


class TestDashboard(unittest.TestCase):
    def setUp(self):
        self.dashboard = Dashboard()

    def alerts(self, camera="Connected", barrier=True, message="OK:OPEN", level="Not Congested", monitoring=True, error=None):
        return self.dashboard.showAlerts(camera, barrier, message, level, monitoring, error)

    def test_no_alert_when_everything_works(self):
        """showAlerts | camera Connected, Arduino connected, Not Congested, monitoring on | no alerts"""
        self.assertEqual(self.alerts(), [])

    def test_camera_not_connected(self):
        """showAlerts | camera Not connected | 'Camera is not connected.'"""
        self.assertEqual(self.alerts(camera="Not connected"), [NO_CAMERA])

    def test_arduino_not_connected(self):
        """showAlerts | Arduino not connected | 'Barrier (Arduino) is not connected - <message>'"""
        self.assertEqual(self.alerts(barrier=False, message=NO_ARDUINO),
                         [f"Barrier (Arduino) is not connected - {NO_ARDUINO}"])

    def test_congestion_alert(self):
        """showAlerts | level Congested | 'Congestion detected - the exit is closing.'"""
        self.assertEqual(self.alerts(level="Congested"), ["Congestion detected - the exit is closing."])

    def test_no_device_alerts_when_monitoring_is_off(self):
        """showAlerts | camera and Arduino missing but monitoring off | no alerts"""
        self.assertEqual(self.alerts(camera="Not connected", barrier=False, monitoring=False), [])

    def test_error_message_is_shown(self):
        """showAlerts | lastError 'Database error - reading not saved: locked' | the message is in the alerts"""
        error = "Database error - reading not saved: locked"
        self.assertEqual(self.alerts(error=error), [error])

    def test_camera_error_is_not_repeated(self):
        """showAlerts | camera Not connected and lastError 'Camera is not connected.' | shown only once"""
        self.assertEqual(self.alerts(camera="Not connected", error=NO_CAMERA), [NO_CAMERA])

    def test_cards_show_totals_and_percentages(self):
        """showStatusCards | 3 readings (1 Congested, 2 Not Congested), barrier Closed | counts, 33% / 67%, red Closed card"""
        html = self.dashboard.showStatusCards({"total": 3, "congested": 1, "normal": 2}, "Closed", 1, "AUTO")
        for text in ("<h2>3</h2>", "33% of total", "67% of total", 'class="red">Closed', "AUTO"):
            self.assertIn(text, html)

    def test_cards_with_no_readings(self):
        """showStatusCards | no readings yet (SUM returns None) | 0, '0% of total', no crash"""
        html = self.dashboard.showStatusCards({"total": 0, "congested": None, "normal": None}, "Open", 1, "AUTO")
        self.assertIn("0% of total", html)
        self.assertIn('class="green">Open', html)


if __name__ == "__main__":
    unittest.main(verbosity=2)
