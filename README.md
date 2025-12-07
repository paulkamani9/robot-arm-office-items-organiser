# Yahboom Dofbot Vision-Based Pick-and-Place System

A modular Python application for automated object sorting using a Yahboom Dofbot robot arm with computer vision.

## Overview

This system uses a YOLOv8 classification model to identify office items and automatically sorts them into designated locations using the Yahboom Dofbot 6-DOF robot arm.

### Features

- **Object Classification:** Identifies 6 office item classes using YOLOv8m-cls
- **Automated Sorting:** Picks objects from a fixed position and places them at class-specific locations
- **Confidence Filtering:** Only acts on detections with ≥75% confidence
- **Easy Calibration:** All positions configurable in a single file
- **Modular Design:** Independent, testable components
- **RPi4 Optimized:** Efficient processing for Raspberry Pi 4

### Supported Objects

1. Chair
2. Computer Keyboard
3. Computer Mouse
4. Headphones
5. Mobile Phone
6. Pen

## Hardware Requirements

- Yahboom Dofbot (6-DOF robot arm)
- Raspberry Pi 4 (4GB+ recommended)
- USB webcam
- Monitor (HDMI)
- Pre-trained YOLO model (`best.pt`)

## Project Structure

```
dofbot_project/
├── config/
│   └── positions.py      # All position and parameter configuration
├── modules/
│   ├── vision.py         # Camera and YOLO classification
│   ├── robot_control.py  # Robot arm control
│   └── coordinator.py    # Main control logic
├── tests/
│   ├── test_camera.py    # Test camera and classification
│   ├── test_positions.py # Test robot positions
│   └── test_sequence.py  # Test pick-and-place sequence
├── main.py               # Main application entry point
├── requirements.txt      # Python dependencies
├── setup_instructions.md # Detailed setup guide
└── README.md             # This file
```

## Quick Start

### 1. Setup Environment

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Place YOLO Model

Copy your trained `best.pt` model to the project directory.

### 3. Test Components

```bash
# Test camera and classification
python tests/test_camera.py

# Test robot positions (simulation mode)
python tests/test_positions.py --simulation --interactive

# Test pick-and-place sequence (simulation mode)
python tests/test_sequence.py --simulation
```

### 4. Calibrate Positions

Edit `config/positions.py` to set correct joint angles for your setup.

### 5. Run the System

```bash
python main.py
```

## Usage

### Main Application

```bash
# Standard run
python main.py

# With debug logging
python main.py --debug

# Without camera preview
python main.py --no-preview

# Simulation mode (no robot movement)
python main.py --simulation

# Custom detection interval
python main.py --interval 5
```

### Controls

| Key   | Action             |
| ----- | ------------------ |
| Q     | Quit               |
| SPACE | Force detection    |
| H     | Move to home       |
| P     | Test pick sequence |

### Test Scripts

#### Camera Test

```bash
python tests/test_camera.py
```

Tests camera and classification without robot movement.

#### Position Test

```bash
# List all positions
python tests/test_positions.py --list

# Test specific position
python tests/test_positions.py --position home

# Test all positions
python tests/test_positions.py --all

# Interactive mode
python tests/test_positions.py --interactive

# Simulation mode
python tests/test_positions.py --simulation
```

#### Sequence Test

```bash
# Test specific class
python tests/test_sequence.py --class "Mobile Phone"

# Test all classes
python tests/test_sequence.py --all

# Interactive mode
python tests/test_sequence.py

# Simulation mode
python tests/test_sequence.py --simulation
```

## Configuration

All configuration is centralized in `config/positions.py`:

### Robot Positions

```python
# Home position (resting)
HOME_POSITION = [90, 90, 90, 90, 90, 90]

# Pickup position (center)
PICKUP_POSITION = [90, 45, 45, 90, 90, 90]

# Placement positions per class
PLACEMENT_POSITIONS = {
    'Chair': [45, 60, 60, 90, 90, 90],
    'Computer Keyboard': [60, 60, 60, 90, 90, 90],
    # ... more classes
}
```

### Detection Parameters

```python
CONFIDENCE_THRESHOLD = 0.75  # 75% minimum confidence
DETECTION_INTERVAL = 3.0     # Seconds between detections
CROP_PERCENTAGE = 0.7        # Center crop of frame
```

### Movement Speeds

```python
SPEED_FAST = 500      # Fast movements (ms)
SPEED_NORMAL = 1000   # Normal speed
SPEED_SLOW = 1500     # Careful movements
```

## Position Calibration Guide

1. **Start with HOME_POSITION:**

   - Run `python tests/test_positions.py --position home`
   - Adjust angles until robot is in a safe, neutral position

2. **Calibrate PICKUP_POSITION:**

   - Place an object at the pickup location
   - Run `python tests/test_positions.py --position pickup`
   - Adjust angles until gripper is directly above the object

3. **Calibrate PLACEMENT_POSITIONS:**

   - For each class, determine where objects should be placed
   - Test each position and adjust angles

4. **Fine-tune timing:**
   - If movements are too fast/slow, adjust SPEED values
   - If gripper doesn't close properly, adjust GRIPPER_CLOSED value

## Architecture

```
┌─────────────────┐
│     main.py     │ ← Entry point
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   Coordinator   │ ← Main control loop
└────────┬────────┘
         │
    ┌────┴────┐
    ▼         ▼
┌───────┐ ┌───────┐
│Vision │ │Robot  │ ← Hardware interfaces
└───────┘ └───────┘
```

### Module Responsibilities

- **Vision:** Camera capture, YOLO classification, visualization
- **Robot:** Arm movement, gripper control, pick/place sequences
- **Coordinator:** Orchestrates vision and robot, handles user input

## Troubleshooting

### Camera Issues

```bash
# Check if camera is detected
ls /dev/video*

# Test camera with OpenCV
python -c "import cv2; cap = cv2.VideoCapture(0); print('OK' if cap.isOpened() else 'FAIL')"
```

### Robot Issues

```bash
# Check serial connection
ls /dev/ttyAMA0 /dev/ttyUSB*

# Test in simulation mode first
python tests/test_positions.py --simulation
```

### Model Issues

```bash
# Verify model loads correctly
python -c "from ultralytics import YOLO; m = YOLO('best.pt'); print(m.names)"
```

### Performance Issues

- Close other applications
- Reduce camera resolution in `config/positions.py`
- Increase detection interval

## Safety Notes

⚠️ **Before running with hardware:**

1. Ensure robot arm has clear space to move
2. Keep hands away from moving parts
3. Test in simulation mode first
4. Start with slow speeds during calibration
5. Have emergency stop ready (Ctrl+C)

## License

This project is provided for educational purposes.

## Acknowledgments

- Yahboom for the Dofbot robot arm
- Ultralytics for YOLOv8
