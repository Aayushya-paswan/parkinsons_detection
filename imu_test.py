import serial
import time

# --- CONFIGURATION ---
# Replace 'COM3' with your port (e.g., '/dev/ttyUSB0' on Linux/Mac)
SERIAL_PORT = 'COM12' 
BAUD_RATE = 115200

def parse_mpu_data():
    try:
        # Initialize Serial Connection
        ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
        time.sleep(2) # Wait for Arduino to reset/stabilize
        print(f"Connected to {SERIAL_PORT}...")

        while True:
            if ser.in_waiting > 0:
                # Read line and decode to string
                line = ser.readline().decode('utf-8', errors='ignore').strip()
                
                # Check if the line contains our data markers
                if "ACCEL:" in line and "GYRO:" in line:
                    try:
                        # Splitting logic based on your Arduino print format
                        parts = line.split('|')
                        
                        # Extracting Accelerometer (X, Y, Z)
                        accel_str = parts[0].replace("ACCEL:", "").strip()
                        ax, ay, az = [float(val) for val in accel_str.split(',')]
                        
                        # Extracting Temperature
                        temp_str = parts[1].replace("TEMP:", "").strip()
                        temp = float(temp_str)
                        
                        # Extracting Gyroscope (X, Y, Z)
                        gyro_str = parts[2].replace("GYRO:", "").strip()
                        gx, gy, gz = [float(val) for val in gyro_str.split(',')]

                        # Displaying the results
                        print(f"A: {ax:>5.2f}, {ay:>5.2f}, {az:>5.2f} | T: {temp}°C | G: {gx:>6.1f}, {gy:>6.1f}, {gz:>6.1f}")
                        
                    except (ValueError, IndexError):
                        # Skip malformed lines (common at startup)
                        continue

    except serial.SerialException as e:
        print(f"Error: {e}")
    except KeyboardInterrupt:
        print("\nStopping data collection.")
    finally:
        if 'ser' in locals() and ser.is_open:
            ser.close()

if __name__ == "__main__":
    parse_mpu_data()