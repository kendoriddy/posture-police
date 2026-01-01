#!/usr/bin/env python3
"""
Posture Police - Monitor your sitting posture via webcam
Requires Python 3.6+
"""

import sys

# Check Python version
if sys.version_info < (3, 6):
    print("Error: This script requires Python 3.6 or higher.")
    print(f"Current version: {sys.version}")
    sys.exit(1)

import cv2
import numpy as np
import time
import pygame
import os
from threading import Thread

# Import MediaPipe with error checking
try:
    import mediapipe as mp
    # Verify MediaPipe is properly installed and has solutions
    if not hasattr(mp, 'solutions'):
        # Try direct import as fallback
        try:
            from mediapipe import solutions
            mp.solutions = solutions
        except ImportError:
            mp_version = getattr(mp, '__version__', 'unknown')
            raise ImportError(
                f"MediaPipe {mp_version} installation appears corrupted. The 'solutions' module is missing.\n"
                "This may be a Python 3.13 compatibility issue.\n\n"
                "Try one of these solutions:\n"
                "1. Install a specific working version:\n"
                "   pip3 uninstall mediapipe\n"
                "   pip3 install mediapipe==0.10.9\n"
                "2. Use Python 3.11 or 3.12 instead of Python 3.13\n"
                "3. Install from source (slower):\n"
                "   pip3 install --no-binary mediapipe mediapipe"
            )
except ImportError as e:
    print("Error: MediaPipe is not installed or not working correctly.")
    print("Please install it with: pip3 install mediapipe==0.10.9")
    if "solutions" in str(e):
        print(f"\n{e}")
    else:
        print(f"Detailed error: {e}")
    sys.exit(1)

class PosturePolice:
    def __init__(self):
        # Initialize MediaPipe Pose
        try:
            self.mp_pose = mp.solutions.pose
            self.pose = self.mp_pose.Pose(
                min_detection_confidence=0.5,
                min_tracking_confidence=0.5
            )
            self.mp_drawing = mp.solutions.drawing_utils
        except AttributeError as e:
            print("Error: MediaPipe installation is incomplete or corrupted.")
            print("The 'solutions' module is missing from MediaPipe.")
            print("Please reinstall MediaPipe:")
            print("  pip3 uninstall mediapipe")
            print("  pip3 install mediapipe")
            print(f"Detailed error: {e}")
            sys.exit(1)
        
        # Initialize Pygame for sound
        pygame.mixer.init()
        
        # Posture tracking variables
        self.calibrated_distance = None
        self.is_calibrated = False
        self.bad_posture_start_time = None
        self.alert_threshold_seconds = 3.0
        self.percent_threshold = 0.05  # 15% threshold
        
        # Alert state
        self.alert_active = False
        self.alert_window_created = False
        
        # Load alert sound
        self.sound_file = "alert.wav"
        if not os.path.exists(self.sound_file):
            self.create_placeholder_sound()
        
        # Camera initialization
        self.cap = cv2.VideoCapture(0)
        if not self.cap.isOpened():
            raise Exception("Could not open webcam")
        
        # Get screen dimensions for fullscreen overlay
        try:
            import tkinter as tk
            root = tk.Tk()
            self.screen_width = root.winfo_screenwidth()
            self.screen_height = root.winfo_screenheight()
            root.destroy()
        except:
            # Fallback to camera dimensions if tkinter not available
            self.screen_width = 1920
            self.screen_height = 1080
    
    def create_placeholder_sound(self):
        """Create a placeholder alert sound file if it doesn't exist"""
        try:
            import wave
            import struct
            
            # Create a simple beep sound (440 Hz sine wave for 1 second)
            sample_rate = 44100
            duration = 1.0
            frequency = 440
            
            num_samples = int(sample_rate * duration)
            samples = []
            
            for i in range(num_samples):
                # Generate sine wave
                value = int(32767 * 0.5 * np.sin(2 * np.pi * frequency * i / sample_rate))
                samples.append(struct.pack('<h', value))
            
            with wave.open(self.sound_file, 'wb') as wav_file:
                wav_file.setnchannels(1)  # Mono
                wav_file.setsampwidth(2)  # 16-bit
                wav_file.setframerate(sample_rate)
                wav_file.writeframes(b''.join(samples))
            
            print(f"Created placeholder alert sound: {self.sound_file}")
        except Exception as e:
            print(f"Warning: Could not create sound file: {e}")
            print("The app will continue without sound alerts.")
            self.sound_file = None
    
    def get_landmarks(self, image, results):
        """Extract relevant landmarks from pose detection"""
        landmarks = {}
        if results.pose_landmarks:
            h, w, _ = image.shape
            for idx, landmark in enumerate(results.pose_landmarks.landmark):
                if idx in [self.mp_pose.PoseLandmark.LEFT_EAR.value,
                          self.mp_pose.PoseLandmark.RIGHT_EAR.value,
                          self.mp_pose.PoseLandmark.LEFT_SHOULDER.value,
                          self.mp_pose.PoseLandmark.RIGHT_SHOULDER.value]:
                    landmarks[idx] = (int(landmark.x * w), int(landmark.y * h))
        return landmarks
    
    def calculate_shoulder_ear_distance(self, landmarks):
        """
        Calculate the vertical distance between ears and shoulders.
        
        Returns:
            distance: The average distance between ear and shoulder y-coordinates
                      (None if landmarks are not detected)
        """
        if not all(key in landmarks for key in [
            self.mp_pose.PoseLandmark.LEFT_EAR.value,
            self.mp_pose.PoseLandmark.RIGHT_EAR.value,
            self.mp_pose.PoseLandmark.LEFT_SHOULDER.value,
            self.mp_pose.PoseLandmark.RIGHT_SHOULDER.value
        ]):
            return None
        
        # Get y-coordinates (vertical position on screen)
        left_ear_y = landmarks[self.mp_pose.PoseLandmark.LEFT_EAR.value][1]
        right_ear_y = landmarks[self.mp_pose.PoseLandmark.RIGHT_EAR.value][1]
        left_shoulder_y = landmarks[self.mp_pose.PoseLandmark.LEFT_SHOULDER.value][1]
        right_shoulder_y = landmarks[self.mp_pose.PoseLandmark.RIGHT_SHOULDER.value][1]
        
        # Average the left and right sides for more stability
        avg_ear_y = (left_ear_y + right_ear_y) / 2.0
        avg_shoulder_y = (left_shoulder_y + right_shoulder_y) / 2.0
        
        # Calculate vertical distance (ears are above shoulders, so ear_y < shoulder_y)
        # Distance = shoulder_y - ear_y (positive value indicating how far apart they are)
        distance = abs(avg_shoulder_y - avg_ear_y)
        
        return distance
    
    def check_posture(self, current_distance):
        """
        Check if current posture is bad compared to calibrated good posture.
        
        Logic:
        - If ears drop 15% closer to shoulders, that means:
          current_distance < (1 - 0.15) * calibrated_distance
          current_distance < 0.85 * calibrated_distance
        
        Returns:
            is_bad: True if posture is bad, False otherwise
        """
        if not self.is_calibrated or current_distance is None:
            return False
        
        threshold_distance = (1 - self.percent_threshold) * self.calibrated_distance
        
        return current_distance < threshold_distance
    
    def trigger_alert(self):
        """Trigger the alert: play sound and show fullscreen overlay"""
        if self.alert_active:
            return
        
        self.alert_active = True
        
        # Play sound in a separate thread to avoid blocking
        if self.sound_file and os.path.exists(self.sound_file):
            def play_sound_loop():
                try:
                    sound = pygame.mixer.Sound(self.sound_file)
                    # Play sound in a loop while alert is active
                    while self.alert_active:
                        sound.play()
                        pygame.time.wait(int(sound.get_length() * 1000))
                except Exception as e:
                    print(f"Error playing sound: {e}")
            
            sound_thread = Thread(target=play_sound_loop, daemon=True)
            sound_thread.start()
        
        # Create fullscreen overlay window
        self.show_alert_overlay()
    
    def hide_alert(self):
        """Hide the alert overlay and stop sound"""
        if not self.alert_active:
            return
        
        self.alert_active = False
        
        if self.alert_window_created:
            cv2.destroyWindow("ALERT - SIT UP STRAIGHT")
            self.alert_window_created = False
        
        pygame.mixer.stop()
    
    def show_alert_overlay(self):
        """Create and display a fullscreen red overlay window"""
        # Create a fullscreen window with red background and text
        overlay = np.zeros((int(self.screen_height), int(self.screen_width), 3), dtype=np.uint8)
        overlay[:] = (0, 0, 255)  # Red background (BGR format in OpenCV)
        
        # Add text
        font = cv2.FONT_HERSHEY_SIMPLEX
        font_scale = 3
        thickness = 10
        text = "SIT UP STRAIGHT"
        
        # Get text size to center it
        (text_width, text_height), baseline = cv2.getTextSize(text, font, font_scale, thickness)
        text_x = int((self.screen_width - text_width) / 2)
        text_y = int((self.screen_height + text_height) / 2)
        
        # Draw text with outline for better visibility
        cv2.putText(overlay, text, (text_x, text_y), font, font_scale, (255, 255, 255), thickness + 2)
        cv2.putText(overlay, text, (text_x, text_y), font, font_scale, (0, 0, 0), thickness)
        
        # Create fullscreen window (only create once, then just update)
        if not self.alert_window_created:
            cv2.namedWindow("ALERT - SIT UP STRAIGHT", cv2.WINDOW_NORMAL)
            cv2.setWindowProperty("ALERT - SIT UP STRAIGHT", cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
            self.alert_window_created = True
        
        cv2.imshow("ALERT - SIT UP STRAIGHT", overlay)
    
    def run(self):
        """Main application loop"""
        print("Posture Police started!")
        print("Instructions:")
        print("  - Press 'C' to calibrate good posture")
        print("  - Press 'Q' to quit")
        print("\nWaiting for calibration...")
        
        while True:
            ret, frame = self.cap.read()
            if not ret:
                break
            
            # Flip frame horizontally for mirror effect
            frame = cv2.flip(frame, 1)
            
            # Convert BGR to RGB for MediaPipe
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = self.pose.process(rgb_frame)
            
            # Draw pose landmarks
            if results.pose_landmarks:
                self.mp_drawing.draw_landmarks(
                    frame, results.pose_landmarks, self.mp_pose.POSE_CONNECTIONS
                )
            
            # Get landmarks and calculate distance
            landmarks = self.get_landmarks(frame, results)
            current_distance = self.calculate_shoulder_ear_distance(landmarks)
            
            # Display information on frame
            info_y = 30
            cv2.putText(frame, "Posture Police", (10, info_y), 
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
            info_y += 40
            
            if self.is_calibrated:
                cv2.putText(frame, f"Calibrated: {self.calibrated_distance:.1f}px", 
                           (10, info_y), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                info_y += 30
                
                if current_distance is not None:
                    cv2.putText(frame, f"Current: {current_distance:.1f}px", 
                               (10, info_y), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                    info_y += 30
                    
                    # Check posture
                    is_bad = self.check_posture(current_distance)
                    
                    if is_bad:
                        if self.bad_posture_start_time is None:
                            self.bad_posture_start_time = time.time()
                        
                        elapsed = time.time() - self.bad_posture_start_time
                        cv2.putText(frame, f"BAD POSTURE! ({elapsed:.1f}s)", 
                                   (10, info_y), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
                        
                        if elapsed >= self.alert_threshold_seconds:
                            self.trigger_alert()
                    else:
                        # Posture is good, reset timer and hide alert
                        self.bad_posture_start_time = None
                        self.hide_alert()
                        cv2.putText(frame, "Good Posture", 
                                   (10, info_y), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                else:
                    cv2.putText(frame, "Pose not detected", 
                               (10, info_y), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 165, 255), 2)
            else:
                cv2.putText(frame, "Press 'C' to calibrate", 
                           (10, info_y), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 165, 255), 2)
            
            # Show frame
            cv2.imshow("Posture Police", frame)
            
            # Handle keyboard input
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q') or key == ord('Q'):
                break
            elif key == ord('c') or key == ord('C'):
                if current_distance is not None:
                    self.calibrated_distance = current_distance
                    self.is_calibrated = True
                    print(f"\n✓ Calibrated! Good posture distance: {self.calibrated_distance:.1f}px")
                    print("   Monitoring your posture...")
                else:
                    print("\n✗ Cannot calibrate: Pose not detected. Please ensure you're visible in the camera.")
            
            # Update alert overlay if active
            if self.alert_active:
                self.show_alert_overlay()
        
        # Cleanup
        self.cap.release()
        cv2.destroyAllWindows()
        pygame.quit()


if __name__ == "__main__":
    try:
        app = PosturePolice()
        app.run()
    except KeyboardInterrupt:
        print("\nExiting...")
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

