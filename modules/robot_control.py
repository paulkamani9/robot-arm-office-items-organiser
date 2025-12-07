"""
Robot Control Module for Yahboom Dofbot Pick-and-Place System

This module handles all robot arm movements and gripper operations.
Uses Yahboom's Arm_Lib library for servo control.
"""

import time
import logging
from typing import List, Optional, Tuple

# Import configuration
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from config.positions import (
    HOME_POSITION,
    PICKUP_POSITION,
    PICKUP_APPROACH_POSITION,
    PLACEMENT_POSITIONS,
    PLACEMENT_APPROACH_OFFSET,
    GRIPPER_OPEN,
    GRIPPER_CLOSED,
    SPEED_FAST,
    SPEED_NORMAL,
    SPEED_SLOW,
    JOINT_LIMITS,
    MOVEMENT_DELAY,
    GRIPPER_DELAY,
    PICKUP_SETTLE_TIME,
    PLACE_SETTLE_TIME,
    RETURN_HOME_DELAY,
    get_placement_approach,
    validate_position,
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# Try to import Arm_Lib (only available on Raspberry Pi)
try:
    from Arm_Lib import Arm_Device
    ARM_LIB_AVAILABLE = True
except ImportError:
    ARM_LIB_AVAILABLE = False
    logger.warning("Arm_Lib not available - running in simulation mode")


class RobotController:
    """
    Controls the Yahboom Dofbot 6-DOF robot arm.
    
    Provides high-level methods for pick-and-place operations:
    - Movement to specific joint positions
    - Gripper control (open/close)
    - Complete pick and place sequences
    
    If Arm_Lib is not available, runs in simulation mode (logs only).
    """
    
    def __init__(self, simulation_mode: bool = False):
        """
        Initialize the robot controller.
        
        Args:
            simulation_mode: Force simulation mode even if Arm_Lib available
        """
        self.simulation_mode = simulation_mode or not ARM_LIB_AVAILABLE
        self.arm = None
        self.is_initialized = False
        self.current_position = HOME_POSITION.copy()
        self.gripper_state = GRIPPER_OPEN
        
        if self.simulation_mode:
            logger.info("RobotController created in SIMULATION mode")
        else:
            logger.info("RobotController created")
    
    def initialize(self) -> bool:
        """
        Initialize the robot arm and move to home position.
        
        Returns:
            True if initialization successful, False otherwise
        """
        try:
            if self.simulation_mode:
                logger.info("[SIM] Initializing robot arm...")
                logger.info("[SIM] Moving to home position")
                self.is_initialized = True
                return True
            
            logger.info("Initializing Arm_Device...")
            self.arm = Arm_Device()
            time.sleep(0.5)  # Allow device to initialize
            
            # Move to home position
            logger.info("Moving to home position...")
            self.move_home()
            
            self.is_initialized = True
            logger.info("RobotController initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize RobotController: {e}")
            return False
    
    def _validate_angles(self, angles: List[int]) -> Tuple[bool, str]:
        """
        Validate joint angles are within safe limits.
        
        Args:
            angles: List of 6 joint angles
        
        Returns:
            Tuple of (valid: bool, message: str)
        """
        if len(angles) != 6:
            return False, f"Expected 6 angles, got {len(angles)}"
        
        joint_names = ['J1', 'J2', 'J3', 'J4', 'J5', 'J6']
        
        for i, angle in enumerate(angles):
            min_angle, max_angle = JOINT_LIMITS[joint_names[i]]
            if not (min_angle <= angle <= max_angle):
                return False, f"{joint_names[i]} angle {angle} out of range [{min_angle}, {max_angle}]"
        
        return True, "Valid"
    
    def move_to_position(
        self,
        joint_angles: List[int],
        speed: int = SPEED_NORMAL,
        wait: bool = True
    ) -> bool:
        """
        Move arm to specified joint angles.
        
        Args:
            joint_angles: List of 6 joint angles [J1, J2, J3, J4, J5, J6]
            speed: Movement speed in milliseconds
            wait: Whether to wait for movement to complete
        
        Returns:
            True if movement successful, False otherwise
        """
        # Validate angles
        valid, message = self._validate_angles(joint_angles)
        if not valid:
            logger.error(f"Invalid angles: {message}")
            return False
        
        try:
            if self.simulation_mode:
                logger.info(f"[SIM] Moving to position: {joint_angles} (speed={speed}ms)")
                if wait:
                    time.sleep(speed / 1000.0)
                self.current_position = joint_angles.copy()
                return True
            
            # Send command to arm
            self.arm.Arm_serial_servo_write6(
                joint_angles[0],  # J1 - Base
                joint_angles[1],  # J2 - Shoulder
                joint_angles[2],  # J3 - Elbow
                joint_angles[3],  # J4 - Wrist rotation
                joint_angles[4],  # J5 - Wrist pitch
                joint_angles[5],  # J6 - Gripper
                speed
            )
            
            if wait:
                # Wait for movement to complete
                time.sleep(speed / 1000.0 + MOVEMENT_DELAY)
            
            self.current_position = joint_angles.copy()
            logger.debug(f"Moved to position: {joint_angles}")
            return True
            
        except Exception as e:
            logger.error(f"Movement error: {e}")
            return False
    
    def move_servo(self, servo_id: int, angle: int, speed: int = SPEED_NORMAL) -> bool:
        """
        Move a single servo to a specified angle.
        
        Args:
            servo_id: Servo ID (1-6)
            angle: Target angle
            speed: Movement speed in milliseconds
        
        Returns:
            True if successful, False otherwise
        """
        if servo_id < 1 or servo_id > 6:
            logger.error(f"Invalid servo ID: {servo_id}")
            return False
        
        joint_name = f'J{servo_id}'
        min_angle, max_angle = JOINT_LIMITS[joint_name]
        
        if not (min_angle <= angle <= max_angle):
            logger.error(f"{joint_name} angle {angle} out of range [{min_angle}, {max_angle}]")
            return False
        
        try:
            if self.simulation_mode:
                logger.info(f"[SIM] Moving servo {servo_id} to {angle}°")
                time.sleep(speed / 1000.0)
                self.current_position[servo_id - 1] = angle
                return True
            
            self.arm.Arm_serial_servo_write(servo_id, angle, speed)
            time.sleep(speed / 1000.0 + MOVEMENT_DELAY)
            
            self.current_position[servo_id - 1] = angle
            return True
            
        except Exception as e:
            logger.error(f"Servo movement error: {e}")
            return False
    
    def open_gripper(self, speed: int = SPEED_NORMAL) -> bool:
        """
        Open the gripper.
        
        Args:
            speed: Movement speed in milliseconds
        
        Returns:
            True if successful, False otherwise
        """
        logger.info("Opening gripper...")
        
        try:
            if self.simulation_mode:
                logger.info(f"[SIM] Opening gripper to {GRIPPER_OPEN}°")
                time.sleep(GRIPPER_DELAY)
                self.gripper_state = GRIPPER_OPEN
                return True
            
            self.arm.Arm_serial_servo_write(6, GRIPPER_OPEN, speed)
            time.sleep(GRIPPER_DELAY)
            
            self.gripper_state = GRIPPER_OPEN
            self.current_position[5] = GRIPPER_OPEN
            return True
            
        except Exception as e:
            logger.error(f"Failed to open gripper: {e}")
            return False
    
    def close_gripper(self, speed: int = SPEED_SLOW) -> bool:
        """
        Close the gripper.
        
        Args:
            speed: Movement speed in milliseconds
        
        Returns:
            True if successful, False otherwise
        """
        logger.info("Closing gripper...")
        
        try:
            if self.simulation_mode:
                logger.info(f"[SIM] Closing gripper to {GRIPPER_CLOSED}°")
                time.sleep(GRIPPER_DELAY)
                self.gripper_state = GRIPPER_CLOSED
                return True
            
            self.arm.Arm_serial_servo_write(6, GRIPPER_CLOSED, speed)
            time.sleep(GRIPPER_DELAY)
            
            self.gripper_state = GRIPPER_CLOSED
            self.current_position[5] = GRIPPER_CLOSED
            return True
            
        except Exception as e:
            logger.error(f"Failed to close gripper: {e}")
            return False
    
    def move_home(self, speed: int = SPEED_NORMAL) -> bool:
        """
        Move robot to home position.
        
        Args:
            speed: Movement speed in milliseconds
        
        Returns:
            True if successful, False otherwise
        """
        logger.info("Moving to home position...")
        return self.move_to_position(HOME_POSITION, speed)
    
    def pick_from_center(self) -> bool:
        """
        Execute pick sequence from center position.
        
        Sequence:
        1. Move to approach position (above pickup)
        2. Open gripper
        3. Lower to pickup position
        4. Close gripper
        5. Lift back to approach position
        
        Returns:
            True if successful, False otherwise
        """
        logger.info("Executing pick sequence...")
        
        try:
            # 1. Move to approach position
            logger.info("Moving to approach position...")
            if not self.move_to_position(PICKUP_APPROACH_POSITION, SPEED_NORMAL):
                return False
            
            # 2. Open gripper
            if not self.open_gripper():
                return False
            
            # 3. Lower to pickup position
            logger.info("Lowering to pickup position...")
            if not self.move_to_position(PICKUP_POSITION, SPEED_SLOW):
                return False
            
            # 4. Close gripper
            if not self.close_gripper():
                return False
            
            # Wait for grip to settle
            time.sleep(PICKUP_SETTLE_TIME)
            
            # 5. Lift back to approach position
            logger.info("Lifting object...")
            if not self.move_to_position(PICKUP_APPROACH_POSITION, SPEED_SLOW):
                return False
            
            logger.info("Pick sequence completed")
            return True
            
        except Exception as e:
            logger.error(f"Pick sequence error: {e}")
            return False
    
    def place_at_position(self, placement_position: List[int]) -> bool:
        """
        Execute place sequence at specified position.
        
        Args:
            placement_position: Joint angles for placement
        
        Sequence:
        1. Move to placement approach position
        2. Lower to placement position
        3. Open gripper
        4. Lift back to approach position
        
        Returns:
            True if successful, False otherwise
        """
        logger.info(f"Executing place sequence at {placement_position}...")
        
        try:
            # Calculate approach position
            approach_position = [
                placement_position[i] + PLACEMENT_APPROACH_OFFSET[i]
                for i in range(6)
            ]
            
            # Validate positions
            if not validate_position(approach_position):
                # Use placement position directly if approach invalid
                approach_position = placement_position.copy()
            
            # 1. Move to approach position
            logger.info("Moving to placement approach...")
            if not self.move_to_position(approach_position, SPEED_NORMAL):
                return False
            
            # 2. Lower to placement position
            logger.info("Lowering to placement position...")
            if not self.move_to_position(placement_position, SPEED_SLOW):
                return False
            
            # Wait before releasing
            time.sleep(PLACE_SETTLE_TIME)
            
            # 3. Open gripper
            if not self.open_gripper():
                return False
            
            # 4. Lift back to approach position
            logger.info("Lifting from placement...")
            if not self.move_to_position(approach_position, SPEED_SLOW):
                return False
            
            logger.info("Place sequence completed")
            return True
            
        except Exception as e:
            logger.error(f"Place sequence error: {e}")
            return False
    
    def execute_pick_and_place(self, class_name: str) -> bool:
        """
        Execute complete pick and place sequence for a classified object.
        
        Args:
            class_name: Name of the object class (must be in PLACEMENT_POSITIONS)
        
        Returns:
            True if successful, False otherwise
        """
        logger.info(f"Executing pick-and-place for: {class_name}")
        
        # Get placement position
        if class_name not in PLACEMENT_POSITIONS:
            logger.error(f"Unknown class: {class_name}")
            return False
        
        placement_position = PLACEMENT_POSITIONS[class_name]
        
        try:
            # 1. Pick from center
            if not self.pick_from_center():
                logger.error("Pick failed, returning home")
                self.move_home()
                return False
            
            # 2. Place at designated position
            if not self.place_at_position(placement_position):
                logger.error("Place failed, returning home")
                self.move_home()
                return False
            
            # Wait before returning home
            time.sleep(RETURN_HOME_DELAY)
            
            # 3. Return home
            if not self.move_home():
                logger.error("Failed to return home")
                return False
            
            logger.info(f"Pick-and-place complete for: {class_name}")
            return True
            
        except Exception as e:
            logger.error(f"Pick-and-place error: {e}")
            self.move_home()
            return False
    
    def emergency_stop(self) -> None:
        """Stop all movement immediately."""
        logger.warning("EMERGENCY STOP")
        
        if self.simulation_mode:
            logger.info("[SIM] Emergency stop triggered")
            return
        
        try:
            # Stop all servos by sending current position
            if self.arm is not None:
                # Some implementations might have a dedicated stop method
                # For now, we'll move to home as a safe position
                self.arm.Arm_serial_servo_write6(
                    HOME_POSITION[0],
                    HOME_POSITION[1],
                    HOME_POSITION[2],
                    HOME_POSITION[3],
                    HOME_POSITION[4],
                    HOME_POSITION[5],
                    SPEED_FAST
                )
        except Exception as e:
            logger.error(f"Emergency stop error: {e}")
    
    def get_current_position(self) -> List[int]:
        """
        Get current joint positions.
        
        Returns:
            List of 6 joint angles
        """
        return self.current_position.copy()
    
    def cleanup(self) -> None:
        """Safe shutdown of arm (move to home and release)."""
        logger.info("Cleaning up RobotController...")
        
        try:
            # Move to home position
            self.move_home(SPEED_SLOW)
            
            # Open gripper
            self.open_gripper()
            
            if self.arm is not None:
                # Release device if needed
                pass
            
            self.is_initialized = False
            logger.info("RobotController cleaned up")
            
        except Exception as e:
            logger.error(f"Cleanup error: {e}")
    
    def __enter__(self):
        """Context manager entry."""
        self.initialize()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.cleanup()
        return False


# For testing this module independently
if __name__ == "__main__":
    print("Testing RobotController...")
    print("Running in simulation mode (Arm_Lib not available)")
    
    with RobotController(simulation_mode=True) as robot:
        if not robot.is_initialized:
            print("Failed to initialize robot")
            exit(1)
        
        print("\nTesting movement sequence...")
        
        # Test home position
        print("1. Moving to home...")
        robot.move_home()
        
        # Test gripper
        print("2. Testing gripper...")
        robot.open_gripper()
        robot.close_gripper()
        robot.open_gripper()
        
        # Test pick sequence
        print("3. Testing pick sequence...")
        robot.pick_from_center()
        
        # Test place sequence
        print("4. Testing place sequence...")
        robot.place_at_position(PLACEMENT_POSITIONS['Chair'])
        
        # Return home
        print("5. Returning home...")
        robot.move_home()
        
        print("\nTest complete!")
