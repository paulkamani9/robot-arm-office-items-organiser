#!/usr/bin/env python3
"""
Test Pick-and-Place Sequence

This script tests the complete pick-and-place sequence with manual
class selection. No vision classification - purely for testing
robot movements and sequence timing.

Usage:
    python test_sequence.py
    python test_sequence.py --class "Mobile Phone"
    python test_sequence.py --simulation
    
Controls (interactive mode):
    1-6 - Select object class
    p   - Test pick sequence only
    h   - Move to home
    q   - Quit
"""

import argparse
import sys
import time
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from modules.robot_control import RobotController
from config.positions import (
    PLACEMENT_POSITIONS,
    VALID_CLASSES,
    SPEED_NORMAL,
)


def display_menu():
    """Display class selection menu."""
    print("\n" + "=" * 60)
    print("Pick-and-Place Sequence Test")
    print("=" * 60)
    print("\nSelect object class:")
    
    for i, class_name in enumerate(VALID_CLASSES, 1):
        print(f"  {i}. {class_name}")
    
    print("\nOther commands:")
    print("  p - Test pick sequence only (no place)")
    print("  h - Move to home position")
    print("  q - Quit")
    print("=" * 60)


def test_full_sequence(robot: RobotController, class_name: str):
    """Test full pick-and-place sequence for a class."""
    print(f"\n{'=' * 60}")
    print(f"Executing pick-and-place for: {class_name}")
    print(f"{'=' * 60}")
    
    placement = PLACEMENT_POSITIONS.get(class_name)
    if placement is None:
        print(f"ERROR: Unknown class '{class_name}'")
        return False
    
    print(f"Placement position: {placement}")
    
    start_time = time.time()
    
    # Execute pick-and-place
    success = robot.execute_pick_and_place(class_name)
    
    elapsed = time.time() - start_time
    
    if success:
        print(f"\n✓ Sequence completed successfully")
        print(f"  Total time: {elapsed:.1f} seconds")
    else:
        print(f"\n✗ Sequence failed")
        print(f"  Time before failure: {elapsed:.1f} seconds")
    
    return success


def test_pick_only(robot: RobotController):
    """Test pick sequence only."""
    print(f"\n{'=' * 60}")
    print("Testing pick sequence only")
    print(f"{'=' * 60}")
    
    start_time = time.time()
    
    # Execute pick
    success = robot.pick_from_center()
    
    elapsed = time.time() - start_time
    
    if success:
        print(f"\n✓ Pick sequence completed")
        print(f"  Time: {elapsed:.1f} seconds")
        
        # Return home with object
        print("\nReturning to home with object...")
        robot.move_home()
        
        # Open gripper to release
        input("\nPress Enter to release object...")
        robot.open_gripper()
        
    else:
        print(f"\n✗ Pick sequence failed")
    
    return success


def interactive_mode(robot: RobotController):
    """Interactive mode for testing sequences."""
    display_menu()
    
    while True:
        try:
            cmd = input("\n> ").strip().lower()
            
            if cmd == 'q':
                print("Exiting...")
                break
            
            elif cmd == 'p':
                test_pick_only(robot)
            
            elif cmd == 'h':
                print("Moving to home...")
                robot.move_home()
                print("Done")
            
            elif cmd.isdigit():
                idx = int(cmd) - 1
                if 0 <= idx < len(VALID_CLASSES):
                    class_name = VALID_CLASSES[idx]
                    test_full_sequence(robot, class_name)
                else:
                    print(f"Invalid selection. Use 1-{len(VALID_CLASSES)}")
            
            else:
                print("Unknown command")
                display_menu()
        
        except KeyboardInterrupt:
            print("\nInterrupted")
            break


def benchmark_all_classes(robot: RobotController):
    """Benchmark all classes to measure timing."""
    print("\n" + "=" * 60)
    print("Benchmarking All Classes")
    print("=" * 60)
    
    results = {}
    
    for class_name in VALID_CLASSES:
        input(f"\nPress Enter to test '{class_name}'...")
        
        start_time = time.time()
        success = robot.execute_pick_and_place(class_name)
        elapsed = time.time() - start_time
        
        results[class_name] = {
            'success': success,
            'time': elapsed,
        }
        
        print(f"  {'✓' if success else '✗'} {class_name}: {elapsed:.1f}s")
        
        # Pause between tests
        time.sleep(1)
    
    # Print summary
    print("\n" + "=" * 60)
    print("Benchmark Results")
    print("=" * 60)
    
    successful = sum(1 for r in results.values() if r['success'])
    total_time = sum(r['time'] for r in results.values())
    
    print(f"\nSuccess rate: {successful}/{len(results)}")
    print(f"Total time: {total_time:.1f}s")
    print(f"Average time: {total_time/len(results):.1f}s per object")
    
    print("\nIndividual times:")
    for class_name, result in results.items():
        status = "✓" if result['success'] else "✗"
        print(f"  {status} {class_name:20s}: {result['time']:.1f}s")
    
    print("=" * 60 + "\n")
    
    return results


def main():
    """Main function."""
    parser = argparse.ArgumentParser(
        description="Test pick-and-place sequence"
    )
    parser.add_argument(
        '--class',
        dest='class_name',
        type=str,
        help='Object class to test'
    )
    parser.add_argument(
        '--all',
        action='store_true',
        help='Test all classes (benchmark mode)'
    )
    parser.add_argument(
        '--pick-only',
        action='store_true',
        help='Test pick sequence only'
    )
    parser.add_argument(
        '--simulation',
        action='store_true',
        help='Run in simulation mode'
    )
    
    args = parser.parse_args()
    
    # Validate class name if provided
    if args.class_name and args.class_name not in VALID_CLASSES:
        print(f"Unknown class: {args.class_name}")
        print("Valid classes:")
        for c in VALID_CLASSES:
            print(f"  - {c}")
        return
    
    # Initialize robot
    print("\nInitializing robot controller...")
    robot = RobotController(simulation_mode=args.simulation)
    
    if not robot.initialize():
        print("ERROR: Failed to initialize robot")
        return
    
    print("Robot initialized")
    
    try:
        if args.pick_only:
            test_pick_only(robot)
        
        elif args.all:
            benchmark_all_classes(robot)
        
        elif args.class_name:
            test_full_sequence(robot, args.class_name)
        
        else:
            # Default: interactive mode
            interactive_mode(robot)
    
    except KeyboardInterrupt:
        print("\nInterrupted by user")
    
    finally:
        robot.cleanup()
        print("\nTest complete")


if __name__ == "__main__":
    main()
