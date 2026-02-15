# test_hvac_sender.py
"""
Test script to send fake HVAC commands to simulator
"""

import socket
import json
import time

def send_hvac_command(commands, host='localhost', port=5001):
    """Send HVAC commands via UDP"""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    
    payload = json.dumps({'commands': commands}).encode('utf-8')
    sock.sendto(payload, (host, port))
    sock.close()

def main():
    print("Sending test HVAC commands...\n")
    
    # Test 1: Driver only (zones 0 active, rest off)
    print("Test 1: Driver only (60 frames)")
    for i in range(60):
        commands = [
            {'temp_setpoint': 22.0, 'fan_speed': 100, 'active': 1},  # Zone 0: ON
            {'temp_setpoint': 28.0, 'fan_speed': 20, 'active': 0},   # Zone 1: OFF
            {'temp_setpoint': 28.0, 'fan_speed': 20, 'active': 0},   # Zone 2: OFF
            {'temp_setpoint': 28.0, 'fan_speed': 20, 'active': 0}    # Zone 3: OFF
        ]
        send_hvac_command(commands)
        time.sleep(0.1)
    
    print("\nTest 2: Emergency mode (60 frames)")
    for i in range(60):
        commands = [
            {'temp_setpoint': 18.0, 'fan_speed': 100, 'active': 1},  # MAX
            {'temp_setpoint': 18.0, 'fan_speed': 100, 'active': 1},  # MAX
            {'temp_setpoint': 18.0, 'fan_speed': 100, 'active': 1},  # MAX
            {'temp_setpoint': 18.0, 'fan_speed': 100, 'active': 1}   # MAX
        ]
        send_hvac_command(commands)
        time.sleep(0.1)
    
    print("\n✓ Test complete")

if __name__ == '__main__':
    main()