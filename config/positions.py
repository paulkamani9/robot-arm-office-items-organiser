"""
Position Configuration for Yahboom Dofbot Pick-and-Place System

This file contains all robot positions, gripper settings, and system parameters.
Modify the values below to calibrate your robot positions.

IMPORTANT: All positions are defined as joint angles [J1, J2, J3, J4, J5, J6]
- J1: Base rotation (0-180°, center=90°)
- J2: Shoulder (0-180°)
- J3: Elbow (0-180°)
- J4: Wrist rotation (0-180°)
- J5: Wrist pitch (0-180°)
- J6: Gripper (0-180°)

To calibrate positions:
1. Run: python tests/test_positions.py --position home
2. Manually adjust the robot to desired position
3. Record the joint angles
4. Update the values in this file
"""

# =============================================================================
# HOME POSITION
# =============================================================================
# Default resting position - robot returns here between operations
# Adjust these values so the robot is in a safe, neutral position
HOME_POSITION = [90, 90, 90, 90, 90, 90]  # [J1, J2, J3, J4, J5, J6]


# =============================================================================
# PICKUP POSITION
# =============================================================================
# Position above the center pickup location (approach position)
# Robot moves here before lowering to grab the object
PICKUP_APPROACH_POSITION = [90, 60, 60, 90, 90, 90]  # Above pickup point

# Position to grab the object (lower than approach)
PICKUP_POSITION = [90, 45, 45, 90, 90, 90]  # At object level


# =============================================================================
# PLACEMENT POSITIONS
# =============================================================================
# Define where each class of object should be placed
# Format: 'ClassName': [J1, J2, J3, J4, J5, J6]
#
# Tips for calibration:
# - Use test_positions.py to move to each position
# - Arrange positions in a semicircle around the robot
# - Ensure no collisions between positions

PLACEMENT_POSITIONS = {
    'Chair': [45, 60, 60, 90, 90, 90],           # Front-left
    'Computer Keyboard': [60, 60, 60, 90, 90, 90],  # Left
    'Computer Mouse': [75, 60, 60, 90, 90, 90],     # Slight left
    'Headphones': [105, 60, 60, 90, 90, 90],        # Slight right
    'Mobile Phone': [120, 60, 60, 90, 90, 90],      # Right
    'Pen': [135, 60, 60, 90, 90, 90],               # Front-right
}

# Approach positions for placement (slightly above placement positions)
# These are calculated automatically but can be overridden if needed
PLACEMENT_APPROACH_OFFSET = [0, 15, 15, 0, 0, 0]  # Offset to add for approach


# =============================================================================
# GRIPPER SETTINGS
# =============================================================================
# Gripper servo (J6) positions
GRIPPER_OPEN = 60      # Angle when gripper is fully open
GRIPPER_CLOSED = 130   # Angle when gripper is closed/gripping
GRIPPER_HALF = 95      # Half-open position for delicate objects


# =============================================================================
# MOVEMENT SPEEDS
# =============================================================================
# Speed values in milliseconds (time to complete movement)
# Lower = faster, Higher = slower and smoother
SPEED_FAST = 500       # Fast movements (positioning)
SPEED_NORMAL = 1000    # Normal speed (most operations)
SPEED_SLOW = 1500      # Slow, careful movements (picking/placing)
SPEED_VERY_SLOW = 2000 # Very slow (delicate operations)


# =============================================================================
# JOINT LIMITS (Safety)
# =============================================================================
# Minimum and maximum angles for each joint to prevent damage
JOINT_LIMITS = {
    'J1': (0, 180),    # Base rotation
    'J2': (0, 180),    # Shoulder
    'J3': (0, 180),    # Elbow
    'J4': (0, 180),    # Wrist rotation
    'J5': (0, 180),    # Wrist pitch
    'J6': (0, 180),    # Gripper
}


# =============================================================================
# TIMING PARAMETERS
# =============================================================================
# Delays and timeouts (in seconds)
MOVEMENT_DELAY = 0.5          # Wait time after movement commands
GRIPPER_DELAY = 0.3           # Wait time after gripper operations
PICKUP_SETTLE_TIME = 0.5      # Wait after picking before moving
PLACE_SETTLE_TIME = 0.3       # Wait after placing before releasing
RETURN_HOME_DELAY = 0.5       # Wait before returning home


# =============================================================================
# VISION PARAMETERS
# =============================================================================
# Detection and classification settings
CONFIDENCE_THRESHOLD = 0.75   # Minimum confidence for valid detection (75%)
DETECTION_INTERVAL = 3.0      # Seconds between detection attempts
CROP_PERCENTAGE = 0.7         # Center crop percentage (70% of frame)

# Camera settings
CAMERA_INDEX = 0              # USB camera index (usually 0)
CAMERA_WIDTH = 416            # Frame width (optimized for YOLO)
CAMERA_HEIGHT = 416           # Frame height (optimized for YOLO)
CAMERA_FPS = 10               # Frames per second (low for RPi4)

# YOLO model path (relative to project root)
MODEL_PATH = "best.pt"


# =============================================================================
# CLASS NAMES
# =============================================================================
# List of valid class names (must match model training)
VALID_CLASSES = [
    'Chair',
    'Computer Keyboard',
    'Computer Mouse',
    'Headphones',
    'Mobile Phone',
    'Pen',
]


# =============================================================================
# DEBUG SETTINGS
# =============================================================================
SHOW_PREVIEW = True           # Show camera preview window
SHOW_CROP_REGION = True       # Draw crop region on preview
VERBOSE_LOGGING = True        # Enable detailed logging
SAVE_DETECTIONS = False       # Save detection images (for debugging)
DETECTION_SAVE_PATH = "detections/"  # Path to save detection images


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================
def get_placement_approach(class_name: str) -> list:
    """
    Get approach position for a placement location.
    Returns position slightly above the placement position.
    """
    if class_name not in PLACEMENT_POSITIONS:
        return None
    
    base_position = PLACEMENT_POSITIONS[class_name]
    approach = [
        base_position[i] + PLACEMENT_APPROACH_OFFSET[i]
        for i in range(6)
    ]
    return approach


def validate_position(position: list) -> bool:
    """
    Validate that a position is within safe joint limits.
    Returns True if valid, False otherwise.
    """
    if len(position) != 6:
        return False
    
    joint_names = ['J1', 'J2', 'J3', 'J4', 'J5', 'J6']
    for i, angle in enumerate(position):
        min_angle, max_angle = JOINT_LIMITS[joint_names[i]]
        if not (min_angle <= angle <= max_angle):
            return False
    
    return True


def get_all_positions() -> dict:
    """
    Return all defined positions for testing/calibration.
    """
    positions = {
        'home': HOME_POSITION,
        'pickup_approach': PICKUP_APPROACH_POSITION,
        'pickup': PICKUP_POSITION,
    }
    
    # Add all placement positions
    for class_name, position in PLACEMENT_POSITIONS.items():
        key = class_name.lower().replace(' ', '_')
        positions[key] = position
    
    return positions
