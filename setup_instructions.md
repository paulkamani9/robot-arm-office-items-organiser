# Setup Instructions for Raspberry Pi 4

This guide walks you through setting up the Yahboom Dofbot Pick-and-Place System on a Raspberry Pi 4.

## Prerequisites

- Raspberry Pi 4 (4GB or 8GB recommended)
- Yahboom Dofbot robot arm connected and powered
- USB webcam connected
- Monitor connected via HDMI
- Keyboard and mouse
- Internet connection (for initial setup)

## Step 1: Update System

Open a terminal and run:

```bash
sudo apt update && sudo apt upgrade -y
```

## Step 2: Install Python 3.9+

Raspberry Pi OS should have Python 3.9+ pre-installed. Verify:

```bash
python3 --version
```

If you need to install Python 3.9+:

```bash
sudo apt install python3.9 python3.9-venv python3.9-pip -y
```

## Step 3: Create Project Directory

```bash
mkdir -p ~/dofbot_project
cd ~/dofbot_project
```

## Step 4: Create Virtual Environment

```bash
python3 -m venv venv
source venv/bin/activate
```

Your prompt should now show `(venv)` at the beginning.

## Step 5: Install Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

**Note:** Installing OpenCV and Ultralytics on RPi4 may take 10-30 minutes.

### Troubleshooting Package Installation

If you encounter issues with OpenCV:

```bash
sudo apt install libatlas-base-dev libjasper-dev libqt4-test -y
pip install opencv-python-headless
```

If you encounter issues with ultralytics:

```bash
pip install --no-cache-dir ultralytics
```

## Step 6: Install Arm_Lib

Arm_Lib is Yahboom's proprietary library. It should be pre-installed on the Dofbot's SD card.

If not installed, copy from Yahboom's provided resources:

```bash
# Usually located at:
cp -r /path/to/yahboom/Arm_Lib ~/dofbot_project/
```

Or install via pip if Yahboom provides a package:

```bash
pip install Arm_Lib
```

## Step 7: Place YOLO Model

Copy your trained model file (`best.pt`) to the project directory:

```bash
cp /path/to/your/best.pt ~/dofbot_project/
```

Verify the model exists:

```bash
ls -la ~/dofbot_project/best.pt
```

## Step 8: Configure Camera

Check that the USB camera is detected:

```bash
ls /dev/video*
```

You should see `/dev/video0` or similar.

Test the camera:

```bash
# Quick test with Python
python3 -c "import cv2; cap = cv2.VideoCapture(0); print('Camera OK' if cap.isOpened() else 'Camera FAIL')"
```

## Step 9: Test Components

### Test Camera and Classification

```bash
cd ~/dofbot_project
source venv/bin/activate
python tests/test_camera.py
```

Controls:

- `SPACE` - Run classification
- `Q` - Quit

### Test Robot Positions (Simulation)

```bash
python tests/test_positions.py --simulation --interactive
```

### Test Robot Positions (Hardware)

⚠️ **WARNING:** Make sure the robot has clear space to move!

```bash
python tests/test_positions.py --interactive
```

### Test Pick-and-Place Sequence (Simulation)

```bash
python tests/test_sequence.py --simulation
```

## Step 10: Calibrate Positions

The robot positions need to be calibrated for your setup:

1. Edit `config/positions.py`
2. Adjust the joint angles for each position
3. Test each position using `test_positions.py`
4. Repeat until all positions are correct

### Calibration Tips

- Start with HOME_POSITION - this is the robot's resting position
- Test PICKUP_POSITION - where the robot grabs objects
- Test each PLACEMENT_POSITION - where objects are placed
- Use small adjustments (5-10 degrees at a time)
- Record angles that work well

## Step 11: Run the System

Once calibration is complete:

```bash
cd ~/dofbot_project
source venv/bin/activate
python main.py
```

### Command Line Options

```bash
# Run with debug logging
python main.py --debug

# Run without camera preview
python main.py --no-preview

# Run robot in simulation mode
python main.py --simulation

# Change detection interval
python main.py --interval 5
```

## Step 12: Auto-Start on Boot (Optional)

To start the system automatically on boot:

1. Create a systemd service:

```bash
sudo nano /etc/systemd/system/dofbot.service
```

2. Add the following content:

```ini
[Unit]
Description=Dofbot Pick-and-Place System
After=network.target

[Service]
Type=simple
User=pi
WorkingDirectory=/home/pi/dofbot_project
Environment=DISPLAY=:0
ExecStart=/home/pi/dofbot_project/venv/bin/python main.py
Restart=on-failure
RestartSec=10

[Install]
WantedBy=multi-user.target
```

3. Enable the service:

```bash
sudo systemctl enable dofbot.service
sudo systemctl start dofbot.service
```

## Troubleshooting

### Camera Not Detected

```bash
# Check USB devices
lsusb

# Check video devices
ls -la /dev/video*

# Try different camera index
python -c "import cv2; cap = cv2.VideoCapture(1); print(cap.isOpened())"
```

### Robot Not Moving

1. Check power to the robot arm
2. Verify serial connection:
   ```bash
   ls /dev/ttyAMA0
   ls /dev/ttyUSB*
   ```
3. Check permissions:
   ```bash
   sudo usermod -a -G dialout $USER
   # Log out and back in
   ```

### YOLO Model Not Loading

1. Verify model file exists and is not corrupted
2. Check model file size (should be ~50-100MB for YOLOv8m-cls)
3. Try loading model directly:
   ```python
   from ultralytics import YOLO
   model = YOLO('best.pt')
   print(model.names)
   ```

### Low FPS / Slow Performance

1. Close other applications
2. Reduce camera resolution in `config/positions.py`
3. Increase detection interval
4. Use `opencv-python-headless` instead of `opencv-python`

### Import Errors

1. Make sure virtual environment is activated
2. Verify all packages are installed:
   ```bash
   pip list | grep -E "ultralytics|opencv|numpy"
   ```
3. Re-install requirements:
   ```bash
   pip install -r requirements.txt --force-reinstall
   ```

## Support

For issues with:

- **Robot hardware:** Contact Yahboom support
- **YOLO model:** Refer to Ultralytics documentation
- **This software:** Check the project's issue tracker

## Version Information

- Python: 3.9+
- OpenCV: 4.8.0+
- Ultralytics: 8.0.0+
- Arm_Lib: (Yahboom version)
