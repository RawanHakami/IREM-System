"""Step 4 - automatic decision:   python run_decision.py
Live camera with the vehicle count, the traffic status and the decision OPEN / CLOSE the exit (FR4).   Q = quit
"""
import cv2

import config
from irem_system import IREM_System

COLORS = {"Congested": (0, 0, 255), "Not Congested": (0, 180, 0), "Waiting": (0, 200, 255)}   # red / green / orange


def main():
    irem = IREM_System()
    print(f"Congested = {config.CONGESTION_THRESHOLD} vehicles or more "
          f"(the same result {config.STABLE_FRAMES} times in a row). Press Q to quit.")
    while True:
        if not irem.run():
            print(irem.lastError)
            break
        color = COLORS[irem.currentTrafficLevel]
        cv2.putText(irem.image, f"Vehicles: {irem.vehicleCount}", (10, 40), cv2.FONT_HERSHEY_SIMPLEX, 1.2, color, 3)
        cv2.putText(irem.image, f"Status: {irem.currentTrafficLevel}", (10, 85), cv2.FONT_HERSHEY_SIMPLEX, 1.2, color, 3)
        cv2.putText(irem.image, f"Decision: {irem.lastDecision or 'Waiting'} exit", (10, 130),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.2, color, 3)
        cv2.imshow("IREM - Decision", irem.image)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break
    irem.stop()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
