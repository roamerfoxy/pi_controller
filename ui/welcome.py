import time
from ui.base import BaseWindow
from ui.theme import Theme
from PIL import ImageDraw

class WelcomeWindow(BaseWindow):
    def __init__(self, message="Hello"):
        self.message = message
        self.start_time = time.time()
        self.duration = 4.0
        Theme.load_fonts()

    def reset(self, message="Hello"):
        self.message = message
        self.start_time = time.time()
        
    def draw(self, draw: ImageDraw.ImageDraw, width: int, height: int):
        Theme.draw_bg(draw, width, height)
        
        elapsed = time.time() - self.start_time
        
        # Simple Opacity Fade In
        # Text color interpolates Black -> White
        alpha = min(1.0, elapsed / 1.5)
        
        val = int(255 * alpha)
        color = (val, val, val)
        
        Theme.center_text(draw, width, (height // 2) - 30, self.message, Theme.font("huge"), fill=color)
        
        # Subtext
        if elapsed > 1.0:
            sub_alpha = min(1.0, (elapsed - 1.0) / 1.5)
            s_val = int(255 * sub_alpha)
            # Blue accent? Or just gray.
            # Apple "Hello" screen usually cycles languages or just clean text.
            s_color = (s_val, s_val, s_val)
            Theme.center_text(draw, width, (height // 2) + 40, "Swipe up to open", Theme.font("small"), fill=s_color)


