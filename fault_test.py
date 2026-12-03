"""IREM System - Hardware fault tests (guided, with the REAL camera and Arduino).

  python test/integration/fault_test.py             all scenarios, one by one
  python test/integration/fault_test.py camera      camera scenarios only
  python test/integration/fault_test.py arduino     Arduino scenarios only

The script tells you what to unplug / plug back. After every step it checks how IREM_System
reacts and shows the alert EXACTLY as the dashboard would (Dashboard.showAlerts), the recovery time,
and saves PASS / FAIL in evaluation/results/fault_tests.csv and fault_results.md.
A temporary database is used, so the dashboard statistics are not changed.
Close the Streamlit app first
(the camera and the COM port can be used by one program only).
"""
import argparse
import csv
import os
import sys
import tempfile
import time

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))    # the IREM_System folder (this file is in test/integration/)
sys.path.insert(0, BASE_DIR)
import config  # noqa: E402
RESULTS = os.path.join(BASE_DIR, "evaluation", "results")
TIMEOUT = 15                                   # seconds to wait for the system to react / recover

config.DB_FILE = os.path.join(tempfile.mkdtemp(), "fault_test.db")     # do not touch the real database
from dashboard import Dashboard                # noqa: E402
from irem_system import IREM_System            # noqa: E402  (after the database path is set)

rows = []


def flush_input():
    """Throw away Enter presses typed while the script was busy (otherwise they skip the next step)."""
    try:
        import msvcrt
        while msvcrt.kbhit():
            msvcrt.getch()
    except ImportError:                                            # not Windows
        pass


def pause(instruction):
    """Do the physical action FIRST, then type ok. Only the word 'ok' continues (a stray Enter does nothing)."""
    flush_input()
    print(f"\n>>> {instruction}")
    while input("    Do it first, then type ok and press Enter: ").strip().lower() != "ok":
        pass


def wait_for(check, timeout=TIMEOUT, step=0.5):
    """Call check() until it returns True. Returns (reached, seconds). One call can take a few seconds
    (the camera scan and the Arduino connect are slow), so the seconds are approximate."""
    start = time.perf_counter()
    while time.perf_counter() - start < timeout:
        if check():
            return True, time.perf_counter() - start
        time.sleep(step)
    return False, time.perf_counter() - start


def alerts_of(irem):
    """The alerts the dashboard shows while monitoring is on (same function as app.py uses)."""
    return Dashboard().showAlerts(irem.camera.status, irem.barrier.isConnected(), irem.barrier.lastConfirmation,
                                  irem.currentTrafficLevel, True, irem.lastError)


def has_alert(irem, text):
    return any(text in alert for alert in alerts_of(irem))


def record(test_id, title, expected, observed, passed):
    rows.append({"id": test_id, "test": title, "expected": expected, "observed": observed,
                 "result": "PASS" if passed else "FAIL"})
    print(f"    [{rows[-1]['result']}] {test_id} {title}: {observed}")


def case(test_id, title, expected, function):
    """Run one scenario. If the system crashes, that is also a FAIL (it must show a message instead)."""
    try:
        function()
    except KeyboardInterrupt:
        raise
    except Exception as error:                                     # noqa: BLE001
        record(test_id, title, expected, f"CRASHED: {type(error).__name__}: {error}", False)


# ============================= camera =============================
def camera_tests():
    print("\n=== Camera fault tests ===  (the first cycle is slow: the YOLO model is loading)")
    print("Use the USB camera (Brio). NOTE: CameraSystem.connect() tries CAMERA_INDEX first and then 0-5,")
    print("so if another camera exists (laptop webcam) the system may switch to it - the script reports that.")
    irem = IREM_System()
    irem.mode = "MANUAL"                                           # no barrier movement during camera tests
    try:
        print("Checking that the camera works before the test...")
        if not irem.run():
            print(f"Camera / model problem before the test: {irem.lastError}. Fix it, then run again.")
            return
        start_index = irem.camera.cameraIndex
        print(f"Camera works (index {start_index}).")

        def f1():
            pause("F1: UNPLUG the camera now (USB cable) while monitoring is running.")
            reached, sec = wait_for(lambda: not irem.run())
            shown = alerts_of(irem)
            record("F1", "Camera unplugged while monitoring", "dashboard alert 'Camera is not connected.'",
                   f"{'detected in %.1f s' % sec if reached else 'NOT detected in %d s' % TIMEOUT}; "
                   f"dashboard alert: {shown or 'none'}",
                   reached and has_alert(irem, "Camera is not connected"))
        case("F1", "Camera unplugged while monitoring", "alert shown", f1)

        def f2():
            pause("F2: PLUG the camera back in (or leave it unplugged if a laptop webcam exists).")
            reached, sec = wait_for(irem.run)
            index = irem.camera.cameraIndex
            if reached:
                note = "" if index == start_index else f" - different from the original {start_index}: switched to another camera"
                observed = f"monitoring continued after {sec:.1f} s on camera index {index}{note}"
            else:
                observed = f"did NOT recover in {TIMEOUT} s - app restart needed"
            record("F2", "Camera back (recovery)", "monitoring continues without restarting the app", observed, reached)
        case("F2", "Camera back (recovery)", "recovers", f2)

        def f3():
            pause("F3: UNPLUG the camera again, then the system is started WITHOUT it.")
            fresh = IREM_System()
            try:
                ok = fresh.run()
                shown = alerts_of(fresh)
                if ok:
                    record("F3", "Start without the camera", "alert, or another camera is used",
                           f"started on another camera (index {fresh.camera.cameraIndex}), no alert", True)
                else:
                    record("F3", "Start without the camera", "alert, or another camera is used",
                           f"run() = False; dashboard alert: {shown or 'none'}",
                           has_alert(fresh, "Camera is not connected"))
            finally:
                fresh.stop()
            pause("Plug the camera back in.")
        case("F3", "Start without the camera", "alert shown", f3)
    finally:
        irem.stop()                                                # release camera + COM port for the next tests


# ---- Abrar: FR5, FR6: Arduino fault tests ----
# ============================= Arduino =============================
def arduino_tests():
    print("\n=== Arduino / barrier fault tests ===")
    irem = IREM_System()
    gate = irem.barrier
    try:
        def a1():
            pause("A1: UNPLUG the Arduino USB cable (and close Arduino IDE / Serial Monitor).")
            ok = gate.connect()
            record("A1", "Start without Arduino", "connect() = False + dashboard alert 'Barrier (Arduino) is not connected'",
                   f"connect() = {ok}; dashboard alert: {[a for a in alerts_of(irem) if 'Barrier' in a] or 'none'}",
                   (not ok) and has_alert(irem, "Barrier (Arduino) is not connected"))
        case("A1", "Start without Arduino", "alert shown", a1)

        def a2():
            pause("A2: PLUG the Arduino USB cable.")
            reached, sec = wait_for(gate.connect)
            record("A2", "Connect when Arduino is plugged", "connect() = True",
                   f"connected after {sec:.1f} s" if reached else f"NOT connected: {gate.lastConfirmation}", reached)
            if reached:
                ok = irem.sendCommand("OPEN", source="OFFICER")
                record("A2b", "OPEN command works", "confirmed by the Arduino, status OPEN",
                       f"sendCommand = {ok}; status = {gate.currentStatus}", bool(ok) and gate.currentStatus == "OPEN")
        case("A2", "Connect when Arduino is plugged", "connected", a2)

        def a3():
            pause("A3: UNPLUG the Arduino USB cable now. After you press Enter the script sends CLOSE.")
            ok = irem.sendCommand("CLOSE", source="OFFICER")
            record("A3", "USB removed while sending a command", "command fails, no crash, alert shown",
                   f"sendCommand = {ok}; connected = {gate.isConnected()}; message: {gate.lastConfirmation}",
                   (not ok) and (not gate.isConnected()) and has_alert(irem, "Barrier (Arduino) is not connected"))
        case("A3", "USB removed while sending a command", "no crash", a3)

        def a4():
            pause("A4: PLUG the Arduino back in.")
            reached, sec = wait_for(gate.connect)
            record("A4", "Reconnect after unplugging", "connect() = True again without restarting the app",
                   f"reconnected after {sec:.1f} s" if reached else f"NOT reconnected: {gate.lastConfirmation}", reached)
        case("A4", "Reconnect after unplugging", "reconnects", a4)

        def a5():
            gate.close()
            pause("A5: OPEN Arduino IDE > Serial Monitor on the Arduino port (it takes the port).")
            ok = gate.connect()
            record("A5", "Port busy (Serial Monitor open)", "connect() = False + message 'Cannot open ...'",
                   f"connect() = {ok}; message: {gate.lastConfirmation}",
                   (not ok) and "cannot open" in (gate.lastConfirmation or "").lower())
            pause("CLOSE the Serial Monitor.")
        case("A5", "Port busy (Serial Monitor open)", "message shown", a5)
    finally:
        irem.stop()


# ============================= report =============================
def save_results():
    os.makedirs(RESULTS, exist_ok=True)
    try:
        with open(os.path.join(RESULTS, "fault_tests.csv"), "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
    except PermissionError:
        print("Cannot save fault_tests.csv - close it in Excel, then run again.")
        return
    passed = sum(r["result"] == "PASS" for r in rows)
    lines = ["# Hardware fault tests", "", "| ID | Test | Expected | Observed | Result |", "|---|---|---|---|---|"]
    lines += [f"| {r['id']} | {r['test']} | {r['expected']} | {r['observed']} | {r['result']} |" for r in rows]
    lines += ["", f"Passed {passed} of {len(rows)} tests ({100 * passed / len(rows):.0f} %)."]
    with open(os.path.join(RESULTS, "fault_results.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n" + "\n".join(lines))
    print(f"\nSaved in {RESULTS}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="IREM hardware fault tests")
    parser.add_argument("part", nargs="?", default="all", choices=["all", "camera", "arduino"])
    args = parser.parse_args()
    if args.part in ("all", "camera"):
        camera_tests()
    if args.part in ("all", "arduino"):
        arduino_tests()
    if rows:
        save_results()
