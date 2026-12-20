import json
import struct
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import minimalmodbus
import serial

PORT = '/dev/ttyUSB0'
SLAVE_ID = 1
BAUD_RATE = 9600
HTTP_PORT = 8080

ON_THRESHOLD_CM = 18
OFF_THRESHOLD_CM = 23

latest_telemetry = {
    "limit_switch": 0,
    "mpu_ax": 0,
    "mpu_ay": 0,
    "mpu_az": 0,
    "lidar_dist_cm": 0,
    "lidar_strength": 0,
    "pump_cmd": 0,
    "pump_status": 0,
    "override_mode": "AUTO",  # "AUTO", "FORCE_ON", "FORCE_OFF"
    "status_msg": "Starting...",
    "updated_at": 0,
}
state_lock = threading.Lock()

HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>Modbus RTU Water Pump Monitor</title>
  <style>
    body { font-family: Arial, sans-serif; background: #111827; color: #f9fafb; margin: 24px; }
    h1 { margin-bottom: 6px; font-size: 22px; }
    .sub { color: #9ca3af; font-size: 13px; margin-bottom: 20px; }
    .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 14px; }
    .card { background: #1f2937; border: 1px solid #374151; border-radius: 10px; padding: 16px; }
    .label { color: #9ca3af; font-size: 12px; text-transform: uppercase; }
    .val { font-size: 26px; font-weight: bold; margin-top: 6px; }
    .on { color: #34d399; }
    .off { color: #f87171; }
    .controls { margin-top: 18px; display: flex; gap: 10px; flex-wrap: wrap; }
    button { padding: 10px 16px; border: none; border-radius: 8px; cursor: pointer; font-weight: bold; }
    .btn-auto { background: #2563eb; color: white; }
    .btn-on { background: #059669; color: white; }
    .btn-off { background: #dc2626; color: white; }
  </style>
</head>
<body>
  <h1>Modbus RTU Sensor & Pump Dashboard</h1>
  <div class="sub" id="statusLine">Connecting...</div>

  <div class="grid">
    <div class="card"><div class="label">Limit Switch</div><div class="val" id="limitVal">--</div></div>
    <div class="card"><div class="label">MPU6050 Accel (X, Y, Z)</div><div class="val" id="accelVal">--</div></div>
    <div class="card"><div class="label">TF-Luna Distance</div><div class="val" id="lidarDist">-- cm</div></div>
    <div class="card"><div class="label">TF-Luna Strength</div><div class="val" id="lidarStr">--</div></div>
    <div class="card"><div class="label">Pump Cmd (Reg 6)</div><div class="val" id="pumpCmd">--</div></div>
    <div class="card"><div class="label">Actual Pump (Reg 7)</div><div class="val" id="pumpActual">--</div></div>
  </div>

  <div class="controls">
    <button class="btn-auto" onclick="setMode('AUTO')">Mode: AUTO</button>
    <button class="btn-on" onclick="setMode('FORCE_ON')">Force Pump ON</button>
    <button class="btn-off" onclick="setMode('FORCE_OFF')">Force Pump OFF</button>
  </div>

  <script>
    async function setMode(mode) {
      await fetch('/api/mode', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ mode })
      });
      poll();
    }

    async function poll() {
      try {
        const res = await fetch('/api/telemetry');
        const d = await res.json();
        document.getElementById('limitVal').textContent = d.limit_switch ? '1 (PRESSED)' : '0 (OPEN)';
        document.getElementById('accelVal').textContent = `${d.mpu_ax}, ${d.mpu_ay}, ${d.mpu_az}`;
        document.getElementById('lidarDist').textContent = `${d.lidar_dist_cm} cm`;
        document.getElementById('lidarStr').textContent = d.lidar_strength;

        const cmdEl = document.getElementById('pumpCmd');
        cmdEl.textContent = d.pump_cmd ? '1 (ON)' : '0 (OFF)';
        cmdEl.className = 'val ' + (d.pump_cmd ? 'on' : 'off');

        const actEl = document.getElementById('pumpActual');
        actEl.textContent = d.pump_status ? '1 (RUNNING)' : '0 (STOPPED)';
        actEl.className = 'val ' + (d.pump_status ? 'on' : 'off');

        document.getElementById('statusLine').textContent =
          `Mode: ${d.override_mode} | ${d.status_msg}`;
      } catch (e) {
        document.getElementById('statusLine').textContent = 'Dashboard poll error';
      }
    }

    setInterval(poll, 300);
    poll();
  </script>
</body>
</html>
"""

class DashboardHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/api/telemetry':
            with state_lock:
                payload = json.dumps(latest_telemetry).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
        else:
            body = HTML_PAGE.encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    def do_POST(self):
        if self.path == '/api/mode':
            length = int(self.headers.get('Content-Length', 0))
            data = json.loads(self.rfile.read(length) or b'{}')
            mode = data.get('mode', 'AUTO')
            if mode in ('AUTO', 'FORCE_ON', 'FORCE_OFF'):
                with state_lock:
                    latest_telemetry['override_mode'] = mode
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(b'{"ok":true}')
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):
        return

def to_signed_16(val):
    return struct.unpack('h', struct.pack('H', val))[0]

def modbus_worker():
    instrument = minimalmodbus.Instrument(PORT, SLAVE_ID)
    instrument.serial.baudrate = BAUD_RATE
    instrument.serial.bytesize = 8
    instrument.serial.parity = serial.PARITY_NONE
    instrument.serial.stopbits = 1
    instrument.serial.timeout = 1.0
    instrument.mode = minimalmodbus.MODE_RTU
    instrument.clear_buffers_before_each_transaction = False

    time.sleep(2.0)
    desired_cmd = 0
    last_written_cmd = None

    while True:
        try:
            if not instrument.serial.is_open:
                instrument.serial.open()
                time.sleep(0.5)

            regs = instrument.read_registers(0, 8, functioncode=3)
            limit_switch = regs[0]
            mpu_ax = to_signed_16(regs[1])
            mpu_ay = to_signed_16(regs[2])
            mpu_az = to_signed_16(regs[3])
            lidar_dist_cm = regs[4]
            lidar_strength = regs[5]
            pump_status = regs[7]

            with state_lock:
                mode = latest_telemetry['override_mode']

            if limit_switch == 1 or mode == 'FORCE_OFF':
                desired_cmd = 0
            elif mode == 'FORCE_ON':
                desired_cmd = 1
            elif 0 < lidar_dist_cm < ON_THRESHOLD_CM:
                desired_cmd = 1
            elif lidar_dist_cm == 0 or lidar_dist_cm > OFF_THRESHOLD_CM:
                desired_cmd = 0

            if desired_cmd != last_written_cmd or (desired_cmd == 0 and pump_status == 1):
                instrument.write_register(6, desired_cmd, functioncode=6)
                last_written_cmd = desired_cmd
                time.sleep(0.05)

            with state_lock:
                latest_telemetry.update({
                    "limit_switch": limit_switch,
                    "mpu_ax": mpu_ax,
                    "mpu_ay": mpu_ay,
                    "mpu_az": mpu_az,
                    "lidar_dist_cm": lidar_dist_cm,
                    "lidar_strength": lidar_strength,
                    "pump_cmd": desired_cmd,
                    "pump_status": pump_status,
                    "status_msg": "OK",
                    "updated_at": time.time(),
                })

            print(
                f"Limit: {limit_switch} | "
                f"Accel (X,Y,Z): ({mpu_ax:+4d}, {mpu_ay:+4d}, {mpu_az:+4d}) | "
                f"LiDAR: {lidar_dist_cm:3d} cm (Str: {lidar_strength:4d}) | "
                f"Pump Cmd: {desired_cmd} | Actual Pump: {pump_status}"
            )

        except (minimalmodbus.NoResponseError, minimalmodbus.InvalidResponseError) as e:
            with state_lock:
                latest_telemetry["status_msg"] = f"Modbus glitch: {e}"
            time.sleep(0.2)
        except (OSError, serial.SerialException) as e:
            with state_lock:
                latest_telemetry["status_msg"] = f"Serial hiccup: {e}"
            try:
                instrument.serial.close()
            except Exception:
                pass
            last_written_cmd = None
            time.sleep(0.5)

        time.sleep(0.25)

if __name__ == "__main__":
    server = ThreadingHTTPServer(("0.0.0.0", HTTP_PORT), DashboardHandler)
    t = threading.Thread(target=modbus_worker, daemon=True)
    t.start()
    print(f"Dashboard running at http://0.0.0.0:{HTTP_PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down dashboard.")