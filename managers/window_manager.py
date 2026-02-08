from core.logger import get_logger
from PIL import ImageDraw

logger = get_logger(__name__)

class WindowManager:
    """
    Manages the lifecycle and switching of UI windows.
    """
    def __init__(self):
        self.windows = {}
        self.active_window_name = None
        
    def register_window(self, name: str, window):
        """
        Registers a window instance with a unique name.
        """
        self.windows[name] = window
        logger.info(f"Window registered: {name}")
        
    def set_active_window(self, name: str):
        """
        Sets the active window by name.
        """
        if name in self.windows:
            self.active_window_name = name
            logger.info(f"Active window switched to: {name}")
        else:
            logger.error(f"Attempted to switch to unknown window: {name}")
            
    def get_active_window(self):
        """
        Returns the currently active window instance.
        """
        return self.windows.get(self.active_window_name)

    def handle_input(self, event):
        """
        Delegates input handling to the active window.
        """
        active_window = self.get_active_window()
        if active_window:
            active_window.handle_input(event)
            
    def draw(self, draw: ImageDraw.ImageDraw, width: int, height: int):
        """
        Delegates drawing to the active window.
        """
        active_window = self.get_active_window()
        if active_window:
            active_window.draw(draw, width, height)
