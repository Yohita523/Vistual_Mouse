"""
cursor_mode.py
Cursor control mode for the Hand Gesture Controller
"""

import cv2
import time
import numpy as np
from pynput.mouse import Controller, Button
from gesture_utils import GestureUtils
from gesture_modes import GestureConfig

def _draw_control_box(frame):
    from gesture_modes import GestureConfig as GC
    if not getattr(GC, "CONTROL_BOX_ENABLED", True):
        return
    if not getattr(GC, "DRAW_CONTROL_BOX", True):
        return

    l, t, r, b = getattr(GC, "CONTROL_BOX", (0.20, 0.20, 0.80, 0.80))
    h, w = frame.shape[:2]
    x1, y1 = int(l * w), int(t * h)
    x2, y2 = int(r * w), int(b * h)
 
    if getattr(GC, "CONTROL_BOX_SHADE_OUTSIDE", False):
        overlay = frame.copy()
        
        cv2.rectangle(overlay, (0, 0),     (w, y1), (0, 0, 0), -1)
        cv2.rectangle(overlay, (0, y2),    (w, h),  (0, 0, 0), -1)
        cv2.rectangle(overlay, (0, y1),    (x1, y2),(0, 0, 0), -1)
        cv2.rectangle(overlay, (x2, y1),   (w, y2), (0, 0, 0), -1)
        cv2.addWeighted(overlay, 0.30, frame, 0.70, 0, dst=frame)

    color = getattr(GC, "CONTROL_BOX_COLOR", (0, 180, 255))
    thick = getattr(GC, "CONTROL_BOX_THICKNESS", 2)
    cv2.rectangle(frame, (x1, y1), (x2, y2), color, thick)
    cv2.putText(frame, "CONTROL BOX", (x1+6, y1-8),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)


def _dbg(frame, text, org, color=(255, 255, 255), scale=0.8, thickness=2):
    if getattr(GestureConfig, "DEBUG_UI", False):
        cv2.putText(frame, text, org, cv2.FONT_HERSHEY_SIMPLEX, scale, color, thickness)

class CursorMode:
    """Handles cursor movement, clicking, dragging, scrolling, and pause/resume"""

    def __init__(self, screen_width, screen_height, controller=None):
        self.screen_width = screen_width
        self.screen_height = screen_height
        # Reference back to GestureController for global pause flag
        self.controller = controller

        # Movement sensitivity gain
        self.gain = getattr(GestureConfig, "MOVEMENT_GAIN", 1.6)

        # Cursor fixed offset (เบามาก ไม่เพิ่มภาระ)
        self.x_offset = getattr(GestureConfig, "CURSOR_X_OFFSET_PX", 0)
        self.y_offset = getattr(GestureConfig, "CURSOR_Y_OFFSET_PX", -50)

        # Deadzone เพื่อลด jitter โดยไม่เพิ่มหน่วง
        self.deadzone = getattr(GestureConfig, "CURSOR_DEADZONE_PX", 2)

        # For smoothing
        self.prev_point = None

        # Click and drag functionality
        self.click_threshold     = getattr(GestureConfig, "CLICK_THRESHOLD", 22)
        self.pinch_start_time    = 0.0
        self.is_pinching         = False
        self.is_dragging         = False
        self.drag_threshold_time = getattr(GestureConfig, "DRAG_THRESHOLD_TIME", 0.25)
        self.drag_start_pos      = None
        self.click_cooldown      = getattr(GestureConfig, "CLICK_COOLDOWN", 8)
        # Gesture thresholds (touch distance)
        self.scroll_threshold = getattr(GestureConfig, "TOUCH_THRESHOLD", 28)

        # Edge-trigger flags
        self.middle_active = False  # thumb+middle -> right click
        self.ring_active   = False  # thumb+ring   -> scroll up
        self.pinky_active  = False  # thumb+pinky  -> scroll down

        # Mouse controller
        self.mouse = Controller()

        print("Cursor Mode initialized")

    def process(self, landmarks, frame):
        """Process right hand landmarks for cursor, scroll, and pause/resume"""
        frame_h, frame_w = frame.shape[:2]
        _draw_control_box(frame)

        thumb      = landmarks[4]
        index_tip  = landmarks[8]
        middle_tip = landmarks[12]
        ring_tip   = landmarks[16]
        pinky_tip  = landmarks[20]

        th_x, th_y     = thumb.x * frame_w, thumb.y * frame_h
        mid_x, mid_y   = middle_tip.x * frame_w, middle_tip.y * frame_h
        ring_x, ring_y = ring_tip.x * frame_w,  ring_tip.y * frame_h
        pink_x, pink_y = pinky_tip.x * frame_w, pinky_tip.y * frame_h

        dist_tm = GestureUtils.calculate_distance((th_x, th_y), (mid_x, mid_y))
        dist_tr = GestureUtils.calculate_distance((th_x, th_y), (ring_x, ring_y))
        dist_tp = GestureUtils.calculate_distance((th_x, th_y), (pink_x, pink_y))

        # Global pause (handled by LEFT hand)
        if self.controller and getattr(self.controller, 'global_paused', False):
            return

        # Right Click (thumb + middle)
        if dist_tm < self.scroll_threshold:
            if not self.middle_active:
                self.mouse.click(Button.right, 1)
                _dbg(frame, "RIGHT CLICK", (50, 150), (255, 255, 0))
            self.middle_active = True
        else:
            self.middle_active = False

        # Scroll Up (thumb + ring)
        if dist_tr < self.scroll_threshold:
            if not self.ring_active:
                self.mouse.scroll(0, 5)
                _dbg(frame, "SCROLL UP", (50, 150), (0, 255, 255))
            self.ring_active = True
        else:
            self.ring_active = False

        # Scroll Down (thumb + pinky)
        if dist_tp < self.scroll_threshold:
            if not self.pinky_active:
                self.mouse.scroll(0, -5)
                _dbg(frame, "SCROLL DOWN", (50, 180), (255, 255, 0))
            self.pinky_active = True
        else:
            self.pinky_active = False

        # Cursor Move & Click/Drag
        palm_ids = [0, 5, 9, 13, 17]
        palm_x = sum(landmarks[i].x for i in palm_ids) / len(palm_ids)
        palm_y = sum(landmarks[i].y for i in palm_ids) / len(palm_ids)

        if getattr(GestureConfig, "CONTROL_BOX_ENABLED", True):
            l, t, r, b = getattr(GestureConfig, "CONTROL_BOX", (0.20, 0.20, 0.80, 0.80))
            l, t = max(0.0, min(1.0, l)), max(0.0, min(1.0, t))
            r, b = max(0.0, min(1.0, r)), max(0.0, min(1.0, b))
            eps = 1e-6

            u = (palm_x - l) / max(eps, (r - l))
            v = (palm_y - t) / max(eps, (b - t))
            u = 0.0 if u < 0.0 else (1.0 if u > 1.0 else u)
            v = 0.0 if v < 0.0 else (1.0 if v > 1.0 else v)

            scaled_x = u * self.screen_width
            scaled_y = v * self.screen_height

            if getattr(GestureConfig, "DEBUG_UI", False):
                fh, fw = frame.shape[:2]
                x1, y1 = int(l * fw), int(t * fh)
                x2, y2 = int(r * fw), int(b * fh)
                cv2.rectangle(frame, (x1, y1), (x2, y2), (255, 100, 0), 1)
        else:
            raw_x = palm_x * self.screen_width
            raw_y = palm_y * self.screen_height
            center_x = self.screen_width / 2
            center_y = self.screen_height / 2
            scaled_x = (raw_x - center_x) * self.gain + center_x
            scaled_y = (raw_y - center_y) * self.gain + center_y

        scaled_x += self.x_offset
        scaled_y += self.y_offset

        current_point = np.array([scaled_x, scaled_y], dtype=float)

        if self.prev_point is None:
            self.prev_point = current_point

        speed = np.linalg.norm(current_point - self.prev_point)

        dynamic_factor = max(0.3, min(0.7, 1 - speed / 80.0))
        smoothed_point = self.prev_point * dynamic_factor + current_point * (1 - dynamic_factor)

        x, y = int(smoothed_point[0]), int(smoothed_point[1])

        distance = GestureUtils.calculate_distance(
            (index_tip.x * frame_w, index_tip.y * frame_h),
            (thumb.x * frame_w, thumb.y * frame_h)
        )

        self._handle_pinch_gesture(distance, x, y, frame)

        if not self.is_dragging:
            if self.prev_point is None or np.linalg.norm(smoothed_point - self.prev_point) > self.deadzone:
                self.mouse.position = (x, y)

        self.prev_point = smoothed_point

        if self.click_cooldown > 0:
            self.click_cooldown -= 1

    def _handle_pinch_gesture(self, distance, x, y, frame):
        """Handle pinch gesture for clicking and dragging"""
        current_time = time.time()

        if distance < self.click_threshold:
            if not self.is_pinching:
                
                self.is_pinching = True
                self.pinch_start_time = current_time
                self.drag_start_pos = (x, y)
                _dbg(frame, "PINCHING...", (50, 100), (255, 255, 0), 0.7)
            else:
                pinch_duration = current_time - self.pinch_start_time
                if pinch_duration >= self.drag_threshold_time and not self.is_dragging:
                    
                    self.is_dragging = True
                    self.mouse.press(Button.left)
                    _dbg(frame, "DRAG ACTIVE", (50, 100), (0, 255, 0), 0.8)
                elif self.is_dragging:
                    
                    self.mouse.position = (x, y)
                    _dbg(frame, "DRAGGING...", (50, 100), (0, 255, 0), 0.8)
        else:
            if self.is_dragging:
                self.mouse.release(Button.left)
                _dbg(frame, "DRAG RELEASED", (50, 100), (255, 0, 0), 0.8)
                self.is_dragging = False
            elif self.is_pinching and not self.is_dragging:
                if self.click_cooldown <= 0 and self.drag_start_pos:
                    self.mouse.click(Button.left, 1)
                    self.click_cooldown = getattr(GestureConfig, "CLICK_COOLDOWN", 8)
                    _dbg(frame, "CLICK!", (50, 100), (0, 255, 0), 1.0)

            self.is_pinching = False
            self.pinch_start_time = 0.0
            self.drag_start_pos = None
