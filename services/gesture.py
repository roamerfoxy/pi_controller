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

    def process_hand(self, hand_landmarks: List) -> bool:
        """
        Detects the 'OK' gesture accurately.
        1. Thumb and Index tips touching.
        2. Middle, Ring, Pinky extended.
        """
        # MediaPipe landmark indices
        THUMB_TIP = 4
        INDEX_TIP = 8
        MIDDLE_TIP = 12
        MIDDLE_MCP = 9
        RING_TIP = 16
        RING_MCP = 13
        PINKY_TIP = 20
        PINKY_MCP = 17

        # 1. Circle Check (Euclidean distance)
        t = hand_landmarks[THUMB_TIP]
        i = hand_landmarks[INDEX_TIP]
        dist = math.sqrt((t.x - i.x)**2 + (t.y - i.y)**2 + (t.z - i.z)**2)
        
        if dist > self.config.ok_threshold:
            return False

        # 2. Extension Check (Tips should be above MCPs/knuckles in camera view)
        # Note: y decreases as we move up in the frame
        if (hand_landmarks[MIDDLE_TIP].y < hand_landmarks[MIDDLE_MCP].y and
            hand_landmarks[RING_TIP].y < hand_landmarks[RING_MCP].y and
            hand_landmarks[PINKY_TIP].y < hand_landmarks[PINKY_MCP].y):
            
            logger.info("OK GESTURE CONFIRMED")
            if self.event_bus:
                self.event_bus.emit(EventType.GESTURE_CONFIRM)
            return True
        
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
        self.hand_detector: Optional[vision.HandLandmarker] = None
        self.cap: Optional[cv2.VideoCapture] = None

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
        
        # Hand Detector
        hand_options = vision.HandLandmarkerOptions(
            base_options=python.BaseOptions(model_asset_path=self.config.hand_model_path),
            running_mode=vision.RunningMode.IMAGE,
            num_hands=1
        )
        self.hand_detector = vision.HandLandmarker.create_from_options(hand_options)
        logger.info("Pose and Hand Detection initialized.")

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
                
                # 1. Pose Detection (Required for Intent)
                pose_result = await asyncio.to_thread(self.pose_detector.detect, mp_image)
                if pose_result.pose_landmarks:
                    for landmarks in pose_result.pose_landmarks:
                        self.controller.process_pose(landmarks)

                # 2. Smart Hand Detection (Only in PENDING_CONFIRMATION)
                if self.state_machine and self.state_machine.current_state == SystemState.PENDING_CONFIRMATION:
                    hand_result = await asyncio.to_thread(self.hand_detector.detect, mp_image)
                    if hand_result.hand_landmarks:
                        for landmarks in hand_result.hand_landmarks:
                            self.controller.process_hand(landmarks)

                await asyncio.sleep(0.01)

        finally:
            await self._cleanup()

    async def _cleanup(self):
        if self.cap: self.cap.release()
        if self.pose_detector: self.pose_detector.close()
        if self.hand_detector: self.hand_detector.close()
        logger.info("Service stopped.")
