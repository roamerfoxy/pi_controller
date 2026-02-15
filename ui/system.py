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
        self.clear_bg(draw, width, height)
        
        # Header
        draw.text((10, 10), "SYSTEM STATUS", font=fnt_small, fill=self.COLOR_PRIMARY)
        draw.line([(10, 35), (width - 10, 35)], fill=self.COLOR_DIM)
        
        uptime = str(datetime.datetime.now() - datetime.datetime.fromtimestamp(psutil.boot_time())).split('.')[0]
        usage = psutil.virtual_memory()
        disk = psutil.disk_usage("/")
        load = os.getloadavg()[0]
        
        # Layout:
        # Left Side (Text Data), Right Side (Gauges) or
        # Top (Text), Bottom (Gauges)
        
        # Uptime
        draw.text((10, 45), "Uptime:", font=fnt_small, fill=self.COLOR_DIM)
        draw.text((90, 45), uptime, font=fnt_small, fill=self.COLOR_TEXT)
        
        # Load
        draw.text((10, 70), "Load:", font=fnt_small, fill=self.COLOR_DIM)
        draw.text((90, 70), f"{load:.2f}", font=fnt_small, fill=self.COLOR_SECONDARY)

        # Graphical Gauges Config
        gauge_y = 100
        gauge_w = 40
        gauge_h = 100
        spacing = 60
        start_x = 20
        
        # MEM Gauge
        mem_pct = usage.percent / 100.0
        self.draw_gauge(draw, start_x, gauge_y, gauge_w, gauge_h, mem_pct, "MEM", fnt_small, self.COLOR_PRIMARY)
        # Value Label
        draw.text((start_x, gauge_y + gauge_h + 5), f"{usage.percent:.0f}%", font=fnt_small, fill=self.COLOR_PRIMARY)
        
        # DISK Gauge
        disk_pct = disk.percent / 100.0
        self.draw_gauge(draw, start_x + spacing, gauge_y, gauge_w, gauge_h, disk_pct, "SD", fnt_small, self.COLOR_SECONDARY)
        # Value Label
        draw.text((start_x + spacing, gauge_y + gauge_h + 5), f"{disk.percent:.0f}%", font=fnt_small, fill=self.COLOR_SECONDARY)
        
        # TEMP Gauge (if available on Pi, usually /sys/class/thermal/thermal_zone0/temp)
        # For now, let's just do CPU Load bar if possible or just stick to 2 gauges to fit 240x240
