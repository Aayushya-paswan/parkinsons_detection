import winsound

import serial
import time
import pyqtgraph as pg
from collections import deque
from pyqtgraph.Qt import QtCore, QtWidgets
import sys
import math

def play_c4():
    winsound.PlaySound(f"C:\\Users\\Lenovo\\Documents\\GitHub\\Imu + accelerometer data cleaning\\Air piano\\C4.wav", winsound.SND_FILENAME | winsound.SND_ASYNC)

def play_e4():
    winsound.PlaySound(f"C:\\Users\\Lenovo\\Documents\\GitHub\\Imu + accelerometer data cleaning\\Air piano\\E4.wav", winsound.SND_FILENAME | winsound.SND_ASYNC)

def play_a4():
    winsound.PlaySound(f"C:\\Users\\Lenovo\\Documents\\GitHub\\Imu + accelerometer data cleaning\\Air piano\\A4.wav", winsound.SND_FILENAME | winsound.SND_ASYNC)

def play_g4():
    winsound.PlaySound(f"C:\\Users\\Lenovo\\Documents\\GitHub\\Imu + accelerometer data cleaning\\Air piano\\G4.wav", winsound.SND_FILENAME | winsound.SND_ASYNC)
def play_d4():
    winsound.PlaySound(f"C:\\Users\\Lenovo\\Documents\\GitHub\\Imu + accelerometer data cleaning\\Air piano\\D4.wav", winsound.SND_FILENAME | winsound.SND_ASYNC)
faded = ['c', 'c', 'c', 'e', 'a', 'a', 'a', 'g', 'e', 'e', 'e', 'e', 'd', 'd', 'd', 'c']
i = 0;
class HighPassFilter:
    """Removes DC offset (like gravity) using an Exponential Moving Average."""
    def __init__(self, alpha=0.98): # Increased alpha so it doesn't "eat" fast taps
        self.alpha = alpha  
        self.gravity = None

    def update(self, measurement):
        if self.gravity is None:
            self.gravity = measurement
            
        # Estimate gravity (Low-Pass Filter)
        self.gravity = self.alpha * self.gravity + (1 - self.alpha) * measurement
        return measurement - self.gravity

serial_port = 'COM12' # Change this to your actual port
baud_rate = 115200
max_points = 200

# Tap Detection Constants
TAP_THRESHOLD = 6.0  
DEBOUNCE_SAMPLES = 20  

# --- Filter Initialization ---
# Using 0.98 to preserve the sharp transient spikes of a tap
hpf_x = HighPassFilter(alpha=0.98)
hpf_y = HighPassFilter(alpha=0.98)
hpf_z = HighPassFilter(alpha=0.98)

# --- Create application ---
app = QtWidgets.QApplication(sys.argv)
win = pg.GraphicsLayoutWidget(show=True, title="Real-time Tap Detection")
win.resize(800, 600)

# Create plot
plot = win.addPlot(title="Impact Magnitude (Tap Detection)")
plot.setLabel('left', 'Filtered Magnitude', units='m/s²')
plot.setLabel('bottom', 'Sample')
plot.showGrid(x=True, y=True)

# LOCK THE Y-AXIS to prevent the auto-scaling optical illusion
plot.setYRange(-2, 25) 

curve_mag = plot.plot(pen=pg.mkPen('y', width=2), name='Magnitude')

threshold_line = pg.InfiniteLine(
    pos=TAP_THRESHOLD, 
    angle=0, 
    pen=pg.mkPen('r', width=2, style=QtCore.Qt.PenStyle.DashLine), 
    label='Threshold', 
    labelOpts={'position':0.1, 'color': (255,0,0), 'fill': (255,255,255,100), 'movable': True}
)
plot.addItem(threshold_line)

# Data storage
mag_data = deque(maxlen=max_points)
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

def update():
    global counter, samples_since_last_tap, i
    try:
        current_threshold = threshold_line.value()

        while ser.in_waiting > 0:
            line = ser.readline().decode('utf-8', errors='ignore').rstrip()
            if line and 'X:' in line:
                # Parse numbers based on your specific Arduino output format
                parts = line.replace('X:', '').replace('Y:', '').replace('Z:', '').replace('m/s^2', '').split()
                nums = []
                for p in parts:
                    try:
                        nums.append(float(p))
                    except ValueError:
                        pass
                
                if len(nums) >= 3:
                    raw_x, raw_y, raw_z = nums[0], nums[1], nums[2]

                    hpf_x_val = 0 #hpf_x.update(raw_x)
                    hpf_y_val = 0 #hpf_y.update(raw_y)
                    hpf_z_val = hpf_z.update(raw_z)

                    magnitude = math.sqrt(hpf_x_val**2 + hpf_y_val**2 + hpf_z_val**2)
                    samples_since_last_tap += 1
                    
                    if magnitude > current_threshold and samples_since_last_tap > DEBOUNCE_SAMPLES:
                        print(f"tapped... (Peak: {magnitude:.2f})") 
                        samples_since_last_tap = 0 # Reset cooldown
                        if i >= len(faded):
                            i = 0
                            
                        if i < len(faded):
                            note = faded[i]
                            if note == 'c':
                                play_c4()
                            elif note == 'e':
                                play_e4()
                            elif note == 'a':
                                play_a4()
                            elif note == 'g':
                                play_g4()
                            elif note == 'd':
                                play_d4() 
                            i+=1
                
                        plot.getViewBox().setBackgroundColor((50, 50, 100))
                        QtCore.QTimer.singleShot(100, lambda: plot.getViewBox().setBackgroundColor('k'))
                        

                    # Store data for plotting
                    time_data.append(counter)
                    mag_data.append(magnitude)
                    counter += 1
        
        # Update curve
        if len(time_data) > 0:
            curve_mag.setData(list(time_data), list(mag_data))
            
    except Exception as e:
        # Ignore serial read errors that happen occasionally
        pass

# Timer for GUI updates
timer = QtCore.QTimer()
timer.timeout.connect(update)
timer.start(0)  # Update as fast as possible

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