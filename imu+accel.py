import serial
import time
import pyqtgraph as pg
from collections import deque
from pyqtgraph.Qt import QtCore, QtWidgets
import sys
import re

# --- Filter Implementations ---

class SimpleKalmanFilter:
    """1D Kalman Filter for smoothing noisy sensor data."""
    def __init__(self, q=0.01, r=0.1, p=1.0, initial_value=0.0):
        self.q = q  # Process noise covariance (trust in model)
        self.r = r  # Measurement noise covariance (trust in sensor)
        self.p = p  # Estimation error covariance
        self.x = initial_value  # State estimate

    def update(self, measurement):
        self.p = self.p + self.q

        # Measurement Update
        k = self.p / (self.p + self.r) # Kalman Gain
        self.x = self.x + k * (measurement - self.x)
        self.p = (1 - k) * self.p

        return self.x

# --- Configuration ---
serial_port = 'COM12' # CHANGE THIS to your actual port
baud_rate = 115200
max_points = 200

# --- Filter Initialization ---
# ADXL345 Filters
adxl_kf  = [SimpleKalmanFilter(q=0.01, r=0.2) for _ in range(3)]

# MPU6050 Accelerometer Filters
mpu_a_kf  = [SimpleKalmanFilter(q=0.01, r=0.2) for _ in range(3)]

# MPU6050 Gyroscope Filters (Kalman for noise)
mpu_g_kf  = [SimpleKalmanFilter(q=0.01, r=0.1) for _ in range(3)]

# --- Create Application & Layout ---
app = QtWidgets.QApplication(sys.argv)
win = pg.GraphicsLayoutWidget(show=True, title="Dual IMU Real-time Data")
win.resize(1000, 800)

# 1. ADXL345 Plot
p1 = win.addPlot(title="ADXL345 Accelerometer (Filtered)")
p1.setLabel('left', 'Accel', units='g')
p1.showGrid(x=True, y=True)
p1.addLegend()
adxl_curves = [p1.plot(pen='r', name='X'), p1.plot(pen='g', name='Y'), p1.plot(pen='b', name='Z')]

win.nextRow()

# 2. MPU6050 Accel Plot
p2 = win.addPlot(title="MPU6050 Accelerometer (Filtered)")
p2.setLabel('left', 'Accel', units='g')
p2.showGrid(x=True, y=True)
p2.addLegend()
mpu_a_curves = [p2.plot(pen='r', name='X'), p2.plot(pen='g', name='Y'), p2.plot(pen='b', name='Z')]

win.nextRow()

# 3. MPU6050 Gyro Plot
p3 = win.addPlot(title="MPU6050 Gyroscope (Filtered)")
p3.setLabel('left', 'Gyro', units='deg/s')
p3.setLabel('bottom', 'Sample')
p3.showGrid(x=True, y=True)
p3.addLegend()
mpu_g_curves = [p3.plot(pen='r', name='X'), p3.plot(pen='g', name='Y'), p3.plot(pen='b', name='Z')]

# Data storage
time_data = deque(maxlen=max_points)
adxl_data = [deque(maxlen=max_points) for _ in range(3)]
mpu_a_data = [deque(maxlen=max_points) for _ in range(3)]
mpu_g_data = [deque(maxlen=max_points) for _ in range(3)]

# Serial connection
try:
    ser = serial.Serial(serial_port, baud_rate, timeout=0)
    print(f"Connected to {serial_port}")
    time.sleep(2) # Give Arduino time to reset
except:
    print(f"Failed to connect to {serial_port}. Check port and close serial monitor.")
    sys.exit(1)

counter = 0

# Temporary storage for a single frame of data
frame_adxl = None
frame_mpu_a = None
frame_mpu_g = None

def extract_numbers(line_str, split_keyword):
    """Helper to pull XYZ floats from the serial string safely."""
    try:
        parts = line_str.split(split_keyword)[1]
        # Regex to find all numbers (including negatives and decimals)
        nums = [float(s) for s in re.findall(r"[-+]?(?:\d*\.\d+|\d+)", parts)]
        if len(nums) >= 3:
            return nums[:3]
    except Exception:
        pass
    return None

def update():
    global counter, frame_adxl, frame_mpu_a, frame_mpu_g
    try:
        while ser.in_waiting > 0:
            line = ser.readline().decode('utf-8', errors='ignore').rstrip()
            
            # Parse each line based on the ESP32 code's output format
            if "ADXL345 -> Accel" in line:
                frame_adxl = extract_numbers(line, "Accel")
            elif "MPU6050 -> Accel" in line:
                frame_mpu_a = extract_numbers(line, "Accel")
            elif "Gyro" in line:
                frame_mpu_g = extract_numbers(line, "Gyro")
            
            # When we hit the separator, process the completed frame
            elif "---" in line:
                if frame_adxl and frame_mpu_a and frame_mpu_g:
                    time_data.append(counter)
                    
                    for i in range(3):
                        # ADXL processing (Kalman ONLY)
                        adxl_data[i].append(adxl_kf[i].update(frame_adxl[i]))
                        
                        # MPU Accel processing (Kalman ONLY)
                        mpu_a_data[i].append(mpu_a_kf[i].update(frame_mpu_a[i]))
                        
                        # MPU Gyro processing (Kalman ONLY)
                        mpu_g_data[i].append(mpu_g_kf[i].update(frame_mpu_g[i]))

                    counter += 1
                    
                    # Update graphs
                    for i in range(3):
                        adxl_curves[i].setData(list(time_data), list(adxl_data[i]))
                        mpu_a_curves[i].setData(list(time_data), list(mpu_a_data[i]))
                        mpu_g_curves[i].setData(list(time_data), list(mpu_g_data[i]))

                # Reset frame storage for the next loop
                frame_adxl = None
                frame_mpu_a = None
                frame_mpu_g = None

    except Exception as e:
        pass # print(f"Error: {e}")

# Timer for updates
timer = QtCore.QTimer()
timer.timeout.connect(update)
timer.start(0)  # Update as fast as the serial port allows

# Start event loop
try:
    if sys.flags.interactive != 1 or not hasattr(QtCore, 'PYQT_VERSION'):
        app.exec()
except KeyboardInterrupt:
    pass
finally:
    if 'ser' in locals() and ser.is_open:
        ser.close()
        print("\nSerial port closed")