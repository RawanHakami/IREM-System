"""Step 2 - receive the camera images and analyze them with YOLO:   python run_detection.py
Shows the live camera with a box on every vehicle and the vehicle count (FR2).   Q = quit
"""
import cv2

from irem_system import IREM_System


def main():
    irem = IREM_System()
    print("Connecting to the camera and loading YOLO (the first time takes a few seconds)...")
    while True:
        if not irem.run():
            print(irem.lastError)
            break
        cv2.putText(irem.image, f"Vehicles: {irem.vehicleCount}", (10, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 255), 3)
        cv2.imshow("IREM - Vehicle Detection", irem.image)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break
    irem.stop()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
