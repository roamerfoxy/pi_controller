import datetime
from PIL import ImageFont, ImageDraw
from ui.base import BaseWindow

# Enhanced fonts
FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
try:
    fnt_title = ImageFont.truetype(FONT_PATH, 36)
    fnt_message = ImageFont.truetype(FONT_PATH, 24)
    fnt_time = ImageFont.truetype(FONT_PATH, 20)
except OSError:
    fnt_title = fnt_message = fnt_time = ImageFont.load_default()

class ReminderWindow(BaseWindow):
    """Displays a reminder to stand up after sitting too long."""
    
    def __init__(self):
        self.minutes_sitting = 0
        self.animation_frame = 0
    
    def set_duration(self, minutes: int):
        """Set how long the user has been sitting."""
        self.minutes_sitting = minutes
    
    def draw(self, draw: ImageDraw.ImageDraw, width: int, height: int):
        self.clear_bg(draw, width, height)
        self.animation_frame += 1
        
        # Pulse effect
        pulse = (math.sin(self.animation_frame * 0.1) + 1) / 2
        pulse_color = tuple(int(c * (0.5 + 0.5 * pulse)) for c in self.COLOR_WARNING)
        
        # Border
        draw.rectangle((0,0,width-1, height-1), outline=pulse_color, width=4)
        
        # Header
        draw.text(((width - draw.textbbox((0,0), "HEALTH ALERT", font=fnt_time)[2]) // 2, 15),
                  "HEALTH ALERT", font=fnt_time, fill=self.COLOR_WARNING)
                  
        # Main Message
        draw.text(((width - draw.textbbox((0,0), "STAND UP", font=fnt_title)[2]) // 2, 50),
                  "STAND UP", font=fnt_title, fill=self.COLOR_TEXT)
        
        # Icon (Chair -> Arrow Up)
        cx, cy = width // 2, 130
        
        # Draw Arrow Up
        arrow_color = self.COLOR_PRIMARY
        draw.polygon([
            (cx, cy - 30),
            (cx - 20, cy),
            (cx - 8, cy),
            (cx - 8, cy + 30),
            (cx + 8, cy + 30),
            (cx + 8, cy),
            (cx + 20, cy)
        ], fill=arrow_color)
        
        # Duration
        if self.minutes_sitting > 0:
            msg = f"Sitting: {self.minutes_sitting}m"
            draw.text(((width - draw.textbbox((0,0), msg, font=fnt_message)[2]) // 2, 180),
                      msg, font=fnt_message, fill=self.COLOR_DIM)
