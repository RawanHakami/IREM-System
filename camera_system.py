"""CameraSystem class - captureImage() / sendImage()."""
from datetime import datetime
import cv2

import config


class CameraSystem:
    def __init__(self, camera_id, camera_index, location):
        self.cameraID = camera_id
        self.cameraIndex = camera_index
        self.location = location
        self.status = "Not connected"
        self.timestamp = None
        self.cap = None

    def connect(self):
        """Open the camera: tries the index in config.py first, then 0-5 (3 Windows camera drivers)."""
        for index in dict.fromkeys([self.cameraIndex, *range(6)]):
            for backend in (cv2.CAP_DSHOW, cv2.CAP_MSMF, cv2.CAP_ANY):
                try:
                    cap = cv2.VideoCapture(index, backend)
                    if cap.isOpened():
                        self.setQuality(cap)
                        if cap.read()[0]:
                            self.cap, self.cameraIndex, self.status = cap, index, "Connected"
                            return True
                    cap.release()
                except cv2.error:
                    # SPECIFIC: OpenCV driver error for this index/backend -> try the next one
                    continue
        self.status = "Not connected"
        return False

    def setQuality(self, cap):
        """HD image + let the auto exposure / brightness adjust before the first analysis."""
        cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))   # needed for HD on USB cameras
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.CAMERA_WIDTH)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.CAMERA_HEIGHT)
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)                             # always the newest image
        for _ in range(15):                                             # warm-up (first frames are dark)
            cap.read()

    # ---------- FR1: capture real-time images of the road exit ----------
    def captureImage(self):
        """Returns one image, or None if the camera is not connected."""
        if self.cap is None and not self.connect():
            return None
        try:
            self.cap.grab()                  # skip the old buffered frame -> real-time image
            ok, frame = self.cap.read()
        except cv2.error:                    # SPECIFIC: camera driver failed while reading
            ok, frame = False, None
        if not ok or frame is None:          # camera unplugged -> reconnect next time
            self.release()
            return None
        self.status = "Connected"
        self.timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return frame

    def sendImage(self):
        """Send the captured image to the IREM System."""
        return self.captureImage()

    def release(self):
        if self.cap is not None:
            self.cap.release()
        self.cap = None
        self.status = "Not connected"
