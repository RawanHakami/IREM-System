# IREM System – Intelligent Road Exit Management System

| File | Description |
|---|---|
| `camera_system.py` | `CameraSystem` class: connects to the USB camera and captures images (FR1) |
| `irem_system.py` | `IREM_System` class: receives the images and counts vehicles with YOLO26 (FR2) |
| `config.py` | Settings: camera index, resolution, location, YOLO model |
| `yolo26n.pt` | YOLO26 nano model |
| `run_camera.py` | Step 1 – opens the live camera |
| `run_detection.py` | Step 2 – live camera with vehicle detection and count |

## Install
```
pip install -r requirements.txt
```

## Step 1 – Camera (FR1)
```
python run_camera.py
```

## Step 2 – Receive and analyze images (FR2)
```
python run_detection.py
```
YOLO draws a box on every vehicle (car, motorcycle, bus, truck) and shows the vehicle count.
Press **Q** to quit. If the wrong camera opens, change `CAMERA_INDEX` in `config.py`
(0 = laptop webcam, 2 = Logitech Brio).
