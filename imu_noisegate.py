import sys
import serial
import pyqtgraph as pg
from PyQt5.QtWidgets import QApplication, QMainWindow, QVBoxLayout, QWidget
from PyQt5.QtCore import QTimer
from collections import deque

SERIAL_PORT = 'COM12'  # Change this to your Arduino's port (e.g., 'COM3' or '/dev/ttyUSB0')
BAUD_RATE = 115200
MAX_DATAPOINTS = 200  # Number of points to show on the screen at once

class MPUVisualizer(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("MPU6050 Real-Time Data (Thresholded)")
        self.resize(800, 600)

        # Connect to Serial Port
        try:
            self.ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=0)
        except Exception as e:
            print(f"Failed to connect to {SERIAL_PORT}: {e}")
            sys.exit(1)

        # Central widget and layout
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.layout = QVBoxLayout(self.central_widget)

        # PyQtGraph widget
        self.graph_widget = pg.GraphicsLayoutWidget()
        self.layout.addWidget(self.graph_widget)

        # Set up buffers (deques) for data
        self.time_data = deque(maxlen=MAX_DATAPOINTS)
        self.acc_x = deque(maxlen=MAX_DATAPOINTS)
        self.acc_y = deque(maxlen=MAX_DATAPOINTS)
        self.acc_z = deque(maxlen=MAX_DATAPOINTS)
        self.temp  = deque(maxlen=MAX_DATAPOINTS)
        self.gyr_x = deque(maxlen=MAX_DATAPOINTS)
        self.gyr_y = deque(maxlen=MAX_DATAPOINTS)
        self.gyr_z = deque(maxlen=MAX_DATAPOINTS)
        self.counter = 0

        self.setup_plots()

        # Setup Timer for updating plots
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_data)
        self.timer.start(20) # Update every 20ms

    def setup_plots(self):
        # 1. Accelerometer Plot
        self.p1 = self.graph_widget.addPlot(title="Accelerometer (g)")
        self.p1.showGrid(x=True, y=True)
        self.p1.addLegend()
        self.curve_ax = self.p1.plot(pen='r', name="Acc X")
        self.curve_ay = self.p1.plot(pen='g', name="Acc Y")
        self.curve_az = self.p1.plot(pen='b', name="Acc Z")
        self.graph_widget.nextRow()

        # 2. Gyroscope Plot
        self.p2 = self.graph_widget.addPlot(title="Gyroscope (°/s)")
        self.p2.showGrid(x=True, y=True)
        self.p2.addLegend()
        self.curve_gx = self.p2.plot(pen='r', name="Gyro X")
        self.curve_gy = self.p2.plot(pen='g', name="Gyro Y")
        self.curve_gz = self.p2.plot(pen='b', name="Gyro Z")
        self.graph_widget.nextRow()

        # 3. Temperature Plot
        self.p3 = self.graph_widget.addPlot(title="Temperature (°C)")
        self.p3.showGrid(x=True, y=True)
        self.curve_t = self.p3.plot(pen='y')

    def parse_serial_line(self, line):
        """
        Expects line format: 
        ACCEL:0.01,-0.02,1.01 | TEMP:25.4 | GYRO:0.1,-0.5,0.0
        """
        try:
            line_str = line.decode('utf-8').strip()
            
            # Skip startup messages
            if not line_str.startswith("ACCEL:"):
                return False

            # Split into sections
            parts = line_str.split(" | ")
            accel_str = parts[0].replace("ACCEL:", "")
            temp_str = parts[1].replace("TEMP:", "")
            gyro_str = parts[2].replace("GYRO:", "")

            # Parse floats
            ax, ay, az = map(float, accel_str.split(","))
            t = float(temp_str)
            gx, gy, gz = map(float, gyro_str.split(","))

            # --- THRESHOLD LOGIC ---
            # If the absolute value is <= 0.1, force it to 0.0
            threshold = 0.2
            
            ax = 0.0 if abs(ax) <= threshold else ax
            ay = 0.0 if abs(ay) <= threshold else ay
            az = 0.0 if abs(az) <= threshold else az
            
            gx = 0.0 if abs(gx) <= threshold else gx
            gy = 0.0 if abs(gy) <= threshold else gy
            gz = 0.0 if abs(gz) <= threshold else gz
            # -----------------------

            # Append to buffers
            self.time_data.append(self.counter)
            self.acc_x.append(ax)
            self.acc_y.append(ay)
            self.acc_z.append(az)
            self.temp.append(t)  # Left temperature untouched
            self.gyr_x.append(gx)
            self.gyr_y.append(gy)
            self.gyr_z.append(gz)
            self.counter += 1

            return True

        except Exception as e:
            # Catch parsing errors (e.g., corrupted serial data)
            pass
        return False

    def update_data(self):
        data_updated = False
        
        # Read all available lines in the serial buffer
        while self.ser.in_waiting:
            line = self.ser.readline()
            if self.parse_serial_line(line):
                data_updated = True

        # Only redraw if we actually got new data
        if data_updated and len(self.time_data) > 0:
            time_list = list(self.time_data)
            
            self.curve_ax.setData(time_list, list(self.acc_x))
            self.curve_ay.setData(time_list, list(self.acc_y))
            self.curve_az.setData(time_list, list(self.acc_z))
            
            self.curve_gx.setData(time_list, list(self.gyr_x))
            self.curve_gy.setData(time_list, list(self.gyr_y))
            self.curve_gz.setData(time_list, list(self.gyr_z))
            
            self.curve_t.setData(time_list, list(self.temp))

    def closeEvent(self, event):
        # Ensure serial port is closed when the window is closed
        if self.ser.is_open:
            self.ser.close()
        event.accept()

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = MPUVisualizer()
    window.show()
    sys.exit(app.exec_())