import datetime
from PIL import ImageFont, ImageDraw
from ui.base import BaseWindow

# Enhanced fonts with multiple sizes
FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
try:
    fnt_time = ImageFont.truetype(FONT_PATH, 52)
    fnt_date = ImageFont.truetype(FONT_PATH, 24)
    fnt_weekday = ImageFont.truetype(FONT_PATH, 18)
except OSError:
    fnt_time = fnt_date = fnt_weekday = ImageFont.load_default()

class DateTimeWindow(BaseWindow):
    def __init__(self):
        self.sec_flag = 0
        # Modern color palette
        self.bg_top = (15, 20, 35)      # Dark blue-gray
        self.bg_bottom = (25, 30, 45)   # Slightly lighter
        self.time_bg = (45, 55, 80)     # Muted blue
        self.time_text = (240, 245, 255) # Off-white
        self.accent = (100, 180, 255)   # Bright blue
        self.date_text = (180, 190, 210) # Light gray-blue

    def _draw_gradient_bg(self, draw, width, height):
        """Draw a subtle vertical gradient background"""
        for y in range(height):
            # Interpolate between top and bottom colors
            ratio = y / height
            r = int(self.bg_top[0] + (self.bg_bottom[0] - self.bg_top[0]) * ratio)
            g = int(self.bg_top[1] + (self.bg_bottom[1] - self.bg_top[1]) * ratio)
            b = int(self.bg_top[2] + (self.bg_bottom[2] - self.bg_top[2]) * ratio)
            draw.line([(0, y), (width, y)], fill=(r, g, b))

    def _draw_rounded_rect(self, draw, coords, radius, fill):
        """Draw a rounded rectangle"""
        x1, y1, x2, y2 = coords
        # Draw main rectangle
        draw.rectangle([(x1 + radius, y1), (x2 - radius, y2)], fill=fill)
        draw.rectangle([(x1, y1 + radius), (x2, y2 - radius)], fill=fill)
        # Draw corners
        draw.ellipse([(x1, y1), (x1 + 2*radius, y1 + 2*radius)], fill=fill)
        draw.ellipse([(x2 - 2*radius, y1), (x2, y1 + 2*radius)], fill=fill)
        draw.ellipse([(x1, y2 - 2*radius), (x1 + 2*radius, y2)], fill=fill)
        draw.ellipse([(x2 - 2*radius, y2 - 2*radius), (x2, y2)], fill=fill)

    def draw(self, draw: ImageDraw.ImageDraw, width: int, height: int):
        now = datetime.datetime.now()
        today_date = now.strftime("%d %B")
        today_weekday = now.strftime("%A").upper()
        today_time = now.strftime("%H:%M")
        
        # Update blink flag
        self.sec_flag = now.second % 2

        # Draw gradient background
        self._draw_gradient_bg(draw, width, height)

        # Draw time display with rounded rectangles
        # Calculate centered position
        time_y = 70
        digit_width = 48
        digit_height = 65
        colon_width = 20
        total_width = digit_width * 4 + colon_width
        start_x = (width - total_width) // 2

        # Draw digit backgrounds with rounded corners
        positions = [
            start_x,
            start_x + digit_width,
            start_x + digit_width * 2 + colon_width,
            start_x + digit_width * 3 + colon_width
        ]
        
        for pos in positions:
            self._draw_rounded_rect(
                draw,
                (pos, time_y, pos + digit_width, time_y + digit_height),
                radius=6,
                fill=self.time_bg
            )

        # Draw time digits
        parts = today_time.split(":")
        digits = [parts[0][0], parts[0][1], parts[1][0], parts[1][1]]
        
        for i, digit in enumerate(digits):
            # Center text in each box
            bbox = draw.textbbox((0, 0), digit, font=fnt_time)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            x = positions[i] + (digit_width - text_width) // 2
            y = time_y + (digit_height - text_height) // 2 - 5
            draw.text((x, y), digit, font=fnt_time, fill=self.time_text)

        # Draw animated colon separator
        colon_x = start_x + digit_width * 2 + colon_width // 2 - 3
        if self.sec_flag:
            draw.ellipse((colon_x, time_y + 18, colon_x + 6, time_y + 24), fill=self.accent)
            draw.ellipse((colon_x, time_y + 41, colon_x + 6, time_y + 47), fill=self.accent)

        # Draw date and weekday
        date_y = 155
        
        # Weekday (centered, above date)
        bbox = draw.textbbox((0, 0), today_weekday, font=fnt_weekday)
        weekday_width = bbox[2] - bbox[0]
        weekday_x = (width - weekday_width) // 2
        draw.text((weekday_x, date_y), today_weekday, font=fnt_weekday, fill=self.accent)
        
        # Date (centered, below weekday)
        bbox = draw.textbbox((0, 0), today_date, font=fnt_date)
        date_width = bbox[2] - bbox[0]
        date_x = (width - date_width) // 2
        draw.text((date_x, date_y + 25), today_date, font=fnt_date, fill=self.date_text)
