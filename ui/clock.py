import datetime
from PIL import ImageDraw
from ui.base import BaseWindow
from ui.theme import Theme

class DateTimeWindow(BaseWindow):
    def __init__(self):
        self.sec_flag = 0
        Theme.load_fonts()

    def draw(self, draw: ImageDraw.ImageDraw, width: int, height: int):
        Theme.draw_bg(draw, width, height)
        
        now = datetime.datetime.now()
        date_full_str = now.strftime("%a %d %b").upper()
        
        hour_str = now.strftime("%H")
        min_str = now.strftime("%M")
        self.sec_flag = now.second % 2
        
        # --- Layer 1: Date Complication (Centered) ---
        margin = 15
        fnt_tiny = Theme.font("tiny")
        fnt_medium = Theme.font("medium")
        fnt_large = Theme.font("large")
        fnt_huge = Theme.font("huge")
        
        # Measure date text for centering the pill
        bbox_date = draw.textbbox((0, 0), date_full_str, font=fnt_medium)
        date_w = bbox_date[2] - bbox_date[0]
        
        pill_padding = 20
        pill_w = date_w + pill_padding
        pill_h = 35
        pill_x = (width - pill_w) // 2
        pill_y = margin
        
        Theme.draw_card(draw, pill_x, pill_y, pill_w, pill_h, fill=Theme.GRAY_6, radius=10)
        
        # Center the text inside the pill
        Theme.center_text(draw, width, pill_y + 5, date_full_str, fnt_medium, fill=Theme.WHITE)
        # Highlight the day part in Red? User didn't ask but previous design had Red. 
        # Actually, let's keep it simple as requested: "format of day date with month".
        # If I want to be fancy, I could split and color the first word, but simple white is often cleaner for Apple style.
        # Let's check if the user wanted specific colors. "format of day date with month" is the primary request.
        # I'll stick to uniform White for the full string to keep it clean.
        
        # --- Layer 2: Split Time Blocks (Hours & Mins) ---
        # Move them "up" - previously was at y=height//2 + 10, now higher.
        block_w = 95
        block_h = 100
        block_gap = 20
        total_time_w = (block_w * 2) + block_gap
        
        start_x = (width - total_time_w) // 2
        start_y = (height // 2) - 30 # Moved up significantly
        
        # Hour Block
        Theme.draw_card(draw, start_x, start_y, block_w, block_h, fill=(15, 15, 15), radius=18)
        # Minute Block
        Theme.draw_card(draw, start_x + block_w + block_gap, start_y, block_w, block_h, fill=(15, 15, 15), radius=18)
        
        # --- Layer 3: Typography ---
        # Draw Hour
        bbox_h = draw.textbbox((0, 0), hour_str, font=fnt_huge)
        w_h = bbox_h[2] - bbox_h[0]
        h_h = bbox_h[3] - bbox_h[1]
        draw.text((start_x + (block_w - w_h) // 2, start_y + (block_h - h_h) // 2 - 8), hour_str, font=fnt_huge, fill=Theme.WHITE)
        
        # Draw Minute
        bbox_m = draw.textbbox((0, 0), min_str, font=fnt_huge)
        w_m = bbox_m[2] - bbox_m[0]
        h_m = bbox_m[3] - bbox_m[1]
        draw.text((start_x + block_w + block_gap + (block_w - w_m) // 2, start_y + (block_h - h_m) // 2 - 8), min_str, font=fnt_huge, fill=Theme.WHITE)
        
        # Draw Colon (Central Heartbeat)
        if self.sec_flag:
            # Subtle indicator between blocks or overlay?
            # Let's put a small active dot or keep it as a pulsing colon.
            # Pulsing colon overlaying the gap
            Theme.center_text(draw, width, start_y + 20, ":", fnt_large, fill=Theme.ACTIVE)
        
        # --- Footer ---
        Theme.center_text(draw, width, height - 25, "Active", Theme.font("tiny"), fill=Theme.GRAY_2)




