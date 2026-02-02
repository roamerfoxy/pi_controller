import asyncio
import time
import core.logger as logger
from PIL import Image, ImageDraw

from drivers.display import DisplayManager
from drivers.input import InputManager
from ui.clock import DateTimeWindow
from ui.system import SystemStatusWindow
from ui.movement import DeskMovementWindow
from ui.confirmation import ConfirmationWindow
from services.gesture import GestureService, Config as GestureConfig
from services.desk import DeskService
from core.events import EventType
from core.state import SystemState

# logger
logger_app = logger.get_logger(__name__)

class AppController:
    """
    Main Loop: Manages the frame rate and overall lifecycle.
    State: Keeps track of the currently active window.
    Coordination: Connects input events to window switching logic.
    """
    def __init__(self):
        from core.events import EventBus
        from core.config import config
        from core.state import StateMachine
        
        self.event_bus = EventBus()
        self.state_machine = StateMachine(self.event_bus)
        
        self.display = DisplayManager()
        self.input = InputManager(self.event_bus)
        
        self.movement_window = DeskMovementWindow()
        self.confirmation_window = ConfirmationWindow()
        self.windows = [
            DateTimeWindow(),
            SystemStatusWindow(),
            self.movement_window,
            self.confirmation_window
        ]
        self.current_window_index = 0
        self.running = True
        self.frame_rate = config.get('system.frame_rate', 10)
        self._loop = None
        self._confirmation_task = None
        
        # Initialize DeskService
        self.desk_service = DeskService(self.event_bus, state_machine=self.state_machine)
        
        # Initialize GestureService with EventBus
        gesture_config = GestureConfig()
        self.gesture_service = GestureService(gesture_config, self.event_bus)
        self.gesture_service.set_state_machine(self.state_machine)
        
        # Subscribe to events
        self.event_bus.subscribe(EventType.INPUT_EVENT, self._handle_input_event)
        self.event_bus.subscribe(EventType.MOVEMENT_START, self._handle_movement_start)
        self.event_bus.subscribe(EventType.MOVEMENT_END, self._handle_movement_end)
        self.event_bus.subscribe(EventType.DESK_PRESET_INTENT, self._handle_preset_intent)
        self.event_bus.subscribe(EventType.GESTURE_CONFIRM, self._handle_gesture_confirm)
        
        logger_app.info("AppController initialized with EventBus")

    def _handle_input_event(self, event):
        """
        Subscriber for INPUT_EVENT.
        """
        # If in confirmation, any button overrides or cancels?
        # For now, let's allow navigation to switch windows which effectively cancels
        
        if event == "LEFT":
            self.current_window_index = (self.current_window_index - 1) % len(self.windows)
            self._cancel_confirmation()
        elif event == "RIGHT":
            self.current_window_index = (self.current_window_index + 1) % len(self.windows)
            self._cancel_confirmation()
        elif event == "DOWN":
            self.current_window_index = 0  # Revert to first window
            self._cancel_confirmation()
        elif event == "BUTTON_1":
            logger_app.info("BUTTON_1 pressed: triggering desk preset 'Focus'")
            self.event_bus.emit(EventType.DESK_PRESET_REQUESTED, "Focus")
        elif event == "BUTTON_2":
            logger_app.info("BUTTON_2 pressed: triggering desk preset 'Standing'")
            self.event_bus.emit(EventType.DESK_PRESET_REQUESTED, "Standing")
        elif event == "BUTTON_3":
            logger_app.info("BUTTON_3 pressed: triggering desk preset 'Sitting'")
            self.event_bus.emit(EventType.DESK_PRESET_REQUESTED, "Sitting")
        
        # Pass event to active window
        self.windows[self.current_window_index].handle_input(event)

    def _handle_preset_intent(self, preset_name):
        if self.state_machine.current_state != SystemState.IDLE:
            return

        logger_app.info(f"Gesture intent detected for {preset_name}. Waiting for confirmation...")
        self.state_machine.transition_to(SystemState.PENDING_CONFIRMATION)
        
        self.confirmation_window.reset(preset_name)
        self.current_window_index = self.windows.index(self.confirmation_window)
        
        # Start timeout timer
        self._cancel_confirmation()
        self._confirmation_task = asyncio.create_task(self._wait_for_confirmation())

    def _handle_gesture_confirm(self):
        if self.state_machine.current_state != SystemState.PENDING_CONFIRMATION:
            return

        logger_app.info("Gesture confirmation received. Triggering movement.")
        preset = self.confirmation_window.preset_name
        self._cancel_confirmation()
        
        # Emit the actual request
        self.event_bus.emit(EventType.DESK_PRESET_REQUESTED, preset)

    def _cancel_confirmation(self):
        if self._confirmation_task:
            self._confirmation_task.cancel()
            self._confirmation_task = None

    async def _wait_for_confirmation(self):
        try:
            await asyncio.sleep(10.0)
            logger_app.info("Confirmation timed out. Reverting to IDLE.")
            self.state_machine.transition_to(SystemState.IDLE)
            self.current_window_index = 0
        except asyncio.CancelledError:
            pass

    def _handle_movement_start(self, preset_name):
        logger_app.info(f"Desk movement started to {preset_name}, switching to movement window")
        self.movement_window.set_preset(preset_name)
        self.current_window_index = self.windows.index(self.movement_window)

    def _handle_movement_end(self):
        logger_app.info("Desk movement ended, switching back to time window")
        self.current_window_index = 0 # DateTimeWindow

    async def run(self):
        """
        Main Loop: Manages the frame rate and overall lifecycle.
        """
        self._loop = asyncio.get_running_loop()
        self.event_bus.set_loop(self._loop)
        logger_app.info("Starting main loop")
        
        # Start GestureService
        asyncio.create_task(self.gesture_service.run())
        
        try:
            while self.running:
                start_time = time.time()
                
                # Setup canvas
                image = Image.new("RGB", (self.display.width, self.display.height), "black")
                draw = ImageDraw.Draw(image)
                
                # Draw active window
                active_window = self.windows[self.current_window_index]
                active_window.draw(draw, self.display.width, self.display.height)
                
                # Flush to display
                self.display.flush(image)
                
                # Maintain frame rate
                elapsed = time.time() - start_time
                sleep_time = max(0, (1.0 / self.frame_rate) - elapsed)
                await asyncio.sleep(sleep_time)
        except asyncio.CancelledError:
            logger_app.info("Main loop cancelled")
        except KeyboardInterrupt:
            logger_app.info("Main loop interrupted by user")
        finally:
            await self.cleanup()

    async def cleanup(self):
        logger_app.info("Cleaning up resources")
        self._cancel_confirmation()
        await self.desk_service.cleanup()
        self.display.cleanup()
        self.input.cleanup()
