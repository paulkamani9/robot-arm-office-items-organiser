#!/usr/bin/env python3
"""
Test Robot Positions

This script tests individual robot positions for calibration.
No camera or vision involved - purely for testing robot movements.

Usage:
    python test_positions.py --position home
    python test_positions.py --position pickup
    python test_positions.py --position chair
    python test_positions.py --position all
    python test_positions.py --gripper
    python test_positions.py --list
    
Options:
    --position <name>  Move to specified position
    --gripper          Test gripper open/close
    --list             List all available positions
    --speed <ms>       Movement speed in milliseconds (default: 1000)
    --simulation       Run in simulation mode (no actual robot)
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
    HOME_POSITION,
    PICKUP_POSITION,
    PICKUP_APPROACH_POSITION,
    PLACEMENT_POSITIONS,
    GRIPPER_OPEN,
    GRIPPER_CLOSED,
    SPEED_NORMAL,
    SPEED_SLOW,
    get_all_positions,
)


def list_positions():
    """List all available positions."""
    print("\n" + "=" * 60)
    print("Available Positions")
    print("=" * 60)
    
    positions = get_all_positions()
    
    for name, angles in positions.items():
        print(f"  {name:20s} : {angles}")
    
    print("\n" + "=" * 60)
    print("Gripper Settings")
    print("=" * 60)
    print(f"  GRIPPER_OPEN   : {GRIPPER_OPEN}°")
    print(f"  GRIPPER_CLOSED : {GRIPPER_CLOSED}°")
    print("=" * 60 + "\n")


def test_position(robot: RobotController, name: str, angles: list, speed: int):
    """Test a single position."""
    print(f"\nMoving to: {name}")
    print(f"  Angles: {angles}")
    print(f"  Speed: {speed}ms")
    
    # Move to position
    success = robot.move_to_position(angles, speed)
    
    if success:
        print(f"  ✓ Reached position")
        
        # Wait for user to observe
        print("  Waiting 2 seconds...")
        time.sleep(2)
        
        # Return to home
        print("  Returning to home...")
        robot.move_home(speed)
        print("  ✓ Back at home")
    else:
        print(f"  ✗ Failed to reach position")
    
    return success


def test_gripper(robot: RobotController):
    """Test gripper open/close."""
    print("\n" + "=" * 60)
    print("Testing Gripper")
    print("=" * 60)
    
    print("\n1. Opening gripper...")
    robot.open_gripper()
    print(f"   Gripper at {GRIPPER_OPEN}°")
    time.sleep(1)
    
    print("\n2. Closing gripper...")
    robot.close_gripper()
    print(f"   Gripper at {GRIPPER_CLOSED}°")
    time.sleep(1)
    
    print("\n3. Opening gripper again...")
    robot.open_gripper()
    print(f"   Gripper at {GRIPPER_OPEN}°")
    time.sleep(1)
    
    print("\n✓ Gripper test complete")


def test_all_positions(robot: RobotController, speed: int):
    """Test all positions sequentially."""
    positions = get_all_positions()
    
    print("\n" + "=" * 60)
    print(f"Testing All Positions ({len(positions)} total)")
    print("=" * 60)
    
    successful = 0
    failed = 0
    
    for name, angles in positions.items():
        success = test_position(robot, name, angles, speed)
        if success:
            successful += 1
        else:
            failed += 1
        
        # Brief pause between positions
        time.sleep(0.5)
    
    print("\n" + "=" * 60)
    print("Results")
    print("=" * 60)
    print(f"  Successful: {successful}")
    print(f"  Failed: {failed}")
    print("=" * 60 + "\n")


def interactive_mode(robot: RobotController, speed: int):
    """Interactive mode for testing positions."""
    positions = get_all_positions()
    position_names = list(positions.keys())
    
    print("\n" + "=" * 60)
    print("Interactive Position Test")
    print("=" * 60)
    print("Commands:")
    print("  <number>  - Move to position by number")
    print("  g         - Test gripper")
    print("  h         - Move to home")
    print("  l         - List positions")
    print("  q         - Quit")
    print("=" * 60)
    
    # List positions with numbers
    print("\nPositions:")
    for i, name in enumerate(position_names):
        print(f"  {i+1}. {name}")
    
    while True:
        try:
            cmd = input("\n> ").strip().lower()
            
            if cmd == 'q':
                break
            elif cmd == 'g':
                test_gripper(robot)
            elif cmd == 'h':
                print("Moving to home...")
                robot.move_home(speed)
                print("Done")
            elif cmd == 'l':
                print("\nPositions:")
                for i, name in enumerate(position_names):
                    print(f"  {i+1}. {name}")
            elif cmd.isdigit():
                idx = int(cmd) - 1
                if 0 <= idx < len(position_names):
                    name = position_names[idx]
                    test_position(robot, name, positions[name], speed)
                else:
                    print(f"Invalid number. Use 1-{len(position_names)}")
            else:
                print("Unknown command. Use 'l' to list, 'q' to quit")
        
        except KeyboardInterrupt:
            print("\nInterrupted")
            break


def main():
    """Main function."""
    parser = argparse.ArgumentParser(
        description="Test robot positions for calibration"
    )
    parser.add_argument(
        '--position',
        type=str,
        help='Position to test (home, pickup, chair, etc.)'
    )
    parser.add_argument(
        '--gripper',
        action='store_true',
        help='Test gripper open/close'
    )
    parser.add_argument(
        '--list',
        action='store_true',
        help='List all available positions'
    )
    parser.add_argument(
        '--all',
        action='store_true',
        help='Test all positions'
    )
    parser.add_argument(
        '--interactive',
        action='store_true',
        help='Interactive mode'
    )
    parser.add_argument(
        '--speed',
        type=int,
        default=SPEED_NORMAL,
        help=f'Movement speed in ms (default: {SPEED_NORMAL})'
    )
    parser.add_argument(
        '--simulation',
        action='store_true',
        help='Run in simulation mode'
    )
    
    args = parser.parse_args()
    
    # List positions
    if args.list:
        list_positions()
        return
    
    # Get available positions
    positions = get_all_positions()
    
    # Validate position name if provided
    if args.position:
        position_key = args.position.lower().replace(' ', '_')
        if position_key not in positions:
            print(f"Unknown position: {args.position}")
            print("Available positions:")
            for name in positions.keys():
                print(f"  - {name}")
            return
    
    # Initialize robot
    print("\nInitializing robot controller...")
    robot = RobotController(simulation_mode=args.simulation)
    
    if not robot.initialize():
        print("ERROR: Failed to initialize robot")
        return
    
    print("Robot initialized")
    
    try:
        if args.gripper:
            test_gripper(robot)
        
        elif args.all:
            test_all_positions(robot, args.speed)
        
        elif args.position:
            position_key = args.position.lower().replace(' ', '_')
            test_position(robot, position_key, positions[position_key], args.speed)
        
        elif args.interactive:
            interactive_mode(robot, args.speed)
        
        else:
            # Default: interactive mode
            interactive_mode(robot, args.speed)
    
    except KeyboardInterrupt:
        print("\nInterrupted by user")
    
    finally:
        robot.cleanup()
        print("\nTest complete")


if __name__ == "__main__":
    main()
