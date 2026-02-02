import time
import math
from PIL import ImageFont, ImageDraw
from ui.base import BaseWindow

FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
try:
    fnt_large = ImageFont.truetype(FONT_PATH, 32)
    fnt_medium = ImageFont.truetype(FONT_PATH, 24)
    fnt_small = ImageFont.truetype(FONT_PATH, 16)
except OSError:
    fnt_large = fnt_medium = fnt_small = ImageFont.load_default()

class DeskMovementWindow(BaseWindow):
    def __init__(self, preset_name=""):
        self.preset_name = preset_name
        self.primary_color = (0, 191, 255)  # Deep Sky Blue
        self.secondary_color = (255, 255, 255)  # White

    def set_preset(self, preset_name):
        self.preset_name = preset_name

    def draw(self, draw: ImageDraw.ImageDraw, width: int, height: int):
        # Calculate pulse effect (0.0 to 1.0)
        pulse = (math.sin(time.time() * 5) + 1) / 2
        pulse_color = tuple(int(c * (0.6 + 0.4 * pulse)) for c in self.primary_color)

        # 1. Background accents (pulsing corners)
        margin = 10
        draw.rectangle((margin, margin, width - margin, height - margin), outline=pulse_color, width=2)
        
        # 2. Draw movement icon (Triangle)
        is_up = "stand" in self.preset_name.lower() or "focus" in self.preset_name.lower()
        center_x, center_y = width // 2, height // 2 - 10
        
        size = 30
        if is_up:
            points = [(center_x, center_y - size), (center_x - size, center_y), (center_x + size, center_y)]
        else:
            points = [(center_x, center_y), (center_x - size, center_y - size), (center_x + size, center_y - size)]
            
        draw.polygon(points, fill=pulse_color)

        # 3. Main Text (Centered)
        status_text = "DESK MOVING"
        text_bbox = draw.textbbox((0, 0), status_text, font=fnt_medium)
        text_w = text_bbox[2] - text_bbox[0]
        draw.text(((width - text_w) // 2, height // 2 + 25), status_text, font=fnt_medium, fill=self.primary_color)

        # 4. Preset Subtext
        preset_text = f"Target: {self.preset_name}"
        preset_bbox = draw.textbbox((0, 0), preset_text, font=fnt_small)
        preset_w = preset_bbox[2] - preset_bbox[0]
        draw.text(((width - preset_w) // 2, height // 2 + 60), preset_text, font=fnt_small, fill=self.secondary_color)
