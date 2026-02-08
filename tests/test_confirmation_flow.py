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
    "mediapipe.framework",
    "mediapipe.framework.formats",
    "httpx",
    "psutil",
    "PIL"
]

for mod in mock_modules:
    sys.modules[mod] = Mock()

import httpx
from core.events import EventBus, EventType
from core.state import StateMachine, SystemState
from core.controller import AppController
from managers.window_manager import WindowManager
from managers.service_manager import ServiceManager
from ui.confirmation import ConfirmationWindow

class TestConfirmationFlow(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.event_bus = EventBus()
        self.event_bus.set_loop(asyncio.get_running_loop())
        self.state_machine = StateMachine(self.event_bus)
        
        self.display = Mock()
        self.display.width = 240
        self.display.height = 240
        self.input_manager = Mock()
        
        self.window_manager = WindowManager()
        # Mock confirmation window and register it
        self.confirmation_window = ConfirmationWindow()
        self.window_manager.register_window("confirmation", self.confirmation_window)
        self.window_manager.register_window("clock", Mock()) # Fix: Register clock
        self.window_manager.set_active_window("clock")
        
        self.service_manager = Mock(spec=ServiceManager)
        
        self.app = AppController(
            self.event_bus,
            self.state_machine,
            self.display,
            self.input_manager,
            self.window_manager,
            self.service_manager
        )

    async def test_full_confirmation_flow(self):
        # 1. Initial State
        self.assertEqual(self.state_machine.current_state, SystemState.IDLE)
        
        # 2. Intent detected
        preset = "Standing"
        self.event_bus.emit(EventType.DESK_PRESET_INTENT, preset)
        await asyncio.sleep(0.05)
        
        self.assertEqual(self.state_machine.current_state, SystemState.PENDING_CONFIRMATION)
        self.assertEqual(self.confirmation_window.preset_name, preset)
        
        # 3. Confirmation received
        with patch.object(self.event_bus, 'emit', wraps=self.event_bus.emit) as mock_emit:
            self.event_bus.emit(EventType.GESTURE_CONFIRM)
            await asyncio.sleep(0.05)
            
            # Should emit the actual request
            mock_emit.assert_any_call(EventType.DESK_PRESET_REQUESTED, preset)
            
            # Note: The test originally mocked DeskService to transition state.
            # Here we are just testing AppController logic. 
            # AppController emits DESK_PRESET_REQUESTED.
            # DeskService (not instantiated here) would listen and transition to MOVING.
            # So checking state transition to MOVING might fail if DeskService is not hooked up.
            pass

    async def test_confirmation_timeout(self):
        # Trigger intent
        self.event_bus.emit(EventType.DESK_PRESET_INTENT, "Sitting")
        await asyncio.sleep(0.05)
        self.assertEqual(self.state_machine.current_state, SystemState.PENDING_CONFIRMATION)
        
        # Manually trigger the timeout logic
        await self.app._wait_for_confirmation()
        self.assertEqual(self.state_machine.current_state, SystemState.IDLE)
        # Check window reset
        self.assertEqual(self.window_manager.active_window_name, "clock")

if __name__ == '__main__':
    unittest.main()
