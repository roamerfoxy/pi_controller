import math
from PIL import ImageDraw
from ui.base import BaseWindow
from ui.theme import Theme

class ReminderWindow(BaseWindow):
    def __init__(self):
        self.minutes_sitting = 0
        self.animation_frame = 0
        Theme.load_fonts()
    
    def set_duration(self, minutes: int):
        self.minutes_sitting = minutes
    
    def draw(self, draw: ImageDraw.ImageDraw, width: int, height: int):
        Theme.draw_bg(draw, width, height)
        self.animation_frame += 1
        
        # Layout: Activity Ring style
        cx, cy = width // 2, height // 2
        radius = 70
        
        # Pulsing Teal/Blue Ring
        # Blue is standard "Stand" color in Apple Activity
        
        # Complete Ring (Goal) - just for visuals
        Theme.draw_circle_progress(draw, cx, cy, radius, 0.75, Theme.TEAL, width=20)
        
        # Arrow Icon inside? Or just text.
        # "TIME TO STAND!"
        
        Theme.center_text(draw, width, cy - 15, "TIME TO", Theme.font("small"), fill=Theme.MINT)
        Theme.center_text(draw, width, cy + 5, "STAND!", Theme.font("large"), fill=Theme.WHITE)
        
        # Duration helper
        if self.minutes_sitting > 0:
             Theme.center_text(draw, width, height - 30, f"Idle: {self.minutes_sitting}m", Theme.font("tiny"), fill=Theme.GRAY_TEXT)


