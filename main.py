"""
main.py
Hand Gesture Controller - Main Application Entry Point - Cursor Mode Only
"""

import cv2
import sys
import win32gui
import argparse
import os
import psutil
from gesture_controller import GestureController
from gesture_modes import GestureConfig


class HandGestureApp:
    def __init__(self, camera_index=0, debug=False, no_preview=False):
        self.controller = None
        self.running = False
        self.camera_index = camera_index
        self.debug = debug

        # OpenCV
        self.window_name = 'Hand Gesture Controller - Cursor Mode'
        self.hwnd = None

        # preview
        self.preview_enabled = not no_preview

    def initialize(self):
        try:
            self.controller = GestureController(camera_index=self.camera_index)
            if self.controller.cap is not None:
                self.controller.cap.set(cv2.CAP_PROP_FRAME_WIDTH,  GestureConfig.CAMERA_WIDTH)
                self.controller.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, GestureConfig.CAMERA_HEIGHT)
                self.controller.cap.set(cv2.CAP_PROP_FPS, 30)

            print(f"Hand Gesture Controller initialized in cursor mode (camera {self.camera_index})")
            print("Controls:")
            print("- Press 'h' for help")
            print("- Press 'q' or ESC to quit")
            print("- Press 'v' to toggle preview (on/off)")
            return True
        except Exception as e:
            print(f"Failed to initialize controller: {e}")
            return False

    def run(self):
        if not self.controller:
            print("Controller not initialized!")
            return

        self.running = True

        try:
            while self.running:
                frame = self.controller.process_frame()
                if frame is None:
                    print("Failed to get camera frame")
                    break

                if self.preview_enabled:
                    if self.hwnd is None:
                        cv2.imshow(self.window_name, frame)
                        self.hwnd = win32gui.FindWindow(None, self.window_name)
                    else:
                        try:
                            if self.hwnd and not win32gui.IsIconic(self.hwnd):
                                cv2.imshow(self.window_name, frame)
                        except Exception:
                            self.hwnd = None
                else:
                    if self.hwnd is not None:
                        try:
                            cv2.destroyWindow(self.window_name)
                        except Exception:
                            pass
                        self.hwnd = None

                key = cv2.waitKey(1) & 0xFF
                if key != 255:
                    if not self._handle_keyboard_input(key):
                        break
                    if key == ord('v'):
                        self.preview_enabled = not self.preview_enabled
                        state = "ON" if self.preview_enabled else "OFF"
                        print(f"[Preview] {state}")

        except KeyboardInterrupt:
            print("\nApplication interrupted by user")
        except Exception as e:
            print(f"Application error: {e}")
        finally:
            self._cleanup()

    def _handle_keyboard_input(self, key):
        if key == ord('q') or key == 27:
            return False
        elif key == ord('h'):
            self._show_help()
        return True

    def _show_help(self):
        print("\n=== Hand Gesture Controller Help ===")
        print("Keyboard Controls:")
        print("  h - Show this help")
        print("  v - Toggle camera preview on/off")
        print("  q/ESC - Quit application")
        print("\nCursor Mode Gestures:")
        print("  - Move hand to control cursor")
        print("  - Thumb + Index = Left Click (Hold = Drag)")
        print("  - Thumb + Middle = Right Click")
        print("  - Thumb + Ring = Scroll Up")
        print("  - Thumb + Pinky = Scroll Down")
        print("  - Left Thumb + Pinky = Pause/Resume")
        print("=====================================\n")

    def _cleanup(self):
        print("Cleaning up...")
        if self.controller:
            self.controller.cleanup()
        cv2.destroyAllWindows()
        print("Application closed successfully")


def parse_arguments():
    parser = argparse.ArgumentParser(description='Hand Gesture Controller - Cursor Mode')
    parser.add_argument('--camera', type=int, default=0,
                        help='Camera index to use (default: 0)')
    parser.add_argument('--debug', action='store_true',
                        help='Enable debug mode with additional output')
    parser.add_argument('--no-preview', action='store_true',
                        help='Run without camera preview (max FPS for background use)')
    return parser.parse_args()


def main():
    print("=" * 50)
    print("    Hand Gesture Controller - Cursor Mode")
    print("    Advanced Cursor Control System")
    print("=" * 50)

    try:
        p = psutil.Process(os.getpid())
        p.nice(psutil.HIGH_PRIORITY_CLASS)
        print("[INFO] Process priority set to HIGH")
    except Exception as e:
        print("[WARN] Cannot set process priority:", e)

    args = parse_arguments()
    app = HandGestureApp(
        camera_index=args.camera,
        debug=args.debug,
        no_preview=args.no_preview
    )

    if not app.initialize():
        print("Failed to initialize application")
        sys.exit(1)

    if args.debug:
        app._show_help()

    try:
        app.run()
    except Exception as e:
        print(f"Application failed: {e}")
        sys.exit(1)

    print("Application terminated successfully")


if __name__ == "__main__":
    main()
