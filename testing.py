import serial
import time


serial_port = 'COM12' 
baud_rate = 115200

try:
    ser = serial.Serial(serial_port, baud_rate, timeout=1)
    print(f"Connected to {serial_port}")
    time.sleep(2) 

    while True:
        if ser.in_waiting > 0:
            line = ser.readline().decode('utf-8', errors='ignore').rstrip()          
            print(f"Data: {line}")

except serial.SerialException as e:
    print(f"Error: {e}")
except KeyboardInterrupt:
    print("\nClosing connection...")
finally:
    if 'ser' in locals() and ser.is_open:
        ser.close()