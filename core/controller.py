import asyncio
import time
import core.logger as logger
from PIL import Image, ImageDraw

from core.events import EventType
from core.state import SystemState

# logger
logger_app = logger.get_logger(__name__)

class AppController:
    """
    Main Loop: Manages the frame rate and overall lifecycle.
    State: Keeps track of the currently active window via WindowManager.
    Coordination: Connects input events to window switching logic.
    """
    def __init__(self, event_bus, state_machine, display, input_manager, window_manager, service_manager):
        self.event_bus = event_bus
        self.state_machine = state_machine
        self.display = display
        self.input = input_manager
        self.window_manager = window_manager
        self.service_manager = service_manager
        
        self.running = True
        self.frame_rate = 10 # Could be injected from config, but hardcoding default for now
        self._loop = None
        self._loop = None
        self._confirmation_task = None
        self.tasks = set()
        
        # Window navigation order
        self.window_order = ["clock", "system"]
        # Note: 'movement' and 'confirmation' are special state-triggered windows, 
        # but in the original code they were part of the cycle.
        # To maintain exact behavior, we include them if they were reachable via NEXT/PREV.
        # Original: windows = [DateTime, SystemStatus, Movement, Confirmation]
        # Navigation logic in original: 
        # LEFT/RIGHT cycles through ALL of them.
        self.window_order = ["clock", "system", "movement", "confirmation"]
        
        # Subscribe to events
        self.event_bus.subscribe(EventType.INPUT_EVENT, self._handle_input_event)
        self.event_bus.subscribe(EventType.MOVEMENT_START, self._handle_movement_start)
        self.event_bus.subscribe(EventType.MOVEMENT_END, self._handle_movement_end)
        self.event_bus.subscribe(EventType.DESK_PRESET_INTENT, self._handle_preset_intent)
        self.event_bus.subscribe(EventType.GESTURE_CONFIRM, self._handle_gesture_confirm)
        self.event_bus.subscribe(EventType.STANDING_REMINDER, self._handle_standing_reminder)
        self.event_bus.subscribe(EventType.POSTURE_CHANGED, self._handle_posture_changed)
        self.event_bus.subscribe(EventType.USER_AWAY, self._handle_user_away)
        self.event_bus.subscribe(EventType.USER_PRESENT, self._handle_user_present)
        
        logger_app.info("AppController initialized with Injected Dependencies")

    def _get_current_window_index(self):
        current_name = self.window_manager.active_window_name
        if current_name in self.window_order:
            return self.window_order.index(current_name)
        return 0

    def _handle_input_event(self, event):
        """
        Subscriber for INPUT_EVENT.
        """
        current_index = self._get_current_window_index()
        
        if event == "LEFT":
            new_index = (current_index - 1) % len(self.window_order)
            self.window_manager.set_active_window(self.window_order[new_index])
            self._cancel_confirmation()
        elif event == "RIGHT":
            new_index = (current_index + 1) % len(self.window_order)
            self.window_manager.set_active_window(self.window_order[new_index])
            self._cancel_confirmation()
        elif event == "DOWN":
            self.window_manager.set_active_window(self.window_order[0]) # Revert to first window (clock)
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
        self.window_manager.handle_input(event)

    def _handle_preset_intent(self, preset_name):
        if self.state_machine.current_state != SystemState.IDLE:
            return

        logger_app.info(f"Gesture intent detected for {preset_name}. Waiting for confirmation...")
        self.state_machine.transition_to(SystemState.PENDING_CONFIRMATION, context=f"Intent: {preset_name}")
        
        # Configure confirmation window
        confirmation_window = self.window_manager.windows.get("confirmation")
        if confirmation_window:
            confirmation_window.reset(preset_name)
            self.window_manager.set_active_window("confirmation")
        
        # Start timeout timer
        self._cancel_confirmation()
        self._confirmation_task = asyncio.create_task(self._wait_for_confirmation())

    def _handle_gesture_confirm(self):
        if self.state_machine.current_state != SystemState.PENDING_CONFIRMATION:
            return

        logger_app.info("Gesture confirmation received. Triggering movement.")
        
        preset = "Unknown"
        confirmation_window = self.window_manager.windows.get("confirmation")
        if confirmation_window:
            preset = confirmation_window.preset_name
            
        self._cancel_confirmation()
        
        # Emit the actual request
        self.event_bus.emit(EventType.DESK_PRESET_REQUESTED, preset)

    def _cancel_confirmation(self):
        if self._confirmation_task:
            self._confirmation_task.cancel()
            self._confirmation_task = None
            # If we were in PENDING_CONFIRMATION, should we revert state?
            # The timeout handler does it. Manual navigation does it (by side effect).
            # But explicit cancel might need state revert if not handled elsewhere.
            # Logic from original:
            # Navigation -> _cancel_confirmation -> (does not revert state explicitly here, but maybe expects IDLE?)
            # Actually original just cancelled task.
            pass

    async def _wait_for_confirmation(self):
        try:
            await asyncio.sleep(10.0)
            logger_app.info("Confirmation timed out. Reverting to IDLE.")
            self.state_machine.transition_to(SystemState.IDLE, context="Timeout")
            self.window_manager.set_active_window("clock")
        except asyncio.CancelledError:
            pass

    def _handle_movement_start(self, preset_name):
        logger_app.info(f"Desk movement started to {preset_name}, switching to movement window")
        
        movement_window = self.window_manager.windows.get("movement")
        if movement_window:
            movement_window.set_preset(preset_name)
            self.window_manager.set_active_window("movement")

    def _handle_movement_end(self):
        logger_app.info("Desk movement ended, switching back to time window")
        self.window_manager.set_active_window("clock")
    
    def _handle_standing_reminder(self, minutes_sitting: int):
        """Handle standing reminder event by switching to reminder window."""
        logger_app.info(f"Standing reminder triggered (sitting for {minutes_sitting} minutes)")
        
        # Update reminder window with duration
        reminder_window = self.window_manager.windows.get("reminder")
        if reminder_window:
            reminder_window.set_duration(minutes_sitting)
            self.window_manager.set_active_window("reminder")
    
    def _handle_posture_changed(self, posture: str):
        """Handle posture change event."""
        logger_app.info(f"Posture changed to: {posture}")
        
        # If user stands up while reminder is showing, dismiss it
        if posture == "Standing" and self.window_manager.active_window_name == "reminder":
            logger_app.info("User stood up - dismissing reminder")
            self.window_manager.set_active_window("clock")

    def _handle_user_away(self):
        # Only switch to privacy if we are safely idle or just clock/status
        # Use a list of 'safe' windows to interrupt
        safe_windows = ["clock", "status", "welcome", "reminder"]
        if self.window_manager.active_window_name in safe_windows:
            self.window_manager.set_active_window("privacy")

    def _handle_user_present(self):
        # If we are in privacy mode, show welcome
        if self.window_manager.active_window_name == "privacy":
             # Reset welcome window timer naturally happens if we check start_time in loop
             # checking start time in loop needs modification if we want to reset it explicitly
             # But let's just switch to it.
             self.window_manager.windows["welcome"].reset()
             self.window_manager.set_active_window("welcome")

    async def run(self):
        """
        Main Loop: Manages the frame rate and overall lifecycle.
        """
        self._loop = asyncio.get_running_loop()
        self.event_bus.set_loop(self._loop)
        logger_app.info("Starting main loop")
        
    async def _main_loop(self):
        # Start services safely
        t1 = asyncio.create_task(self.gesture_service.run())
        t2 = asyncio.create_task(self.sitting_tracker.run())
        self.tasks.add(t1)
        self.tasks.add(t2)
        
        # Add done callbacks to discard them if they finish (optional but good practice)
        t1.add_done_callback(self.tasks.discard)
        t2.add_done_callback(self.tasks.discard)
        
        try:
            while self.running:
                start_time = time.time()
                
                # Check for Welcome Window Timeout
                if self.window_manager.active_window_name == "welcome":
                     if time.time() - self.window_manager.windows["welcome"].start_time > 4.0: # 4 seconds
                         self.window_manager.set_active_window("clock")
                
                # Setup canvas
                image = Image.new("RGB", (self.display.width, self.display.height), "black")
                draw = ImageDraw.Draw(image)
                
                # Draw active window via WindowManager
                self.window_manager.draw(draw, self.display.width, self.display.height)
                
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
        
        # Stop Services
        await self.service_manager.stop_all()
        
        # Cancel background tasks
        for task in self.tasks:
            task.cancel()
        if self.tasks:
            await asyncio.gather(*self.tasks, return_exceptions=True)
        
        # Cleanup Drivers
        self.display.cleanup()
        self.input.cleanup()
