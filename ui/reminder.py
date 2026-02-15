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
        # Vibrant alert colors
        self.bg_color = (40, 20, 60)        # Deep purple
        self.accent_color = (255, 100, 150) # Bright pink
        self.text_color = (255, 255, 255)   # White
        self.warning_color = (255, 200, 0)  # Yellow
    
    def set_duration(self, minutes: int):
        """Set how long the user has been sitting."""
        self.minutes_sitting = minutes
    
    def _draw_pulsing_border(self, draw, width, height):
        """Draw an animated pulsing border."""
        # Pulse effect based on animation frame
        pulse = abs((self.animation_frame % 60) - 30) / 30.0  # 0.0 to 1.0 and back
        border_width = int(4 + pulse * 4)  # 4-8 pixels
        
        # Calculate color intensity
        r = int(self.accent_color[0])
        g = int(self.accent_color[1] * (0.5 + pulse * 0.5))
        b = int(self.accent_color[2] * (0.5 + pulse * 0.5))
        border_color = (r, g, b)
        
        # Draw border rectangles
        for i in range(border_width):
            draw.rectangle([(i, i), (width - i - 1, height - i - 1)], outline=border_color)
    
    def draw(self, draw: ImageDraw.ImageDraw, width: int, height: int):
        # Increment animation frame
        self.animation_frame += 1
        
        # Background
        draw.rectangle([(0, 0), (width, height)], fill=self.bg_color)
        
        # Pulsing border
        self._draw_pulsing_border(draw, width, height)
        
        # Title: "TIME TO STAND!"
        title = "TIME TO"
        bbox = draw.textbbox((0, 0), title, font=fnt_title)
        title_width = bbox[2] - bbox[0]
        title_x = (width - title_width) // 2
        draw.text((title_x, 30), title, font=fnt_title, fill=self.warning_color)
        
        title2 = "STAND!"
        bbox = draw.textbbox((0, 0), title2, font=fnt_title)
        title2_width = bbox[2] - bbox[0]
        title2_x = (width - title2_width) // 2
        draw.text((title2_x, 70), title2, font=fnt_title, fill=self.accent_color)
        
        # Icon: Simple standing person (stick figure)
        center_x = width // 2
        icon_y = 120
        
        # Head
        draw.ellipse(
            [(center_x - 10, icon_y), (center_x + 10, icon_y + 20)],
            fill=self.text_color
        )
        
        # Body
        draw.rectangle(
            [(center_x - 3, icon_y + 20), (center_x + 3, icon_y + 50)],
            fill=self.text_color
        )
        
        # Legs (standing position)
        draw.polygon(
            [(center_x - 3, icon_y + 50), (center_x - 12, icon_y + 75), (center_x - 8, icon_y + 75), (center_x, icon_y + 50)],
            fill=self.text_color
        )
        draw.polygon(
            [(center_x + 3, icon_y + 50), (center_x + 12, icon_y + 75), (center_x + 8, icon_y + 75), (center_x, icon_y + 50)],
            fill=self.text_color
        )
        
        # Arms (raised)
        draw.polygon(
            [(center_x - 3, icon_y + 25), (center_x - 18, icon_y + 15), (center_x - 15, icon_y + 12), (center_x - 3, icon_y + 22)],
            fill=self.text_color
        )
        draw.polygon(
            [(center_x + 3, icon_y + 25), (center_x + 18, icon_y + 15), (center_x + 15, icon_y + 12), (center_x + 3, icon_y + 22)],
            fill=self.text_color
        )
        
        # Duration message
        if self.minutes_sitting > 0:
            message = f"Sitting for {self.minutes_sitting} min"
            bbox = draw.textbbox((0, 0), message, font=fnt_time)
            msg_width = bbox[2] - bbox[0]
            msg_x = (width - msg_width) // 2
            draw.text((msg_x, 200), message, font=fnt_time, fill=self.text_color)
