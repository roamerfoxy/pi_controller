import os
import sys
import asyncio
import time
import logging
import signal
import warnings
import math
from dataclasses import dataclass
from collections import deque
from typing import Optional, List, Tuple, Deque, Any
from enum import IntEnum

import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
from mediapipe.framework.formats import landmark_pb2

from core.events import EventBus, EventType
import core.logger as logger_mod

logger = logger_mod.get_logger(__name__)

# --- Configuration ---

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
        self.eye_jitter_grace = config.get("gesture.eye_contact.jitter_grace_seconds", 0.3)
        
        # Presence
        self.presence_timeout = config.get("gesture.presence.timeout_seconds", 10.0)
        self.presence_min_vis = config.get("gesture.presence.min_visibility", 0.5)
        self.presence_enter_frames = config.get("gesture.presence.enter_frames", 5)

# --- Constants ---

class BodyLandmark(IntEnum):
    NOSE = 0
    LEFT_EYE = 2
    RIGHT_EYE = 5
    LEFT_EAR = 7
    RIGHT_EAR = 8
    LEFT_SHOULDER = 11
    RIGHT_SHOULDER = 12

# --- Analyzers ---

class PoseAnalyzer:
    """Analyzes pose history to detect posture transitions (Standing/Sitting)."""
    def __init__(self, config: Config):
        self.config = config
        self.pose_history: Deque[Tuple[float, float, float]] = deque(maxlen=config.history_length)
        self.last_gesture_time = 0.0

    def process(self, landmarks) -> Optional[str]:
        """
        Processes a single frame's landmarks.
        Returns:
            - "Standing" or "Sitting" (str) if a gesture is detected.
            - None otherwise.
        """
        current_time = time.time()
        nose = landmarks[BodyLandmark.NOSE]
        self.pose_history.append((current_time, nose.y, nose.z))
        
        if len(self.pose_history) < 10:
            return None
            
        _, start_y, start_z = self.pose_history[0]
        _, end_y, end_z = self.pose_history[-1]
        
        if current_time - self.last_gesture_time < self.config.lockout_seconds:
            return None
        if start_z > self.config.z_proximity_limit or end_z > self.config.z_proximity_limit:
            return None

        delta_y = start_y - end_y
        delta_z = start_z - end_z
        
        if abs(delta_y) > self.config.y_trigger_threshold and abs(delta_z) < self.config.z_trigger_threshold:
            preset = None
            if delta_y > self.config.y_trigger_threshold:
                preset = "Standing"
            elif delta_y < -self.config.y_trigger_threshold:
                preset = "Sitting"
            
            if preset:
                logger.debug(f"PoseAnalyzer: Intent {preset} detected")
                self.last_gesture_time = current_time
                self.pose_history.clear()
                return preset
        return None

class EyeContactAnalyzer:
    """Analyzes face orientation to detect sustained eye contact."""
    def __init__(self, config: Config):
        self.config = config
        self.eye_contact_start_time: Optional[float] = None
        self.last_eye_contact_time: Optional[float] = None

    def process(self, landmarks) -> Optional[str]:
        """
        Returns:
            - EventType.GESTURE_CONFIRM (str) if confirmed.
            - None otherwise.
        """
        current_time = time.time()
        
        nose = landmarks[BodyLandmark.NOSE]
        left_eye = landmarks[BodyLandmark.LEFT_EYE]
        right_eye = landmarks[BodyLandmark.RIGHT_EYE]
        left_ear = landmarks[BodyLandmark.LEFT_EAR]
        right_ear = landmarks[BodyLandmark.RIGHT_EAR]
        
        # 1. Calculate characteristic face scales
        eye_gap = math.sqrt((left_eye.x - right_eye.x)**2 + (left_eye.y - right_eye.y)**2)
        if eye_gap < 0.01: 
            self._reset_contact(current_time)
            return None

        # 2. Check Horizontal Rotation (Yaw)
        eye_center_x = (left_eye.x + right_eye.x) / 2
        h_offset_norm = abs(nose.x - eye_center_x) / eye_gap
        
        # 3. Check Vertical Rotation (Pitch)
        eye_center_y = (left_eye.y + right_eye.y) / 2
        v_offset_norm = (nose.y - eye_center_y) / eye_gap
        
        # 4. Check Tilt (Roll)
        tilt_norm = abs(left_eye.y - right_eye.y) / eye_gap
        
        # 5. Check Depth/Orientation (Z-axis)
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
            if self.eye_contact_start_time is None:
                self.eye_contact_start_time = current_time
                logger.debug(f"Eye contact started (h:{h_offset_norm:.2f} v:{v_offset_norm:.2f})")
            else:
                duration = current_time - self.eye_contact_start_time
                if duration >= self.config.eye_duration:
                    logger.debug(f"Eye contact confirmed ({duration:.1f}s)")
                    self.eye_contact_start_time = None
                    self.last_eye_contact_time = current_time # Update last contact time
                    return EventType.GESTURE_CONFIRM
            self.last_eye_contact_time = current_time
        else:
            self._reset_contact(current_time)
            
        return None

    def _reset_contact(self, current_time):
        if self.eye_contact_start_time is not None:
             # Use jitter grace period
            if self.last_eye_contact_time and (current_time - self.last_eye_contact_time > self.config.eye_jitter_grace):
                 self.eye_contact_start_time = None
                 logger.debug("Eye contact lost")

class PersonDetector:
    """Detects if a person is present based on landmark visibility and depth."""
    def __init__(self, config: Config):
        self.config = config
        self.is_user_present = True # Assume present at start
        self.last_detection_time = time.time()
        self.consecutive_present_frames = 0

    def process(self, pose_landmarks_list: List[Any]) -> Optional[str]:
        """
        Processes list of poses (from detection result).
        Returns:
            - EventType.USER_PRESENT
            - EventType.USER_AWAY
            - None (no state change)
        """
        has_valid_person = False
        valid_landmarks = None
        
        if pose_landmarks_list:
            for landmarks in pose_landmarks_list:
                # Check Nose
                nose = landmarks[BodyLandmark.NOSE]
                # Assuming landmarks have .visibility attr (MediaPipe standard)
                # or we just access x/y/z if they are minimal objects. 
                # Real MediaPipe landmarks have visibility.
                if hasattr(nose, 'visibility') and nose.visibility > self.config.presence_min_vis:
                    if nose.z <= self.config.z_proximity_limit:
                        has_valid_person = True
                        valid_landmarks = landmarks
                        break
                elif not hasattr(nose, 'visibility'):
                    # Fallback for simple objects if visibility missing (testing?)
                    # But real usage demands visibility.
                    if nose.z <= self.config.z_proximity_limit:
                        has_valid_person = True
                        valid_landmarks = landmarks
                        break
                        
                # Check Shoulders
                if len(landmarks) > BodyLandmark.RIGHT_SHOULDER:
                    left = landmarks[BodyLandmark.LEFT_SHOULDER]
                    right = landmarks[BodyLandmark.RIGHT_SHOULDER]
                    
                    vis_ok = False
                    if hasattr(left, 'visibility'):
                        if left.visibility > self.config.presence_min_vis or right.visibility > self.config.presence_min_vis:
                            vis_ok = True
                    else:
                        vis_ok = True # Assume visible if no attr
                        
                    if vis_ok:
                        if left.z <= self.config.z_proximity_limit or right.z <= self.config.z_proximity_limit:
                            has_valid_person = True
                            valid_landmarks = landmarks
                            break
        
        event = None
        if has_valid_person:
            self.consecutive_present_frames += 1
            if self.consecutive_present_frames >= self.config.presence_enter_frames:
                self.last_detection_time = time.time()
                if not self.is_user_present:
                    self.is_user_present = True
                    logger.info("PersonDetector: USER_PRESENT")
                    event = EventType.USER_PRESENT
        else:
            self.consecutive_present_frames = 0
            if self.is_user_present:
                if time.time() - self.last_detection_time > self.config.presence_timeout:
                    self.is_user_present = False
                    logger.info("PersonDetector: USER_AWAY")
                    event = EventType.USER_AWAY
                    
        return event

# --- Service ---

class GestureService:
    """Manages the camera feed and coordinates analyzers."""
    def __init__(self, config: Config, event_bus: EventBus):
        self.config = config
        self.event_bus = event_bus
        self.running = True
        self.state_machine = None
        
        # Analyzers
        self.pose_analyzer = PoseAnalyzer(config)
        self.eye_contact_analyzer = EyeContactAnalyzer(config)
        self.person_detector = PersonDetector(config)
        
        self.pose_detector: Optional[vision.PoseLandmarker] = None
        self.cap: Optional[cv2.VideoCapture] = None

    def set_state_machine(self, state_machine):
        self.state_machine = state_machine

    def stop(self, *args):
        self.running = False

    def _init_detectors(self) -> None:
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

        # Import SystemState for state check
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
                
                pose_result = await asyncio.to_thread(self.pose_detector.detect, mp_image)
                
                # 1. Check Presence
                presence_event = self.person_detector.process(pose_result.pose_landmarks)
                if presence_event and self.event_bus:
                    self.event_bus.emit(presence_event)
                
                if self.person_detector.is_user_present and pose_result.pose_landmarks:
                    # We have a valid person, process other logic
                    landmarks = pose_result.pose_landmarks[0]
                    
                    # 2. Check Pose Intent
                    intent_preset = self.pose_analyzer.process(landmarks)
                    if intent_preset:
                        logger.info(f"Gesture detected: {intent_preset}")
                        if self.event_bus:
                            self.event_bus.emit(EventType.DESK_PRESET_INTENT, intent_preset)
                            
                    # 3. Check Eye Contact (if pending)
                    if self.state_machine and self.state_machine.current_state == SystemState.PENDING_CONFIRMATION:
                        confirm_event = self.eye_contact_analyzer.process(landmarks)
                        if confirm_event and self.event_bus:
                            logger.info("Confirmation confirmed via Eye Contact")
                            self.event_bus.emit(confirm_event)

                await asyncio.sleep(0.01)

        finally:
            await self._cleanup()

    async def _cleanup(self):
        if self.cap: self.cap.release()
        if self.pose_detector: self.pose_detector.close()
        logger.info("Service stopped.")
