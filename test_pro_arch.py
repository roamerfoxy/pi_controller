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
    "psutil",
    "PIL"
]

for mod in mock_modules:
    sys.modules[mod] = Mock()

import httpx
import core.logger as logger

from core.config import config
from core.state import StateMachine, SystemState
from core.events import EventBus
from services.desk import DeskService

class TestProArchitecture(unittest.IsolatedAsyncioTestCase):
    def test_config_loading(self):
        print(f"DEBUG: Internal config state: {config._config}")
        # We know we just wrote config.yaml
        frame_rate = config.get('system.frame_rate')
        self.assertEqual(frame_rate, 10)
        
        api_url = config.get('desk.api_url')
        self.assertEqual(api_url, "http://raspb-home-server.local:8000/desk/preset")

    async def test_state_machine_integration(self):
        event_bus = EventBus()
        event_bus.set_loop(asyncio.get_running_loop())
        state_machine = StateMachine(event_bus)
        
        # Mock httpx properly
        mock_response = MagicMock(spec=httpx.Response)
        mock_response.status_code = 200
        mock_response.raise_for_status = MagicMock()
        
        with patch('httpx.AsyncClient') as mock_client_class:
            mock_client = mock_client_class.return_value
            mock_client.put = AsyncMock(return_value=mock_response)
            
            desk_service = DeskService(event_bus, state_machine=state_machine)
            
            # Initial state
            self.assertEqual(state_machine.current_state, SystemState.IDLE)
            
            # Trigger movement (simulated)
            desk_service._on_preset_requested("Standing")
            self.assertEqual(state_machine.current_state, SystemState.MOVING)
            
            # Wait for movement task to finish
            await asyncio.sleep(0.05)
            self.assertEqual(state_machine.current_state, SystemState.IDLE)

if __name__ == '__main__':
    unittest.main()
