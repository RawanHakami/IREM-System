"""IREM_System class - the core: receives the camera images and analyzes them with YOLO."""
import config
from camera_system import CameraSystem

VEHICLE_CLASSES = [2, 3, 5, 7]      # YOLO (COCO) ids: car, motorcycle, bus, truck


class IREM_System:
    def __init__(self):
        self.camera = CameraSystem(config.CAMERA_ID, config.CAMERA_INDEX, config.LOCATION)
        self.model = None                          # YOLO is loaded the first time it is needed
        self.vehicleCount = 0
        self.image = None                          # last image with YOLO boxes
        self.lastError = None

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

    # ---------- one analysis cycle: image -> YOLO ----------
    def run(self):
        frame = self.receiveRequestedImage()
        if frame is None:
            self.lastError = "Camera is not connected."
            return False
        try:
            self.analyzeTraffic(frame)
        except (FileNotFoundError, ConnectionError, ImportError) as e:
            # SPECIFIC: yolo26n.pt is missing / cannot be downloaded, or ultralytics is not installed
            self.lastError = f"AI model could not be loaded: {e}"
            return False
        self.lastError = None
        return True

    def stop(self):
        self.camera.release()
