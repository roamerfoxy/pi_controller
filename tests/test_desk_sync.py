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

# Mock httpx properly
import httpx
httpx.AsyncClient = MagicMock()
mock_client = httpx.AsyncClient.return_value
mock_client.put = AsyncMock()

from core.events import EventBus, EventType
from services.desk import DeskService

class TestDeskSync(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.event_bus = EventBus()
        self.event_bus.set_loop(asyncio.get_running_loop())
        # Fix: Provide a mock state machine so concurrent requests are ignored
        self.mock_state_machine = MagicMock()
        self.mock_state_machine.current_state = 1 # IDLE usually, but we want it to block if MOVING
        # Logic is: if state NOT in [IDLE, PENDING], ignore.
        # So for first request we want IDLE.
        from core.state import SystemState
        self.mock_state_machine.current_state = SystemState.IDLE
        
        def update_state(new_state, context=""):
            self.mock_state_machine.current_state = new_state
        self.mock_state_machine.transition_to.side_effect = update_state
        
        self.desk_service = DeskService(self.event_bus, state_machine=self.mock_state_machine)

    async def test_concurrent_requests_are_ignored(self):
        # 1. Mock the API call to take some time
        async def slow_put(*args, **kwargs):
            await asyncio.sleep(0.1)
            return MagicMock()
        
        mock_client.put.side_effect = slow_put
        
        # 2. Trigger two requests almost simultaneously
        # We manually call _on_preset_requested to simulate event reception
        self.desk_service._on_preset_requested("Standing")
        self.desk_service._on_preset_requested("Sitting")
        
        # 3. Wait for both tasks to settle (one should be running, one ignored)
        # Give it a tiny bit of time for the first task to set is_moving=True
        await asyncio.sleep(0.01)
        
        # 4. Check that only one API call was made
        self.assertEqual(mock_client.put.call_count, 1)
        # Fix: Check state machine instead of is_moving
        from core.state import SystemState
        self.assertEqual(self.mock_state_machine.current_state, SystemState.MOVING)
        
        # 5. Wait for the first one to finish
        await asyncio.sleep(0.15)
        # 5. Wait for the first one to finish
        await asyncio.sleep(0.15)
        self.assertEqual(self.mock_state_machine.current_state, SystemState.IDLE)
        self.assertEqual(mock_client.put.call_count, 1)

if __name__ == '__main__':
    unittest.main()
