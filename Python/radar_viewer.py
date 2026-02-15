# radar_viewer.py

import pickle
import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
from matplotlib.animation import FuncAnimation
import sys
import os

class RadarViewer:
    def __init__(self, scenario_file):
        """Load radar scenario"""
        print(f"\n📂 Loading scenario: {os.path.basename(scenario_file)}")
        
        if not os.path.exists(scenario_file):
            print(f"❌ ERROR: File not found!")
            print(f"   Path: {scenario_file}")
            sys.exit(1)
        
        with open(scenario_file, 'rb') as f:
            self.frames = pickle.load(f)
        
        print(f"✓ Loaded {len(self.frames)} frames")
        print(f"  Scenario: {self.frames[0]['scenario_name']}")
        print(f"  Config: {self.frames[0]['config']}")
        print(f"  Duration: {len(self.frames)/10:.1f}s")
        
        # Setup figure
        self.fig = plt.figure(figsize=(16, 9))
        self.fig.canvas.manager.set_window_title('SafeCabin Radar Viewer')
        
        # 3D point cloud
        self.ax1 = self.fig.add_subplot(121, projection='3d')
        self.ax1.set_xlabel('X (meters) - Forward →', fontsize=10)
        self.ax1.set_ylabel('Y (meters) - Lateral →', fontsize=10)
        self.ax1.set_zlabel('Z (meters) - Height ↑', fontsize=10)
        self.ax1.set_title('🎯 Radar Point Cloud (Car Interior)', fontsize=14, fontweight='bold', pad=20)
        
        self.ax1.set_xlim(0, 2.5)
        self.ax1.set_ylim(-1, 1)
        self.ax1.set_zlim(-0.5, 1.5)
        self.ax1.view_init(elev=25, azim=45)
        
        # Seat occupancy
        self.ax2 = self.fig.add_subplot(122)
        self.ax2.set_xlim(-0.5, 2.5)
        self.ax2.set_ylim(-0.5, 2.5)
        self.ax2.set_aspect('equal')
        self.ax2.set_title('🚗 Seat Occupancy Status', fontsize=14, fontweight='bold', pad=20)
        self.ax2.axis('off')
        
        self.frame_text = self.fig.text(0.5, 0.02, '', ha='center', fontsize=11, 
                                        bbox=dict(boxstyle='round', facecolor='lightblue', alpha=0.8))
        
        plt.tight_layout(rect=[0, 0.03, 1, 0.97])
    
    def draw_seat_boxes_3d(self):
        """Draw seat bounding boxes"""
        seat_positions_3d = {
            0: (0.5, -0.3, "S0"),
            1: (0.5, 0.3, "S1"),
            2: (1.8, -0.3, "S2"),
            3: (1.8, 0.3, "S3")
        }
        
        for seat_id, (x, y, label) in seat_positions_3d.items():
            self.ax1.plot([x, x], [y, y], [-0.2, 1.2], 
                         'gray', linestyle='--', alpha=0.4, linewidth=2)
            self.ax1.text(x, y, -0.3, label, fontsize=8, color='gray', ha='center')
    
    def update_frame(self, frame_num):
        """Update visualization"""
        frame = self.frames[frame_num]
        points = frame['points']
        
        # Clear
        self.ax1.cla()
        
        # Reset
        self.ax1.set_xlim(0, 2.5)
        self.ax1.set_ylim(-1, 1)
        self.ax1.set_zlim(-0.5, 1.5)
        self.ax1.set_xlabel('X (meters) - Forward →', fontsize=10)
        self.ax1.set_ylabel('Y (meters) - Lateral →', fontsize=10)
        self.ax1.set_zlabel('Z (meters) - Height ↑', fontsize=10)
        self.ax1.set_title('🎯 Radar Point Cloud (Car Interior)', fontsize=14, fontweight='bold', pad=20)
        self.ax1.view_init(elev=25, azim=45)
        
        # Extract points
        xs = [p['x'] for p in points]
        ys = [p['y'] for p in points]
        zs = [p['z'] for p in points]
        rcs_values = [p['rcs'] for p in points]
        
        rcs_normalized = np.array(rcs_values)
        if rcs_normalized.max() > 0:
            rcs_normalized = rcs_normalized / rcs_normalized.max()
        
        colors = plt.cm.RdYlBu_r(rcs_normalized)
        sizes = 30 + rcs_normalized * 70
        
        self.ax1.scatter(xs, ys, zs, c=colors, s=sizes, alpha=0.7, 
                        edgecolors='black', linewidth=0.3)
        
        self.draw_seat_boxes_3d()
        self.ax1.grid(True, alpha=0.3)
        
        elapsed = frame['timestamp']
        self.frame_text.set_text(
            f"Frame {frame_num + 1}/{len(self.frames)} | "
            f"Time: {elapsed:.1f}s | "
            f"Points: {len(points)} | "
            f"Scenario: {frame['scenario_name']}"
        )
        
        self.update_seat_display(frame)
        
        return []
    
    def update_seat_display(self, frame):
        """Update seat occupancy"""
        self.ax2.cla()
        self.ax2.set_xlim(-0.5, 2.5)
        self.ax2.set_ylim(-0.5, 2.5)
        self.ax2.set_aspect('equal')
        self.ax2.set_title('🚗 Seat Occupancy Status', fontsize=14, fontweight='bold', pad=20)
        self.ax2.axis('off')
        
        seat_display_positions = {
            0: (0, 1.5),
            1: (1.5, 1.5),
            2: (0, 0),
            3: (1.5, 0)
        }
        
        seat_labels = {
            0: "Seat 0\nDriver",
            1: "Seat 1\nPassenger",
            2: "Seat 2\nBack-Left",
            3: "Seat 3\nBack-Right"
        }
        
        seat_positions_3d = {
            0: (0.5, -0.3),
            1: (0.5, 0.3),
            2: (1.8, -0.3),
            3: (1.8, 0.3)
        }
        
        seat_counts = {0: 0, 1: 0, 2: 0, 3: 0}
        
        for point in frame['points']:
            px, py = point['x'], point['y']
            
            for seat_id, (sx, sy) in seat_positions_3d.items():
                dist = np.sqrt((px - sx)**2 + (py - sy)**2)
                if dist < 0.5:
                    seat_counts[seat_id] += 1
        
        config = frame.get('config', {})
        
        for seat_id in range(4):
            dx, dy = seat_display_positions[seat_id]
            count = seat_counts[seat_id]
            occupant_type = config.get(seat_id, 'empty')
            
            if occupant_type == 'adult':
                color = '#FF4444'
                emoji = '👤'
                label = 'ADULT'
                fill_alpha = 0.4
            elif occupant_type == 'child':
                color = '#FFA500'
                emoji = '👶'
                label = 'CHILD'
                fill_alpha = 0.4
            elif occupant_type == 'pet':
                color = '#4CAF50'
                emoji = '🐾'
                label = 'PET'
                fill_alpha = 0.4
            else:
                color = '#CCCCCC'
                emoji = '⚪'
                label = 'EMPTY'
                fill_alpha = 0.1
            
            rect = plt.Rectangle((dx - 0.4, dy - 0.4), 0.8, 0.8,
                                 fill=True, 
                                 facecolor=color, 
                                 edgecolor='black',
                                 alpha=fill_alpha,
                                 linewidth=2)
            self.ax2.add_patch(rect)
            
            border_width = 3 if occupant_type != 'empty' else 1
            border_rect = plt.Rectangle((dx - 0.4, dy - 0.4), 0.8, 0.8,
                                       fill=False,
                                       edgecolor=color,
                                       linewidth=border_width)
            self.ax2.add_patch(border_rect)
            
            self.ax2.text(dx, dy + 0.15, emoji, 
                         ha='center', va='center', fontsize=32)
            
            self.ax2.text(dx, dy - 0.25, f"{label}\n{count} pts",
                         ha='center', va='center',
                         fontsize=9,
                         fontweight='bold' if occupant_type != 'empty' else 'normal')
            
            self.ax2.text(dx, dy + 0.5, seat_labels[seat_id],
                         ha='center', va='center',
                         fontsize=8, color='gray')
        
        # Legend
        legend_y = 2.2
        self.ax2.text(1.25, legend_y, 'Color Code:', 
                     fontsize=10, fontweight='bold', ha='center')
        
        legend_items = [
            ('🔴 Adult', '#FF4444', '50-80 points'),
            ('🟠 Child', '#FFA500', '20-40 points'),
            ('🟢 Pet', '#4CAF50', '10-15 points'),
            ('⚪ Empty', '#CCCCCC', '0 points')
        ]
        
        for i, (text, color, desc) in enumerate(legend_items):
            y = legend_y - 0.2 - i * 0.15
            
            box = plt.Rectangle((0.4, y - 0.05), 0.1, 0.1,
                               facecolor=color, edgecolor='black', linewidth=0.5)
            self.ax2.add_patch(box)
            
            self.ax2.text(0.55, y, f"{text} ({desc})",
                         fontsize=8, va='center')
    
    def play(self, interval=100, save_gif=False):
        """Play animation"""
        print(f"\n▶️  Playing animation...")
        print(f"   Interval: {interval}ms ({1000/interval:.1f} FPS)")
        print(f"   Press Ctrl+C or close window to stop")
        
        if save_gif:
            print("   💾 Saving as GIF (this may take a while)...")
        
        anim = FuncAnimation(self.fig, self.update_frame,
                            frames=len(self.frames),
                            interval=interval,
                            blit=False,
                            repeat=True)
        
        if save_gif:
            anim.save('radar_animation.gif', writer='pillow', fps=10)
            print("   ✓ Saved: radar_animation.gif")
        
        try:
            plt.show()
        except KeyboardInterrupt:
            print("\n⚠️  Animation stopped by user")

def main():
    print("\n" + "="*70)
    print("  SafeCabin Radar Data Viewer")
    print("="*70)
    
    possible_base_paths = [
        r'C:\Users\baluc\QNX Project\scenarios',
        '../scenarios',
        'scenarios',
    ]
    
    scenario_dir = None
    for path in possible_base_paths:
        if os.path.exists(path):
            scenario_dir = path
            print(f"\n✓ Found scenarios folder:")
            print(f"  {os.path.abspath(path)}")
            break
    
    if scenario_dir is None:
        print("\n❌ ERROR: Could not find scenarios folder!")
        return
    
    scenarios = [
        os.path.join(scenario_dir, 'normal_driving.pkl'),
        os.path.join(scenario_dir, 'forgotten_child.pkl'),
        os.path.join(scenario_dir, 'full_car.pkl')
    ]
    
    scenario_names = [
        'normal_driving',
        'forgotten_child',
        'full_car'
    ]
    
    scenario_descriptions = [
        'Driver + Child in back seat',
        'Child left alone (EMERGENCY)',
        '2 Adults + 2 Children (full car)'
    ]
    
    print("\nAvailable scenarios:")
    print()
    
    for i, (path, name, desc) in enumerate(zip(scenarios, scenario_names, scenario_descriptions)):
        exists = os.path.exists(path)
        status = "✓" if exists else "❌ (not found)"
        
        if exists:
            size_mb = os.path.getsize(path) / (1024 * 1024)
            print(f"  {i+1}. {name:20s} {status:15s} - {desc} ({size_mb:.1f} MB)")
        else:
            print(f"  {i+1}. {name:20s} {status:15s} - {desc}")
    
    print()
    
    try:
        choice = input("Select scenario (1-3) or 'q' to quit: ").strip()
        
        if choice.lower() == 'q':
            print("\n👋 Goodbye!")
            return
        
        idx = int(choice) - 1
        
        if idx < 0 or idx >= len(scenarios):
            print("❌ Invalid choice. Please select 1-3.")
            return
        
        scenario_file = scenarios[idx]
        
        if not os.path.exists(scenario_file):
            print(f"\n❌ File not found: {scenario_file}")
            return
        
        viewer = RadarViewer(scenario_file)
        
        save_gif = False
        gif_choice = input("\nSave as GIF? (y/n): ").strip().lower()
        if gif_choice == 'y':
            save_gif = True
        
        print()
        viewer.play(interval=100, save_gif=save_gif)
        
    except ValueError:
        print("❌ Invalid input. Please enter a number (1-3).")
    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted by user")
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    main()