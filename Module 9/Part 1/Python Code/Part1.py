import csv
from datetime import datetime
import serial

PORT = "COM9"        # Change to your Arduino port (e.g., "COM4" on Windows or "/dev/ttyUSB0" on Linux/macOS)
BAUD_RATE = 9600
OUTPUT_FILE = "huskylens_log.csv"

# Optional: map learned HuskyLens Color IDs to human-readable labels
COLOR_NAMES = {
    1: "RED",
    2: "PURPLE",
    3: "BLUE",
}

def main():
    print(f"Connecting to {PORT} at {BAUD_RATE} baud...")
    with serial.Serial(PORT, BAUD_RATE, timeout=1) as ser, open(
        OUTPUT_FILE, mode="w", newline="", encoding="utf-8"
    ) as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow([
            "timestamp",
            "color_id",
            "color_name",
            "x_center",
            "y_center",
            "width",
            "height",
        ])

        print(f"Logging to {OUTPUT_FILE}. Press Ctrl+C to stop.")
        try:
            while True:
                raw_line = ser.readline().decode("utf-8", errors="ignore").strip()
                if not raw_line:
                    continue

                parts = raw_line.split(",")
                if len(parts) != 5:
                    continue

                try:
                    color_id = int(parts[0])
                    x_center = int(parts[1])
                    y_center = int(parts[2])
                    width = int(parts[3])
                    height = int(parts[4])
                except ValueError:
                    continue

                timestamp = datetime.now().isoformat(timespec="milliseconds")
                color_name = COLOR_NAMES.get(color_id, f"ID_{color_id}")

                row = [timestamp, color_id, color_name, x_center, y_center, width, height]
                writer.writerow(row)
                csvfile.flush()
                print(row)

        except KeyboardInterrupt:
            print(f"\nStopped. Data saved to {OUTPUT_FILE}.")

if __name__ == "__main__":
    main()
