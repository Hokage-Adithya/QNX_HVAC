# hvac_simulator.py
import socket
import json
import time
import os
from datetime import datetime

LISTEN_PORT = 5005
DASHBOARD_PORT = 5003
LOG_DIR = r"C:\Users\baluc\QNX Project\laptop_code\logs"
LOG_FILE = os.path.join(LOG_DIR, "hvac_power_log.csv")

os.makedirs(LOG_DIR, exist_ok=True)
if not os.path.exists(LOG_FILE):
    with open(LOG_FILE, "w") as f:
        f.write("timestamp,power_w,savings_pct\n")

def main():
    print("✓ HVAC Simulator starting...")
    
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(("", LISTEN_PORT))
    print(f"✓ Listening on port {LISTEN_PORT}")
    
    dash_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    
    while True:
        try:
            data, addr = sock.recvfrom(8192)
            payload = json.loads(data.decode('utf-8'))
            
            power = payload.get("power", 0)
            baseline = 2200
            savings = ((baseline - power) / baseline) * 100
            
            # Log
            ts = datetime.now().isoformat()
            with open(LOG_FILE, "a") as f:
                f.write(f"{ts},{int(power)},{savings:.1f}\n")
            
            # Send to dashboard
            feedback = {"power": power, "savings": savings}
            dash_sock.sendto(json.dumps(feedback).encode(), ("127.0.0.1", DASHBOARD_PORT))
            
            print(f"[HVAC_SIM] Power={power:.0f}W | Savings={savings:.1f}%")
            
        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"Error: {e}")
            time.sleep(1)

if __name__ == "__main__":
    main()