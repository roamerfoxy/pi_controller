from gpiozero import Button
import core.logger as logger
from core.events import EventType

logger_drivers = logger.get_logger(__name__)

class InputManager:
    """
    Uses gpiozero to monitor joystick movements and buttons.
    """
    # GPIO Pins (Using BCM pin numbers)
    PINS = {
        5: "LEFT",
        26: "RIGHT",
        13: "DOWN",
        21: "BUTTON_1",
        20: "BUTTON_2",
        16: "BUTTON_3"
    }

    def __init__(self, event_bus):
        from core.config import config
        self.event_bus = event_bus
        self.buttons = []
        
        pins = config.get('hardware.input.pins', self.PINS)
        
        for pin, event_name in pins.items():
            btn = Button(pin, pull_up=True, bounce_time=0.2)
            btn.when_pressed = self._get_handler(event_name)
            self.buttons.append(btn)
        
        logger_drivers.info("InputManager initialized with gpiozero Buttons and EventBus")

    def _get_handler(self, event_name):
        """
        Returns a closure that emits an event to the event_bus.
        """
        def handler():
            logger_drivers.debug(f"Input event detected: {event_name}")
            self.event_bus.emit(EventType.INPUT_EVENT, event_name)
        return handler

    def cleanup(self):
        """
        Closes all button connections.
        """
        for btn in self.buttons:
            btn.close()
        logger_drivers.info("InputManager resources cleaned up")
