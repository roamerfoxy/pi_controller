import os
import sys
import asyncio
import time
import logging
import signal
import warnings
import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
from mediapipe.framework.formats import landmark_pb2
from dataclasses import dataclass
from collections import deque
from typing import Optional, List, Tuple, Deque

from core.events import EventBus, EventType
import core.logger as logger_mod

logger = logger_mod.get_logger(__name__)

@dataclass
class Config:
    """Centralized configuration for the Gesture Service."""
    def __init__(self):
        from core.config import config
        self.api_url = config.get("desk.api_url", "http://localhost:8000/desk/preset")
        self.pose_model_path = config.get("gesture.pose_model_path", "pose_landmarker_lite.task")
        self.hand_model_path = config.get("gesture.hand_model_path", "hand_landmarker.task")
        self.camera_index = config.get("gesture.camera_index", 0)
        self.show_visuals = config.get("gesture.show_visuals", False)
        
        # Thresholds
        self.y_trigger_threshold = config.get("gesture.thresholds.y_trigger", 0.20)
        self.z_trigger_threshold = config.get("gesture.thresholds.z_trigger", 0.20)
        self.z_proximity_limit = config.get("gesture.thresholds.z_proximity", -0.5)
        self.lockout_seconds = config.get("gesture.thresholds.lockout_seconds", 10.0)
        self.ok_threshold = config.get("gesture.thresholds.ok_dist", 0.05)
        
        self.history_length = 20
        self.frame_skip = config.get("gesture.frame_skip", 2)
        self.max_fail_count = 5
        
        # Eye Contact Thresholds
        self.eye_h_offset = config.get("gesture.eye_contact.h_offset_threshold", 0.3)
        self.eye_v_offset_min = config.get("gesture.eye_contact.v_offset_min", 0.2)
        self.eye_v_offset_max = config.get("gesture.eye_contact.v_offset_max", 0.6)
        self.eye_tilt = config.get("gesture.eye_contact.tilt_threshold", 0.2)
        self.eye_ear_z_diff = config.get("gesture.eye_contact.ear_z_diff_threshold", 0.15)
        self.eye_distance = config.get("gesture.eye_contact.distance_threshold", -0.2)
        self.eye_duration = config.get("gesture.eye_contact.duration_seconds", 2.0)
        self.eye_duration = config.get("gesture.eye_contact.duration_seconds", 2.0)
        self.eye_jitter_grace = config.get("gesture.eye_contact.jitter_grace_seconds", 0.3)
        
        
        # Presence
        self.presence_timeout = config.get("gesture.presence.timeout_seconds", 10.0)
        self.presence_min_vis = config.get("gesture.presence.min_visibility", 0.5)
        self.presence_enter_frames = config.get("gesture.presence.enter_frames", 5)

import math

class GestureController:
    """Logic for detecting posture transitions and confirmation gestures."""
    def __init__(self, config: Config, event_bus: EventBus):
        self.config = config
        self.event_bus = event_bus
        self.pose_history: Deque[Tuple[float, float, float]] = deque(maxlen=config.history_length)
        self.last_gesture_time = 0.0

    def process_pose(self, pose_landmarks: List) -> None:
        current_time = time.time()
        nose = pose_landmarks[0]
        self.pose_history.append((current_time, nose.y, nose.z))
        
        if len(self.pose_history) < 10:
            return
            
        _, start_y, start_z = self.pose_history[0]
        _, end_y, end_z = self.pose_history[-1]
        
        if current_time - self.last_gesture_time < self.config.lockout_seconds:
            return
        if start_z > self.config.z_proximity_limit or end_z > self.config.z_proximity_limit:
            return

        delta_y = start_y - end_y
        delta_z = start_z - end_z
        
        if abs(delta_y) > self.config.y_trigger_threshold and abs(delta_z) < self.config.z_trigger_threshold:
            preset = "UNKNOWN"
            if delta_y > self.config.y_trigger_threshold:
                preset = "Standing"
            elif delta_y < -self.config.y_trigger_threshold:
                preset = "Sitting"
            
            if preset != "UNKNOWN":
                logger.info(f"INTENT DETECTED: {preset}")
                if self.event_bus:
                    self.event_bus.emit(EventType.DESK_PRESET_INTENT, preset)
                self.last_gesture_time = current_time
                self.pose_history.clear()

    def process_eye_contact(self, pose_landmarks: List) -> bool:
        """
        Detects if the user is looking at the camera by analyzing face orientation.
        Improved version with normalized thresholds and stabilization.
        Returns True if user has been looking at camera for 2+ seconds.
        """
        current_time = time.time()
        
        # MediaPipe pose landmark indices
        NOSE = 0
        LEFT_EYE = 2
        RIGHT_EYE = 5
        LEFT_EAR = 7
        RIGHT_EAR = 8
        
        nose = pose_landmarks[NOSE]
        left_eye = pose_landmarks[LEFT_EYE]
        right_eye = pose_landmarks[RIGHT_EYE]
        left_ear = pose_landmarks[LEFT_EAR]
        right_ear = pose_landmarks[RIGHT_EAR]
        
        # 1. Calculate characteristic face scales
        # Horizontal distance between eyes used for normalization
        eye_gap = math.sqrt((left_eye.x - right_eye.x)**2 + (left_eye.y - right_eye.y)**2)
        if eye_gap < 0.01: return False # Face too far or corrupted landmarks

        # 2. Check Horizontal Rotation (Yaw)
        # Nose should be centered horizontally between the eyes
        eye_center_x = (left_eye.x + right_eye.x) / 2
        # Normalize offset by eye gap to make it scale-invariant
        h_offset_norm = abs(nose.x - eye_center_x) / eye_gap
        
        # 3. Check Vertical Rotation (Pitch)
        # Nose should be vertically below eyes but above mouth (approximated here via ears/eyes)
        eye_center_y = (left_eye.y + right_eye.y) / 2
        v_offset_norm = (nose.y - eye_center_y) / eye_gap
        
        # 4. Check Tilt (Roll)
        # Eyes should be relatively level
        tilt_norm = abs(left_eye.y - right_eye.y) / eye_gap
        
        # 5. Check Depth/Orientation (Z-axis)
        # Check symmetry of ears - if one ear is much further back, face is turned
        ear_z_diff_norm = abs(left_ear.z - right_ear.z) 

        # Refined Thresholds
        is_looking = (
            h_offset_norm < self.config.eye_h_offset and
            self.config.eye_v_offset_min < v_offset_norm < self.config.eye_v_offset_max and
            tilt_norm < self.config.eye_tilt and
            ear_z_diff_norm < self.config.eye_ear_z_diff and
            nose.z < self.config.eye_distance
        )
        
        if is_looking:
            if not hasattr(self, 'eye_contact_start_time') or self.eye_contact_start_time is None:
                self.eye_contact_start_time = current_time
                logger.debug(f"Eye contact started (h:{h_offset_norm:.2f} v:{v_offset_norm:.2f})")
            else:
                duration = current_time - self.eye_contact_start_time
                if duration >= self.config.eye_duration:
                    logger.info(f"EYE CONTACT CONFIRMED ({duration:.1f}s)")
                    if self.event_bus:
                        self.event_bus.emit(EventType.GESTURE_CONFIRM)
                    self.eye_contact_start_time = None
                    return True
        else:
            if hasattr(self, 'eye_contact_start_time') and self.eye_contact_start_time is not None:
                # Use jitter grace period from config
                if current_time - self.eye_contact_start_time > self.config.eye_jitter_grace: 
                    if not hasattr(self, 'last_eye_contact_time') or (current_time - self.last_eye_contact_time > 0.2):
                         self.eye_contact_start_time = None
                         logger.debug("Eye contact lost and reset")
            
        if is_looking:
            self.last_eye_contact_time = current_time

        return False

class GestureService:
    """Manages the camera feed and pose/hand detection."""
    def __init__(self, config: Config, event_bus: EventBus):
        self.config = config
        self.event_bus = event_bus
        self.running = True
        self.state_machine = None
        self.controller = GestureController(config, event_bus)
        self.pose_detector: Optional[vision.PoseLandmarker] = None
        self.pose_detector: Optional[vision.PoseLandmarker] = None
        self.cap: Optional[cv2.VideoCapture] = None
        
        # Presence state
        self.is_user_present = True  # Assume present at start
        self.last_detection_time = time.time()
        self.consecutive_present_frames = 0

    def set_state_machine(self, state_machine):
        self.state_machine = state_machine

    def stop(self, *args):
        self.running = False

    def _init_detectors(self) -> None:
        # Pose Detector
        pose_options = vision.PoseLandmarkerOptions(
            base_options=python.BaseOptions(model_asset_path=self.config.pose_model_path),
            running_mode=vision.RunningMode.IMAGE,
            num_poses=1
        )
        self.pose_detector = vision.PoseLandmarker.create_from_options(pose_options)
        logger.info("Pose Detection initialized.")

    def _find_camera(self) -> cv2.VideoCapture:
        indices = [self.config.camera_index] + [i for i in [0, 1, 2, 4, 6] if i != self.config.camera_index]
        for idx in indices:
            cap = cv2.VideoCapture(idx)
            if cap.isOpened():
                ret, _ = cap.read()
                if ret:
                    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
                    return cap
                cap.release()
        logger.error("No functional camera found.")
        sys.exit(1)

    async def run(self):
        self._init_detectors()
        self.cap = self._find_camera()
        
        logger.info("Gesture Service running...")
        frame_count = 0
        fail_count = 0

        from core.state import SystemState

        try:
            while self.running:
                ret, frame = await asyncio.to_thread(self.cap.read)
                if not ret:
                    fail_count += 1
                    if fail_count > self.config.max_fail_count: break
                    await asyncio.sleep(0.1); continue
                
                fail_count = 0
                frame_count += 1
                if frame_count % self.config.frame_skip != 0:
                    await asyncio.sleep(0.01); continue

                frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=frame_rgb)
                
                # 1. Pose Detection (Always active for posture and eye contact)
                # 1. Pose Detection (Always active for posture and eye contact)
                pose_result = await asyncio.to_thread(self.pose_detector.detect, mp_image)
                
                # Robust Presence Logic
                has_valid_person = False
                
                if pose_result.pose_landmarks:
                    # Check visibility of key landmarks (Nose=0, Left Shoulder=11, Right Shoulder=12)
                    # We accept if at least one of these is highly visible
                    for landmarks in pose_result.pose_landmarks:
                        # Note: MediaPipe Python task object structure for landmarks: 
                        # landmarks is a list of NormalizedLandmark, which has .visibility
                        # But wait, looking at previous code, we accessed .x .y .z directly on objects in the list.
                        # Assuming they have .visibility as well (standard in MP).
                        
                        # Let's check Nose (0)
                        # Check visibility AND depth (z-proximity)
                        # We use the same z_proximity_limit as gesture detection (default -0.5)
                        # If z > limit, user is too close (or invalid depth) -> Ignore
                        
                        nose = landmarks[0]
                        if nose.visibility > self.config.presence_min_vis:
                            if nose.z <= self.config.z_proximity_limit:
                                has_valid_person = True
                                break
                                
                        # Or Shoulders
                        if len(landmarks) > 12:
                            left_shoulder = landmarks[11]
                            right_shoulder = landmarks[12]
                            
                            # Check visibility
                            if (left_shoulder.visibility > self.config.presence_min_vis or 
                                right_shoulder.visibility > self.config.presence_min_vis):
                                
                                # Check depth (average of shoulders or just one)
                                # Using roughly same logic as nose
                                if (left_shoulder.z <= self.config.z_proximity_limit or 
                                    right_shoulder.z <= self.config.z_proximity_limit):
                                    has_valid_person = True
                                    break
                
                if has_valid_person:
                    self.consecutive_present_frames += 1
                    
                    if self.consecutive_present_frames >= self.config.presence_enter_frames:
                        self.last_detection_time = time.time()
                        if not self.is_user_present:
                            self.is_user_present = True
                            logger.info("USER PRESENT (Confirmed)")
                            self.event_bus.emit(EventType.USER_PRESENT)
                            
                        # Process logic only if we have a valid confirmed person
                        for landmarks in pose_result.pose_landmarks:
                            self.controller.process_pose(landmarks)
                            if self.state_machine and self.state_machine.current_state == SystemState.PENDING_CONFIRMATION:
                                self.controller.process_eye_contact(landmarks)
                else:
                    self.consecutive_present_frames = 0
                    # No valid person detected
                    if self.is_user_present:
                        time_since_detection = time.time() - self.last_detection_time
                        if time_since_detection > self.config.presence_timeout:
                            self.is_user_present = False
                            logger.info(f"USER AWAY (No valid detection for {time_since_detection:.1f}s)")
                            self.event_bus.emit(EventType.USER_AWAY)

                await asyncio.sleep(0.01)


        finally:
            await self._cleanup()

    async def _cleanup(self):
        if self.cap: self.cap.release()
        if self.pose_detector: self.pose_detector.close()
        logger.info("Service stopped.")
