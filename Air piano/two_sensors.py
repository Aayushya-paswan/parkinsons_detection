import winsound
import serial
import time
import pyqtgraph as pg
from collections import deque
from pyqtgraph.Qt import QtCore, QtWidgets
import sys
import math

# --- Audio Playback Functions ---
def play_c():
    winsound.PlaySound(f"C:\\Users\\Lenovo\\Documents\\GitHub\\Imu + accelerometer data cleaning\\Air piano\\C4.wav", winsound.SND_FILENAME | winsound.SND_ASYNC)

def play_e():
    winsound.PlaySound(f"C:\\Users\\Lenovo\\Documents\\GitHub\\Imu + accelerometer data cleaning\\Air piano\\E4.wav", winsound.SND_FILENAME | winsound.SND_ASYNC)

def play_a():
    winsound.PlaySound(f"C:\\Users\\Lenovo\\Documents\\GitHub\\Imu + accelerometer data cleaning\\Air piano\\A4.wav", winsound.SND_FILENAME | winsound.SND_ASYNC)

def play_g():
    winsound.PlaySound(f"C:\\Users\\Lenovo\\Documents\\GitHub\\Imu + accelerometer data cleaning\\Air piano\\G4.wav", winsound.SND_FILENAME | winsound.SND_ASYNC)

def play_d():
    winsound.PlaySound(f"C:\\Users\\Lenovo\\Documents\\GitHub\\Imu + accelerometer data cleaning\\Air piano\\D4.wav", winsound.SND_FILENAME | winsound.SND_ASYNC)

faded = ['c', 'c', 'c', 'e', 'a', 'a', 'a', 'g', 'e', 'e', 'e', 'e', 'd', 'd', 'd', 'c']
i = 0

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

# --- Configuration ---
serial_port = 'COM12' # Change this to your actual port
baud_rate = 115200
max_points = 200

TAP_THRESHOLD = 1.0  
DEBOUNCE_SAMPLES = 20  

# --- Filter Initialization (Separate for each sensor!) ---
hpf1_x = HighPassFilter(alpha=0.98)
hpf1_y = HighPassFilter(alpha=0.98)
hpf1_z = HighPassFilter(alpha=0.98)

hpf2_x = HighPassFilter(alpha=0.98)
hpf2_y = HighPassFilter(alpha=0.98)
hpf2_z = HighPassFilter(alpha=0.98)

# --- Create application ---
app = QtWidgets.QApplication(sys.argv)
win = pg.GraphicsLayoutWidget(show=True, title="Real-time Dual Tap Detection")
win.resize(800, 600)

# Create plot
plot = win.addPlot(title="Impact Magnitude (Sensor 1 & 2)")
plot.setLabel('left', 'Filtered Magnitude', units='m/s²')
plot.setLabel('bottom', 'Sample')
plot.showGrid(x=True, y=True)
plot.addLegend() # Added a legend so you know which hand is which

plot.setYRange(-2, 25) 

# Two curves for two sensors
curve_mag1 = plot.plot(pen=pg.mkPen('y', width=2), name='Sensor 1 (Yellow)')
curve_mag2 = plot.plot(pen=pg.mkPen('c', width=2), name='Sensor 2 (Cyan)')

threshold_line = pg.InfiniteLine(
    pos=TAP_THRESHOLD, 
    angle=0, 
    pen=pg.mkPen('r', width=2, style=QtCore.Qt.PenStyle.DashLine), 
    label='Threshold', 
    labelOpts={'position':0.1, 'color': (255,0,0), 'fill': (255,255,255,100), 'movable': True}
)
plot.addItem(threshold_line)

# Data storage
mag1_data = deque(maxlen=max_points)
mag2_data = deque(maxlen=max_points)
time_data = deque(maxlen=max_points)

try:
    ser = serial.Serial(serial_port, baud_rate, timeout=0)
    print(f"Connected to {serial_port}")
    time.sleep(2)
except:
    print(f"Failed to connect to {serial_port}. Please check your connection.")
    sys.exit(1)

counter = 0
samples_since_last_tap = DEBOUNCE_SAMPLES

# Track the most recent readings for both sensors
current_mag1 = 0.0
current_mag2 = 0.0

def update():
    global counter, samples_since_last_tap, i, current_mag1, current_mag2
    try:
        current_threshold = threshold_line.value()

        while ser.in_waiting > 0:
            line = ser.readline().decode('utf-8', errors='ignore').rstrip()
            
            # 1. Parse Sensor 1
            if 'Sensor 1' in line and 'X:' in line:
                clean_str = line.split('->')[-1]
                parts = clean_str.replace('X:', '').replace('Y:', '').replace('Z:', '').split()
                nums = [float(p) for p in parts if p.replace('.','',1).replace('-','',1).isdigit()]
                
                if len(nums) >= 3:
                    hpf_x_val = hpf1_x.update(nums[0])
                    hpf_y_val = hpf1_y.update(nums[1])
                    hpf_z_val = hpf1_z.update(nums[2])
                    current_mag1 = math.sqrt(hpf_x_val**2 + hpf_y_val**2 + hpf_z_val**2)

            # 2. Parse Sensor 2
            elif 'Sensor 2' in line and 'X:' in line:
                clean_str = line.split('->')[-1]
                parts = clean_str.replace('X:', '').replace('Y:', '').replace('Z:', '').split()
                nums = [float(p) for p in parts if p.replace('.','',1).replace('-','',1).isdigit()]
                
                if len(nums) >= 3:
                    hpf_x_val = hpf2_x.update(nums[0])
                    hpf_y_val = hpf2_y.update(nums[1])
                    hpf_z_val = hpf2_z.update(nums[2])
                    current_mag2 = math.sqrt(hpf_x_val**2 + hpf_y_val**2 + hpf_z_val**2)

            # 3. Process the "Frame" when Arduino sends the dashed line
            elif '---' in line:
                time_data.append(counter)
                mag1_data.append(current_mag1)
                mag2_data.append(current_mag2)
                counter += 1
                samples_since_last_tap += 1
                
                # Check if EITHER sensor crossed the threshold
                if (current_mag1 > current_threshold or current_mag2 > current_threshold) and samples_since_last_tap > DEBOUNCE_SAMPLES:
                    
                    max_hit = max(current_mag1, current_mag2)
                    sensor_name = "Sensor 1" if current_mag1 > current_mag2 else "Sensor 2"
                    print(f"Tapped by {sensor_name}! (Peak: {max_hit:.2f})") 
                    
                    samples_since_last_tap = 0 # Reset cooldown
                    
                    # Play the song sequence
                    if i >= len(faded):
                        i = 0
                        
                    if i < len(faded):
                        note = faded[i]
                        if note == 'c': play_c()
                        elif note == 'e': play_e()
                        elif note == 'a': play_a()
                        elif note == 'g': play_g()
                        elif note == 'd': play_d()
                        i += 1
            
                    plot.getViewBox().setBackgroundColor((50, 50, 100))
                    QtCore.QTimer.singleShot(100, lambda: plot.getViewBox().setBackgroundColor('k'))

        # Update both curves on the graph
        if len(time_data) > 0:
            curve_mag1.setData(list(time_data), list(mag1_data))
            curve_mag2.setData(list(time_data), list(mag2_data))
            
    except Exception as e:
        pass

# Timer for GUI updates
timer = QtCore.QTimer()
timer.timeout.connect(update)
timer.start(0)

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