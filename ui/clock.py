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

    def _draw_gradient_bg(self, draw, width, height):
        """Draw a subtle vertical gradient background"""
        for y in range(height):
            # Interpolate between top and bottom colors
            ratio = y / height
            # Simple fade from Black to Dark Blue
            # Top: Black (0,0,0) -> Bottom: BG (10,15,20)
            r = int(self.COLOR_BG[0] * ratio)
            g = int(self.COLOR_BG[1] * ratio)
            b = int(self.COLOR_BG[2] * ratio)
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

        # Use BaseWindow theme colors
        self._draw_gradient_bg(draw, width, height)

        # Draw time display with rounded rectangles
        # Calculate centered position
        time_y = 60
        digit_width = 48
        digit_height = 70
        colon_width = 20
        total_width = digit_width * 4 + colon_width
        start_x = (width - total_width) // 2

        # Draw digit backgrounds (Dimmed panel look)
        positions = [
            start_x,
            start_x + digit_width,
            start_x + digit_width * 2 + colon_width,
            start_x + digit_width * 3 + colon_width
        ]
        
        box_bg = (20, 30, 40) # Slightly lighter than BG
        
        for pos in positions:
            self._draw_rounded_rect(
                draw,
                (pos, time_y, pos + digit_width, time_y + digit_height),
                radius=4,
                fill=box_bg
            )
            # Add a subtle highlight border
            draw.rectangle((pos, time_y, pos + digit_width, time_y + digit_height), outline=self.COLOR_DIM, width=1)
            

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
            # Use Primary Color for Time
            draw.text((x, y), digit, font=fnt_time, fill=self.COLOR_PRIMARY)

        # Draw animated colon separator
        colon_x = start_x + digit_width * 2 + colon_width // 2 - 3
        if self.sec_flag:
            draw.ellipse((colon_x, time_y + 20, colon_x + 6, time_y + 26), fill=self.COLOR_PRIMARY)
            draw.ellipse((colon_x, time_y + 44, colon_x + 6, time_y + 50), fill=self.COLOR_PRIMARY)

        # Draw date and weekday
        date_y = 155
        
        # Weekday (centered, above date)
        bbox = draw.textbbox((0, 0), today_weekday, font=fnt_weekday)
        weekday_width = bbox[2] - bbox[0]
        weekday_x = (width - weekday_width) // 2
        draw.text((weekday_x, date_y), today_weekday, font=fnt_weekday, fill=self.COLOR_SECONDARY)
        
        # Date (centered, below weekday)
        bbox = draw.textbbox((0, 0), today_date, font=fnt_date)
        date_width = bbox[2] - bbox[0]
        date_x = (width - date_width) // 2
        draw.text((date_x, date_y + 25), today_date, font=fnt_date, fill=self.COLOR_TEXT)
