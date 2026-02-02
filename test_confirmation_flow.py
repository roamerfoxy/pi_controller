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

class TestConfirmationFlow(unittest.IsolatedAsyncioTestCase):
    async def test_full_confirmation_flow(self):
        # We need to mock display and input to avoid real hardware init
        with patch('drivers.display.DisplayManager'), \
             patch('drivers.input.InputManager'), \
             patch('services.gesture.GestureService.run', return_value=None):
            
            app = AppController()
            app.event_bus.set_loop(asyncio.get_running_loop())
            
            # 1. Initial State
            self.assertEqual(app.state_machine.current_state, SystemState.IDLE)
            
            # 2. Intent detected
            preset = "Standing"
            app.event_bus.emit(EventType.DESK_PRESET_INTENT, preset)
            await asyncio.sleep(0.05)
            
            self.assertEqual(app.state_machine.current_state, SystemState.PENDING_CONFIRMATION)
            self.assertEqual(app.confirmation_window.preset_name, preset)
            
            # 3. Confirmation received
            with patch.object(app.event_bus, 'emit', wraps=app.event_bus.emit) as mock_emit:
                # Mock the actual API call to take some time
                with patch.object(app.desk_service, '_apply_preset', wraps=app.desk_service._apply_preset) as mock_apply:
                    async def slow_apply(preset_name):
                        await asyncio.sleep(0.2)
                        app.event_bus.emit(EventType.MOVEMENT_START, preset_name)
                        app.state_machine.transition_to(SystemState.IDLE)
                        app.event_bus.emit(EventType.MOVEMENT_END)
                    
                    mock_apply.side_effect = slow_apply
                    
                    app.event_bus.emit(EventType.GESTURE_CONFIRM)
                    await asyncio.sleep(0.05)
                    
                    # Should emit the actual request
                    mock_emit.assert_any_call(EventType.DESK_PRESET_REQUESTED, preset)
                    
                    # Now it should be in MOVING state (set by _on_preset_requested)
                    self.assertEqual(app.state_machine.current_state, SystemState.MOVING)
                    
                    # Wait for movement to "finish"
                    await asyncio.sleep(0.25)
                    self.assertEqual(app.state_machine.current_state, SystemState.IDLE)

    async def test_confirmation_timeout(self):
        with patch('drivers.display.DisplayManager'), \
             patch('drivers.input.InputManager'), \
             patch('services.gesture.GestureService.run', return_value=None):
            
            app = AppController()
            app.event_bus.set_loop(asyncio.get_running_loop())
            
            # Trigger intent
            app.event_bus.emit(EventType.DESK_PRESET_INTENT, "Sitting")
            await asyncio.sleep(0.05)
            self.assertEqual(app.state_machine.current_state, SystemState.PENDING_CONFIRMATION)
            
            # Manually trigger the timeout logic
            await app._wait_for_confirmation()
            self.assertEqual(app.state_machine.current_state, SystemState.IDLE)
            self.assertEqual(app.current_window_index, 0)

if __name__ == '__main__':
    unittest.main()
