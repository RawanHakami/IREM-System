"""Step 5 - send the decision to the barrier:   python run_barrier.py
Live camera -> YOLO -> traffic status -> OPEN / CLOSE command -> Arduino servo (FR4, FR5).   Q = quit
Close the Arduino Serial Monitor first (only one program can use the port).
"""
import cv2

from irem_system import IREM_System

COLORS = {"Congested": (0, 0, 255), "Not Congested": (0, 180, 0), "Waiting": (0, 200, 255)}


def main():
    irem = IREM_System()
    if irem.barrier.connect():
        print(f"Arduino connected on {irem.barrier.port} - barrier {irem.barrier.currentStatus}")
    else:
        print(f"Barrier (Arduino) is not connected: {irem.barrier.lastConfirmation}")
        print("The camera keeps working; commands are sent when the Arduino is connected.")
    while True:
        if not irem.run():
            print(irem.lastError)
            break
        color = COLORS[irem.currentTrafficLevel]
        barrier = irem.barrier.currentStatus if irem.barrier.isConnected() else "Not connected"
        lines = [f"Vehicles: {irem.vehicleCount}", f"Status: {irem.currentTrafficLevel}",
                 f"Barrier: {barrier}", f"Decision: {irem.lastDecision or 'Waiting'}", f"Last command: {irem.lastCommand or '-'}"]
        for i, text in enumerate(lines):
            cv2.putText(irem.image, text, (10, 40 + 40 * i), cv2.FONT_HERSHEY_SIMPLEX, 1.0, color, 3)
        cv2.imshow("IREM - Barrier Control", irem.image)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break
    irem.stop()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
