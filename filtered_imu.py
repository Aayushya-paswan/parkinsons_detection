import sys
import serial
import pyqtgraph as pg
from PyQt5.QtWidgets import QApplication, QMainWindow, QVBoxLayout, QWidget
from PyQt5.QtCore import QTimer
from collections import deque

# --- CONFIGURATION ---
SERIAL_PORT = 'COM12'  # Change this to your Arduino's port
BAUD_RATE = 115200
MAX_DATAPOINTS = 200   # Number of points to show on the screen at once

# --- FILTER CLASSES ---
class HighPassFilter:
    """ First-order IIR High Pass Filter """
    def __init__(self, alpha=0.9):
        self.alpha = alpha
        self.y_prev = 0.0
        self.x_prev = 0.0
        self.initialized = False

    def update(self, x):
        if not self.initialized:
            self.y_prev = 0.0
            self.x_prev = x
            self.initialized = True
            return 0.0 # Initial state assumes 0 DC offset

        # HPF difference equation
        y = self.alpha * self.y_prev + self.alpha * (x - self.x_prev)
        self.x_prev = x
        self.y_prev = y
        return y

class KalmanFilter1D:
    """ Standard 1D Kalman Filter """
    def __init__(self, process_noise=1e-4, measurement_noise=1e-2):
        self.q = process_noise      # Q: Process noise covariance
        self.r = measurement_noise  # R: Measurement noise covariance
        self.x = 0.0                # State estimate
        self.p = 1.0                # Estimate covariance
        self.initialized = False

    def update(self, measurement):
        if not self.initialized:
            self.x = measurement
            self.initialized = True
            return self.x
        
        # Prediction
        self.p = self.p + self.q
        
        # Measurement Update (Kalman Gain)
        k = self.p / (self.p + self.r)
        self.x = self.x + k * (measurement - self.x)
        self.p = (1 - k) * self.p
        
        return self.x

class MPUVisualizer(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("MPU6050 Real-Time Denoised Data")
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

        # Initialize Filters for each axis
        # alpha ~ 0.9 to 0.98. Lower alpha = more aggressive high-pass (removes more low frequencies)
        self.hpf = {axis: HighPassFilter(alpha=0.95) for axis in ['ax', 'ay', 'az', 'gx', 'gy', 'gz']}
        
        # Q: Process Noise, R: Measurement Noise. 
        # Increase R to smooth more (but adds lag). Decrease Q to trust model over measurement.
        self.kf = {axis: KalmanFilter1D(process_noise=1e-4, measurement_noise=0.05) for axis in ['ax', 'ay', 'az', 'gx', 'gy', 'gz']}

        self.setup_plots()

        # Setup Timer for updating plots
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_data)
        self.timer.start(20) # Update every 20ms

    def setup_plots(self):
        # 1. Accelerometer Plot
        self.p1 = self.graph_widget.addPlot(title="Filtered Accelerometer (g)")
        self.p1.showGrid(x=True, y=True)
        self.p1.addLegend()
        self.curve_ax = self.p1.plot(pen='r', name="Acc X")
        self.curve_ay = self.p1.plot(pen='g', name="Acc Y")
        self.curve_az = self.p1.plot(pen='b', name="Acc Z")
        self.graph_widget.nextRow()

        # 2. Gyroscope Plot
        self.p2 = self.graph_widget.addPlot(title="Filtered Gyroscope (°/s)")
        self.p2.showGrid(x=True, y=True)
        self.p2.addLegend()
        self.curve_gx = self.p2.plot(pen='r', name="Gyro X")
        self.curve_gy = self.p2.plot(pen='g', name="Gyro Y")
        self.curve_gz = self.p2.plot(pen='b', name="Gyro Z")
        self.graph_widget.nextRow()

     

    def parse_serial_line(self, line):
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

            # Filter the data: Raw -> HPF -> Kalman
            raw_data = {'ax': ax, 'ay': ay, 'az': az, 'gx': gx, 'gy': gy, 'gz': gz}
            filt_data = {}

            for axis, val in raw_data.items():
                hpf_val = self.hpf[axis].update(val)
                kalman_val = self.kf[axis].update(hpf_val)
                filt_data[axis] = kalman_val

            # Append to buffers
            self.time_data.append(self.counter)
            self.acc_x.append(filt_data['ax'])
            self.acc_y.append(filt_data['ay'])
            self.acc_z.append(filt_data['az'])
            self.temp.append(t)  # Kept raw, as temp drift is usually real
            self.gyr_x.append(filt_data['gx'])
            self.gyr_y.append(filt_data['gy'])
            self.gyr_z.append(filt_data['gz'])
            
            self.counter += 1
            return True

        except Exception as e:
            pass
        return False

    def update_data(self):
        data_updated = False
        
        while self.ser.in_waiting:
            line = self.ser.readline()
            if self.parse_serial_line(line):
                data_updated = True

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
        if self.ser.is_open:
            self.ser.close()
        event.accept()

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = MPUVisualizer()
    window.show()
    sys.exit(app.exec_())