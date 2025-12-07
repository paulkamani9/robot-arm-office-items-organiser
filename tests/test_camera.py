#!/usr/bin/env python3
"""
Test Camera and Classification

This script tests the camera and YOLO classification independently
without any robot movement.

Usage:
    python test_camera.py
    
Controls:
    Q - Quit
    SPACE - Run classification on current frame
    C - Toggle crop region display
    S - Save current frame
"""

import cv2
import sys
import time
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from modules.vision import VisionSystem
from config.positions import (
    CONFIDENCE_THRESHOLD,
    CROP_PERCENTAGE,
    VALID_CLASSES,
)


def main():
    """Main test function."""
    print("\n" + "=" * 60)
    print("Camera and Classification Test")
    print("=" * 60)
    print(f"Confidence threshold: {CONFIDENCE_THRESHOLD:.0%}")
    print(f"Crop percentage: {CROP_PERCENTAGE:.0%}")
    print(f"Valid classes: {', '.join(VALID_CLASSES)}")
    print("=" * 60)
    print("\nControls:")
    print("  Q - Quit")
    print("  SPACE - Run classification")
    print("  C - Toggle crop region display")
    print("  S - Save current frame")
    print("=" * 60 + "\n")
    
    # Initialize vision system
    vision = VisionSystem()
    
    if not vision.initialize():
        print("ERROR: Failed to initialize vision system")
        print("Make sure camera is connected and YOLO model is available")
        return
    
    print("Vision system initialized. Starting preview...")
    
    show_crop = True
    last_result = {
        'valid': False,
        'class_name': None,
        'confidence': 0.0,
        'inference_time': 0.0,
    }
    frame_count = 0
    save_count = 0
    
    try:
        while True:
            # Capture frame
            frame = vision.capture_frame()
            if frame is None:
                print("Failed to capture frame")
                time.sleep(0.1)
                continue
            
            frame_count += 1
            
            # Create display with visualization
            display = vision.visualize(frame, last_result, show_crop_region=show_crop)
            
            # Show cropped region in separate window (optional)
            if show_crop:
                cropped = vision.crop_center(frame)
                cv2.imshow("Cropped Region", cropped)
            
            # Show main display
            cv2.imshow("Camera Test", display)
            
            # Handle keyboard input
            key = cv2.waitKey(1) & 0xFF
            
            if key == ord('q') or key == ord('Q'):
                print("\nQuitting...")
                break
            
            elif key == ord(' '):  # Space - run classification
                print("\nRunning classification...")
                result = vision.get_detection()
                last_result = result
                
                print(f"  Valid: {result['valid']}")
                print(f"  Class: {result['class_name']}")
                print(f"  Confidence: {result['confidence']:.1%}")
                print(f"  Reason: {result['reason']}")
                print(f"  Inference time: {result['inference_time']*1000:.0f}ms")
            
            elif key == ord('c') or key == ord('C'):  # Toggle crop display
                show_crop = not show_crop
                print(f"Crop region display: {'ON' if show_crop else 'OFF'}")
                if not show_crop:
                    cv2.destroyWindow("Cropped Region")
            
            elif key == ord('s') or key == ord('S'):  # Save frame
                save_count += 1
                filename = f"capture_{save_count:03d}.jpg"
                cv2.imwrite(filename, frame)
                print(f"Saved: {filename}")
                
                # Also save cropped
                cropped = vision.crop_center(frame)
                cropped_filename = f"capture_{save_count:03d}_cropped.jpg"
                cv2.imwrite(cropped_filename, cropped)
                print(f"Saved: {cropped_filename}")
    
    except KeyboardInterrupt:
        print("\nInterrupted by user")
    
    finally:
        vision.cleanup()
        cv2.destroyAllWindows()
        print(f"\nTotal frames captured: {frame_count}")
        print("Test complete")


if __name__ == "__main__":
    main()
