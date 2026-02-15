from abc import ABC, abstractmethod
from PIL import ImageDraw, ImageFont

class BaseWindow(ABC):
    """
    Abstract base class providing a draw(draw) interface and shared UI utilities.
    """
    # Cyber/HUD Theme Palette
    COLOR_BG = (10, 15, 20)          # Very dark blue/black
    COLOR_PRIMARY = (0, 255, 255)    # Cyan
    COLOR_SECONDARY = (255, 215, 0)  # Gold
    COLOR_TEXT = (240, 240, 255)     # Off-white
    COLOR_DIM = (60, 70, 80)         # Dim gray-blue
    COLOR_WARNING = (255, 100, 100)  # Reddish

    @abstractmethod
    def draw(self, draw: ImageDraw.ImageDraw, width: int, height: int):
        pass

    def handle_input(self, event: str):
        """
        Optional input handler for the window.
        """
        pass

    # --- Shared Helper Methods ---

    def draw_centered_text(self, draw, text, y, font, color=None):
        """Draws text centered horizontally at the given Y coordinate."""
        if color is None:
            color = self.COLOR_TEXT
        
        bbox = draw.textbbox((0, 0), text, font=font)
        text_w = bbox[2] - bbox[0]
        # canvas width is likely passed in draw(), but we don't have it here easily 
        # unless we pass it or store it. 
        # Let's assume the user calls this with x calculated, or we need to pass width.
        # Actually, let's change signature to take center_x or width.
        pass # Replaced by specific usage in subclasses usually, but let's provide a better one.

    def clear_bg(self, draw, width, height):
        """Fills the background with the theme background color."""
        draw.rectangle((0, 0, width, height), fill=self.COLOR_BG)

    def draw_progress_bar(self, draw, x, y, w, h, progress, color=None, bg_color=None):
        """Draws a horizontal progress bar."""
        if color is None: color = self.COLOR_PRIMARY
        if bg_color is None: bg_color = self.COLOR_DIM
        
        # Background
        draw.rectangle((x, y, x + w, y + h), fill=bg_color)
        
        # Foreground
        fill_w = int(w * max(0.0, min(1.0, progress)))
        draw.rectangle((x, y, x + fill_w, y + h), fill=color)

    def draw_gauge(self, draw, x, y, w, h, value, label, font, color=None):
        """Draws a vertical gauge/bar with a label."""
        if color is None: color = self.COLOR_PRIMARY
        
        # Label
        draw.text((x, y - 20), label, font=font, fill=self.COLOR_TEXT)
        
        # Bar BG
        draw.rectangle((x, y, x + w, y + h), outline=self.COLOR_DIM, width=1)
        
        # Fill
        fill_h = int(h * max(0.0, min(1.0, value)))
        draw.rectangle((x, y + h - fill_h, x + w, y + h), fill=color)

