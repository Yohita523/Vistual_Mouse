"""
gesture_modes.py
Gesture modes and configurations for the Hand Gesture Controller
"""

from enum import Enum

class GestureMode(Enum):
    CURSOR = "cursor"

class GestureConfig:
    """Configuration constants for gesture detection"""
    
    # General thresholds
    TOUCH_THRESHOLD = 15
    CLICK_THRESHOLD = 20
    GESTURE_THRESHOLD = 40

    # Smoothing and timing
    SMOOTHING_FACTOR = 0.7
    DRAG_THRESHOLD_TIME = 1.0
    
    # Cooldown periods
    CLICK_COOLDOWN = 10
    
    # Camera settings
    CAMERA_WIDTH = 500
    CAMERA_HEIGHT = 150
    
    # MediaPipe settings
    MIN_DETECTION_CONFIDENCE = 0.7
    MIN_TRACKING_CONFIDENCE = 0.5
    MAX_NUM_HANDS = 2

    # Sensitivity
    MOVEMENT_GAIN = 1.5

    CURSOR_X_OFFSET_PX = 0
    CURSOR_Y_OFFSET_PX = 0 

    DEBUG_UI = False  
    FPS_LOG_INTERVAL = 1.0  

    # Cursor control box
    CONTROL_BOX_ENABLED = True
    CONTROL_BOX = (0.40, 0.40, 0.80, 0.80) 
    DRAW_CONTROL_BOX = False             
    CONTROL_BOX_COLOR = (0, 180, 255)  
    CONTROL_BOX_THICKNESS = 5    
    #CONTROL_BOX_SHADE_OUTSIDE = False
