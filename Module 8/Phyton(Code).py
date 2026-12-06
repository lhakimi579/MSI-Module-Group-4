import re
import time
import serial
import matplotlib

matplotlib.use("QtAgg")
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation

PORT = "COM3"  # Keep the COM port that is currently receiving data
ser = serial.Serial(PORT, 115200, timeout=0.1)

temperatures = []
elapsed_times = []
start_time = time.monotonic()

fig, ax = plt.subplots()
(line,) = ax.plot([], [], marker="o")
ax.set_title("Real-Time Temperature Monitoring")
ax.set_xlabel("Elapsed Time (s)")
ax.set_ylabel("Temperature (°C)")
ax.set_ylim(20, 40)
ax.grid(True)
fig.tight_layout()


def update(_frame):
    updated = False
    while ser.in_waiting:
        raw = ser.readline()
        if not raw:
            break
        text = raw.decode("utf-8", errors="ignore").strip()
        if not text:
            continue

        match = re.search(r"Temp:\s*([+-]?\d+(?:\.\d+)?)", text)
        if match:
            temp = float(match.group(1))
        else:
            try:
                temp = float(text)
            except ValueError:
                print(f"Ignored unrecognized line: {text!r}")
                continue

        elapsed = time.monotonic() - start_time
        elapsed_times.append(elapsed)
        temperatures.append(temp)
        updated = True
        print(f"[{elapsed:5.1f}s] Temperature: {temp:.2f} °C")

    if updated:
        line.set_data(elapsed_times, temperatures)
        ax.relim()
        ax.autoscale_view()

    return (line,)


ani = FuncAnimation(fig, update, interval=200, blit=False, cache_frame_data=False)

try:
    plt.show()
finally:
    ser.close()
