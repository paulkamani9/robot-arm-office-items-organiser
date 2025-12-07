#!/usr/bin/env python3
"""
Yahboom Dofbot Vision-Based Pick-and-Place System

Main application entry point.

Usage:
    python main.py
    python main.py --debug
    python main.py --no-preview
    python main.py --simulation

Options:
    --debug         Enable debug logging
    --no-preview    Disable camera preview window
    --simulation    Run robot in simulation mode
    --interval N    Detection interval in seconds (default: 3)
"""

import argparse
import logging
import signal
import sys
from pathlib import Path

# Add project root to path for imports
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from modules.coordinator import PickAndPlaceCoordinator
from modules.vision import VisionSystem
from modules.robot_control import RobotController
from config.positions import (
    DETECTION_INTERVAL,
    SHOW_PREVIEW,
    CONFIDENCE_THRESHOLD,
    VALID_CLASSES,
    MODEL_PATH,
)


def setup_logging(debug: bool = False):
    """Configure logging."""
    level = logging.DEBUG if debug else logging.INFO
    
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout),
        ]
    )
    
    # Reduce noise from some libraries
    logging.getLogger('ultralytics').setLevel(logging.WARNING)
    logging.getLogger('PIL').setLevel(logging.WARNING)


def print_banner():
    """Print startup banner."""
    banner = """
    ╔══════════════════════════════════════════════════════════════╗
    ║                                                              ║
    ║   Yahboom Dofbot Vision-Based Pick-and-Place System          ║
    ║                                                              ║
    ╚══════════════════════════════════════════════════════════════╝
    """
    print(banner)


def print_config(args):
    """Print configuration summary."""
    print("\n" + "=" * 60)
    print("Configuration")
    print("=" * 60)
    print(f"  Model:              {MODEL_PATH}")
    print(f"  Confidence:         {CONFIDENCE_THRESHOLD:.0%}")
    print(f"  Detection interval: {args.interval}s")
    print(f"  Preview:            {'Enabled' if args.preview else 'Disabled'}")
    print(f"  Robot mode:         {'Simulation' if args.simulation else 'Hardware'}")
    print(f"  Debug:              {'Enabled' if args.debug else 'Disabled'}")
    print("\n  Valid classes:")
    for cls in VALID_CLASSES:
        print(f"    • {cls}")
    print("=" * 60 + "\n")


def main():
    """Main application entry point."""
    parser = argparse.ArgumentParser(
        description="Yahboom Dofbot Vision-Based Pick-and-Place System"
    )
    parser.add_argument(
        '--debug',
        action='store_true',
        help='Enable debug logging'
    )
    parser.add_argument(
        '--no-preview',
        action='store_true',
        dest='no_preview',
        help='Disable camera preview window'
    )
    parser.add_argument(
        '--simulation',
        action='store_true',
        help='Run robot in simulation mode'
    )
    parser.add_argument(
        '--interval',
        type=float,
        default=DETECTION_INTERVAL,
        help=f'Detection interval in seconds (default: {DETECTION_INTERVAL})'
    )
    
    args = parser.parse_args()
    args.preview = not args.no_preview
    
    # Setup logging
    setup_logging(args.debug)
    logger = logging.getLogger(__name__)
    
    # Print startup information
    print_banner()
    print_config(args)
    
    # Initialize components
    logger.info("Initializing system...")
    
    try:
        # Create vision system
        vision = VisionSystem()
        
        # Create robot controller
        robot = RobotController(simulation_mode=args.simulation)
        
        # Create coordinator
        coordinator = PickAndPlaceCoordinator(
            vision=vision,
            robot=robot,
            detection_interval=args.interval,
            show_preview=args.preview,
        )
        
        # Setup signal handler for graceful shutdown
        def signal_handler(sig, frame):
            logger.info("Shutdown signal received")
            coordinator.running = False
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        
        # Run main loop
        logger.info("Starting main control loop...")
        coordinator.run()
        
    except KeyboardInterrupt:
        logger.info("Interrupted by user")
    
    except Exception as e:
        logger.error(f"Error: {e}")
        if args.debug:
            import traceback
            traceback.print_exc()
        sys.exit(1)
    
    finally:
        logger.info("Shutdown complete")


if __name__ == "__main__":
    main()
