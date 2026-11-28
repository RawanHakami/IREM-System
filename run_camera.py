"""Step 1 - run the camera on this computer:   python run_camera.py
Opens the road camera in a window (FR1: capture real-time images).   Q = quit
"""
import cv2

import config
from camera_system import CameraSystem


def main():
    camera = CameraSystem(config.CAMERA_ID, config.CAMERA_INDEX, config.LOCATION)
    print("Connecting to the camera...")
    if not camera.connect():
        print("Camera is not connected - check the USB cable and CAMERA_INDEX in config.py")
        return
    print(f"Camera connected (index {camera.cameraIndex}). Press Q in the camera window to quit.")

    while True:
        frame = camera.captureImage()
        if frame is None:
            print("Camera disconnected.")
            break
        cv2.putText(frame, f"{camera.location} | Camera {camera.cameraID} | {camera.timestamp}",
                    (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
        cv2.imshow("IREM - Live Camera", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    camera.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
