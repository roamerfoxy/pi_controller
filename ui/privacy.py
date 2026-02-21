import time
import math
import random
from ui.base import BaseWindow
from ui.theme import Theme
from PIL import ImageDraw

class PrivacyWindow(BaseWindow):
    def __init__(self):
        self.start_time = time.time()
        Theme.load_fonts()
        # Initialize floating particles for screensaver effect
        self.particles = []
        for _ in range(6):
            self.particles.append({
                'x': random.randint(0, 240),
                'y': random.randint(0, 240),
                'vx': random.uniform(-0.5, 0.5),
                'vy': random.uniform(-0.5, 0.5),
                'radius': random.randint(20, 50),
                'color': random.choice([Theme.BLUE, Theme.INDIGO, Theme.PURPLE, Theme.TEAL])
            })
        
    def reset(self):
        self.start_time = time.time()
        
    def draw(self, draw: ImageDraw.ImageDraw, width: int, height: int):
        Theme.draw_bg(draw, width, height)
        
        # 1. Screensaver Animation: Floating Orbs
        t = time.time()
        for p in self.particles:
            # Update position
            p['x'] = (p['x'] + p['vx']) % width
            p['y'] = (p['y'] + p['vy']) % height
            
            # Pulse radius slightly
            pulse = math.sin(t * 2 + p['radius']) * 5
            r = p['radius'] + pulse
            
            # Simulate a "soft" orb with nested ellipses (Gradient-ish)
            # Since PIL doesn't do true blur easily without filters, 
            # we draw concentric circles with decreasing intensity.
            cx, cy = p['x'], p['y']
            base_col = p['color']
            
            # Outer faint glow
            for i in range(3, 0, -1):
                # Scale color intensity
                intensity = 0.1 * (4-i)
                col = tuple(int(c * intensity) for c in base_col)
                rad = r * (1 + i*0.2)
                draw.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), fill=col)
        
        # 2. Privacy Indicator (Apple Style Green Dot)
        dot_radius = 6
        draw.ellipse((width - 20 - dot_radius, 20 - dot_radius, 
                      width - 20 + dot_radius, 20 + dot_radius), 
                      fill=Theme.GREEN)
        
        # 3. Clean Typography Overlay
        # Use a slightly darker overlay area if text is hard to read? 
        # For now, White text on moving orbs is fine (classic Apple).
        Theme.center_text(draw, width, (height // 2) - 10, "Camera Active", Theme.font("medium"), fill=Theme.WHITE)
        Theme.center_text(draw, width, (height // 2) + 20, "Gesture Recognition", Theme.font("tiny"), fill=Theme.GRAY_TEXT)



