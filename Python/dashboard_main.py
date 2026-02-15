# dashboard_main.py
"""
SafeCabin Complete Dashboard - AUTO-VISUALIZATION
Automatically displays live radar data being sent to Raspberry Pi
"""

import sys
import socket
import json
import threading
import time
import pickle
import os
from datetime import datetime
from collections import deque
import struct

import numpy as np
import matplotlib
matplotlib.use('Qt5Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from mpl_toolkits.mplot3d import Axes3D
from matplotlib.patches import Rectangle, FancyBboxPatch

try:
    from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                                  QHBoxLayout, QPushButton, QComboBox, QLabel, 
                                  QTextEdit, QGroupBox, QGridLayout, QLCDNumber)
    from PyQt5.QtCore import QTimer, pyqtSignal, QObject
    from PyQt5.QtGui import QFont
except ImportError:
    print("❌ PyQt5 not installed!")
    print("   Install with: pip install PyQt5")
    sys.exit(1)

# ============= CONFIGURATION =============
RASPBERRY_PI_IP = '10.0.0.1'  # ← UPDATE WITH YOUR PI's IP
RADAR_SNIFF_PORT = 5004             # Listen to radar data being sent
HVAC_PORT = 5003                    # Receive HVAC data from Pi
# =========================================

class LiveRadarReceiver(QObject):
    """Sniffs/receives live radar data being sent to Raspberry Pi"""
    frame_received = pyqtSignal(dict)
    
    def __init__(self, port):
        super().__init__()
        self.port = port
        self.running = False
        self.sock = None
        self.frame_count = 0
    
    def start(self):
        """Start receiving radar data"""
        self.running = True
        self.thread = threading.Thread(target=self._receive_loop, daemon=True)
        self.thread.start()
    
    def _receive_loop(self):
        """Background thread to receive radar frames"""
        try:
            # Create UDP socket to listen on same port as Pi
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            
            # Bind to receive broadcasts/multicasts or specific interface
            self.sock.bind(('0.0.0.0', self.port))
            self.sock.settimeout(1.0)
            
            print(f"✓ Live Radar Receiver listening on port {self.port}")
            print(f"  Automatically capturing radar data...")
            
            while self.running:
                try:
                    data, addr = self.sock.recvfrom(65536)
                    
                    # Parse JSON radar data
                    try:
                        frame = json.loads(data.decode('utf-8'))
                        self.frame_count += 1
                        
                        # Emit to UI
                        self.frame_received.emit(frame)
                        
                    except json.JSONDecodeError:
                        pass  # Not JSON, ignore
                
                except socket.timeout:
                    continue
                except Exception as e:
                    if self.running:
                        print(f"Receive error: {e}")
        
        except Exception as e:
            print(f"❌ Radar receiver error: {e}")
        finally:
            if self.sock:
                self.sock.close()
    
    def stop(self):
        """Stop receiving"""
        self.running = False

class HVACReceiver(QObject):
    """Receives HVAC data from Raspberry Pi"""
    hvac_received = pyqtSignal(dict)
    
    def __init__(self, port):
        super().__init__()
        self.port = port
        self.running = False
        self.sock = None
    
    def start(self):
        """Start receiving HVAC data"""
        self.running = True
        self.thread = threading.Thread(target=self._receive_loop, daemon=True)
        self.thread.start()
    
    def _receive_loop(self):
        """Background thread to receive HVAC commands"""
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.sock.bind(('0.0.0.0', self.port))
            self.sock.settimeout(1.0)
            
            print(f"✓ HVAC receiver listening on port {self.port}")
            
            while self.running:
                try:
                    data, addr = self.sock.recvfrom(4096)
                    payload = json.loads(data.decode('utf-8'))
                    self.hvac_received.emit(payload)
                except socket.timeout:
                    continue
                except Exception as e:
                    if self.running:
                        print(f"HVAC receive error: {e}")
        
        except Exception as e:
            print(f"❌ HVAC receiver error: {e}")
        finally:
            if self.sock:
                self.sock.close()
    
    def stop(self):
        """Stop receiving"""
        self.running = False

class Dashboard(QMainWindow):
    """Main dashboard window - AUTO-VISUALIZATION"""
    
    def __init__(self):
        super().__init__()
        
        self.setWindowTitle("SafeCabin: Live Radar & HVAC Monitoring")
        self.setGeometry(50, 50, 1600, 900)
        
        # Data storage
        self.current_frame = None
        self.scenario_name = "Waiting for data..."
        self.power_history = deque(maxlen=600)  # 60 seconds at 10 FPS
        self.baseline_power = 2200  # Watts
        self.current_power = 800  # Default simulated power
        self.event_log = []
        self.frame_count = 0
        
        # Auto-populate power history with simulated baseline
        for i in range(100):
            # Simulate varying power consumption
            power = 700 + np.random.randint(-50, 150)
            self.power_history.append(power)
        
        # Components
        self.radar_receiver = LiveRadarReceiver(RADAR_SNIFF_PORT)
        self.radar_receiver.frame_received.connect(self.on_radar_frame)
        
        self.hvac_receiver = HVACReceiver(HVAC_PORT)
        self.hvac_receiver.hvac_received.connect(self.on_hvac_data)
        
        # Build UI
        self.init_ui()
        
        # Start receivers
        self.radar_receiver.start()
        self.hvac_receiver.start()
        
        # Update timer
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_display)
        self.timer.start(100)  # Update every 100ms
        
        self.add_log("Dashboard started - monitoring live data")
        self.add_log(f"Listening for radar data on port {RADAR_SNIFF_PORT}")
    
    def init_ui(self):
        """Create user interface"""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QVBoxLayout(central_widget)
        
        # Title
        title = QLabel("SafeCabin: Live Occupancy & HVAC Monitoring")
        title_font = QFont("Arial", 18, QFont.Bold)
        title.setFont(title_font)
        title.setStyleSheet("color: white; background-color: #2c3e50; padding: 10px;")
        main_layout.addWidget(title)
        
        # Status bar with live indicators
        status_panel = self.create_status_panel()
        main_layout.addWidget(status_panel)
        
        # Main content (4 panels in 2x2 grid)
        content_layout = QGridLayout()
        
        # Panel 1: 3D Point Cloud (top-left)
        self.radar_canvas = self.create_radar_panel()
        content_layout.addWidget(self.radar_canvas, 0, 0)
        
        # Panel 2: Seat Occupancy (top-right)
        self.occupancy_canvas = self.create_occupancy_panel()
        content_layout.addWidget(self.occupancy_canvas, 0, 1)
        
        # Panel 3: Power Graph (bottom-left)
        self.power_canvas = self.create_power_panel()
        content_layout.addWidget(self.power_canvas, 1, 0)
        
        # Panel 4: Event Log (bottom-right)
        self.log_widget = self.create_log_panel()
        content_layout.addWidget(self.log_widget, 1, 1)
        
        main_layout.addLayout(content_layout)
        
        # Dark theme
        self.setStyleSheet("""
            QMainWindow { background-color: #1a1a1a; }
            QWidget { background-color: #2a2a2a; color: white; }
            QPushButton { 
                background-color: #3498db; 
                color: white; 
                border: none; 
                padding: 8px 16px; 
                font-size: 12px;
                border-radius: 4px;
            }
            QPushButton:hover { background-color: #2980b9; }
            QGroupBox {
                border: 2px solid #3498db;
                border-radius: 5px;
                margin-top: 10px;
                font-weight: bold;
                color: white;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }
            QTextEdit {
                background-color: #1c1c1c;
                color: #00ff00;
                font-family: 'Consolas', monospace;
                font-size: 11px;
                border: 1px solid #3498db;
            }
            QLCDNumber {
                background-color: #1c1c1c;
                color: #00ff00;
                border: 1px solid #3498db;
            }
        """)
    
    def create_status_panel(self):
        """Create live status indicators"""
        group = QGroupBox("Live Status")
        layout = QHBoxLayout()
        
        # Frame counter
        layout.addWidget(QLabel("Frames Received:"))
        self.frame_counter = QLCDNumber()
        self.frame_counter.setDigitCount(5)
        self.frame_counter.display(0)
        self.frame_counter.setMaximumHeight(40)
        layout.addWidget(self.frame_counter)
        
        # Scenario name
        layout.addWidget(QLabel("Scenario:"))
        self.scenario_label = QLabel("Waiting...")
        self.scenario_label.setStyleSheet("color: cyan; font-weight: bold; font-size: 14px;")
        layout.addWidget(self.scenario_label)
        
        # Separator
        layout.addWidget(QLabel("│"))
        
        # Normal Car Power
        layout.addWidget(QLabel("Normal Car:"))
        self.normal_power_label = QLabel("2200 W")
        self.normal_power_label.setStyleSheet("color: red; font-weight: bold; font-size: 14px;")
        layout.addWidget(self.normal_power_label)
        
        # SafeCabin Power
        layout.addWidget(QLabel("SafeCabin:"))
        self.safecabin_power_label = QLabel("800 W")
        self.safecabin_power_label.setStyleSheet("color: lime; font-weight: bold; font-size: 14px;")
        layout.addWidget(self.safecabin_power_label)
        
        # Power savings
        layout.addWidget(QLabel("Savings:"))
        self.savings_label = QLabel("64%")
        self.savings_label.setStyleSheet("color: lime; font-weight: bold; font-size: 18px;")
        layout.addWidget(self.savings_label)
        
        # Cost savings
        layout.addWidget(QLabel("Cost Saved:"))
        self.cost_label = QLabel("$0.35/hr")
        self.cost_label.setStyleSheet("color: yellow; font-weight: bold; font-size: 14px;")
        layout.addWidget(self.cost_label)
        
        layout.addStretch()
        
        # Clear log button
        clear_btn = QPushButton("🗑 Clear Log")
        clear_btn.clicked.connect(self.clear_log)
        layout.addWidget(clear_btn)
        
        group.setLayout(layout)
        return group
    
    def create_radar_panel(self):
        """Create 3D radar visualization"""
        fig = Figure(figsize=(7, 6), facecolor='#2a2a2a')
        canvas = FigureCanvasQTAgg(fig)
        
        self.ax_radar = fig.add_subplot(111, projection='3d')
        self.ax_radar.set_facecolor('#1a1a1a')
        self.ax_radar.set_xlabel('X (Forward, m)', color='white', fontsize=10)
        self.ax_radar.set_ylabel('Y (Lateral, m)', color='white', fontsize=10)
        self.ax_radar.set_zlabel('Z (Height, m)', color='white', fontsize=10)
        self.ax_radar.set_title('Live 3D Radar Point Cloud', color='white', fontsize=14, fontweight='bold')
        
        self.ax_radar.set_xlim(0, 2.5)
        self.ax_radar.set_ylim(-1, 1)
        self.ax_radar.set_zlim(-0.5, 1.5)
        
        self.ax_radar.tick_params(colors='white', labelsize=8)
        self.ax_radar.xaxis.pane.fill = False
        self.ax_radar.yaxis.pane.fill = False
        self.ax_radar.zaxis.pane.fill = False
        self.ax_radar.grid(True, alpha=0.3)
        
        # Add "waiting" text
        self.radar_wait_text = self.ax_radar.text2D(0.5, 0.5, 'Waiting for radar data...', 
                                                     transform=self.ax_radar.transAxes,
                                                     ha='center', va='center', 
                                                     color='yellow', fontsize=14)
        
        fig.tight_layout()
        return canvas
    
    def create_occupancy_panel(self):
        """Create seat occupancy visualization"""
        fig = Figure(figsize=(7, 6), facecolor='#2a2a2a')
        canvas = FigureCanvasQTAgg(fig)
        
        self.ax_occupancy = fig.add_subplot(111)
        self.ax_occupancy.set_facecolor('#1a1a1a')
        self.ax_occupancy.set_xlim(-0.5, 2.5)
        self.ax_occupancy.set_ylim(-1.2, 1.2)
        self.ax_occupancy.set_aspect('equal')
        self.ax_occupancy.axis('off')
        self.ax_occupancy.set_title('Live Seat Occupancy & HVAC Zones', 
                                     color='white', fontsize=14, fontweight='bold')
        
        # Draw empty car initially
        self.draw_empty_car()
        
        fig.tight_layout()
        return canvas
    
    def draw_empty_car(self):
        """Draw empty car outline"""
        car = FancyBboxPatch((0, -0.9), 2.4, 1.8, boxstyle="round,pad=0.05",
                            edgecolor='white', facecolor='none', linewidth=2)
        self.ax_occupancy.add_patch(car)
        
        # Draw empty seats
        seat_positions = [
            (0.5, -0.4, 'Seat 0\nDriver'),
            (0.5, 0.4, 'Seat 1\nPassenger'),
            (1.8, -0.4, 'Seat 2\nBack-L'),
            (1.8, 0.4, 'Seat 3\nBack-R')
        ]
        
        for x, y, label in seat_positions:
            seat_rect = Rectangle((x-0.25, y-0.3), 0.5, 0.6,
                                edgecolor='gray', facecolor='none',
                                linewidth=1, linestyle='--', alpha=0.5)
            self.ax_occupancy.add_patch(seat_rect)
            
            self.ax_occupancy.text(x, y, label,
                                  ha='center', va='center', color='gray',
                                  fontsize=9)
        
        # Waiting text
        self.ax_occupancy.text(1.2, -1.1, 'Waiting for occupancy data...',
                              ha='center', color='yellow', fontsize=11)
    
    def create_power_panel(self):
        """Create power consumption graph"""
        fig = Figure(figsize=(7, 6), facecolor='#2a2a2a')
        canvas = FigureCanvasQTAgg(fig)
        
        self.ax_power = fig.add_subplot(111)
        self.ax_power.set_facecolor('#1a1a1a')
        self.ax_power.set_xlabel('Time (seconds)', color='white', fontsize=10)
        self.ax_power.set_ylabel('Power (Watts)', color='white', fontsize=10)
        self.ax_power.set_title('Live Power Consumption', color='white', fontsize=14, fontweight='bold')
        self.ax_power.tick_params(colors='white', labelsize=9)
        self.ax_power.grid(True, alpha=0.3, color='gray')
        
        fig.tight_layout()
        return canvas
    
    def create_log_panel(self):
        """Create event log display"""
        group = QGroupBox("Security & Event Log")
        layout = QVBoxLayout()
        
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        layout.addWidget(self.log_text)
        
        group.setLayout(layout)
        return group
    
    def add_log(self, message, level="INFO"):
        """Add message to log"""
        timestamp = datetime.now().strftime('%H:%M:%S')
        
        if level == "ERROR":
            prefix = "❌"
        elif level == "WARNING":
            prefix = "⚠️"
        elif level == "SUCCESS":
            prefix = "✓"
        elif level == "EMERGENCY":
            prefix = "🚨"
        else:
            prefix = "ℹ️"
        
        log_entry = f"[{timestamp}] {prefix} {message}"
        self.event_log.append(log_entry)
        
        # Update display
        self.log_text.append(log_entry)
        self.log_text.verticalScrollBar().setValue(
            self.log_text.verticalScrollBar().maximum()
        )
    
    def clear_log(self):
        """Clear event log"""
        self.event_log.clear()
        self.log_text.clear()
        self.add_log("Log cleared")
    
    def on_radar_frame(self, frame):
        """Handle received radar frame"""
        self.current_frame = frame
        self.frame_count += 1
        
        # Update scenario name
        scenario = frame.get('scenario_name', 'Unknown')
        if scenario != self.scenario_name:
            self.scenario_name = scenario
            self.add_log(f"Scenario detected: {scenario}", "SUCCESS")
            
            # Check for emergency
            if 'forgotten' in scenario.lower() or 'child' in scenario.lower():
                self.add_log("🚨🚨🚨 EMERGENCY: CHILD LEFT ALONE! 🚨🚨🚨", "EMERGENCY")
                self.add_log("⚠️ ALL HVAC ZONES ACTIVATED TO MAXIMUM COOLING", "EMERGENCY")
                self.add_log("⚠️ CHILD SAFETY PROTOCOL ENGAGED", "EMERGENCY")
                
                # System beep
                try:
                    import winsound
                    winsound.Beep(1000, 500)
                except:
                    print('\a')
                
                # Change scenario label to RED
                self.scenario_label.setStyleSheet("""
                    color: red; 
                    font-weight: bold; 
                    font-size: 18px;
                    background-color: yellow;
                    padding: 5px;
                    border: 3px solid red;
                """)
            else:
                self.scenario_label.setStyleSheet("""
                    color: cyan; 
                    font-weight: bold; 
                    font-size: 14px;
                """)
        
        # Update UI elements
        self.frame_counter.display(self.frame_count)
        self.scenario_label.setText(scenario)
        
        # Simulate power consumption
        num_points = frame.get('num_points', 0)
        
        if 'forgotten' in scenario.lower() or 'child' in scenario.lower():
            self.current_power = 2200  # EMERGENCY: MAX COOLING
        elif num_points > 70:
            self.current_power = 850 + np.random.randint(-50, 100)
        elif num_points > 30:
            self.current_power = 700 + np.random.randint(-50, 50)
        else:
            self.current_power = 200 + np.random.randint(-50, 50)
        
        self.power_history.append(self.current_power)
        
        if self.frame_count % 100 == 0:
            self.add_log(f"Frame {self.frame_count}: {num_points} points detected")
    
    def on_hvac_data(self, data):
        """Handle received HVAC data"""
        power = data.get('power', self.current_power)
        self.current_power = power
        self.power_history.append(power)
    
    def update_display(self):
        """Update all visualizations"""
        self.update_power_display()
        
        if self.current_frame:
            self.update_radar_display()
            self.update_occupancy_display()
    
    def update_radar_display(self):
        """Update 3D point cloud"""
        if not self.current_frame:
            return
        
        if hasattr(self, 'radar_wait_text') and self.radar_wait_text:
            self.radar_wait_text.remove()
            self.radar_wait_text = None
        
        self.ax_radar.cla()
        
        self.ax_radar.set_xlim(0, 2.5)
        self.ax_radar.set_ylim(-1, 1)
        self.ax_radar.set_zlim(-0.5, 1.5)
        self.ax_radar.set_xlabel('X (m)', color='white', fontsize=9)
        self.ax_radar.set_ylabel('Y (m)', color='white', fontsize=9)
        self.ax_radar.set_zlabel('Z (m)', color='white', fontsize=9)
        self.ax_radar.set_title('Live 3D Radar Point Cloud', color='white', fontsize=12, fontweight='bold')
        self.ax_radar.tick_params(colors='white', labelsize=7)
        self.ax_radar.grid(True, alpha=0.3)
        
        points = self.current_frame.get('points', [])
        
        if len(points) > 0:
            xs = [p['x'] for p in points]
            ys = [p['y'] for p in points]
            zs = [p['z'] for p in points]
            rcs = [p.get('rcs', 0.5) for p in points]
            
            rcs_min, rcs_max = min(rcs), max(rcs)
            if rcs_max > rcs_min:
                rcs_norm = (np.array(rcs) - rcs_min) / (rcs_max - rcs_min)
            else:
                rcs_norm = np.ones(len(rcs)) * 0.5
            
            colors = plt.cm.hot(rcs_norm)
            
            self.ax_radar.scatter(xs, ys, zs, c=colors, s=30, alpha=0.7, edgecolors='white', linewidth=0.3)
            
            frame_info = f"Frame: {self.current_frame.get('frame_id', 0)} | Points: {len(points)}"
            self.ax_radar.text2D(0.05, 0.95, frame_info,
                                transform=self.ax_radar.transAxes,
                                color='cyan', fontsize=9,
                                bbox=dict(boxstyle='round', facecolor='black', alpha=0.7))
        
        self.radar_canvas.draw()
    
    def update_occupancy_display(self):
        """Update seat occupancy"""
        if not self.current_frame:
            return
        
        self.ax_occupancy.cla()
        
        self.ax_occupancy.set_xlim(-0.5, 2.5)
        self.ax_occupancy.set_ylim(-1.2, 1.2)
        self.ax_occupancy.axis('off')
        self.ax_occupancy.set_title('Live Seat Occupancy & HVAC Zones', 
                                     color='white', fontsize=12, fontweight='bold')
        
        car = FancyBboxPatch((0, -0.9), 2.4, 1.8, boxstyle="round,pad=0.05",
                            edgecolor='white', facecolor='none', linewidth=2)
        self.ax_occupancy.add_patch(car)
        
        windshield = Rectangle((0, -0.7), 0.1, 1.4,
                              edgecolor='cyan', facecolor='cyan',
                              alpha=0.3, linewidth=2)
        self.ax_occupancy.add_patch(windshield)
        
        points = self.current_frame.get('points', [])
        
        seat_positions_3d = {
            0: (0.5, -0.4, 'S0\nDriver'),
            1: (0.5, 0.4, 'S1\nPassenger'),
            2: (1.8, -0.4, 'S2\nBack-L'),
            3: (1.8, 0.4, 'S3\nBack-R')
        }
        
        seat_counts = {0: 0, 1: 0, 2: 0, 3: 0}
        
        for point in points:
            px, py = point['x'], point['y']
            
            for seat_id, (sx, sy, _) in seat_positions_3d.items():
                dist = np.sqrt((px - sx)**2 + (py - sy)**2)
                if dist < 0.5:
                    seat_counts[seat_id] += 1
        
        for seat_id, count in seat_counts.items():
            x, y, label = seat_positions_3d[seat_id]
            
            if count >= 50:
                occ_type = 'ADULT'
                color = 'red'
            elif count >= 20:
                occ_type = 'CHILD'
                color = 'orange'
            elif count >= 10:
                occ_type = 'PET'
                color = 'green'
            else:
                occ_type = 'EMPTY'
                color = 'gray'
            
            if occ_type != 'EMPTY':
                seat_rect = Rectangle((x-0.25, y-0.3), 0.5, 0.6,
                                    facecolor=color, alpha=0.4,
                                    edgecolor=color, linewidth=3)
                self.ax_occupancy.add_patch(seat_rect)
            else:
                seat_rect = Rectangle((x-0.25, y-0.3), 0.5, 0.6,
                                    edgecolor='gray', facecolor='none',
                                    linewidth=1, linestyle='--', alpha=0.5)
                self.ax_occupancy.add_patch(seat_rect)
            
            self.ax_occupancy.text(x, y, f"{label}\n{occ_type}\n{count} pts",
                                  ha='center', va='center',
                                  color='white' if count > 0 else 'gray',
                                  fontsize=9, fontweight='bold')
        
        legend_text = "🔴 Adult (50+ pts)\n🟠 Child (20-49 pts)\n🟢 Pet (10-19 pts)\n⚪ Empty (<10 pts)"
        self.ax_occupancy.text(2.3, 0, legend_text,
                              fontsize=9, color='white',
                              bbox=dict(boxstyle='round', facecolor='#1a1a1a', 
                                       edgecolor='cyan', alpha=0.8))
        
        self.occupancy_canvas.draw()
    
    def update_power_display(self):
        """Update power graph"""
        self.ax_power.cla()
        
        self.ax_power.set_xlabel('Time (s)', color='white', fontsize=10)
        self.ax_power.set_ylabel('Power (W)', color='white', fontsize=10)
        self.ax_power.set_title('Power Consumption: Normal Car vs SafeCabin', 
                               color='white', fontsize=12, fontweight='bold')
        self.ax_power.tick_params(colors='white', labelsize=9)
        self.ax_power.grid(True, alpha=0.3, color='gray')
        
        if len(self.power_history) > 0:
            times = np.arange(len(self.power_history)) / 10.0
            powers = list(self.power_history)
            
            self.ax_power.plot(times, powers, 'lime', linewidth=2, 
                              label='SafeCabin (Smart Zones)')
            
            self.ax_power.axhline(self.baseline_power, color='red', linestyle='--', 
                                 linewidth=2, label='Normal Car (Always-On AC)')
            
            self.ax_power.fill_between(times, powers, self.baseline_power, 
                                      where=(np.array(powers) < self.baseline_power),
                                      alpha=0.3, color='green', label='Energy Saved')
            
            self.ax_power.legend(loc='upper right', fontsize=9, 
                               facecolor='#2a2a2a', edgecolor='cyan', labelcolor='white')
            
            if self.current_power > 0:
                savings_watts = self.baseline_power - self.current_power
                savings_pct = (savings_watts / self.baseline_power) * 100
                cost_saved_per_hour = (savings_watts / 1000.0) * 0.25
                co2_saved_kg = (savings_watts / 1000.0) * 0.5
                
                self.normal_power_label.setText(f"{self.baseline_power:.0f} W")
                self.safecabin_power_label.setText(f"{self.current_power:.0f} W")
                self.savings_label.setText(f"{savings_pct:.1f}%")
                self.cost_label.setText(f"${cost_saved_per_hour:.2f}/hr")
                
                stats_text = (
                    f"╔════════════════════════════════════╗\n"
                    f"║   POWER SAVINGS DEMONSTRATION     ║\n"
                    f"╠════════════════════════════════════╣\n"
                    f"║ Normal Car:     {self.baseline_power:4.0f} W (Always-On) ║\n"
                    f"║ SafeCabin:      {self.current_power:4.0f} W (Smart)      ║\n"
                    f"║ ─────────────────────────────────  ║\n"
                    f"║ Saved:          {savings_watts:4.0f} W ({savings_pct:5.1f}%)     ║\n"
                    f"║ Cost Saved:    ${cost_saved_per_hour:5.2f}/hr           ║\n"
                    f"║ CO₂ Reduced:    {co2_saved_kg:4.2f} kg/hr         ║\n"
                    f"╚════════════════════════════════════╝"
                )
                
                self.ax_power.text(0.5, 0.95, stats_text,
                                  transform=self.ax_power.transAxes,
                                  ha='center', va='top',
                                  color='lime',
                                  fontsize=10,
                                  fontweight='bold',
                                  family='monospace',
                                  bbox=dict(boxstyle='round', 
                                           facecolor='black', 
                                           edgecolor='lime', 
                                           alpha=0.9, 
                                           linewidth=2))
        
        self.power_canvas.draw()
    
    def closeEvent(self, event):
        """Clean up"""
        self.radar_receiver.stop()
        self.hvac_receiver.stop()
        event.accept()

def main():
    print("="*70)
    print("  SafeCabin Live Dashboard")
    print("="*70)
    print()
    print(f"  Raspberry Pi Target: {RASPBERRY_PI_IP}")
    print(f"  Radar Monitoring Port: {RADAR_SNIFF_PORT}")
    print(f"  HVAC Data Port: {HVAC_PORT}")
    print()
    print("  Dashboard will automatically visualize live data")
    print()
    
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    
    dashboard = Dashboard()
    dashboard.show()
    
    sys.exit(app.exec_())

if __name__ == '__main__':
    main()