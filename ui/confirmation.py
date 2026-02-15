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

    def reset(self, preset_name):
        self.preset_name = preset_name
        self.start_time = time.time()

    def draw(self, draw: ImageDraw.ImageDraw, width: int, height: int):
        self.clear_bg(draw, width, height)
        elapsed = time.time() - self.start_time
        remaining = max(0, self.timeout - elapsed)
        progress = remaining / self.timeout
        
        center_x, center_y = width // 2, height // 2
        radius = 80
        
        # 1. Circular Progress Track (Dim)
        draw.ellipse((center_x - radius, center_y - radius, center_x + radius, center_y + radius), 
                     outline=self.COLOR_DIM, width=6)
                     
        # 2. Progress Arc (Gold/Secondary)
        # start = -90 (top), sweep = 360 * progress
        start_angle = -90
        extent = 360 * progress
        draw.arc((center_x - radius, center_y - radius, center_x + radius, center_y + radius), 
                 start=start_angle, end=start_angle + extent, fill=self.COLOR_SECONDARY, width=6)
                 
        # 3. Text Info
        # Header
        header = "CONFIRM?"
        draw.text(((width - draw.textbbox((0,0), header, font=fnt_small)[2]) // 2, 20), 
                  header, font=fnt_small, fill=self.COLOR_TEXT)
                  
        # Big Number
        count_text = str(int(remaining + 0.9))
        draw.text(((width - draw.textbbox((0,0), count_text, font=fnt_huge)[2]) // 2, center_y - 20), 
                  count_text, font=fnt_huge, fill=self.COLOR_SECONDARY)
                  
        # Target
        target_text = self.preset_name
        draw.text(((width - draw.textbbox((0,0), target_text, font=fnt_medium)[2]) // 2, center_y + 40), 
                  target_text, font=fnt_medium, fill=self.COLOR_PRIMARY)
                  
        # Instruction
        instr = "[HOLD STEADY]"
        draw.text(((width - draw.textbbox((0,0), instr, font=fnt_small)[2]) // 2, height - 30), 
                  instr, font=fnt_small, fill=self.COLOR_DIM)
