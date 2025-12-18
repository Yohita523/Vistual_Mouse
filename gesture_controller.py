"""
gesture_controller.py
Core Gesture Controller - Hand Detection and Cursor & Left-Hand Commands
"""

import cv2
import mediapipe as mp
import pyautogui
import keyboard
import time
import win32clipboard
import io

from PIL import ImageGrab
from gesture_modes import GestureConfig
from gesture_utils import GestureUtils
from cursor_mode import CursorMode


def _get_debug_flag():
    return getattr(GestureConfig, "DEBUG_UI", False)


def _get_fps_interval():
    return getattr(GestureConfig, "FPS_LOG_INTERVAL", 1.0)


def _dbg(frame, text, org, color=(255, 255, 255), scale=0.8, thickness=2):
    if _get_debug_flag():
        cv2.putText(frame, text, org, cv2.FONT_HERSHEY_SIMPLEX, scale, color, thickness)


def capture_to_clipboard():
    """Screenshot -> Clipboard"""
    try:
        img = ImageGrab.grab()

        output = io.BytesIO()
        img.convert("RGB").save(output, "BMP")
        data = output.getvalue()[14:]
        output.close()

        win32clipboard.OpenClipboard()
        win32clipboard.EmptyClipboard()
        win32clipboard.SetClipboardData(win32clipboard.CF_DIB, data)
        win32clipboard.CloseClipboard()

        print("📋 Screenshot copied to Clipboard")
    except Exception as e:
        print("❌ capture_to_clipboard failed:", e)


class GestureController:
    """Core controller class for hand gesture recognition and mode management"""

    def __init__(self, camera_index=0):
        self.cap = cv2.VideoCapture(camera_index, cv2.CAP_DSHOW)
        if not self.cap.isOpened():
            raise RuntimeError(f"Could not open camera {camera_index}")

        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, getattr(GestureConfig, "CAMERA_WIDTH", 320))
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, getattr(GestureConfig, "CAMERA_HEIGHT", 240))
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

        try:
            fourcc = cv2.VideoWriter_fourcc(*'MJPG')
            self.cap.set(cv2.CAP_PROP_FOURCC, fourcc)
        except Exception:
            pass

        self.cap.set(cv2.CAP_PROP_FPS, 60)

        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=getattr(GestureConfig, "MAX_NUM_HANDS", 2),
            min_detection_confidence=getattr(GestureConfig, "MIN_DETECTION_CONFIDENCE", 0.7),
            min_tracking_confidence=getattr(GestureConfig, "MIN_TRACKING_CONFIDENCE", 0.5),
        )
        self.mp_drawing = mp.solutions.drawing_utils

        screen = pyautogui.size()
        self.screen_width = screen.width
        self.screen_height = screen.height

        self.cursor_mode = CursorMode(self.screen_width, self.screen_height, controller=self)

        self.right_hand_landmarks = None
        self.left_hand_landmarks = None

        self.left_threshold = getattr(GestureConfig, "TOUCH_THRESHOLD", 28)
        self.left_index_active = False
        self.left_middle_active = False
        self.left_ring_active = False
        self.left_pinky_active = False

        self.left_thumb_up_start = None
        self.left_thumb_backspace_timer = 0.0
        self.left_thumb_active = False

        self.right_thumb_up_start = None
        self.right_thumb_active = False
        self.right_enter_cooldown_until = 0.0

        self.snap_both_hands_active = False

        self.global_paused = False

        self.fps_counter = FPSCounter()
        self._last_fps_log = 0.0

        pyautogui.FAILSAFE = True
        pyautogui.PAUSE = 0.0

        print("GestureController initialized successfully")

    def process_frame(self):
        """Capture frame, detect hands, run handlers, return annotated frame"""
        ret, frame = self.cap.read()
        if not ret:
            return None

        frame = cv2.flip(frame, 1)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.hands.process(rgb)

        self.right_hand_landmarks = None
        self.left_hand_landmarks = None

        if results.multi_hand_landmarks:
            self._process_hands(results, frame)

        if self.left_hand_landmarks and self.right_hand_landmarks:
            self._handle_both_hands_snap(self.left_hand_landmarks, self.right_hand_landmarks, frame)
        else:
            self.snap_both_hands_active = False

        if self.left_hand_landmarks:
            self._handle_left_hand_gestures(self.left_hand_landmarks, frame)

        if self.right_hand_landmarks:
            self.cursor_mode.process(self.right_hand_landmarks, frame)

            if not self.global_paused:
                self._handle_right_hand_gestures(self.right_hand_landmarks, frame)

        self._draw_ui(frame)
        self.fps_counter.update()

        now = time.time()
        if now - self._last_fps_log >= _get_fps_interval():
            print(f"FPS: {self.fps_counter.get_fps():.1f}")
            self._last_fps_log = now

        return frame

    # LEFT HAND 
    def _handle_left_hand_gestures(self, lm, frame):
        """
        มือซ้าย:
        - โป้ง+ชี้   = พิมพ์ด้วยเสียง (Win+H)
        - โป้ง+กลาง  = สลับภาษา (Win+Space)
        - โป้ง+นาง   = เปลี่ยนหน้าต่าง (Win+Tab)
        - โป้ง+ก้อย  = Pause/Resume (toggle)
        - กำมือ      = Backspace รัว
        """
        h, w = frame.shape[:2]
        t = lm[4];  x_t, y_t = t.x * w, t.y * h
        i = lm[8];  x_i, y_i = i.x * w, i.y * h
        m = lm[12]; x_m, y_m = m.x * w, m.y * h
        r = lm[16]; x_r, y_r = r.x * w, r.y * h
        p = lm[20]; x_p, y_p = p.x * w, p.y * h

        d_ti = GestureUtils.calculate_distance((x_t, y_t), (x_i, y_i))
        d_tm = GestureUtils.calculate_distance((x_t, y_t), (x_m, y_m))
        d_tr = GestureUtils.calculate_distance((x_t, y_t), (x_r, y_r))
        d_tp = GestureUtils.calculate_distance((x_t, y_t), (x_p, y_p))

        if d_tp < self.left_threshold:
            if not self.left_pinky_active:
                self.global_paused = not self.global_paused
                _dbg(frame, "PAUSED" if self.global_paused else "RESUMED",
                     (50, 150), (0, 0, 255), 0.9)
            self.left_pinky_active = True
            return
        else:
            self.left_pinky_active = False

        if self.global_paused:
            return

        if d_ti < self.left_threshold:
            if not self.left_index_active:
                keyboard.press_and_release('windows + h')
                _dbg(frame, "WIN+H", (50, 50))
            self.left_index_active = True
        else:
            self.left_index_active = False

        if d_tm < self.left_threshold:
            if not self.left_middle_active:
                keyboard.press_and_release('windows + space')
                _dbg(frame, "LANG SWITCH", (50, 80), (255, 255, 0), 0.9)
            self.left_middle_active = True
        else:
            self.left_middle_active = False

        if d_tr < self.left_threshold:
            if not self.left_ring_active:
                keyboard.press_and_release('windows + tab')
                _dbg(frame, "WIN+TAB", (50, 110))
            self.left_ring_active = True
        else:
            self.left_ring_active = False

        MARGIN = 0.02
        i_fold = (lm[8].y  > lm[6].y  + MARGIN)
        m_fold = (lm[12].y > lm[10].y + MARGIN)
        r_fold = (lm[16].y > lm[14].y + MARGIN)
        p_fold = (lm[20].y > lm[18].y + MARGIN)
        is_fist = i_fold and m_fold and r_fold and p_fold

        if is_fist:
            if not self.left_thumb_active:
                self.left_thumb_up_start = time.time()
                self.left_thumb_backspace_timer = time.time()
                self.left_thumb_active = True
            else:
                if time.time() - (self.left_thumb_up_start or time.time()) > 0.25:
                    if time.time() - self.left_thumb_backspace_timer >= 0.10:
                        pyautogui.press('backspace')
                        self.left_thumb_backspace_timer = time.time()
                        _dbg(frame, "BACKSPACE", (50, 200), (0, 255, 255))
        else:
            self.left_thumb_active = False
            self.left_thumb_up_start = None
            self.left_thumb_backspace_timer = 0.0

    # RIGHT HAND 
    def _handle_right_hand_gestures(self, lm, frame):
        """
        มือขวา: กำมือ = Enter
        (คลิกซ้าย/ขวา/scroll อยู่ใน cursor_mode.py)
        """
        MARGIN = 0.02
        i_fold = (lm[8].y  > lm[6].y  + MARGIN)
        m_fold = (lm[12].y > lm[10].y + MARGIN)
        r_fold = (lm[16].y > lm[14].y + MARGIN)
        p_fold = (lm[20].y > lm[18].y + MARGIN)
        is_fist = i_fold and m_fold and r_fold and p_fold

        HOLD_SEC = 0.30
        COOLDOWN_SEC = 0.35
        now = time.time()

        if is_fist:
            if not self.right_thumb_active:
                self.right_thumb_up_start = now
                self.right_thumb_active = True
            else:
                held = now - (self.right_thumb_up_start or now)
                if held >= HOLD_SEC and now >= self.right_enter_cooldown_until:
                    pyautogui.press('enter')
                    _dbg(frame, "ENTER", (50, 170), (0, 255, 0))
                    self.right_enter_cooldown_until = now + COOLDOWN_SEC
                    self.right_thumb_active = False
                    self.right_thumb_up_start = None
        else:
            self.right_thumb_active = False
            self.right_thumb_up_start = None

    # BOTH HANDS 
    def _handle_both_hands_snap(self, left_lm, right_lm, frame):
        """Snap pose both hands -> screenshot to clipboard"""

        def is_snap_pose(lm):
            t = lm[4]
            i = lm[8] 
            pip = lm[6] 
            m = lm[12]
            r = lm[16]
            p = lm[20]
            w = lm[0]

            index_up = (pip.y - i.y) > 0.01
            thumb_out = abs(t.x - w.x) > 0.12
            others_fold = all(
                GestureUtils.calculate_distance((f.x, f.y), (w.x, w.y)) < 0.20
                for f in (m, r, p)
            )
            return index_up and thumb_out and others_fold

        if is_snap_pose(left_lm) and is_snap_pose(right_lm):
            if not self.snap_both_hands_active:
                capture_to_clipboard()
                _dbg(frame, "SNAP TO CLIPBOARD", (50, 250), (0, 255, 255))
                self.snap_both_hands_active = True
        else:
            self.snap_both_hands_active = False

    def _process_hands(self, results, frame):
        for hand_landmarks, handedness in zip(results.multi_hand_landmarks, results.multi_handedness):
            label = handedness.classification[0].label.lower()

            if label == "right":
                self.right_hand_landmarks = hand_landmarks.landmark
            else:
                self.left_hand_landmarks = hand_landmarks.landmark

            if _get_debug_flag():
                self.mp_drawing.draw_landmarks(
                    frame, hand_landmarks, self.mp_hands.HAND_CONNECTIONS,
                    self.mp_drawing.DrawingSpec(color=(0, 255, 0), thickness=1, circle_radius=1),
                    self.mp_drawing.DrawingSpec(color=(255, 0, 0), thickness=1)
                )

    # UI/CLEANUP
    def _draw_ui(self, frame):
        if not getattr(GestureConfig, "DEBUG_UI", False):
            return

        cv2.rectangle(frame, (10, 10), (220, 50), (255, 100, 0), -1)
        cv2.putText(frame, "MODE: CURSOR", (20, 35),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

        fps = self.fps_counter.get_fps()
        cv2.putText(frame, f"FPS: {fps:.1f}", (frame.shape[1] - 120, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)

        paused = self.global_paused
        cv2.putText(frame, f"PAUSE: {'ON' if paused else 'OFF'}", (10, 75),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55,
                    (0, 0, 255) if paused else (0, 255, 0), 2)

    def cleanup(self):
        print("Cleaning up GestureController...")
        try:
            if self.cap:
                self.cap.release()
        except Exception:
            pass

        try:
            if self.hands:
                self.hands.close()
        except Exception:
            pass

        print("GestureController cleanup completed")


class FPSCounter:
    def __init__(self, window_size=30):
        self.window_size = window_size
        self.frame_times = []
        self.last_time = time.time()

    def update(self):
        now = time.time()
        self.frame_times.append(now - self.last_time)
        if len(self.frame_times) > self.window_size:
            self.frame_times.pop(0)
        self.last_time = now

    def get_fps(self):
        if not self.frame_times:
            return 0.0
        avg = sum(self.frame_times) / len(self.frame_times)
        return 1.0 / avg if avg > 0 else 0.0
