# udp_radar_sender.py
"""
SafeCabin UDP Radar Sender
Sends pre-recorded radar scenarios to Raspberry Pi
"""

import socket
import json
import time
import pickle
import os
import sys

# ============= CONFIGURATION =============
RASPBERRY_PI_IP = '10.0.0.1'  # ← UPDATE WITH YOUR PI's IP
RASPBERRY_PI_PORT = 5002           # Must match common.h UDP_PORT_RADAR
DASHBOARD_PORT = 5004              # Send to dashboard too
SCENARIO_PATH = r'C:\Users\baluc\QNX Project\scenarios'
# =========================================

class RadarSender:
    def __init__(self, pi_ip, pi_port, dashboard_port=None):
        """Initialize UDP sender"""
        self.pi_ip = pi_ip
        self.pi_port = pi_port
        self.dashboard_port = dashboard_port
        
        # Create UDP socket
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.pi_target = (pi_ip, pi_port)
        
        # Dashboard target (localhost)
        if dashboard_port:
            self.dashboard_target = ('127.0.0.1', dashboard_port)
        else:
            self.dashboard_target = None
        
        print(f"✓ UDP Radar Sender initialized")
        print(f"  Raspberry Pi: {pi_ip}:{pi_port}")
        if dashboard_port:
            print(f"  Dashboard: 127.0.0.1:{dashboard_port}")
        print(f"  Protocol: UDP")
    
    def send_frame(self, frame):
        """Send a single radar frame to Pi and Dashboard"""
        # Create simplified JSON payload
        payload = {
            'frame_id': frame['frame_id'],
            'timestamp': frame['timestamp'],
            'num_points': frame['num_points'],
            'scenario_name': frame['scenario_name'],
            'points': [
                {
                    'x': float(p['x']),
                    'y': float(p['y']),
                    'z': float(p['z']),
                    'rcs': float(p['rcs']),
                    'doppler': float(p['doppler'])
                }
                for p in frame['points'][:100]  # Limit to 100 points per frame
            ]
        }
        
        # Convert to JSON
        json_data = json.dumps(payload).encode('utf-8')
        
        try:
            # Send to Raspberry Pi
            self.sock.sendto(json_data, self.pi_target)
            
            # ALSO send to Dashboard (localhost)
            if self.dashboard_target:
                self.sock.sendto(json_data, self.dashboard_target)
            
            return True
        except Exception as e:
            print(f"❌ Send error: {e}")
            return False
    
    def send_scenario(self, scenario_file, loop=False):
        """Send entire scenario to Raspberry Pi"""
        print(f"\n📡 Loading scenario: {os.path.basename(scenario_file)}")
        
        # Load scenario
        try:
            with open(scenario_file, 'rb') as f:
                frames = pickle.load(f)
        except Exception as e:
            print(f"❌ Error loading scenario: {e}")
            return
        
        print(f"✓ Loaded {len(frames)} frames")
        print(f"  Duration: {len(frames)/10:.1f}s at 10 FPS")
        print(f"  Scenario: {frames[0]['scenario_name']}")
        print()
        
        print("📤 Sending to Raspberry Pi...")
        print(f"  (Press Ctrl+C to stop)\n")
        
        frame_count = 0
        start_time = time.time()
        
        try:
            while True:
                for i, frame in enumerate(frames):
                    # Send frame
                    if self.send_frame(frame):
                        frame_count += 1
                        
                        # Print progress every 50 frames
                        if frame_count % 50 == 0:
                            elapsed = time.time() - start_time
                            fps = frame_count / elapsed if elapsed > 0 else 0
                            print(f"[{elapsed:6.1f}s] Sent frame {frame_count:4d} | "
                                  f"Scenario: {frame['scenario_name']:20s} | "
                                  f"FPS: {fps:4.1f}")
                    
                    # Maintain 10 FPS (100ms per frame)
                    time.sleep(0.1)
                
                # If not looping, exit after one playback
                if not loop:
                    break
                
                print(f"\n🔄 Looping scenario (iteration complete)\n")
        
        except KeyboardInterrupt:
            print("\n\n⚠️  Transmission stopped by user")
        
        finally:
            elapsed_total = time.time() - start_time
            print(f"\n✓ Transmission complete")
            print(f"  Total frames sent: {frame_count}")
            print(f"  Total time: {elapsed_total:.1f}s")
            print(f"  Average FPS: {frame_count/elapsed_total:.1f}")
    
    def close(self):
        """Close socket"""
        self.sock.close()

# ============= MAIN PROGRAM =============

def main():
    print("\n" + "="*70)
    print("  SafeCabin: UDP Radar Data Sender")
    print("="*70)
    print()
    
    # Check scenario folder
    if not os.path.exists(SCENARIO_PATH):
        print(f"❌ ERROR: Scenario folder not found!")
        print(f"   Looking for: {SCENARIO_PATH}")
        return
    
    # List available scenarios
    scenarios = {
        '1': os.path.join(SCENARIO_PATH, 'normal_driving.pkl'),
        '2': os.path.join(SCENARIO_PATH, 'forgotten_child.pkl'),
        '3': os.path.join(SCENARIO_PATH, 'full_car.pkl')
    }
    
    print(f"✓ Scenario folder: {SCENARIO_PATH}")
    print(f"✓ Target Raspberry Pi: {RASPBERRY_PI_IP}:{RASPBERRY_PI_PORT}")
    print()
    print("Available scenarios:\n")
    
    available = []
    for key, filepath in scenarios.items():
        if os.path.exists(filepath):
            size_mb = os.path.getsize(filepath) / (1024*1024)
            name = os.path.basename(filepath).replace('.pkl', '').replace('_', ' ').title()
            print(f"  [{key}] {name:25s} ({size_mb:4.1f} MB) ✓")
            available.append(key)
        else:
            name = os.path.basename(filepath).replace('.pkl', '')
            print(f"  [{key}] {name:25s} ❌ NOT FOUND")
    
    if not available:
        print("\n❌ No scenario files found!")
        return
    
    # Get user choice
    print()
    while True:
        choice = input(f"Select scenario ({'/'.join(available)}) or 'q' to quit: ").strip()
        
        if choice.lower() == 'q':
            print("👋 Goodbye!")
            return
        
        if choice in available:
            break
        
        print(f"❌ Invalid choice. Please enter {' or '.join(available)}")
    
    # Ask about looping
    print()
    loop_choice = input("Loop continuously? (y/n): ").strip().lower()
    loop = (loop_choice == 'y' or loop_choice == 'yes')
    
    # Create sender and transmit
    sender = RadarSender(RASPBERRY_PI_IP, RASPBERRY_PI_PORT, dashboard_port=DASHBOARD_PORT)
    
    try:
        sender.send_scenario(scenarios[choice], loop=loop)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        sender.close()

if __name__ == '__main__':
    main()