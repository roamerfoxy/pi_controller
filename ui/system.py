import psutil
import datetime
import os
from PIL import ImageFont, ImageDraw
from ui.base import BaseWindow

FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
try:
    fnt_small = ImageFont.truetype(FONT_PATH, 20)
except OSError:
    fnt_small = ImageFont.load_default()

class SystemStatusWindow(BaseWindow):
    def bytes2human(self, n):
        symbols = ("K", "M", "G", "T", "P", "E", "Z", "Y")
        prefix = {s: 1 << (i + 1) * 10 for i, s in enumerate(symbols)}
        for s in reversed(symbols):
            if n >= prefix[s]:
                return f"{int(float(n) / prefix[s])}{s}"
        return f"{n}B"

    def draw(self, draw: ImageDraw.ImageDraw, width: int, height: int):
        uptime = str(datetime.datetime.now() - datetime.datetime.fromtimestamp(psutil.boot_time())).split('.')[0]
        usage = psutil.virtual_memory()
        disk = psutil.disk_usage("/")
        
        draw.text((5, 75), f"Up-Time: {uptime}", font=fnt_small, fill="white")
        draw.text((5, 125), f"Load: {os.getloadavg()[0]:.1f}", font=fnt_small, fill="white")
        draw.text((5, 150), f"Mem: {self.bytes2human(usage.total)} {usage.percent:.0f}%", font=fnt_small, fill="white")
        draw.text((5, 175), f"SD: {self.bytes2human(disk.total)} {disk.percent:.0f}%", font=fnt_small, fill="white")
