"""
Coordinator Module for Yahboom Dofbot Pick-and-Place System

This module coordinates the vision system and robot controller
to perform automated pick-and-place operations.
"""

import cv2
import time
import logging
import threading
from typing import Optional, Dict, Any
from enum import Enum

# Import modules
from .vision import VisionSystem
from .robot_control import RobotController

# Import configuration
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from config.positions import (
    DETECTION_INTERVAL,
    SHOW_PREVIEW,
    VERBOSE_LOGGING,
    VALID_CLASSES,
    CONFIDENCE_THRESHOLD,
)

# Configure logging
log_level = logging.DEBUG if VERBOSE_LOGGING else logging.INFO
logging.basicConfig(
    level=log_level,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class SystemState(Enum):
    """System state enumeration."""
    IDLE = "idle"
    DETECTING = "detecting"
    PICKING = "picking"
    PLACING = "placing"
    ERROR = "error"


class PickAndPlaceCoordinator:
    """
    Coordinates vision and robot systems for automated pick-and-place.
    
    Main control loop:
    1. Display camera preview
    2. Periodically detect objects
    3. If valid detection, execute pick-and-place
    4. Return to monitoring
    
    Threading:
    - Main thread: Camera preview and user input
    - Detection thread: Periodic classification
    - Robot thread: Movement execution
    """
    
    def __init__(
        self,
        vision: Optional[VisionSystem] = None,
        robot: Optional[RobotController] = None,
        detection_interval: float = DETECTION_INTERVAL,
        show_preview: bool = SHOW_PREVIEW,
    ):
        """
        Initialize the coordinator.
        
        Args:
            vision: VisionSystem instance (created if None)
            robot: RobotController instance (created if None)
            detection_interval: Seconds between detection attempts
            show_preview: Whether to show camera preview window
        """
        self.vision = vision
        self.robot = robot
        self.detection_interval = detection_interval
        self.show_preview = show_preview
        
        self.state = SystemState.IDLE
        self.running = False
        self.last_detection_time = 0
        self.last_detection_result: Dict[str, Any] = {}
        
        # Threading
        self._detection_thread: Optional[threading.Thread] = None
        self._robot_thread: Optional[threading.Thread] = None
        self._detection_lock = threading.Lock()
        self._robot_lock = threading.Lock()
        self._robot_busy = False
        
        # Statistics
        self.stats = {
            'total_detections': 0,
            'valid_detections': 0,
            'successful_picks': 0,
            'failed_picks': 0,
            'objects_placed': {},
        }
        
        logger.info("PickAndPlaceCoordinator created")
    
    def initialize(self) -> bool:
        """
        Initialize vision and robot systems.
        
        Returns:
            True if successful, False otherwise
        """
        try:
            # Initialize vision system
            if self.vision is None:
                self.vision = VisionSystem()
            
            if not self.vision.is_initialized:
                logger.info("Initializing vision system...")
                if not self.vision.initialize():
                    logger.error("Failed to initialize vision system")
                    return False
            
            # Initialize robot controller
            if self.robot is None:
                self.robot = RobotController()
            
            if not self.robot.is_initialized:
                logger.info("Initializing robot controller...")
                if not self.robot.initialize():
                    logger.error("Failed to initialize robot controller")
                    return False
            
            logger.info("Coordinator initialized successfully")
            self._print_startup_info()
            
            return True
            
        except Exception as e:
            logger.error(f"Initialization error: {e}")
            return False
    
    def _print_startup_info(self) -> None:
        """Print startup information."""
        print("\n" + "=" * 60)
        print("Yahboom Dofbot Pick-and-Place System")
        print("=" * 60)
        print(f"  Model: best.pt (YOLOv8m-cls)")
        print(f"  Confidence threshold: {CONFIDENCE_THRESHOLD:.0%}")
        print(f"  Detection interval: {self.detection_interval}s")
        print(f"  Classes: {', '.join(VALID_CLASSES)}")
        print("=" * 60)
        print("Controls:")
        print("  Q - Quit")
        print("  SPACE - Force detection")
        print("  H - Move to home")
        print("  P - Test pick sequence")
        print("=" * 60 + "\n")
    
    def run(self) -> None:
        """
        Main control loop.
        
        Displays camera preview, detects objects periodically,
        and executes pick-and-place when valid detection occurs.
        """
        if not self.initialize():
            logger.error("Failed to initialize - cannot run")
            return
        
        self.running = True
        logger.info("Starting main control loop...")
        
        try:
            while self.running:
                # Update display
                self._update_display()
                
                # Check for periodic detection
                current_time = time.time()
                if (current_time - self.last_detection_time >= self.detection_interval
                    and not self._robot_busy):
                    self._trigger_detection()
                
                # Handle keyboard input
                key = cv2.waitKey(1) & 0xFF
                self._handle_key(key)
                
        except KeyboardInterrupt:
            logger.info("Keyboard interrupt - shutting down")
        
        finally:
            self.cleanup()
    
    def _update_display(self) -> None:
        """Update camera preview display."""
        if not self.show_preview or self.vision is None:
            return
        
        frame = self.vision.capture_frame()
        if frame is None:
            return
        
        # Add state overlay
        display = self._add_state_overlay(frame)
        
        # Show preview
        cv2.imshow("Dofbot Pick-and-Place", display)
    
    def _add_state_overlay(self, frame) -> Any:
        """Add state information overlay to frame."""
        if self.vision is None:
            return frame
        
        # Create result dict for visualization
        result = {
            'valid': self.last_detection_result.get('valid', False),
            'class_name': self.last_detection_result.get('class_name'),
            'confidence': self.last_detection_result.get('confidence', 0.0),
            'inference_time': self.last_detection_result.get('inference_time', 0.0),
        }
        
        display = self.vision.visualize(frame, result)
        
        # Add state text
        h, w = display.shape[:2]
        state_text = f"State: {self.state.value.upper()}"
        cv2.putText(
            display,
            state_text,
            (w - 150, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (0, 255, 255),
            1
        )
        
        # Add statistics
        stats_text = f"Picked: {self.stats['successful_picks']}"
        cv2.putText(
            display,
            stats_text,
            (w - 150, 55),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.4,
            (255, 255, 255),
            1
        )
        
        # Add next detection countdown
        if not self._robot_busy:
            time_to_next = max(0, self.detection_interval - (time.time() - self.last_detection_time))
            countdown_text = f"Next: {time_to_next:.1f}s"
            cv2.putText(
                display,
                countdown_text,
                (w - 150, 75),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.4,
                (200, 200, 200),
                1
            )
        
        return display
    
    def _trigger_detection(self) -> None:
        """Trigger object detection."""
        if self.vision is None or self._robot_busy:
            return
        
        self.state = SystemState.DETECTING
        self.last_detection_time = time.time()
        
        logger.info("Detecting object...")
        
        # Run detection
        result = self.vision.get_detection()
        self.last_detection_result = result
        self.stats['total_detections'] += 1
        
        # Log result
        if result['valid']:
            logger.info(f"Valid detection: {result['class_name']} ({result['confidence']:.1%})")
            self.stats['valid_detections'] += 1
            
            # Execute pick-and-place in separate thread
            self._execute_pick_and_place(result['class_name'])
        else:
            logger.debug(f"Invalid detection: {result['reason']}")
            self.state = SystemState.IDLE
    
    def _execute_pick_and_place(self, class_name: str) -> None:
        """
        Execute pick-and-place in a separate thread.
        
        Args:
            class_name: Detected object class
        """
        if self.robot is None or self._robot_busy:
            return
        
        def _robot_task():
            self._robot_busy = True
            
            try:
                self.state = SystemState.PICKING
                logger.info(f"Picking {class_name}...")
                
                success = self.robot.execute_pick_and_place(class_name)
                
                if success:
                    self.stats['successful_picks'] += 1
                    self.stats['objects_placed'][class_name] = \
                        self.stats['objects_placed'].get(class_name, 0) + 1
                    logger.info(f"Successfully placed {class_name}")
                else:
                    self.stats['failed_picks'] += 1
                    logger.warning(f"Failed to pick/place {class_name}")
                
            except Exception as e:
                logger.error(f"Robot task error: {e}")
                self.stats['failed_picks'] += 1
            
            finally:
                self._robot_busy = False
                self.state = SystemState.IDLE
        
        # Start robot task in separate thread
        self._robot_thread = threading.Thread(target=_robot_task)
        self._robot_thread.start()
    
    def _handle_key(self, key: int) -> None:
        """
        Handle keyboard input.
        
        Args:
            key: Key code from cv2.waitKey
        """
        if key == ord('q') or key == ord('Q'):
            logger.info("Quit requested")
            self.running = False
        
        elif key == ord(' '):  # Space - force detection
            if not self._robot_busy:
                logger.info("Manual detection triggered")
                self._trigger_detection()
        
        elif key == ord('h') or key == ord('H'):  # Home
            if not self._robot_busy and self.robot is not None:
                logger.info("Moving to home position")
                self._robot_busy = True
                self.robot.move_home()
                self._robot_busy = False
        
        elif key == ord('p') or key == ord('P'):  # Test pick
            if not self._robot_busy and self.robot is not None:
                logger.info("Testing pick sequence")
                self._robot_busy = True
                self.robot.pick_from_center()
                self.robot.move_home()
                self._robot_busy = False
    
    def process_detection(self, result: Dict[str, Any]) -> None:
        """
        Process a detection result.
        
        Args:
            result: Detection result dictionary
        """
        if not result.get('valid', False):
            return
        
        class_name = result.get('class_name')
        if class_name and class_name in VALID_CLASSES:
            self._execute_pick_and_place(class_name)
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        Get operation statistics.
        
        Returns:
            Statistics dictionary
        """
        return {
            **self.stats,
            'current_state': self.state.value,
            'robot_busy': self._robot_busy,
        }
    
    def cleanup(self) -> None:
        """Clean shutdown of all systems."""
        logger.info("Cleaning up coordinator...")
        
        self.running = False
        
        # Wait for robot thread
        if self._robot_thread is not None and self._robot_thread.is_alive():
            self._robot_thread.join(timeout=5.0)
        
        # Cleanup subsystems
        if self.vision is not None:
            self.vision.cleanup()
        
        if self.robot is not None:
            self.robot.cleanup()
        
        cv2.destroyAllWindows()
        
        # Print final statistics
        self._print_statistics()
        
        logger.info("Coordinator cleaned up")
    
    def _print_statistics(self) -> None:
        """Print final operation statistics."""
        print("\n" + "=" * 60)
        print("Session Statistics")
        print("=" * 60)
        print(f"  Total detections: {self.stats['total_detections']}")
        print(f"  Valid detections: {self.stats['valid_detections']}")
        print(f"  Successful picks: {self.stats['successful_picks']}")
        print(f"  Failed picks: {self.stats['failed_picks']}")
        
        if self.stats['objects_placed']:
            print("  Objects placed by class:")
            for class_name, count in self.stats['objects_placed'].items():
                print(f"    - {class_name}: {count}")
        
        print("=" * 60 + "\n")
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.cleanup()
        return False


# For testing this module independently
if __name__ == "__main__":
    print("Testing PickAndPlaceCoordinator...")
    
    coordinator = PickAndPlaceCoordinator()
    
    try:
        coordinator.run()
    except KeyboardInterrupt:
        print("\nInterrupted by user")
    finally:
        coordinator.cleanup()
    
    print("Test complete")
