import time
from PIL import ImageFont, ImageDraw
from ui.base import BaseWindow

FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
try:
    fnt_medium = ImageFont.truetype(FONT_PATH, 24)
    fnt_small = ImageFont.truetype(FONT_PATH, 18)
    fnt_huge = ImageFont.truetype(FONT_PATH, 48)
except OSError:
    fnt_medium = fnt_small = fnt_huge = ImageFont.load_default()

class ConfirmationWindow(BaseWindow):
    def __init__(self, preset_name=""):
        self.preset_name = preset_name
        self.start_time = 0
        self.timeout = 10.0
        self.primary_color = (255, 215, 0)  # Gold/Yellow for attention
        self.secondary_color = (255, 255, 255)

    def reset(self, preset_name):
        self.preset_name = preset_name
        self.start_time = time.time()

    def draw(self, draw: ImageDraw.ImageDraw, width: int, height: int):
        elapsed = time.time() - self.start_time
        remaining = max(0, self.timeout - elapsed)
        
        # 1. Background Border (pulsing red/gold)
        border_width = 4
        draw.rectangle((0, 0, width, height), outline=self.primary_color, width=border_width)

        # 2. "Confirm Move?" Title
        title_text = "CONFIRM MOVE?"
        t_bbox = draw.textbbox((0, 0), title_text, font=fnt_medium)
        t_w = t_bbox[2] - t_bbox[0]
        draw.text(((width - t_w) // 2, 30), title_text, font=fnt_medium, fill=self.primary_color)

        # 3. Target Preset
        preset_text = f"To: {self.preset_name}"
        p_bbox = draw.textbbox((0, 0), preset_text, font=fnt_small)
        p_w = p_bbox[2] - p_bbox[0]
        draw.text(((width - p_w) // 2, 70), preset_text, font=fnt_small, fill=self.secondary_color)

        # 4. Countdown Number
        count_text = str(int(remaining + 0.9))
        c_bbox = draw.textbbox((0, 0), count_text, font=fnt_huge)
        c_w = c_bbox[2] - c_bbox[0]
        draw.text(((width - c_w) // 2, 110), count_text, font=fnt_huge, fill=self.primary_color)

        # 5. Instructions
        instr_text = "Show 'OK' Gesture"
        i_bbox = draw.textbbox((0, 0), instr_text, font=fnt_small)
        i_w = i_bbox[2] - i_bbox[0]
        draw.text(((width - i_w) // 2, 190), instr_text, font=fnt_small, fill=self.secondary_color)

        # 6. Progress Bar
        bar_width = int((remaining / self.timeout) * (width - 40))
        draw.rectangle((20, height - 20, 20 + bar_width, height - 15), fill=self.primary_color)
