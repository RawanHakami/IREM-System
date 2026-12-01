"""Barrier class - talks to the Arduino + Servo over USB serial."""
import time
import serial
from serial.tools import list_ports


class Barrier:
    def __init__(self, barrier_id, port="auto", baud_rate=9600):
        self.barrierID = barrier_id
        self.port = port
        self.baudRate = baud_rate
        self.currentStatus = "UNKNOWN"
        self.lastConfirmation = "Not connected"
        self.ser = None

    def isConnected(self):
        return self.ser is not None and self.ser.is_open

    def findPort(self):
        """Find the Arduino USB port automatically (Bluetooth ports are skipped)."""
        if self.port.lower() != "auto":
            return self.port
        for p in list_ports.comports():
            info = f"{p.description} {p.hwid}".lower()
            if "bluetooth" not in info and any(k in info for k in ("arduino", "ch340", "cp210", "ftdi", "usb serial")):
                return p.device
        return None

    def connect(self):
        """Connect to the Arduino. Returns False if it is not connected."""
        if self.isConnected():
            return True
        port = self.findPort()
        if port is None:
            self.lastConfirmation = "Arduino not found - check the USB cable"
            return False
        try:
            self.ser = serial.Serial(port, self.baudRate, timeout=1)
            time.sleep(2)                     # Arduino restarts when the port opens
            self.lastConfirmation = f"Connected on {port}"
            return True
        except serial.SerialException as e:
            # SPECIFIC: the port is busy (Serial Monitor open) or the USB cable was removed.
            self.lastConfirmation = f"Cannot open {port}: {e} (close the Serial Monitor)"
        self.close()
        return False

    # ---------- FR5: send the command (OPEN / CLOSE) to the Arduino over USB ----------
    def sendCommand(self, command):
        try:
            self.ser.write(f"{command}\n".encode())
            self.currentStatus = "CLOSED" if command == "CLOSE" else "OPEN"
            self.lastConfirmation = f"{command} sent"
            return True
        except (serial.SerialException, OSError) as e:
            # SPECIFIC: the Arduino was unplugged while sending -> close the port, retry later
            self.lastConfirmation = f"Connection lost: {e}"
            self.close()
            return False

    def openBarrier(self):
        return self.connect() and self.sendCommand("OPEN")

    def closeBarrier(self):
        return self.connect() and self.sendCommand("CLOSE")

    def close(self):
        if self.ser is not None:
            self.ser.close()
        self.ser = None
        self.currentStatus = "UNKNOWN"
