import unittest
from unittest.mock import Mock, patch
import sys
import os
import time
from dataclasses import dataclass
from collections import deque

# Add project root to path
sys.path.append(os.getcwd())

# Mock dependencies
mock_modules = [
    "mediapipe", 
    "mediapipe.tasks", 
    "mediapipe.tasks.python", 
    "mediapipe.tasks.python.vision",
    "mediapipe.framework.formats",
    "cv2", 
    "core.events",
    "core.config" # We might need to mock config too
]
for mod in mock_modules:
    sys.modules[mod] = Mock()

from core.events import EventType

# -- Mocks for testing logic without importing the actual file yet --
# We will replace these with actual imports once the file is refactored
# For now, I'm defining the expected classes here to verify the tests logic 
# and will move/import them later.

@dataclass
class MockLandmark:
    x: float
    y: float
    z: float
    visibility: float = 1.0

def create_mock_pose(nose_y=0.5, nose_z=-0.5, eyes_dist=0.05, look_at_camera=True):
    landmarks = [MockLandmark(0,0,0) for _ in range(33)]
    
    # Nose
    landmarks[0] = MockLandmark(0.5, nose_y, nose_z)
    
    if look_at_camera:
        # Perfect alignment
        landmarks[2] = MockLandmark(0.5 - eyes_dist/2, nose_y - 0.02, nose_z) # LEye
        landmarks[5] = MockLandmark(0.5 + eyes_dist/2, nose_y - 0.02, nose_z) # REye
        landmarks[7] = MockLandmark(0.5 - eyes_dist, nose_y, nose_z + 0.05) # LEar
        landmarks[8] = MockLandmark(0.5 + eyes_dist, nose_y, nose_z + 0.05) # REar
    else:
        # Looking Right significantly
        landmarks[2] = MockLandmark(0.6 - eyes_dist/2, nose_y - 0.02, nose_z + 0.1) 
        landmarks[5] = MockLandmark(0.6 + eyes_dist/2, nose_y - 0.02, nose_z - 0.1)
        landmarks[0] = MockLandmark(0.7, nose_y, nose_z) 
        landmarks[7] = MockLandmark(0.5, nose_y, nose_z + 0.2) 
        landmarks[8] = MockLandmark(0.55, nose_y, nose_z - 0.2) 

    # Shoulders
    landmarks[11] = MockLandmark(0.4, nose_y + 0.2, nose_z)
    landmarks[12] = MockLandmark(0.6, nose_y + 0.2, nose_z)
    
    return landmarks

class TestGestureLogic(unittest.TestCase):
    def setUp(self):
        # Configuration Mock
        self.config = Mock()
        self.config.history_length = 20
        self.config.lockout_seconds = 1
        self.config.z_proximity_limit = -0.3
        self.config.y_trigger_threshold = 0.1
        self.config.z_trigger_threshold = 0.1
        
        self.config.eye_h_offset = 0.3
        self.config.eye_v_offset_min = 0.2
        self.config.eye_v_offset_max = 0.6
        self.config.eye_tilt = 0.2
        self.config.eye_ear_z_diff = 0.15
        self.config.eye_distance = -0.2
        self.config.eye_duration = 0.1 # Short duration for testing
        self.config.eye_jitter_grace = 0.1

        self.config.presence_min_vis = 0.5
        self.config.presence_enter_frames = 3
        self.config.presence_timeout = 0.2

    def test_pose_analyzer(self):
        # Import dynamically to avoid top-level import errors before refactoring
        from services.gesture import PoseAnalyzer
        analyzer = PoseAnalyzer(self.config)
        
        # Test 1: Stable pose -> No event
        landmarks = create_mock_pose(nose_y=0.5)
        event = analyzer.process(landmarks)
        self.assertIsNone(event)
        
        # Test 2: Rapid Move Up (Standing)
        analyzer.pose_history.clear()
        # Add history (need at least 10 items)
        base_time = time.time() - 1.0
        # Fill with "Sitting" state (y=0.8)
        for i in range(10):
            analyzer.pose_history.append((base_time + i*0.05, 0.8, -0.5))
            
        
        # t=now, y=0.5 (standing up)
        landmarks = create_mock_pose(nose_y=0.5) # y decreased (0.8 -> 0.5)
        # Note: logic says delta_y = start_y - end_y = 0.8 - 0.5 = 0.3 > 0.1 (Standing)
        
        event = analyzer.process(landmarks)
        self.assertEqual(event, "Standing") # Based on logic: start - end > threshold

        # Test 3: Lockout
        # Immediate next frame shouldn't trigger
        event = analyzer.process(landmarks)
        self.assertIsNone(event)

    def test_eye_contact_analyzer(self):
        from services.gesture import EyeContactAnalyzer
        analyzer = EyeContactAnalyzer(self.config)
        
        # Test 1: Looking away -> No event
        landmarks = create_mock_pose(look_at_camera=False)
        event = analyzer.process(landmarks)
        self.assertIsNone(event)
        self.assertIsNone(analyzer.eye_contact_start_time)

        # Test 2: Looking at camera -> Start timer
        landmarks = create_mock_pose(look_at_camera=True, nose_z=self.config.eye_distance - 0.1)
        event = analyzer.process(landmarks)
        self.assertIsNone(event) # Too soon
        self.assertIsNotNone(analyzer.eye_contact_start_time)
        
        # Test 3: Maintain contact > duration -> Event
        time.sleep(self.config.eye_duration + 0.05)
        event = analyzer.process(landmarks)
        self.assertEqual(event, EventType.GESTURE_CONFIRM)
        self.assertIsNone(analyzer.eye_contact_start_time) # Should reset

    def test_person_detector(self):
        from services.gesture import PersonDetector
        detector = PersonDetector(self.config)
        
        # Test 1: No person -> No event (initially present=True in original code, but let's see refactored)
        # Assuming refactored starts with assumption or waits for detection
        # Original code: self.is_user_present = True
        
        # Frame with no landmarks
        event = detector.process([]) 
        self.assertIsNone(event) 
        
        # Wait for timeout
        time.sleep(self.config.presence_timeout + 0.05)
        event = detector.process([])
        self.assertEqual(event, EventType.USER_AWAY)
        self.assertFalse(detector.is_user_present)

        # Test 2: Person returns
        landmarks = create_mock_pose()
        # Need 'enter_frames' consecutive frames
        for _ in range(self.config.presence_enter_frames - 1):
             event = detector.process([landmarks]) # wrapping in list of poses
             self.assertIsNone(event)
        
        # Final frame triggers return
        event = detector.process([landmarks]) 
        self.assertEqual(event, EventType.USER_PRESENT)
        self.assertTrue(detector.is_user_present)

if __name__ == '__main__':
    unittest.main()
