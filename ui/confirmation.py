import time
import math
from PIL import ImageDraw
from ui.base import BaseWindow
from ui.theme import Theme

class ConfirmationWindow(BaseWindow):
    def __init__(self, preset_name=""):
        self.preset_name = preset_name
        self.start_time = 0
        self.timeout = 10.0
        Theme.load_fonts()

    def reset(self, preset_name):
        self.preset_name = preset_name
        self.start_time = time.time()

    def draw(self, draw: ImageDraw.ImageDraw, width: int, height: int):
        Theme.draw_bg(draw, width, height)
        
        elapsed = time.time() - self.start_time
        remaining = max(0, self.timeout - elapsed)
        progress = remaining / self.timeout
        
        # Design: Bottom Sheet / Action Sheet
        # Gray background rounded card at bottom
        sheet_h = 180
        sheet_y = height - sheet_h
        
        Theme.draw_rounded_rect(draw, (0, sheet_y, width, height+20), radius=20, fill=Theme.GRAY_6)
        
        # Header
        Theme.center_text(draw, width, sheet_y + 20, "Confirm Move", Theme.font("medium"), fill=Theme.WHITE)
        Theme.center_text(draw, width, sheet_y + 55, f"to {self.preset_name}", Theme.font("small"), fill=Theme.GRAY_TEXT)
        
        # Icon / Progress Area
        # Face ID style icon (Square with rounded corners and smile/eyes?)
        # Or just a big Countdown circle
        
        cx, cy = width // 2, sheet_y + 110
        radius = 30
        
        # Countdown Ring (Green)
        Theme.draw_circle_progress(draw, cx, cy, radius, progress, Theme.CONFIRM, width=6)
        
        # Countdown Text
        sec = int(remaining + 0.9)
        Theme.center_text(draw, width, cy - 10, str(sec), Theme.font("large"), fill=Theme.WHITE)
        
        # Instruction
        # "Look at camera"
        Theme.center_text(draw, width, 20, "Look to Confirm", Theme.font("small"), fill=Theme.GRAY_2)
        
        # Green Dot indicator at top right
        draw.ellipse((width - 20, 10, width - 10, 20), fill=Theme.GREEN)


