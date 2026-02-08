import asyncio
import unittest
from unittest.mock import MagicMock, patch, Mock, AsyncMock
import sys
import os

# Add current directory to path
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

# Mock httpx properly for async calls
import httpx
httpx.AsyncClient = MagicMock()
mock_client = httpx.AsyncClient.return_value
mock_client.put = AsyncMock()

# Now import our classes
from core.controller import AppController
from core.events import EventBus, EventType
from core.state import StateMachine
from services.desk import DeskService
from managers.window_manager import WindowManager
from managers.service_manager import ServiceManager
from ui.movement import DeskMovementWindow

class TestUnifiedDeskService(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.event_bus = EventBus()
        self.event_bus.set_loop(asyncio.get_running_loop())
        self.state_machine = StateMachine(self.event_bus)
        
        self.display = Mock()
        self.display.width = 100
        self.display.height = 100
        self.input_manager = Mock()
        self.window_manager = WindowManager()
        self.service_manager = Mock()
        
        # Register movement window
        self.movement_window = DeskMovementWindow()
        self.window_manager.register_window("movement", self.movement_window)
        self.window_manager.register_window("clock", Mock()) # Default
        self.window_manager.set_active_window("clock")
        
        self.app = AppController(
            self.event_bus,
            self.state_machine,
            self.display,
            self.input_manager,
            self.window_manager,
            self.service_manager
        )
        
        self.desk_service = DeskService(self.event_bus, state_machine=self.state_machine)

    async def test_preset_request_triggers_ui(self):
        # 1. Initial window
        self.assertEqual(self.window_manager.active_window_name, "clock")
        
        # 2. Use a patch to capture events emitted by the bus
        with patch.object(self.event_bus, 'emit', wraps=self.event_bus.emit) as mock_emit:
            # 3. Call _apply_preset directly to wait for it
            await self.desk_service._apply_preset("Sitting")
            
            # Check if active window changed
            # AppController listens to MOVEMENT_START and switches window.
            # However, since DeskService is separated, we need to ensure AppController's listener was called.
            # EventBus dispatching is synchronous (call_soon_threadsafe) but we are in the same loop.
            # But wait, EventBus.emit uses loop.call_soon_threadsafe(self._dispatch)
            # But wait, EventBus.emit uses loop.call_soon_threadsafe(self._dispatch)
            # This schedules it. We need to yield to let it run.
            await asyncio.sleep(0.2)
            
            self.assertEqual(self.window_manager.active_window_name, "movement")
            self.assertEqual(self.movement_window.target_preset, "Sitting")
            
            mock_emit.assert_any_call(EventType.MOVEMENT_START, "Sitting")
            mock_emit.assert_any_call(EventType.MOVEMENT_END)

if __name__ == '__main__':
    unittest.main()

if __name__ == '__main__':
    unittest.main()
