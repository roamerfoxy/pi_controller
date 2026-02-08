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
from core.events import EventBus
from core.state import StateMachine
from managers.window_manager import WindowManager
from managers.service_manager import ServiceManager
from ui.clock import DateTimeWindow

class TestRefactoredStructure(unittest.TestCase):
    def setUp(self):
        self.event_bus = EventBus()
        self.state_machine = StateMachine(self.event_bus)
        self.display = Mock()
        self.display.width = 100
        self.display.height = 100
        self.input_manager = Mock()
        self.window_manager = WindowManager()
        self.service_manager = Mock()
        
        # Register windows
        self.window_manager.register_window("clock", DateTimeWindow())
        self.window_manager.set_active_window("clock")
        
        self.app = AppController(
            self.event_bus,
            self.state_machine,
            self.display,
            self.input_manager,
            self.window_manager,
            self.service_manager
        )
        self.app._loop = asyncio.new_event_loop()
        self.app.event_bus.set_loop(self.app._loop)

    def test_startup_integration(self):
        # Verify subscribers are active in the new structure
        subscribers = self.app.event_bus.subscribers
        self.assertTrue(len(subscribers[EventType.INPUT_EVENT]) > 0)
        self.assertTrue(len(subscribers[EventType.MOVEMENT_START]) > 0)
        
        # Verify windows are initialized via WindowManager
        active_window = self.app.window_manager.get_active_window()
        self.assertIsInstance(active_window, DateTimeWindow)

if __name__ == '__main__':
    unittest.main()
