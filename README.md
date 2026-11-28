# IREM System – Intelligent Road Exit Management System

## Step 1 – Camera
Captures real-time images of the road exit (FR1).

| File | Description |
|---|---|
| `camera_system.py` | `CameraSystem` class: connects to the USB camera and captures images |
| `config.py` | Camera settings (camera index, resolution, location) |
| `run_camera.py` | Opens the live camera in a window |

### Run
```
pip install -r requirements.txt
python run_camera.py
```
Press **Q** to quit. If the wrong camera opens, change `CAMERA_INDEX` in `config.py`
(0 = laptop webcam, 2 = Logitech Brio).
