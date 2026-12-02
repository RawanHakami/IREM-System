# IREM System - settings (change these to match your setup)

# ---- Camera ----
CAMERA_INDEX = 2            # 2 = Logitech Brio (0 = laptop webcam)
CAMERA_WIDTH = 1280         # camera resolution (HD)
CAMERA_HEIGHT = 720
CAMERA_ID = 1
LOCATION = "Main Road - Exit 1"

# ---- Arduino (Barrier) ----
SERIAL_PORT = "auto"        # "auto" finds the Arduino, or write the port e.g. "COM5"
BAUD_RATE = 9600
BARRIER_ID = 1

# ---- AI / decision ----
YOLO_MODEL = "yolo26n.pt"   # YOLO26 nano model
DETECTION_CONF = 0.25       # YOLO confidence threshold (a box below this is ignored)
CONGESTION_THRESHOLD = 5    # vehicles >= this number  => Congested => close exit
STABLE_FRAMES = 3           # same result 3 times in a row before changing the decision
ANALYSIS_INTERVAL = 2       # seconds between each image analysis on the dashboard

# ---- Database (SQLite file, created automatically) ----
DB_FILE = "irem.db"

# ---- Login (created in the database on the first run) ----
DEFAULT_OFFICER = ("officer", "irem-demo", "officer@irem.sa")
