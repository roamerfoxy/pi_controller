import datetime
from PIL import ImageFont, ImageDraw
from ui.base import BaseWindow

# Reusing fonts
FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
try:
    fnt_large = ImageFont.truetype(FONT_PATH, 40)
    fnt_medium = ImageFont.truetype(FONT_PATH, 30)
except OSError:
    fnt_large = fnt_medium = ImageFont.load_default()

class DateTimeWindow(BaseWindow):
    def __init__(self):
        self.sec_flag = 0
        self.fill1 = (140, 140, 140)
        self.fill2 = (100, 100, 100)

    def draw(self, draw: ImageDraw.ImageDraw, width: int, height: int):
        now = datetime.datetime.now()
        today_date = now.strftime("%d %b")
        today_weekday = now.strftime("%a")
        today_time = now.strftime("%H:%M:%S")
        
        parts = today_time.split(":")
        t1, t2 = parts[0][0], parts[0][1]
        t3, t4 = parts[1][0], parts[1][1]
        sec = parts[2][1]
        self.sec_flag = int(sec) % 2

        draw.rectangle(((0, 80), (50, 130)), self.fill1)
        draw.rectangle(((60, 80), (110, 130)), self.fill1)
        draw.rectangle(((130, 80), (180, 130)), self.fill1)
        draw.rectangle(((190, 80), (240, 130)), self.fill1)

        draw.text((10, 85), t1, font=fnt_large, fill="black")
        draw.text((70, 85), t2, font=fnt_large, fill="black")
        draw.text((140, 85), t3, font=fnt_large, fill="black")
        draw.text((200, 85), t4, font=fnt_large, fill="black")

        if self.sec_flag:
            draw.ellipse((115, 90, 123, 98), fill="orange")
            draw.ellipse((115, 110, 123, 118), fill="orange")

        draw.rectangle(((130, 150), (210, 185)), fill=self.fill2)
        draw.text((0, 150), today_date, font=fnt_medium, fill=self.fill2)
        draw.text((135, 150), today_weekday, font=fnt_medium, fill="black")
