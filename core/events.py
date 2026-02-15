import asyncio
from enum import Enum, auto
from typing import Callable, Dict, List, Any
import core.logger as logger

logger_events = logger.get_logger(__name__)

class EventType(Enum):
    INPUT_EVENT = auto()           # Button presses, joystick moves
    MOVEMENT_START = auto()        # Desk movement started
    MOVEMENT_END = auto()          # Desk movement ended
    DESK_PRESET_REQUESTED = auto() # Request to change desk height
    DESK_PRESET_INTENT = auto()    # Posture detected, waiting for confirmation
    GESTURE_CONFIRM = auto()       # OK gesture detected
    STANDING_REMINDER = auto()     # Reminder to stand up after sitting too long
    POSTURE_CHANGED = auto()       # Posture changed (sitting/standing)
    USER_PRESENT = auto()          # User detected at the desk
    USER_AWAY = auto()             # User no longer detected at the desk

class EventBus:
    """
    A simple thread-safe Event Bus for decoupling components.
    """
    def __init__(self):
        self.subscribers: Dict[EventType, List[Callable]] = {
            etype: [] for etype in EventType
        }
        self._loop = None

    def set_loop(self, loop: asyncio.AbstractEventLoop):
        """Sets the event loop to use for thread-safe dispatch."""
        self._loop = loop

    def subscribe(self, event_type: EventType, callback: Callable):
        """Register a callback for a specific event type."""
        if callback not in self.subscribers[event_type]:
            self.subscribers[event_type].append(callback)
            logger_events.debug(f"Subscribed {callback.__name__} to {event_type.name}")

    def emit(self, event_type: EventType, *args, **kwargs):
        """
        Emit an event. If from a thread, uses call_soon_threadsafe 
        to ensure callbacks run on the main event loop.
        """
        if self._loop:
            self._loop.call_soon_threadsafe(self._dispatch, event_type, *args, **kwargs)
        else:
            # Fallback if loop not set yet (should not happen in production)
            self._dispatch(event_type, *args, **kwargs)

    def _dispatch(self, event_type: EventType, *args, **kwargs):
        """Executes all registered callbacks for the event type."""
        logger_events.debug(f"Dispatching event {event_type.name} with args={args}, kwargs={kwargs}")
        for callback in self.subscribers[event_type]:
            try:
                callback(*args, **kwargs)
            except Exception as e:
                logger_events.error(f"Error in event callback {callback.__name__}: {e}", exc_info=True)
