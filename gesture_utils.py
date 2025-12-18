"""
gesture_utils.py
Utility functions for gesture detection and hand analysis - Cursor Mode Only
"""

import math

class GestureUtils: 
    @staticmethod
    def calculate_distance(point1, point2):
        return math.sqrt((point1[0] - point2[0])**2 + (point1[1] - point2[1])**2)
    
    @staticmethod
    def detect_hand_side(landmarks):
        thumb_tip = landmarks[4]
        thumb_mcp = landmarks[2]
        index_mcp = landmarks[5]
        middle_mcp = landmarks[9]
        ring_mcp = landmarks[13]
        pinky_mcp = landmarks[17]
        
        thumb_distance_from_mcp = abs(thumb_tip.x - thumb_mcp.x)
        
        if thumb_distance_from_mcp > 0.05:
            if thumb_tip.x < thumb_mcp.x:
                return "right"
            else:
                return "left"

        finger_positions = [index_mcp.x, middle_mcp.x, ring_mcp.x, pinky_mcp.x]
        left_to_right_trend = sum(1 if finger_positions[i] < finger_positions[i + 1] else -1 
                                 for i in range(len(finger_positions) - 1))
        
        return "right" if left_to_right_trend > 0 else "left"