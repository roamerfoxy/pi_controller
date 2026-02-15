import time
from ui.base import BaseWindow
from PIL import ImageDraw, ImageFont

class WelcomeWindow(BaseWindow):
    def __init__(self, message="Welcome Back"):
        self.message = message
        self.start_time = time.time()
        self.duration = 4.0 # Show for 4 seconds
        
        from core.config import config
        font_path = config.get("hardware.display.fonts.default", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
        bold_path = config.get("hardware.display.fonts.bold", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
        size_large = config.get("hardware.display.fonts.size_large", 32)
        size_small = config.get("hardware.display.fonts.size_medium", 16)

        try:
            self.font_large = ImageFont.truetype(bold_path, size_large)
            self.font_small = ImageFont.truetype(font_path, size_small)
        except:
            self.font_large = ImageFont.load_default()
            self.font_small = ImageFont.load_default()

    def reset(self, message="Welcome Back"):
        self.message = message
        self.start_time = time.time()
        
    def draw(self, draw: ImageDraw.ImageDraw, width: int, height: int):
        elapsed = time.time() - self.start_time
        
        # Fade in effect (0 to 1 over 1 second)
        alpha = min(1.0, elapsed / 1.0)
        
        # Simulate brightness for fade-in
        brightness = int(255 * alpha)
        color = (brightness, brightness, brightness)
        accent = (0, brightness, int(brightness * 0.8)) # Cyan/Greenish
        
        # Draw "Welcome Back"
        text = self.message
        bbox = draw.textbbox((0, 0), text, font=self.font_large)
        w = bbox[2] - bbox[0]
        h = bbox[3] - bbox[1]
        
        # Center text slightly above middle
        draw.text(((width - w) // 2, (height // 2) - h - 10), text, font=self.font_large, fill=color)
        
        # Draw subtext "Tracking Resumed"
        subtext = "Tracking Resumed"
        s_bbox = draw.textbbox((0, 0), subtext, font=self.font_small)
        sw = s_bbox[2] - s_bbox[0]
        
        draw.text(((width - sw) // 2, (height // 2) + 20), subtext, font=self.font_small, fill=accent)
        
        # Progress bar at bottom
        bar_width = int(width * (elapsed / self.duration))
        draw.rectangle((0, height - 5, bar_width, height), fill=accent)
