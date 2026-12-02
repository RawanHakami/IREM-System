# IREM System – Intelligent Road Exit Management System

| File | Description |
|---|---|
| `camera_system.py` | `CameraSystem` class: connects to the USB camera and captures images (FR1) |
| `irem_system.py` | `IREM_System` class: receives the images, counts vehicles with YOLO26 (FR2), decides the traffic status (FR3), decides OPEN / CLOSE (FR4), sends the command to the barrier (FR5) and stores the data (FR8) |
| `barrier.py` | `Barrier` class: finds the Arduino, sends OPEN / CLOSE (FR5) and waits for the confirmation (FR6) |
| `arduino/barrier_controller/barrier_controller.ino` | Arduino code: receives the command (FR6), moves the servo 90° = OPEN, 0° = CLOSED (FR7) and replies OK:OPEN / OK:CLOSED |
| `database.py` | `Database` class: saves every reading and decision in SQLite and reads them back for reports (FR8), officer accounts with hashed passwords (FR9) |
| `database/schema.sql` | SQLite tables (created automatically on the first run) |
| `app.py` | Officer dashboard (Streamlit): login, live camera, status cards, chart, alerts, reports (FR10), manual open / close (FR11) |
| `dashboard.py` | `Dashboard` class: builds the dashboard cards, camera panel, reports table and alerts (FR10) |
| `static/style.css`, `.streamlit/config.toml` | Dashboard look and colors |
| `assets/irem_logo.png` | Logo on the login page |
| `config.py` | Settings: camera, Arduino port, YOLO model, congestion threshold |
| `yolo26n.pt` | YOLO26 nano model |
| `run_camera.py` | Step 1 – opens the live camera |
| `run_detection.py` | Step 2 – live camera with vehicle detection and count |
| `run_congestion.py` | Step 3 – live camera with the traffic status |
| `run_decision.py` | Step 4 – live camera with the decision OPEN / CLOSE |
| `run_barrier.py` | Step 5 – the decision is sent to the barrier automatically |
| `run_report.py` | Step 8 – shows the stored data and saves it as CSV reports |
| `run_login.py` | Step 9 – officer sign in and sign up |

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

## Step 5 – Send the command to the barrier (FR5)
```
python run_barrier.py
```
The decision is sent to the Arduino over USB (9600 baud) as a text command: `OPEN` or `CLOSE`.
A command is sent only when the barrier must change. If the Arduino is not connected, the camera keeps
working and it retries every 10 s. Close the Arduino Serial Monitor first (only one program can use the port).

## Step 6 – The barrier receives the command (FR6)
Upload `arduino/barrier_controller/barrier_controller.ino` with Arduino IDE, then close the Serial Monitor.
The Arduino reads each command (`PING`, `OPEN`, `CLOSE`) and confirms it with `OK:OPEN` or `OK:CLOSED`
(unknown command → `ERROR:UNKNOWN_COMMAND`). `barrier.py` waits up to 3 s for this confirmation, so the
system knows the command really arrived.

## Step 7 – The barrier executes the action (FR7)
1. Wire the servo: signal → pin 9, red → 5V, brown → GND (a stable 5 V supply with a common GND).
2. Upload `arduino/barrier_controller/barrier_controller.ino`, then close the Serial Monitor.
3. Run `python run_barrier.py`: **OPEN** → servo 90°, **CLOSE** → servo 0°. The Arduino confirms only after
   the servo has moved (0.7 s).

## Step 8 – Store traffic data for reports (FR8)
Every analyzed image (time, location, vehicle count, status) and every OPEN / CLOSE decision (source AUTO or
OFFICER, confirmed by the Arduino or not) is saved in the SQLite database `irem.db`, created automatically.
After running `python run_barrier.py` for a while:
```
python run_report.py
```
It shows the latest readings and decisions and saves `reports/traffic_data.csv` and `reports/decisions.csv`.

## Step 9 – Traffic officer login (FR9)
```
python run_login.py
```
Choose **Sign in** (default account `officer` / `irem-demo`) or **Create account**.
- Passwords are never saved as plain text: they are hashed with PBKDF2-SHA256 and a random salt.
- The password is hidden while typing.
- Invalid input is refused: empty field, invalid email, password shorter than 6 characters,
  passwords that do not match, or a user ID that already exists.
- Every successful login is saved in the `Dashboard` table.

## Step 10 – Officer dashboard: view and monitor the traffic (FR10)
```
python -m streamlit run app.py
```
The browser opens the dashboard. Sign in (`officer` / `irem-demo`) and turn on **Start monitoring**:
- **Cards:** analyses today, Not Congested / Congested (% of total), barrier status, mode.
- **Live camera** with the YOLO boxes, the vehicle count and the camera status (**Enlarge camera** = bigger).
- **Barrier status** and the last command with the Arduino confirmation.
- **Vehicle count chart** (last 20 readings) with the congestion threshold line.
- **Reports & History:** the stored decisions, search box and **Download CSV**.
- **Alerts** (bell and dashboard): camera not connected, Arduino not connected, congestion detected.
The dashboard refreshes every `ANALYSIS_INTERVAL` (2) seconds.

## Step 11 – Manual open / close from the dashboard (FR11)
In the **Barrier control** card on the dashboard:
- **Open exit** / **Close exit** send the command to the barrier immediately. The system switches to
  **Manual** mode, so the AI stops changing the barrier.
- Turn **Manual override** off to give the control back to the AI (Automatic mode).
- Every manual command is saved with source **OFFICER** (Reports & History) and the officer's action is
  logged in the `Dashboard` table. If the Arduino is not connected, an error message is shown.

Press **Q** to quit. If the wrong camera opens, change `CAMERA_INDEX` in `config.py`
(0 = laptop webcam, 2 = Logitech Brio).
