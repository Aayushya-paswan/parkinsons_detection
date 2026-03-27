import sys
import serial
import threading
import numpy as np
import pyqtgraph as pg
import pyqtgraph.opengl as gl
import re  # Added for data extraction
from PyQt5 import QtWidgets, QtCore

class Serial3DPlotter(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()

        # UI Setup
        self.view = gl.GLViewWidget()
        self.setCentralWidget(self.view)
        self.setWindowTitle("IMU 3D Visualization")
        self.view.setCameraPosition(distance=100)

        # Grid and Axes
        self.view.addItem(gl.GLGridItem())
        self.view.addItem(gl.GLAxisItem()) 

        # Data Buffer
        self.capacity = 300 
        self.pos = np.zeros((self.capacity, 3))
        
        # Trail/Line
        self.curve = gl.GLLinePlotItem(pos=self.pos, color=(0, 1, 0, 1), width=2)
        self.view.addItem(self.curve)

        self.serial_port = 'COM12'
        self.baud_rate = 115200
        self.running = True

        self.thread = threading.Thread(target=self.read_serial, daemon=True)
        self.thread.start()

        self.timer = QtCore.QTimer()
        self.timer.timeout.connect(self.update_plot)
        self.timer.start(30)

    def read_serial(self):
        # Regex to find all numbers (including negatives and decimals)
        coord_pattern = re.compile(r"[-+]?\d*\.\d+|\d+")
        
        try:
            ser = serial.Serial(self.serial_port, self.baud_rate, timeout=1)
            ser.dtr = True
            while self.running:
                if ser.in_waiting > 0:
                    raw_line = ser.readline().decode('utf-8', errors='ignore').strip()
                    
                    # Extract all numbers from the string
                    matches = coord_pattern.findall(raw_line)
                    
                    if len(matches) >= 3:
                        try:
                            # Convert first 3 matches to floats (X, Y, Z)
                            coords = [float(matches[0]), float(matches[1]), float(matches[2])]
                            
                            self.pos[:-1] = self.pos[1:]
                            self.pos[-1] = coords
                        except ValueError:
                            continue
        except Exception as e:
            print(f"Serial Error: {e}")

    def update_plot(self):
        self.curve.setData(pos=self.pos)

    def closeEvent(self, event):
        self.running = False
        super().closeEvent(event)

if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    window = Serial3DPlotter()
    window.show()
    sys.exit(app.exec_())