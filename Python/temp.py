# temp.py
import pickle
import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
from matplotlib.animation import FuncAnimation
from matplotlib.patches import Rectangle, Circle, Ellipse, FancyBboxPatch, Wedge
from matplotlib.collections import PatchCollection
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
        self.fig = plt.figure(figsize=(18, 9))
        self.fig.canvas.manager.set_window_title('SafeCabin Radar Viewer')
        
        # 3D point cloud (left side)
        self.ax1 = self.fig.add_subplot(121, projection='3d')
        self.ax1.set_xlabel('X (meters) - Forward →', fontsize=10)
        self.ax1.set_ylabel('Y (meters) - Lateral →', fontsize=10)
        self.ax1.set_zlabel('Z (meters) - Height →', fontsize=10)
        self.ax1.set_title('🎯 Radar Point Cloud (Car Interior)', fontsize=14, fontweight='bold', pad=20)
        
        # Set fixed limits (car interior dimensions)
        self.ax1.set_xlim(0, 2.5)
        self.ax1.set_ylim(-1, 1)
        self.ax1.set_zlim(-0.5, 1.5)
        
        # Set viewing angle
        self.ax1.view_init(elev=25, azim=45)
        
        # Car visualization (right side)
        self.ax2 = self.fig.add_subplot(122)
        self.ax2.set_xlim(-2, 2)
        self.ax2.set_ylim(-1, 4)
        self.ax2.set_aspect('equal')
        self.ax2.set_title('🚗 Top-Down Car View with Occupants', fontsize=14, fontweight='bold', pad=20)
        self.ax2.axis('off')
        
        # Frame counter
        self.current_frame = 0
        self.frame_text = self.fig.text(0.5, 0.02, '', ha='center', fontsize=11, 
                                        bbox=dict(boxstyle='round', facecolor='lightblue', alpha=0.8))
        
        plt.tight_layout(rect=[0, 0.03, 1, 0.97])
    
    def draw_seat_boxes_3d(self):
        """Draw seat bounding boxes in 3D view"""
        seat_positions_3d = {
            0: (0.5, -0.3, "S0"),   # Driver
            1: (0.5, 0.3, "S1"),    # Passenger
            2: (1.8, -0.3, "S2"),   # Back-left
            3: (1.8, 0.3, "S3")     # Back-right
        }
        
        for seat_id, (x, y, label) in seat_positions_3d.items():
            # Draw vertical line (seat back)
            self.ax1.plot([x, x], [y, y], [-0.2, 1.2], 
                         'gray', linestyle='--', alpha=0.4, linewidth=2)
            
            # Add seat label
            self.ax1.text(x, y, -0.3, label, fontsize=8, color='gray', ha='center')
    
    def draw_car_body(self):
        """Draw a realistic top-down car outline"""
        # Main car body (rounded rectangle)
        car_body = FancyBboxPatch((-1.3, 0), 2.6, 3.5,
                                   boxstyle="round,pad=0.15",
                                   edgecolor='#2C3E50',
                                   facecolor='#34495E',
                                   linewidth=3,
                                   alpha=0.3)
        self.ax2.add_patch(car_body)
        
        # Windshield (front)
        windshield = Wedge((0, 0.3), 1.0, 180, 0,
                           edgecolor='#3498DB',
                           facecolor='#AED6F1',
                           linewidth=2,
                           alpha=0.4)
        self.ax2.add_patch(windshield)
        
        # Rear windshield
        rear_windshield = Wedge((0, 3.2), 0.8, 0, 180,
                                edgecolor='#3498DB',
                                facecolor='#AED6F1',
                                linewidth=2,
                                alpha=0.4)
        self.ax2.add_patch(rear_windshield)
        
        # Hood
        hood = Rectangle((-0.8, -0.3), 1.6, 0.6,
                        edgecolor='#2C3E50',
                        facecolor='#7F8C8D',
                        linewidth=2,
                        alpha=0.3)
        self.ax2.add_patch(hood)
        
        # Trunk
        trunk = Rectangle((-0.8, 3.5), 1.6, 0.3,
                         edgecolor='#2C3E50',
                         facecolor='#7F8C8D',
                         linewidth=2,
                         alpha=0.3)
        self.ax2.add_patch(trunk)
        
        # Wheels
        wheel_positions = [
            (-1.1, 0.5),   # Front-left
            (1.1, 0.5),    # Front-right
            (-1.1, 2.8),   # Rear-left
            (1.1, 2.8)     # Rear-right
        ]
        
        for wx, wy in wheel_positions:
            wheel = Rectangle((wx - 0.15, wy - 0.25), 0.3, 0.5,
                            edgecolor='#000000',
                            facecolor='#34495E',
                            linewidth=2)
            self.ax2.add_patch(wheel)
        
        # Doors outline
        # Driver side door
        self.ax2.plot([-1.3, -1.3], [0.8, 2.2], color='#2C3E50', linewidth=2, alpha=0.5)
        # Passenger side door
        self.ax2.plot([1.3, 1.3], [0.8, 2.2], color='#2C3E50', linewidth=2, alpha=0.5)
        
        # Side mirrors
        mirror_left = Circle((-1.4, 0.7), 0.12, 
                           edgecolor='#2C3E50',
                           facecolor='#34495E',
                           linewidth=1.5)
        mirror_right = Circle((1.4, 0.7), 0.12,
                            edgecolor='#2C3E50',
                            facecolor='#34495E',
                            linewidth=1.5)
        self.ax2.add_patch(mirror_left)
        self.ax2.add_patch(mirror_right)
    
    def draw_seat(self, x, y, label_pos='below'):
        """Draw a car seat"""
        # Seat base
        seat_base = Rectangle((x - 0.25, y - 0.15), 0.5, 0.3,
                             edgecolor='#34495E',
                             facecolor='#95A5A6',
                             linewidth=1.5,
                             alpha=0.6)
        self.ax2.add_patch(seat_base)
        
        # Seat back
        seat_back = Rectangle((x - 0.22, y + 0.15), 0.44, 0.08,
                             edgecolor='#34495E',
                             facecolor='#7F8C8D',
                             linewidth=1.5,
                             alpha=0.6)
        self.ax2.add_patch(seat_back)
    
    def draw_occupant(self, x, y, occupant_type, breathing_phase=0):
        """Draw an occupant (adult, child, or pet) with animation"""
        if occupant_type == 'empty':
            return
        
        # Breathing animation factor (subtle)
        breath_scale = 1.0 + 0.05 * np.sin(breathing_phase)
        
        if occupant_type == 'adult':
            # Head
            head = Circle((x, y), 0.18 * breath_scale,
                         edgecolor='#E74C3C',
                         facecolor='#F1948A',
                         linewidth=2,
                         alpha=0.9)
            self.ax2.add_patch(head)
            
            # Body
            body = Ellipse((x, y - 0.3), 0.35 * breath_scale, 0.4,
                          edgecolor='#E74C3C',
                          facecolor='#EC7063',
                          linewidth=2,
                          alpha=0.8)
            self.ax2.add_patch(body)
            
            # Arms
            self.ax2.plot([x - 0.18, x - 0.3], [y - 0.25, y - 0.35],
                         color='#E74C3C', linewidth=3, alpha=0.8)
            self.ax2.plot([x + 0.18, x + 0.3], [y - 0.25, y - 0.35],
                         color='#E74C3C', linewidth=3, alpha=0.8)
            
            # Face features
            self.ax2.plot([x - 0.06, x - 0.06], [y + 0.03, y + 0.03],
                         'o', color='#2C3E50', markersize=3)
            self.ax2.plot([x + 0.06, x + 0.06], [y + 0.03, y + 0.03],
                         'o', color='#2C3E50', markersize=3)
            self.ax2.plot([x - 0.05, x + 0.05], [y - 0.08, y - 0.08],
                         color='#2C3E50', linewidth=1.5)
            
            # Label
            self.ax2.text(x, y - 0.65, 'ADULT', ha='center', va='top',
                         fontsize=9, fontweight='bold', color='#E74C3C')
            
        elif occupant_type == 'child':
            # Smaller head
            head = Circle((x, y), 0.13 * breath_scale,
                         edgecolor='#F39C12',
                         facecolor='#F8C471',
                         linewidth=2,
                         alpha=0.9)
            self.ax2.add_patch(head)
            
            # Smaller body
            body = Ellipse((x, y - 0.22), 0.25 * breath_scale, 0.3,
                          edgecolor='#F39C12',
                          facecolor='#F5B041',
                          linewidth=2,
                          alpha=0.8)
            self.ax2.add_patch(body)
            
            # Small arms
            self.ax2.plot([x - 0.13, x - 0.2], [y - 0.18, y - 0.25],
                         color='#F39C12', linewidth=2.5, alpha=0.8)
            self.ax2.plot([x + 0.13, x + 0.2], [y - 0.18, y - 0.25],
                         color='#F39C12', linewidth=2.5, alpha=0.8)
            
            # Face features
            self.ax2.plot([x - 0.04, x - 0.04], [y + 0.02, y + 0.02],
                         'o', color='#2C3E50', markersize=2.5)
            self.ax2.plot([x + 0.04, x + 0.04], [y + 0.02, y + 0.02],
                         'o', color='#2C3E50', markersize=2.5)
            
            # Label
            self.ax2.text(x, y - 0.5, 'CHILD', ha='center', va='top',
                         fontsize=9, fontweight='bold', color='#F39C12')
            
        elif occupant_type == 'pet':
            # Pet body (more rounded)
            body = Ellipse((x, y - 0.1), 0.25 * breath_scale, 0.3,
                          edgecolor='#27AE60',
                          facecolor='#82E0AA',
                          linewidth=2,
                          alpha=0.8)
            self.ax2.add_patch(body)
            
            # Head
            head = Circle((x, y + 0.12), 0.12 * breath_scale,
                         edgecolor='#27AE60',
                         facecolor='#7DCEA0',
                         linewidth=2,
                         alpha=0.9)
            self.ax2.add_patch(head)
            
            # Ears
            ear_left = Ellipse((x - 0.1, y + 0.2), 0.06, 0.12,
                              angle=30,
                              edgecolor='#27AE60',
                              facecolor='#7DCEA0',
                              linewidth=1.5,
                              alpha=0.9)
            ear_right = Ellipse((x + 0.1, y + 0.2), 0.06, 0.12,
                               angle=-30,
                               edgecolor='#27AE60',
                               facecolor='#7DCEA0',
                               linewidth=1.5,
                               alpha=0.9)
            self.ax2.add_patch(ear_left)
            self.ax2.add_patch(ear_right)
            
            # Face
            self.ax2.plot([x - 0.04, x - 0.04], [y + 0.12, y + 0.12],
                         'o', color='#2C3E50', markersize=2)
            self.ax2.plot([x + 0.04, x + 0.04], [y + 0.12, y + 0.12],
                         'o', color='#2C3E50', markersize=2)
            self.ax2.plot([x], [y + 0.08], 'o', color='#2C3E50', markersize=3)
            
            # Label
            self.ax2.text(x, y - 0.45, 'PET', ha='center', va='top',
                         fontsize=9, fontweight='bold', color='#27AE60')
    
    def update_frame(self, frame_num):
        """Update visualization for current frame"""
        frame = self.frames[frame_num]
        points = frame['points']
        
        # Clear previous points
        self.ax1.cla()
        
        # Reset limits and labels
        self.ax1.set_xlim(0, 2.5)
        self.ax1.set_ylim(-1, 1)
        self.ax1.set_zlim(-0.5, 1.5)
        self.ax1.set_xlabel('X (meters) - Forward →', fontsize=10)
        self.ax1.set_ylabel('Y (meters) - Lateral →', fontsize=10)
        self.ax1.set_zlabel('Z (meters) - Height →', fontsize=10)
        self.ax1.set_title('🎯 Radar Point Cloud (Car Interior)', fontsize=14, fontweight='bold', pad=20)
        self.ax1.view_init(elev=25, azim=45)
        
        # Extract point coordinates
        xs = [p['x'] for p in points]
        ys = [p['y'] for p in points]
        zs = [p['z'] for p in points]
        rcs_values = [p['rcs'] for p in points]
        
        # Normalize RCS for coloring (0 to 1)
        rcs_normalized = np.array(rcs_values)
        if rcs_normalized.max() > 0:
            rcs_normalized = rcs_normalized / rcs_normalized.max()
        
        # Color by RCS: Red (high RCS = adult) to Blue (low RCS = clutter)
        colors = plt.cm.RdYlBu_r(rcs_normalized)
        
        # Plot points with varying sizes based on RCS
        sizes = 30 + rcs_normalized * 70
        
        self.ax1.scatter(xs, ys, zs, c=colors, s=sizes, alpha=0.7, 
                        edgecolors='black', linewidth=0.3)
        
        # Draw seat boxes
        self.draw_seat_boxes_3d()
        
        # Add grid
        self.ax1.grid(True, alpha=0.3)
        
        # Update frame counter
        elapsed = frame['timestamp']
        self.frame_text.set_text(
            f"Frame {frame_num + 1}/{len(self.frames)} | "
            f"Time: {elapsed:.1f}s | "
            f"Points: {len(points)} | "
            f"Scenario: {frame['scenario_name']}"
        )
        
        # Update car visualization
        self.update_car_view(frame, frame_num)
        
        return []
    
    def update_car_view(self, frame, frame_num):
        """Update car visualization with occupants"""
        # Clear previous
        self.ax2.cla()
        self.ax2.set_xlim(-2, 2)
        self.ax2.set_ylim(-1, 4)
        self.ax2.set_aspect('equal')
        self.ax2.set_title('🚗 Top-Down Car View with Occupants', fontsize=14, fontweight='bold', pad=20)
        self.ax2.axis('off')
        
        # Draw car body
        self.draw_car_body()
        
        # Seat positions in car view (y increases towards rear)
        seat_positions_car = {
            0: (-0.6, 1.0),   # Driver (front-left)
            1: (0.6, 1.0),    # Passenger (front-right)
            2: (-0.6, 2.4),   # Back-left
            3: (0.6, 2.4)     # Back-right
        }
        
        # Get config
        config = frame.get('config', {})
        
        # Breathing animation phase
        breathing_phase = frame_num * 0.2
        
        # Draw seats and occupants
        for seat_id in range(4):
            x, y = seat_positions_car[seat_id]
            
            # Draw seat
            self.draw_seat(x, y)
            
            # Draw occupant if present
            occupant_type = config.get(seat_id, 'empty')
            if occupant_type != 'empty':
                self.draw_occupant(x, y + 0.05, occupant_type, breathing_phase)
        
        # Add steering wheel
        steering_wheel = Circle((-0.6, 0.6), 0.15,
                               edgecolor='#2C3E50',
                               facecolor='none',
                               linewidth=3)
        self.ax2.add_patch(steering_wheel)
        
        # Add point count info
        seat_positions_3d = {
            0: (0.5, -0.3),
            1: (0.5, 0.3),
            2: (1.8, -0.3),
            3: (1.8, 0.3)
        }
        
        # Count points per seat
        for point in frame['points']:
            px, py = point['x'], point['y']
            
            for seat_id, (sx, sy) in seat_positions_3d.items():
                dist = np.sqrt((px - sx)**2 + (py - sy)**2)
                if dist < 0.5:
                    x, y = seat_positions_car[seat_id]
                    # Show radar activity indicator
                    activity = Circle((x + 0.35, y + 0.25), 0.05,
                                    facecolor='#3498DB',
                                    edgecolor='none',
                                    alpha=0.6)
                    self.ax2.add_patch(activity)
                    break
        
        # Add legend
        legend_x = -1.8
        legend_y = 3.5
        
        self.ax2.text(legend_x + 0.5, legend_y + 0.2, 'Occupant Types:',
                     fontsize=10, fontweight='bold')
        
        legend_items = [
            ('Adult', '#E74C3C'),
            ('Child', '#F39C12'),
            ('Pet', '#27AE60'),
            ('Empty', '#95A5A6')
        ]
        
        for i, (label, color) in enumerate(legend_items):
            y = legend_y - i * 0.25
            circle = Circle((legend_x + 0.15, y), 0.08,
                          facecolor=color,
                          edgecolor='#2C3E50',
                          linewidth=1.5,
                          alpha=0.8)
            self.ax2.add_patch(circle)
            self.ax2.text(legend_x + 0.35, y, label,
                         fontsize=9, va='center')
    
    def play(self, interval=100, save_gif=False):
        """Play animation"""
        print(f"\n▶️ Playing animation...")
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
            print("\n⚠️ Animation stopped by user")

# ============= MAIN PROGRAM =============

def main():
    print("\n" + "="*70)
    print("  SafeCabin Radar Data Viewer - Enhanced Edition")
    print("  Visualizes mmWave radar with realistic car view")
    print("="*70)
    
    # Define possible scenario locations
    possible_base_paths = [
        r'C:\Users\baluc\QNX Project\scenarios',
        r'C:\Users\baluc\Desktop\SafeCabin_Project\scenarios',
        '../scenarios',
        'scenarios',
        os.path.join('..', 'scenarios'),
    ]
    
    # Find scenarios folder
    scenario_dir = None
    for path in possible_base_paths:
        if os.path.exists(path):
            scenario_dir = path
            print(f"\n✓ Found scenarios folder:")
            print(f"  {os.path.abspath(path)}")
            break
    
    if scenario_dir is None:
        print("\n❌ ERROR: Could not find scenarios folder!")
        print("\nSearched in:")
        for path in possible_base_paths:
            print(f"  {os.path.abspath(path)}")
        print("\nPlease run 'scenario_generator.py' first to create scenarios.")
        return
    
    # Build scenario file paths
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
    
    # Show menu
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
    
    # Get user choice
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
            print("   Please run 'scenario_generator.py' first.")
            return
        
        # Create viewer
        viewer = RadarViewer(scenario_file)
        
        # Ask about GIF
        save_gif = False
        gif_choice = input("\nSave as GIF? (y/n): ").strip().lower()
        if gif_choice == 'y':
            save_gif = True
        
        # Play animation
        print()
        viewer.play(interval=100, save_gif=save_gif)
        
    except ValueError:
        print("❌ Invalid input. Please enter a number (1-3).")
    except KeyboardInterrupt:
        print("\n\n⚠️ Interrupted by user")
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    main()