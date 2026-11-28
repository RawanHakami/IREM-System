# IREM System - settings (change these to match your setup)

# ---- Camera ----
CAMERA_INDEX = 2            # 2 = Logitech Brio (0 = laptop webcam)
CAMERA_WIDTH = 1280         # camera resolution (HD)
CAMERA_HEIGHT = 720
CAMERA_ID = 1
LOCATION = "Main Road - Exit 1"

# ---- AI (YOLO) ----
YOLO_MODEL = "yolo26n.pt"   # YOLO26 nano model
DETECTION_CONF = 0.25       # YOLO confidence threshold (a box below this is ignored)
