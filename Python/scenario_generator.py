# scenario_generator.py
"""
SafeCabin Radar Scenario Generator
Generates realistic mmWave radar point clouds for 3 scenarios
"""

import pickle
import numpy as np
import os
from datetime import datetime

class RadarSimulator:
    def __init__(self):
        self.fps = 10  # 10 frames per second
        print("✓ Radar Simulator initialized")
        print(f"  Frame rate: {self.fps} FPS")
        print(f"  Frame duration: {1000/self.fps:.0f}ms")
        
    def generate_scenario(self, name, config, duration_sec=60):
        """
        Generate radar point cloud scenario
        
        Args:
            name: Scenario name (e.g., 'normal_driving')
            config: Dict mapping seat_id to occupant type
                   {0: 'adult', 1: 'empty', 2: 'child', 3: 'empty'}
            duration_sec: Scenario duration in seconds
        
        Seats layout:
            0: Front-Left (Driver)
            1: Front-Right (Passenger)
            2: Back-Left
            3: Back-Right
        """
        print(f"\n{'='*60}")
        print(f"Generating: {name}")
        print(f"{'='*60}")
        print(f"Duration: {duration_sec}s ({duration_sec * self.fps} frames)")
        print(f"Occupancy: {config}")
        print()
        
        # Seat positions in vehicle coordinate system (meters)
        # Origin at radar sensor (mounted on ceiling, center)
        SEAT_POSITIONS = {
            0: np.array([0.5, -0.3, 0.0]),   # Driver (front-left)
            1: np.array([0.5,  0.3, 0.0]),   # Passenger (front-right)
            2: np.array([1.8, -0.3, 0.0]),   # Back-left
            3: np.array([1.8,  0.3, 0.0]),   # Back-right
        }
        
        frames = []
        total_frames = duration_sec * self.fps
        
        for frame_num in range(total_frames):
            points = []
            
            # Generate points for each seat
            for seat_id, occupant_type in config.items():
                if occupant_type == 'empty':
                    continue  # Skip empty seats
                
                pos = SEAT_POSITIONS[seat_id]
                
                if occupant_type == 'adult':
                    # Adult: 50-80 points (large RCS, tall)
                    num_points = np.random.randint(50, 80)
                    
                    for _ in range(num_points):
                        # Spread points around seat position
                        offset = np.random.normal(0, 0.15, 3)  # 15cm std dev
                        
                        # Add breathing motion (micro-Doppler)
                        breathing_freq = 0.25  # Hz (15 breaths/min)
                        breathing_amplitude = 0.02  # m/s
                        doppler = breathing_amplitude * np.sin(
                            2 * np.pi * breathing_freq * frame_num / self.fps
                        )
                        
                        points.append({
                            'x': float(pos[0] + offset[0]),
                            'y': float(pos[1] + offset[1]),
                            'z': float(pos[2] + offset[2] + 0.5),  # Torso height
                            'rcs': float(np.random.uniform(0.5, 1.0)),  # Radar cross-section
                            'doppler': float(doppler)
                        })
                
                elif occupant_type == 'child':
                    # Child: 20-40 points (medium RCS, shorter)
                    num_points = np.random.randint(20, 40)
                    
                    for _ in range(num_points):
                        offset = np.random.normal(0, 0.1, 3)  # 10cm std dev (smaller body)
                        
                        # Faster breathing (children breathe faster)
                        breathing_freq = 0.33  # Hz (20 breaths/min)
                        breathing_amplitude = 0.025  # m/s
                        doppler = breathing_amplitude * np.sin(
                            2 * np.pi * breathing_freq * frame_num / self.fps
                        )
                        
                        points.append({
                            'x': float(pos[0] + offset[0]),
                            'y': float(pos[1] + offset[1]),
                            'z': float(pos[2] + offset[2] + 0.3),  # Lower height
                            'rcs': float(np.random.uniform(0.2, 0.4)),
                            'doppler': float(doppler)
                        })
                
                elif occupant_type == 'pet':
                    # Pet: 10-15 points (small RCS, very low)
                    num_points = np.random.randint(10, 15)
                    
                    for _ in range(num_points):
                        offset = np.random.normal(0, 0.08, 3)
                        
                        # Random movement (pet moves unpredictably)
                        doppler = float(np.random.uniform(-0.05, 0.05))
                        
                        points.append({
                            'x': float(pos[0] + offset[0]),
                            'y': float(pos[1] + offset[1]),
                            'z': float(pos[2] + offset[2] + 0.1),  # Very low
                            'rcs': float(np.random.uniform(0.1, 0.2)),
                            'doppler': doppler
                        })
            
            # Add environmental clutter (dashboard, seats, etc.)
            num_clutter = np.random.randint(5, 10)
            for _ in range(num_clutter):
                points.append({
                    'x': float(np.random.uniform(0, 2.5)),
                    'y': float(np.random.uniform(-0.8, 0.8)),
                    'z': float(np.random.uniform(-0.2, 1.5)),
                    'rcs': float(np.random.uniform(0.05, 0.15)),
                    'doppler': 0.0  # Stationary clutter
                })
            
            # Create frame metadata
            frames.append({
                'frame_id': frame_num,
                'timestamp': frame_num / self.fps,
                'num_points': len(points),
                'points': points,
                'scenario_name': name,
                'config': config
            })
            
            # Progress indicator
            if (frame_num + 1) % 100 == 0 or frame_num == 0:
                progress = (frame_num + 1) / total_frames * 100
                print(f"  Progress: {frame_num + 1:3d}/{total_frames} frames ({progress:5.1f}%)")
        
        # Save to file
        os.makedirs('scenarios', exist_ok=True)
        filename = f'scenarios/{name}.pkl'
        
        with open(filename, 'wb') as f:
            pickle.dump(frames, f)
        
        file_size_mb = os.path.getsize(filename) / 1024 / 1024
        
        print(f"\n✓ Saved: {filename}")
        print(f"  Frames: {len(frames)}")
        print(f"  Duration: {duration_sec}s")
        print(f"  File size: {file_size_mb:.2f} MB")

# ============= MAIN PROGRAM =============

def main():
    print("\n" + "="*60)
    print("  SafeCabin Radar Scenario Generator")
    print("  Generates realistic mmWave radar point clouds")
    print("="*60)
    print(f"\nGeneration started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Initialize simulator
    sim = RadarSimulator()
    
    # ===== SCENARIO 1: Normal Driving =====
    # Driver + child in back seat (most common scenario)
    sim.generate_scenario(
        name='normal_driving',
        config={
            0: 'adult',   # Driver present
            1: 'empty',   # No front passenger
            2: 'child',   # Child in back-left
            3: 'empty'    # Back-right empty
        },
        duration_sec=60
    )
    
    # ===== SCENARIO 2: Forgotten Child =====
    # EMERGENCY: Child left alone in vehicle
    sim.generate_scenario(
        name='forgotten_child',
        config={
            0: 'empty',   # No driver (left the car)
            1: 'empty',   # No passenger
            2: 'child',   # Child alone in back
            3: 'empty'
        },
        duration_sec=60
    )
    
    # ===== SCENARIO 3: Full Car =====
    # Family trip: 2 adults + 2 children
    sim.generate_scenario(
        name='full_car',
        config={
            0: 'adult',   # Driver
            1: 'adult',   # Front passenger
            2: 'child',   # Back-left child
            3: 'child'    # Back-right child
        },
        duration_sec=60
    )
    
    # Summary
    print("\n" + "="*60)
    print("  GENERATION COMPLETE")
    print("="*60)
    print("\nGenerated scenarios:")
    print("  1. normal_driving.pkl    - Driver + 1 child")
    print("  2. forgotten_child.pkl   - Child alone (EMERGENCY)")
    print("  3. full_car.pkl          - 2 adults + 2 children")
    print(f"\nAll files saved to: {os.path.abspath('scenarios')}/")
    print(f"Completed: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()

if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  Generation interrupted by user")
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()