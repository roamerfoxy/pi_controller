import time
import math
from ui.base import BaseWindow
from PIL import ImageDraw, ImageFont

class PrivacyWindow(BaseWindow):
    def __init__(self):
        self.start_time = time.time()
        self.circle_radius = 50
        self.color = (0, 255, 255)  # Cyan
        
    def reset(self):
        self.start_time = time.time()
        
    def draw(self, draw: ImageDraw.ImageDraw, width: int, height: int):
        t = time.time() - self.start_time
        
        # Breathing animation
        # Radius expands and contracts using sine wave
        # Period = 4 seconds
        scale = (math.sin(t * 1.5) + 1) / 2  # 0.0 to 1.0
        current_radius = 30 + (scale * 30)   # 30 to 60 pixel radius
        
        center_x, center_y = width // 2, height // 2
        
        # Draw concentric fading circles (Pulse effect)
        for i in range(3):
            r = current_radius + (i * 20)
            alpha = int(255 * (1 - (r / 120))) # Fade out as it gets larger
            if alpha < 0: alpha = 0
            
            # Since we can't do alpha blending easily with standard PIL without RGBA conversion,
            # and luma.lcd usually expects RGB, we'll simulate intensity with color brightness
            intensity = int(255 * (1 - (i * 0.3)) * ((math.sin(t * 2 - i) + 1) / 2))
            c = (0, intensity, intensity) # Fading cyan
            
            draw.ellipse((center_x - r, center_y - r, center_x + r, center_y + r), outline=c, width=2)

        # Main core circle
        draw.ellipse((center_x - current_radius, center_y - current_radius, 
                      center_x + current_radius, center_y + current_radius), 
                      outline=self.COLOR_PRIMARY, width=3)
        
        # "Protected" text
        text = "MONITORING ACTIVE"
        from core.config import config
        font_path = config.get("hardware.display.fonts.default", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
        size_small = config.get("hardware.display.fonts.size_small", 14)

        try:
            font = ImageFont.truetype(font_path, size_small)
        except:
            font = ImageFont.load_default()
            
        bbox = draw.textbbox((0, 0), text, font=font)
        text_w = bbox[2] - bbox[0]
        draw.text(((width - text_w) // 2, height - 30), text, font=font, fill=(100, 100, 100))
