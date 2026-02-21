import time
import math
from PIL import ImageDraw
from ui.base import BaseWindow
from ui.theme import Theme

class DeskMovementWindow(BaseWindow):
    def __init__(self, preset_name=""):
        self.preset_name = preset_name
        Theme.load_fonts()

    def set_preset(self, preset_name):
        self.preset_name = preset_name

    def draw(self, draw: ImageDraw.ImageDraw, width: int, height: int):
        Theme.draw_bg(draw, width, height)
        
        is_up = "stand" in self.preset_name.lower() or "focus" in self.preset_name.lower()
        
        # Layout: Giant Arrow in Circle
        cx, cy = width // 2, height // 2 - 20
        radius = 60
        
        # Draw Circle Background
        draw.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), fill=Theme.GRAY_6)
        
        # Animate Arrow position
        t = time.time()
        offset = int(math.sin(t * 8) * 10)
        
        arrow_color = Theme.ACTIVE # Blue
        
        # Draw Arrow
        # Simple Triangle
        size = 25
        if is_up:
            pt1 = (cx, cy - size - offset)
            pt2 = (cx - size, cy + size - offset)
            pt3 = (cx + size, cy + size - offset)
        else:
            pt1 = (cx, cy + size + offset)
            pt2 = (cx - size, cy - size + offset)
            pt3 = (cx + size, cy - size + offset)
            
        draw.polygon([pt1, pt2, pt3], fill=arrow_color)
        
        # Text
        Theme.center_text(draw, width, height - 50, self.preset_name, Theme.font("large"), fill=Theme.WHITE)
        Theme.center_text(draw, width, height - 70, "Moving to", Theme.font("tiny"), fill=Theme.GRAY_TEXT)


