import asyncio
from core.events import EventBus
from core.state import StateMachine
from core.config import config
from drivers.display import DisplayManager
from drivers.input import InputManager
from services.desk import DeskService
from services.gesture import GestureService, Config as GestureConfig
from services.sitting_tracker import SittingTracker
from managers.window_manager import WindowManager
from managers.service_manager import ServiceManager
from core.controller import AppController
from ui.clock import DateTimeWindow
from ui.system import SystemStatusWindow
from ui.movement import DeskMovementWindow
from ui.confirmation import ConfirmationWindow
from ui.reminder import ReminderWindow

class DependencyContainer:
    """
    Central dependency injection container.
    Responsible for bootstrapping and wiring up the application components.
    """
    def __init__(self):
        self._app = None
        
    def create_app(self) -> AppController:
        """
        Creates and returns the fully assembled AppController.
        """
        # 1. Core Infrastructure
        event_bus = EventBus()
        state_machine = StateMachine(event_bus)
        
        # 2. Managers
        window_manager = WindowManager()
        service_manager = ServiceManager()
        
        # 3. Drivers
        # Note: DisplayManager loads its own config defaults if not provided
        display = DisplayManager()
        input_manager = InputManager(event_bus)
        
        # 4. Services
        # Desk Service
        desk_service = DeskService(event_bus, state_machine=state_machine)
        service_manager.register_service(desk_service)
        
        # Gesture Service
        gesture_config = GestureConfig()
        gesture_service = GestureService(gesture_config, event_bus)
        gesture_service.set_state_machine(state_machine)
        service_manager.register_service(gesture_service)
        
        # Sitting Tracker Service
        sitting_tracker = SittingTracker(event_bus, config)
        service_manager.register_service(sitting_tracker)
        
        # 5. UI Windows
        # Register windows with WindowManager
        # Note: Some windows might need dependencies injected in the future
        window_manager.register_window("clock", DateTimeWindow())
        window_manager.register_window("system", SystemStatusWindow())
        
        movement_window = DeskMovementWindow()
        window_manager.register_window("movement", movement_window)
        
        confirmation_window = ConfirmationWindow()
        window_manager.register_window("confirmation", confirmation_window)
        
        reminder_window = ReminderWindow()
        window_manager.register_window("reminder", reminder_window)
        
        from ui.privacy import PrivacyWindow
        privacy_window = PrivacyWindow()
        window_manager.register_window("privacy", privacy_window)
        
        from ui.welcome import WelcomeWindow
        welcome_window = WelcomeWindow()
        window_manager.register_window("welcome", welcome_window)
        
        # Set initial window
        window_manager.set_active_window("clock") 
        
        # 6. App Controller
        # We need to modify AppController to accept these dependencies
        # For now, we will assume AppController is refactored to accept them
        # or we update AppController next.
        
        # We'll pass the components needed for the main loop
        app = AppController(
            event_bus=event_bus,
            state_machine=state_machine,
            display=display,
            input_manager=input_manager,
            window_manager=window_manager,
            service_manager=service_manager
        )
        
        self._app = app
        return app
