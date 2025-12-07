"""
Vision System Module for Yahboom Dofbot Pick-and-Place System

This module handles camera capture and YOLO classification.
Optimized for Raspberry Pi 4 (CPU-only inference).
"""

import cv2
import gc
import time
import logging
import threading
from pathlib import Path
from typing import Optional, Dict, Any

import numpy as np

try:
    from ultralytics import YOLO
except ImportError:
    YOLO = None

# Import configuration
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
from config.positions import (
    CONFIDENCE_THRESHOLD,
    CROP_PERCENTAGE,
    CAMERA_INDEX,
    CAMERA_WIDTH,
    CAMERA_HEIGHT,
    CAMERA_FPS,
    MODEL_PATH,
    VALID_CLASSES,
    SHOW_CROP_REGION,
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class VisionSystem:
    """
    Handles camera capture and YOLO classification for object detection.
    
    Optimized for Raspberry Pi 4:
    - Low resolution (416x416) for faster inference
    - MJPEG compression to reduce CPU load
    - Frame skipping and memory cleanup
    - Threading support for smooth preview
    """
    
    def __init__(
        self,
        model_path: str = MODEL_PATH,
        camera_index: int = CAMERA_INDEX,
        confidence_threshold: float = CONFIDENCE_THRESHOLD,
        crop_percentage: float = CROP_PERCENTAGE,
    ):
        """
        Initialize the vision system.
        
        Args:
            model_path: Path to YOLO model file (best.pt)
            camera_index: USB camera index (usually 0)
            confidence_threshold: Minimum confidence for valid detection
            crop_percentage: Percentage of frame to use for classification
        """
        self.model_path = model_path
        self.camera_index = camera_index
        self.confidence_threshold = confidence_threshold
        self.crop_percentage = crop_percentage
        
        self.cap: Optional[cv2.VideoCapture] = None
        self.model: Optional[Any] = None
        self.is_initialized = False
        
        # Performance tracking
        self.last_inference_time = 0
        self.fps_counter = 0
        self.fps_start_time = time.time()
        self.current_fps = 0
        
        # Threading
        self._lock = threading.Lock()
        
        logger.info("VisionSystem created")
    
    def initialize(self) -> bool:
        """
        Initialize camera and load YOLO model.
        
        Returns:
            True if initialization successful, False otherwise
        """
        try:
            # Initialize camera
            logger.info(f"Initializing camera at index {self.camera_index}...")
            self.cap = cv2.VideoCapture(self.camera_index)
            
            if not self.cap.isOpened():
                logger.error("Failed to open camera")
                return False
            
            # Configure camera for RPi4 optimization
            self._configure_camera()
            
            # Warm up camera (capture and discard first 10 frames)
            logger.info("Warming up camera...")
            for _ in range(10):
                ret, _ = self.cap.read()
                if not ret:
                    logger.warning("Failed to read frame during warmup")
            
            # Load YOLO model
            logger.info(f"Loading YOLO model from {self.model_path}...")
            if YOLO is None:
                logger.error("ultralytics not installed. Run: pip install ultralytics")
                return False
            
            # Find model file
            model_file = self._find_model_file()
            if model_file is None:
                logger.error(f"Model file not found: {self.model_path}")
                return False
            
            self.model = YOLO(str(model_file))
            
            # Warm up model (run inference once)
            logger.info("Warming up YOLO model...")
            dummy_frame = np.zeros((416, 416, 3), dtype=np.uint8)
            _ = self.model(dummy_frame, verbose=False)
            
            self.is_initialized = True
            logger.info("VisionSystem initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize VisionSystem: {e}")
            return False
    
    def _configure_camera(self) -> None:
        """Configure camera settings optimized for RPi4."""
        if self.cap is None:
            return
        
        # Set resolution
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, CAMERA_WIDTH)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAMERA_HEIGHT)
        
        # Set FPS
        self.cap.set(cv2.CAP_PROP_FPS, CAMERA_FPS)
        
        # Minimize buffer for real-time performance
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
        # Disable autofocus and auto-exposure for consistency
        self.cap.set(cv2.CAP_PROP_AUTOFOCUS, 0)
        self.cap.set(cv2.CAP_PROP_AUTO_EXPOSURE, 0.25)
        
        # Use MJPEG compression to reduce CPU load
        fourcc = cv2.VideoWriter_fourcc('M', 'J', 'P', 'G')
        self.cap.set(cv2.CAP_PROP_FOURCC, fourcc)
        
        logger.info(f"Camera configured: {CAMERA_WIDTH}x{CAMERA_HEIGHT} @ {CAMERA_FPS}fps")
    
    def _find_model_file(self) -> Optional[Path]:
        """Find the YOLO model file."""
        # Check various possible locations
        possible_paths = [
            Path(self.model_path),
            Path(__file__).parent.parent / self.model_path,
            Path(__file__).parent.parent.parent / self.model_path,
            Path.cwd() / self.model_path,
        ]
        
        for path in possible_paths:
            if path.exists():
                logger.info(f"Found model at: {path}")
                return path
        
        return None
    
    def capture_frame(self) -> Optional[np.ndarray]:
        """
        Capture a single frame from the camera.
        
        Returns:
            Frame as numpy array, or None if capture failed
        """
        if self.cap is None or not self.cap.isOpened():
            logger.error("Camera not initialized")
            return None
        
        with self._lock:
            ret, frame = self.cap.read()
        
        if not ret or frame is None:
            logger.warning("Failed to capture frame")
            return None
        
        # Update FPS counter
        self._update_fps()
        
        return frame
    
    def crop_center(
        self,
        frame: np.ndarray,
        crop_percentage: Optional[float] = None
    ) -> np.ndarray:
        """
        Crop frame to center region.
        
        Args:
            frame: Input frame
            crop_percentage: Percentage of frame to keep (0.0-1.0)
                           If None, uses configured CROP_PERCENTAGE
        
        Returns:
            Cropped frame
        """
        if crop_percentage is None:
            crop_percentage = self.crop_percentage
        
        h, w = frame.shape[:2]
        crop_h = int(h * crop_percentage)
        crop_w = int(w * crop_percentage)
        
        start_y = (h - crop_h) // 2
        start_x = (w - crop_w) // 2
        
        cropped = frame[start_y:start_y + crop_h, start_x:start_x + crop_w]
        
        return cropped
    
    def classify_object(self, frame: np.ndarray) -> Dict[str, Any]:
        """
        Run YOLO classification on a frame.
        
        Args:
            frame: Input frame (should be cropped)
        
        Returns:
            Dictionary with:
                - success: bool
                - class_name: str or None
                - confidence: float
                - reason: str (explanation)
                - inference_time: float (seconds)
        """
        if self.model is None:
            return {
                'success': False,
                'class_name': None,
                'confidence': 0.0,
                'reason': 'Model not loaded',
                'inference_time': 0.0,
            }
        
        try:
            start_time = time.time()
            
            # Run inference
            results = self.model(frame, verbose=False)
            
            inference_time = time.time() - start_time
            self.last_inference_time = inference_time
            
            # Extract classification results
            if len(results) == 0 or results[0].probs is None:
                return {
                    'success': False,
                    'class_name': None,
                    'confidence': 0.0,
                    'reason': 'No classification results',
                    'inference_time': inference_time,
                }
            
            probs = results[0].probs
            top_class_idx = probs.top1
            confidence = float(probs.top1conf)
            class_name = results[0].names[top_class_idx]
            
            # Memory cleanup for RPi4
            gc.collect()
            
            return {
                'success': True,
                'class_name': class_name,
                'confidence': confidence,
                'reason': 'Classification successful',
                'inference_time': inference_time,
            }
            
        except Exception as e:
            logger.error(f"Classification error: {e}")
            return {
                'success': False,
                'class_name': None,
                'confidence': 0.0,
                'reason': f'Classification error: {str(e)}',
                'inference_time': 0.0,
            }
    
    def get_detection(self) -> Dict[str, Any]:
        """
        Main detection method: capture, crop, classify, and validate.
        
        Returns:
            Dictionary with:
                - valid: bool (True if confidence >= threshold)
                - class_name: str or None
                - confidence: float
                - reason: str
                - frame: original frame
                - cropped: cropped frame
                - inference_time: float
        """
        # Capture frame
        frame = self.capture_frame()
        if frame is None:
            return {
                'valid': False,
                'class_name': None,
                'confidence': 0.0,
                'reason': 'Failed to capture frame',
                'frame': None,
                'cropped': None,
                'inference_time': 0.0,
            }
        
        # Crop to center region
        cropped = self.crop_center(frame)
        
        # Resize for YOLO if needed
        if cropped.shape[0] != 416 or cropped.shape[1] != 416:
            cropped_resized = cv2.resize(cropped, (416, 416))
        else:
            cropped_resized = cropped
        
        # Run classification
        result = self.classify_object(cropped_resized)
        
        # Validate against threshold
        valid = (
            result['success'] and
            result['confidence'] >= self.confidence_threshold and
            result['class_name'] in VALID_CLASSES
        )
        
        # Determine reason
        if not result['success']:
            reason = result['reason']
        elif result['confidence'] < self.confidence_threshold:
            reason = f"Confidence {result['confidence']:.1%} below threshold {self.confidence_threshold:.0%}"
        elif result['class_name'] not in VALID_CLASSES:
            reason = f"Unknown class: {result['class_name']}"
        else:
            reason = f"Valid detection: {result['class_name']} ({result['confidence']:.1%})"
        
        return {
            'valid': valid,
            'class_name': result['class_name'] if valid else None,
            'confidence': result['confidence'],
            'reason': reason,
            'frame': frame,
            'cropped': cropped,
            'inference_time': result['inference_time'],
        }
    
    def visualize(
        self,
        frame: np.ndarray,
        result: Dict[str, Any],
        show_crop_region: bool = SHOW_CROP_REGION
    ) -> np.ndarray:
        """
        Draw visualization overlay on frame.
        
        Args:
            frame: Input frame
            result: Detection result dictionary
            show_crop_region: Whether to draw crop region rectangle
        
        Returns:
            Frame with overlay
        """
        if frame is None:
            return np.zeros((416, 416, 3), dtype=np.uint8)
        
        display = frame.copy()
        h, w = display.shape[:2]
        
        # Draw crop region
        if show_crop_region:
            crop_h = int(h * self.crop_percentage)
            crop_w = int(w * self.crop_percentage)
            start_y = (h - crop_h) // 2
            start_x = (w - crop_w) // 2
            
            color = (0, 255, 0) if result.get('valid', False) else (0, 0, 255)
            cv2.rectangle(
                display,
                (start_x, start_y),
                (start_x + crop_w, start_y + crop_h),
                color,
                2
            )
        
        # Status color
        valid = result.get('valid', False)
        status_color = (0, 255, 0) if valid else (0, 0, 255)
        
        # Draw status box
        cv2.rectangle(display, (5, 5), (w - 5, 100), (0, 0, 0), -1)
        cv2.rectangle(display, (5, 5), (w - 5, 100), status_color, 2)
        
        # Status text
        status_text = "VALID" if valid else "INVALID"
        cv2.putText(
            display,
            status_text,
            (15, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            status_color,
            2
        )
        
        # Class name and confidence
        class_name = result.get('class_name', 'None')
        confidence = result.get('confidence', 0.0)
        
        cv2.putText(
            display,
            f"Class: {class_name}",
            (15, 55),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (255, 255, 255),
            1
        )
        
        cv2.putText(
            display,
            f"Conf: {confidence:.1%} (thresh: {self.confidence_threshold:.0%})",
            (15, 75),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.4,
            (255, 255, 255),
            1
        )
        
        # FPS
        cv2.putText(
            display,
            f"FPS: {self.current_fps:.1f}",
            (15, 95),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.4,
            (255, 255, 0),
            1
        )
        
        # Inference time
        inference_time = result.get('inference_time', 0.0)
        cv2.putText(
            display,
            f"Inference: {inference_time*1000:.0f}ms",
            (w - 130, 95),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.4,
            (255, 255, 0),
            1
        )
        
        return display
    
    def _update_fps(self) -> None:
        """Update FPS counter."""
        self.fps_counter += 1
        elapsed = time.time() - self.fps_start_time
        
        if elapsed >= 1.0:
            self.current_fps = self.fps_counter / elapsed
            self.fps_counter = 0
            self.fps_start_time = time.time()
    
    def cleanup(self) -> None:
        """Release camera resources."""
        logger.info("Cleaning up VisionSystem...")
        
        if self.cap is not None:
            self.cap.release()
            self.cap = None
        
        cv2.destroyAllWindows()
        
        self.is_initialized = False
        logger.info("VisionSystem cleaned up")
    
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
    print("Testing VisionSystem...")
    
    with VisionSystem() as vision:
        if not vision.is_initialized:
            print("Failed to initialize vision system")
            exit(1)
        
        print("Press 'Q' to quit, 'SPACE' to trigger detection")
        
        while True:
            # Capture and display
            frame = vision.capture_frame()
            if frame is not None:
                result = {
                    'valid': False,
                    'class_name': None,
                    'confidence': 0.0,
                }
                
                display = vision.visualize(frame, result)
                cv2.imshow("Vision Test", display)
            
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord(' '):
                print("\nRunning detection...")
                result = vision.get_detection()
                print(f"  Valid: {result['valid']}")
                print(f"  Class: {result['class_name']}")
                print(f"  Confidence: {result['confidence']:.1%}")
                print(f"  Reason: {result['reason']}")
                print(f"  Inference time: {result['inference_time']*1000:.0f}ms")
    
    print("Test complete")
