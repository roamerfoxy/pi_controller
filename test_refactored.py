import asyncio
import unittest
from unittest.mock import MagicMock, patch, Mock
import sys
import os

# Add current directory to path so imports work correctly
sys.path.append(os.getcwd())

# Mock dependencies
mock_modules = [
    "luma.core.interface.serial",
    "luma.lcd.device",
    "luma.core.render",
    "gpiozero",
    "lgpio",
    "RPi.GPIO",
    "cv2",
    "mediapipe",
    "mediapipe.tasks",
    "mediapipe.tasks.python",
    "mediapipe.tasks.python.vision",
    "mediapipe.python.solutions.drawing_utils",
    "mediapipe.python.solutions.pose",
    "mediapipe.framework.formats",
    "httpx",
    "psutil",
    "PIL"
]

for mod in mock_modules:
    sys.modules[mod] = Mock()

# Now import our classes from the NEW structure
from core.controller import AppController
from core.events import EventType

class TestRefactoredStructure(unittest.TestCase):
    def setUp(self):
        with patch('drivers.display.DisplayManager'), \
             patch('drivers.input.InputManager'), \
             patch('services.gesture.vision.PoseLandmarker'):
            self.app = AppController()
            self.app._loop = asyncio.get_event_loop()
            self.app.event_bus.set_loop(self.app._loop)

    def test_startup_integration(self):
        # Verify subscribers are active in the new structure
        subscribers = self.app.event_bus.subscribers
        self.assertTrue(len(subscribers[EventType.INPUT_EVENT]) > 0)
        self.assertTrue(len(subscribers[EventType.MOVEMENT_START]) > 0)
        
        # Verify windows are initialized
        from ui.clock import DateTimeWindow
        self.assertIsInstance(self.app.windows[0], DateTimeWindow)

if __name__ == '__main__':
    unittest.main()
