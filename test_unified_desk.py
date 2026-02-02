import asyncio
import unittest
from unittest.mock import MagicMock, patch, Mock, AsyncMock
import sys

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

# Mock httpx properly for async calls
import httpx
httpx.AsyncClient = MagicMock()
mock_client = httpx.AsyncClient.return_value
mock_client.put = AsyncMock()

# Now import our classes
from pi_controller import AppController
from events import EventType
from desk_service import DeskService

class TestUnifiedDeskService(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        with patch('drivers.DisplayManager'), patch('drivers.InputManager'), patch('gesture_service.vision.PoseLandmarker'):
            self.app = AppController()
            self.app._loop = asyncio.get_running_loop()
            self.app.event_bus.set_loop(self.app._loop)

    async def test_preset_request_triggers_ui(self):
        # 1. Initial window
        self.assertEqual(self.app.current_window_index, 0)
        
        # 2. Use a patch to capture events emitted by the bus
        with patch.object(self.app.event_bus, 'emit', wraps=self.app.event_bus.emit) as mock_emit:
            # 3. Call _apply_preset directly to wait for it
            await self.app.desk_service._apply_preset("Sitting")
            
            # Check if current_window_index changed during the process
            # (Note: AppController's _handle_movement_start would have been called)
            # Find MOVEMENT_START call
            mock_emit.assert_any_call(EventType.MOVEMENT_START, "Sitting")
            # Check for MOVEMENT_END
            mock_emit.assert_any_call(EventType.MOVEMENT_END)

if __name__ == '__main__':
    unittest.main()

if __name__ == '__main__':
    unittest.main()
