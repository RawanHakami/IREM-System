"""IREM_System class - the core: analyze images with YOLO, decide, control the barrier, store the data."""
import sqlite3
import time

import config
from database import Database
from camera_system import CameraSystem
from barrier import Barrier

VEHICLE_CLASSES = [2, 3, 5, 7]      # YOLO (COCO) ids: car, motorcycle, bus, truck


class IREM_System:
    def __init__(self):
        self.db = Database(config.DB_FILE)
        self.camera = CameraSystem(config.CAMERA_ID, config.CAMERA_INDEX, config.LOCATION)
        self.barrier = Barrier(config.BARRIER_ID, config.SERIAL_PORT, config.BAUD_RATE)
        self.model = None                          # YOLO is loaded the first time it is needed
        self.congestionThreshold = config.CONGESTION_THRESHOLD
        self.currentTrafficLevel = "Waiting"
        self.vehicleCount = 0
        self.image = None                          # last image with YOLO boxes
        self.mode = "AUTO"                         # AUTO = AI decides, MANUAL = officer decides
        self.lastDecision = None                   # OPEN / CLOSE
        self.lastCommand = None                    # last command sent to the barrier + its answer
        self.lastError = None
        self._lastLevel, self._sameCount = None, 0
        self._nextBarrierTry = 0
        self.lastDataID = None                     # last stored reading (linked to the decisions)

    # ---------- FR2: receive the captured image from the camera ----------
    def receiveRequestedImage(self):
        return self.camera.sendImage()

    # ---------- FR2: analyze the image with AI (YOLO) ----------
    def analyzeTraffic(self, frame):
        if self.model is None:
            from ultralytics import YOLO
            self.model = YOLO(config.YOLO_MODEL)
        result = self.model(frame, classes=VEHICLE_CLASSES, conf=config.DETECTION_CONF, imgsz=640, verbose=False)[0]
        self.vehicleCount = len(result.boxes)
        self.image = result.plot()                 # draw boxes on the image
        return self.vehicleCount

    # ---------- FR3: traffic status Congested / Not Congested ----------
    def predictCongestion(self, vehicle_count):
        """Decide the traffic status from the number of vehicles YOLO counted.

        Input : vehicle_count - number of vehicles in the current image (from analyzeTraffic)
        Output: "Waiting", "Congested" or "Not Congested"
        Rule  : vehicle_count >= CONGESTION_THRESHOLD (5)  -> Congested, otherwise Not Congested.
                The status changes only after the same result appears STABLE_FRAMES (3) times
                in a row, so one wrong image from YOLO does not open or close the exit.
        Example (threshold 5, stable 3): counts 7, 7, 7 -> Congested on the 3rd reading;
                 counts 2, 2, 2, 7, 2, 7 -> stays Not Congested.
        """
        level = "Congested" if vehicle_count >= self.congestionThreshold else "Not Congested"
        # change the status only after the same result appears STABLE_FRAMES times in a row
        self._sameCount = self._sameCount + 1 if level == self._lastLevel else 1
        self._lastLevel = level
        if self._sameCount >= config.STABLE_FRAMES:
            self.currentTrafficLevel = level
        return self.currentTrafficLevel

    # ---------- FR4: automatic decision to open or close the exit ----------
    def makeDecision(self, congestion_level):
        # Congested main road -> close the exit, otherwise keep it open
        return "CLOSE" if congestion_level == "Congested" else "OPEN"

    # ---------- FR5: send the command to the barrier ----------
    def sendCommand(self, command, source="AUTO", data_id=None):
        data_id = data_id or self.lastDataID
        ok = self.barrier.closeBarrier() if command == "CLOSE" else self.barrier.openBarrier()
        self.lastCommand = f"{command} - {self.barrier.lastConfirmation}"
        try:                                       # FR8: store every decision for the reports
            if ok:
                self.db.updateBarrier(self.barrier.barrierID, self.camera.location, self.barrier.currentStatus)
            self.db.saveDecision(data_id, self.barrier.barrierID, self.currentTrafficLevel, command, source, ok)
        except sqlite3.Error as e:
            # SPECIFIC: database locked / damaged -> the barrier still moved, only the log is missing
            self.lastError = f"Database error - decision not saved: {e}"
        return ok

    # ---------- FR8: store the traffic data ----------
    def storeData(self):
        return self.db.saveData(self.camera.cameraID, self.vehicleCount, self.currentTrafficLevel,
                                self.camera.location, self.camera.status)

    # ---------- one monitoring cycle: image -> YOLO -> status -> decision -> barrier ----------
    def run(self):
        frame = self.receiveRequestedImage()
        if frame is None:
            self.lastError = "Camera is not connected."
            return False
        if not self.barrier.isConnected() and time.time() >= self._nextBarrierTry:
            self.barrier.connect()                 # retry the Arduino every 10 s
            self._nextBarrierTry = time.time() + 10
        try:
            level = self.predictCongestion(self.analyzeTraffic(frame))
        except (FileNotFoundError, ConnectionError, ImportError) as e:
            # SPECIFIC: yolo26n.pt is missing / cannot be downloaded, or ultralytics is not installed
            self.lastError = f"AI model could not be loaded: {e}"
            return False
        try:
            data_id = self.lastDataID = self.storeData()
        except sqlite3.Error as e:
            # SPECIFIC: database problem -> keep monitoring and controlling, only saving fails
            self.lastError = f"Database error - reading not saved: {e}"
            data_id = None
        else:
            self.lastError = None
        if level == "Waiting":
            return True                            # result not stable yet
        decision = self.lastDecision = self.makeDecision(level)
        wanted = "CLOSED" if decision == "CLOSE" else "OPEN"
        # only AUTO mode changes the barrier, and only if its state is different
        if self.mode == "AUTO" and self.barrier.isConnected() and self.barrier.currentStatus != wanted:
            self.sendCommand(decision, "AUTO", data_id)
        return True

    def stop(self):
        self.camera.release()
        self.barrier.close()
