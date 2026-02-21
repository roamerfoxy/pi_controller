import psutil
import datetime
from PIL import ImageDraw
from ui.base import BaseWindow
from ui.theme import Theme

class SystemStatusWindow(BaseWindow):
    def __init__(self):
        Theme.load_fonts()

    def draw(self, draw: ImageDraw.ImageDraw, width: int, height: int):
        Theme.draw_bg(draw, width, height)
        
        # Stats
        cpu_load = psutil.cpu_percent(interval=None)
        mem = psutil.virtual_memory()
        disk = psutil.disk_usage("/")
        
        # Layout: 3 Activity Rings side-by-side or Triangle?
        # Screen is 240x240.
        # Top Left, Top Right, Bottom Center?
        
        # Ring 1: CPU (Red) - Top Left
        cx1, cy1 = 60, 80
        Theme.draw_circle_progress(draw, cx1, cy1, 35, cpu_load/100.0, Theme.RED, width=10)
        Theme.center_text(draw, cx1 * 2, cy1 - 8, "CPU", Theme.font("tiny"), fill=Theme.GRAY_TEXT)
        Theme.center_text(draw, cx1 * 2, cy1 + 5, f"{int(cpu_load)}", Theme.font("tiny"), fill=Theme.WHITE)

        # Ring 2: RAM (Green) - Top Right
        cx2, cy2 = 180, 80
        Theme.draw_circle_progress(draw, cx2, cy2, 35, mem.percent/100.0, Theme.GREEN, width=10)
        Theme.center_text(draw, cx2 * 2 - width, cy2 - 8, "RAM", Theme.font("tiny"), fill=Theme.GRAY_TEXT)
        Theme.center_text(draw, cx2 * 2 - width, cy2 + 5, f"{int(mem.percent)}", Theme.font("tiny"), fill=Theme.WHITE)

        # Ring 3: Disk (Blue) - Bottom Center
        cx3, cy3 = 120, 170
        Theme.draw_circle_progress(draw, cx3, cy3, 35, disk.percent/100.0, Theme.BLUE, width=10)
        Theme.center_text(draw, cx3 * 2, cy3 - 8, "DISK", Theme.font("tiny"), fill=Theme.GRAY_TEXT)
        Theme.center_text(draw, cx3 * 2, cy3 + 5, f"{int(disk.percent)}", Theme.font("tiny"), fill=Theme.WHITE)

        # Header
        Theme.center_text(draw, width, 10, "Status", Theme.font("small"), fill=Theme.GRAY_2)


