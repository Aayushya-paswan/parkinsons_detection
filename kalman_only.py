import serial
import collections
import math


serial_port = 'COM10'  # Update this to your port
baud_rate = 115200
WINDOW_SIZE = 5  # Number of readings to average. Lower = faster, Higher = smoother.

# 2. Initialize buffers for each axis
# Using deque with maxlen automatically handles the "sliding window" logic
x_buffer = collections.deque(maxlen=WINDOW_SIZE)
y_buffer = collections.deque(maxlen=WINDOW_SIZE)
z_buffer = collections.deque(maxlen=WINDOW_SIZE)

def get_sma(new_value, buffer):
    buffer.append(new_value)
    return sum(buffer) / len(buffer)

try:
    ser = serial.Serial(serial_port, baud_rate, timeout=1)
    print(f"Connected to {serial_port}. Waiting for Air Piano data...")

    while True:
        if ser.in_waiting > 0:
            line = ser.readline().decode('utf-8').rstrip()
            
            try:
                # Assuming your ESP32 sends: "X: 0.12  Y: 0.45  Z: 9.81 m/s^2"
                # Simple split logic (adjust based on your exact Serial.print format)
                parts = line.replace('X:', '').replace('Y:', '').replace('Z:', '').replace('m/s^2', '').split()
                
                if len(parts) >= 3:
                    raw_x = float(parts[0])
                    raw_y = float(parts[1]) 
                    raw_z = float(parts[2])

                    # 3. Apply the SMA Filter
                    smooth_x = get_sma(raw_x, x_buffer)
                    smooth_y = get_sma(raw_y, y_buffer)
                    smooth_z = get_sma(raw_z, z_buffer)

                    # 4. Calculate Magnitude of the SMOOTHED data
                    mag = math.sqrt(smooth_x**2 + smooth_y**2 + smooth_z**2)

                    # Print to compare Raw vs Smoothed (Optional)
                    print(f"Raw Mag: {math.sqrt(raw_x**2+raw_y**2+raw_z**2):.2f} | Filtered Mag: {mag:.2f}")

            except (ValueError, IndexError):
                pass

except KeyboardInterrupt:
    print("\nStopping...")
finally:
    if 'ser' in locals(): ser.close()