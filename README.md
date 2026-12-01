# IREM System – Intelligent Road Exit Management System

| File | Description |
|---|---|
| `camera_system.py` | `CameraSystem` class: connects to the USB camera and captures images (FR1) |
| `irem_system.py` | `IREM_System` class: receives the images, counts vehicles with YOLO26 (FR2) and decides the traffic status (FR3) and decides OPEN / CLOSE the exit (FR4) |
| `config.py` | Settings: camera, YOLO model, congestion threshold |
| `yolo26n.pt` | YOLO26 nano model |
| `run_camera.py` | Step 1 – opens the live camera |
| `run_detection.py` | Step 2 – live camera with vehicle detection and count |
| `run_congestion.py` | Step 3 – live camera with the traffic status |
| `run_decision.py` | Step 4 – live camera with the decision OPEN / CLOSE |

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

## Step 3 – Traffic status (FR3)
```
python run_congestion.py
```
**Congested** (red) when there are `CONGESTION_THRESHOLD` (5) vehicles or more, otherwise **Not Congested** (green).
The status changes only after the same result appears `STABLE_FRAMES` (3) times in a row, so one wrong frame
does not change it. **Waiting** (orange) is shown until the first stable result.

| Vehicle counts (last readings) | Status | Why |
|---|---|---|
| 7, 7 | Waiting | not 3 equal results yet |
| 7, 7, 7 | Congested | 3 readings ≥ 5 |
| 2, 2, 2 | Not Congested | 3 readings < 5 |
| 2, 2, 2, then 7 | Not Congested | one reading of 7 is not enough |
| 5, 5, 5 | Congested | 5 is equal to the threshold |

## Step 4 – Automatic decision (FR4)
```
python run_decision.py
```
**Congested → CLOSE** the exit, **Not Congested → OPEN** the exit. The decision is made only when the
status is stable (not while it shows Waiting).

Press **Q** to quit. If the wrong camera opens, change `CAMERA_INDEX` in `config.py`
(0 = laptop webcam, 2 = Logitech Brio).
