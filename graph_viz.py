import serial
import time
import pyqtgraph as pg
from collections import deque
from pyqtgraph.Qt import QtCore, QtWidgets
import sys

# Configuration
serial_port = 'COM12' 
baud_rate = 115200
max_points = 200

# Create application
app = QtWidgets.QApplication(sys.argv)
win = pg.GraphicsLayoutWidget(show=True, title="Real-time Accelerometer")
win.resize(800, 600)

# Create plot
plot = win.addPlot(title="Accelerometer Data")
plot.setLabel('left', 'Acceleration', units='m/s²')
plot.setLabel('bottom', 'Sample')
plot.addLegend()
plot.showGrid(x=True, y=True)

# Create curves
curve_x = plot.plot(pen='r', name='X')
curve_y = plot.plot(pen='g', name='Y')
curve_z = plot.plot(pen='b', name='Z')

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
                    time_data.append(counter)
                    x_data.append(nums[0])
                    y_data.append(nums[1])
                    z_data.append(nums[2])
                    counter += 1
        
        # Update curves
        if len(time_data) > 0:
            curve_x.setData(list(time_data), list(x_data))
            curve_y.setData(list(time_data), list(y_data))
            curve_z.setData(list(time_data), list(z_data))
    except:
        pass

# Timer for updates
timer = QtCore.QTimer()
timer.timeout.connect(update)
timer.start(0)  # As fast as possible

# Start event loop
try:
    sys.exit(app.exec_())
except KeyboardInterrupt:
    ser.close()
    print("\nClosed")