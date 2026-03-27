import winsound
import serial
import time
import pyqtgraph as pg
from collections import deque
from pyqtgraph.Qt import QtCore, QtWidgets
import sys

# --- Audio Playback Functions (Absolute Paths) ---
def play_c4():
    winsound.PlaySound(r"C:\Users\Lenovo\Documents\GitHub\Imu + accelerometer data cleaning\Air piano\C4.wav", winsound.SND_FILENAME | winsound.SND_ASYNC)

def play_d4():
    winsound.PlaySound(r"C:\Users\Lenovo\Documents\GitHub\Imu + accelerometer data cleaning\Air piano\D4.wav", winsound.SND_FILENAME | winsound.SND_ASYNC)

def play_e4():
    winsound.PlaySound(r"C:\Users\Lenovo\Documents\GitHub\Imu + accelerometer data cleaning\Air piano\E4.wav", winsound.SND_FILENAME | winsound.SND_ASYNC)

def play_g4():
    winsound.PlaySound(r"C:\Users\Lenovo\Documents\GitHub\Imu + accelerometer data cleaning\Air piano\G4.wav", winsound.SND_FILENAME | winsound.SND_ASYNC)
def play_a4():
    winsound.PlaySound(r"C:\Users\Lenovo\Documents\GitHub\Imu + accelerometer data cleaning\Air piano\A4.wav", winsound.SND_FILENAME | winsound.SND_ASYNC)
def play_f4():
    winsound.PlaySound(r"C:\Users\Lenovo\Documents\GitHub\Imu + accelerometer data cleaning\Air piano\F4.wav", winsound.SND_FILENAME | winsound.SND_ASYNC)
def play_b4():
    winsound.PlaySound(r"C:\Users\Lenovo\Documents\GitHub\Imu + accelerometer data cleaning\Air piano\B4.wav", winsound.SND_FILENAME | winsound.SND_ASYNC)
def play_c5():
    winsound.PlaySound(r"C:\Users\Lenovo\Documents\GitHub\Imu + accelerometer data cleaning\Air piano\C5.wav", winsound.SND_FILENAME | winsound.SND_ASYNC)
def play_d5():
    winsound.PlaySound(r"C:\Users\Lenovo\Documents\GitHub\Imu + accelerometer data cleaning\Air piano\D5.wav", winsound.SND_FILENAME | winsound.SND_ASYNC)
def play_e5():
    winsound.PlaySound(r"C:\Users\Lenovo\Documents\GitHub\Imu + accelerometer data cleaning\Air piano\E5.wav", winsound.SND_FILENAME | winsound.SND_ASYNC)


# --- High Pass Filter ---
class HighPassFilter:
    """Removes DC offset (like gravity) using an Exponential Moving Average."""
    def __init__(self, alpha=0.98):
        self.alpha = alpha  
        self.gravity = None

    def update(self, measurement):
        if self.gravity is None:
            self.gravity = measurement
            
        self.gravity = self.alpha * self.gravity + (1 - self.alpha) * measurement
        return measurement - self.gravity

# --- Configuration Constants ---
serial_port = 'COM12'  # UPDATE THIS to your actual port if it changes
baud_rate = 115200
max_points = 150       # Number 5f points shown on the graph at once
DEBOUNCE_SAMPLES = 5

# --- Initial Sensor Thresholds ---
# You can hardcode your starting sensitivities here. Lower = more sensitive.
initial_thresholds = {
    'S1': 0.8,  # e.g., Index finger
    'S2': 0.9,  # e.g., Middle finger
    'S3': 0.9,  # e.g., Ring finger (usually weaker)
    'S4': 0.9   # e.g., Pinky finger (weakest)
}

# --- Multi-Sensor Setup ---
sensors = {
    'S1': {'hpf': HighPassFilter(0.98), 'cooldown': DEBOUNCE_SAMPLES, 'play': play_c4, 'data': deque(maxlen=max_points)},
    'S2': {'hpf': HighPassFilter(0.98), 'cooldown': DEBOUNCE_SAMPLES, 'play': play_d4, 'data': deque(maxlen=max_points)},
    'S3': {'hpf': HighPassFilter(0.98), 'cooldown': DEBOUNCE_SAMPLES, 'play': play_f4, 'data': deque(maxlen=max_points)},
    'S4': {'hpf': HighPassFilter(0.98), 'cooldown': DEBOUNCE_SAMPLES, 'play': play_e4, 'data': deque(maxlen=max_points)}
}

# Shared time axis for plotting
time_data = deque(maxlen=max_points)
counter = 0

# --- GUI Setup ---
app = QtWidgets.QApplication(sys.argv)
win = pg.GraphicsLayoutWidget(show=True, title="Real-time Air Piano (4 Sensors)")
win.resize(1000, 600)

plot = win.addPlot(title="Impact Magnitude (Z-Axis)")
plot.setLabel('left', 'Filtered Magnitude', units='m/s²')
plot.setLabel('bottom', 'Sample')
plot.showGrid(x=True, y=True)
plot.addLegend()

plot.setYRange(-2, 25) 

# Create 4 colored lines for the 4 sensors
curves = {
    'S1': plot.plot(pen=pg.mkPen('r', width=2), name='S1 (C4)'), # Red
    'S2': plot.plot(pen=pg.mkPen('g', width=2), name='S2 (D4)'), # Green
    'S3': plot.plot(pen=pg.mkPen('b', width=2), name='S3 (E4)'), # Blue
    'S4': plot.plot(pen=pg.mkPen('y', width=2), name='S4 (G4)')  # Yellow
}

# Create 4 individual, color-coded threshold lines
threshold_lines = {
    'S1': pg.InfiniteLine(pos=initial_thresholds['S1'], angle=0, pen=pg.mkPen('r', width=2, style=QtCore.Qt.PenStyle.DashLine), movable=True),
    'S2': pg.InfiniteLine(pos=initial_thresholds['S2'], angle=0, pen=pg.mkPen('g', width=2, style=QtCore.Qt.PenStyle.DashLine), movable=True),
    'S3': pg.InfiniteLine(pos=initial_thresholds['S3'], angle=0, pen=pg.mkPen('b', width=2, style=QtCore.Qt.PenStyle.DashLine), movable=True),
    'S4': pg.InfiniteLine(pos=initial_thresholds['S4'], angle=0, pen=pg.mkPen('y', width=2, style=QtCore.Qt.PenStyle.DashLine), movable=True)
}

# Add all 4 lines to the plot
for line in threshold_lines.values():
    plot.addItem(line)

# --- Serial Connection ---
try:
    ser = serial.Serial(serial_port, baud_rate, timeout=0)
    print(f"Connected to {serial_port}")
    time.sleep(2) # Give ESP32 time to reset
except Exception as e:
    print(f"Failed to connect to {serial_port}: {e}")
    sys.exit(1)

# --- Main Update Loop ---
def update():
    global counter
    try:
        while ser.in_waiting > 0:
            line = ser.readline().decode('utf-8', errors='ignore').rstrip()
            if not line:
                continue

            parts = line.split(',')
            current_z_vals = {'S1': 0.0, 'S2': 0.0, 'S3': 0.0, 'S4': 0.0}
            valid_read = False

            for part in parts:
                if '_Z:' in part:
                    try:
                        sensor_name, val_str = part.split('_Z:')
                        if sensor_name in current_z_vals:
                            current_z_vals[sensor_name] = float(val_str)
                            valid_read = True
                    except ValueError:
                        pass 

            if not valid_read:
                continue

            time_data.append(counter)
            
            for s_name in sensors.keys():
                s_data = sensors[s_name]
                raw_z = current_z_vals[s_name]
                
                # Apply High-Pass Filter
                filtered_z = s_data['hpf'].update(raw_z)
                magnitude = abs(filtered_z) 
                
                s_data['data'].append(magnitude)
                s_data['cooldown'] += 1
                
                # Check this specific sensor's live threshold line!
                current_sensor_threshold = threshold_lines[s_name].value()
                
                if magnitude > current_sensor_threshold and s_data['cooldown'] > DEBOUNCE_SAMPLES:
                    print(f"{s_name} tapped! (Peak: {magnitude:.2f} | Threshold: {current_sensor_threshold:.2f})")
                    s_data['cooldown'] = 0   
                    s_data['play']()         
                    
                    # Flash background briefly
                    plot.getViewBox().setBackgroundColor((50, 50, 100))
                    QtCore.QTimer.singleShot(50, lambda: plot.getViewBox().setBackgroundColor('k'))

            counter += 1

        if len(time_data) > 0:
            time_list = list(time_data)
            for s_name in sensors.keys():
                curves[s_name].setData(time_list, list(sensors[s_name]['data']))
                
    except Exception as e:
        pass

# --- Start the App ---
timer = QtCore.QTimer()
timer.timeout.connect(update)
timer.start(0)  

try:
    if sys.flags.interactive != 1 or not hasattr(QtCore, 'PYQT_VERSION'):
        app.exec()
except KeyboardInterrupt:
    pass
finally:
    if 'ser' in locals() and ser.is_open:
        ser.close()
        print("\nSerial port closed")