from enum import Enum, auto
import core.logger as logger
from core.events import EventBus, EventType

logger_state = logger.get_logger(__name__)

class SystemState(Enum):
    IDLE = auto()      # Normal operation (Clock/System Info)
    MOVING = auto()    # Desk is physically moving
    PENDING_CONFIRMATION = auto()  # Posture detected, waiting for OK gesture
    LOCKED = auto()    # Optional: System is disabled (safety)

class StateMachine:
    """
    Manages the current state of the system and valid transitions.
    """
    def __init__(self, event_bus: EventBus):
        self.event_bus = event_bus
        self.current_state = SystemState.IDLE
        logger_state.info(f"StateMachine initialized in state: {self.current_state.name}")

    def transition_to(self, new_state: SystemState, context: str = ""):
        """
        Attempts to transition to a new state.
        """
        if self.current_state == new_state:
            return

        # Basic transition validation
        # Example: Can't go from MOVING to LOCKED directly without passing IDLE? 
        # (For now we'll allow all transitions but log them formally)
        
        old_state = self.current_state
        self.current_state = new_state
        
        logger_state.info(f"Transition: {old_state.name} -> {new_state.name} | Context: {context}")
        
        # We could emit a dedicated STATE_CHANGED event if needed,
        # but for now we follow the existing MOVEMENT_START/END pattern.
