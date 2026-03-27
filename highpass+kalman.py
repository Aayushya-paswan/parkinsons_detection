import serial
import time
import pyqtgraph as pg
from collections import deque
from pyqtgraph.Qt import QtCore, QtWidgets
import sys

# --- Filter Implementations ---

class HighPassFilter:
    """Removes DC offset (like gravity) using an Exponential Moving Average."""
    def __init__(self, alpha=0.9):
        self.alpha = alpha  # Closer to 1.0 = slower adaptation, stronger filtering
        self.gravity = None

    def update(self, measurement):
        if self.gravity is None:
            self.gravity = measurement
            
        # Estimate gravity (Low-Pass Filter)
        self.gravity = self.alpha * self.gravity + (1 - self.alpha) * measurement
        return measurement - self.gravity

class SimpleKalmanFilter:
    """1D Kalman Filter for smoothing noisy sensor data."""
    def __init__(self, q=0.01, r=0.1, p=1.0, initial_value=0.0):
        self.q = q  # Process noise covariance (trust in model)
        self.r = r  # Measurement noise covariance (trust in sensor)
        self.p = p  # Estimation error covariance
        self.x = initial_value  # State estimate

    def update(self, measurement):
        # Prediction
        self.p = self.p + self.q

        # Measurement Update
        k = self.p / (self.p + self.r) # Kalman Gain
        self.x = self.x + k * (measurement - self.x)
        self.p = (1 - k) * self.p

        return self.x

# --- Configuration ---
serial_port = 'COM12' 
baud_rate = 115200
max_points = 200

# --- Filter Initialization ---
# Tune these parameters based on your specific sensor noise and movement speed
hpf_x = HighPassFilter(alpha=0.9)
hpf_y = HighPassFilter(alpha=0.9)
hpf_z = HighPassFilter(alpha=0.9)

kf_x = SimpleKalmanFilter(q=0.01, r=0.2)
kf_y = SimpleKalmanFilter(q=0.01, r=0.2)
kf_z = SimpleKalmanFilter(q=0.01, r=0.2)

# --- Create application ---
app = QtWidgets.QApplication(sys.argv)
win = pg.GraphicsLayoutWidget(show=True, title="Real-time Accelerometer")
win.resize(800, 600)

# Create plot
plot = win.addPlot(title="Filtered Accelerometer Data")
plot.setLabel('left', 'Acceleration', units='m/s²')
plot.setLabel('bottom', 'Sample')
plot.addLegend()
plot.showGrid(x=True, y=True)

# Create curves
curve_x = plot.plot(pen='r', name='X (Filtered)')
curve_y = plot.plot(pen='g', name='Y (Filtered)')
curve_z = plot.plot(pen='b', name='Z (Filtered)')

# Data storage
x_data = deque(maxlen=max_points)
y_data = deque(maxlen=max_points)
z_data = deque(maxlen=max_points)
time_data = deque(maxlen=max_points)

# Serial connection
try:
    ser = serial.Serial(serial_port, baud_rate, timeout=0)
    print(f"Connected to {serial_port}")
    time.sleep(2)
except:
    print("Failed to connect")
    sys.exit(1)

counter = 0

def update():
    global counter
    try:
        while ser.in_waiting > 0:
            line = ser.readline().decode('utf-8', errors='ignore').rstrip()
            if line and 'X:' in line:
                # Parse numbers
                parts = line.replace('X:', '').replace('Y:', '').replace('Z:', '').replace('m/s^2', '').split()
                nums = []
                for p in parts:
                    try:
                        nums.append(float(p))
                    except:
                        pass
                
                if len(nums) >= 3:
                    raw_x, raw_y, raw_z = nums[0], nums[1], nums[2]

                    # 1. Apply High-Pass Filter (Remove Gravity/DC Offset)
                    hpf_x_val = hpf_x.update(raw_x)
                    hpf_y_val = hpf_y.update(raw_y)
                    hpf_z_val = hpf_z.update(raw_z)

                    # 2. Apply Kalman Filter (Smooth Noise)
                    filt_x_val = kf_x.update(hpf_x_val)
                    filt_y_val = kf_y.update(hpf_y_val)
                    filt_z_val = kf_z.update(hpf_z_val)

                    time_data.append(counter)
                    x_data.append(filt_x_val)
                    y_data.append(filt_y_val)
                    z_data.append(filt_z_val)
                    counter += 1
        
        # Update curves
        if len(time_data) > 0:
            curve_x.setData(list(time_data), list(x_data))
            curve_y.setData(list(time_data), list(y_data))
            curve_z.setData(list(time_data), list(z_data))
    except Exception as e:
        # Better to catch the exception to see what went wrong during runtime
        # print(f"Error: {e}") 
        pass

# Timer for updates
timer = QtCore.QTimer()
timer.timeout.connect(update)
timer.start(0)  # As fast as possible

# Start event loop
try:
    if sys.flags.interactive != 1 or not hasattr(QtCore, 'PYQT_VERSION'):
        app.exec_()
except KeyboardInterrupt:
    pass
finally:
    if 'ser' in locals() and ser.is_open:
        ser.close()
        print("\nSerial port closed")