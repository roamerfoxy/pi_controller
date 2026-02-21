import os
from PIL import ImageFont, ImageDraw

class Theme:
    """
    Centralized theme configuration for the "Apple Style" UI design.
    Minimalist, High Contrast, Deep Black Backgrounds.
    """
    # --- Apple System Colors (Dark Mode) ---
    BLACK = (0, 0, 0)
    WHITE = (255, 255, 255)
    
    # Grays
    GRAY_6 = (28, 28, 30)    # Card Background / Secondary System Background
    GRAY_5 = (44, 44, 46)    # Borders / Separators
    GRAY_2 = (99, 99, 102)   # Tertiary Label
    GRAY_TEXT = (142, 142, 147) # Secondary Label
    
    # Accents
    RED = (255, 69, 58)
    ORANGE = (255, 159, 10)
    YELLOW = (255, 214, 10)
    GREEN = (48, 209, 88)
    MINT = (102, 212, 207)
    TEAL = (64, 200, 224)
    CYAN = (50, 173, 230)
    BLUE = (10, 132, 255)
    INDIGO = (94, 92, 230)
    PURPLE = (191, 90, 242)
    PINK = (255, 55, 95)
    
    # Semantic mapping
    BACKGROUND = BLACK
    CARD_BG = GRAY_6
    TEXT_PRIMARY = WHITE
    TEXT_SECONDARY = GRAY_TEXT
    CONFIRM = GREEN
    WARNING = YELLOW
    DANGER = RED
    ACTIVE = BLUE

    # --- Fonts ---
    _fonts = {}
    
    @classmethod
    def load_fonts(cls):
        # San Francisco approximation (Arial/Helvetica on non-Mac)
        # On Pi, usually DejaVuSans is available, which is decent.
        font_path_bold = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
        font_path_reg = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
        
        # Fallback for dev environment
        if not os.path.exists(font_path_bold):
            font_path_bold = "Arial.ttf" 
            font_path_reg = "Arial.ttf"

        def _load(name, path, size):
            try:
                cls._fonts[name] = ImageFont.truetype(path, size)
            except OSError:
                cls._fonts[name] = ImageFont.load_default()

        _load("huge", font_path_bold, 72)   # Time
        _load("large", font_path_bold, 48)  # Headings
        _load("medium", font_path_reg, 28)  # Subtitles
        _load("small", font_path_reg, 18)   # Body
        _load("tiny", font_path_reg, 14)    # Captions

    @classmethod
    def font(cls, name):
        if not cls._fonts:
            cls.load_fonts()
        return cls._fonts.get(name, ImageFont.load_default())

    # --- Utilities ---
    @staticmethod
    def draw_bg(draw, width, height):
        """Draws the solid black background."""
        draw.rectangle((0,0, width, height), fill=Theme.BACKGROUND)

    @staticmethod
    def draw_rounded_rect(draw, bbox, radius=16, fill=None, outline=None, width=1):
        x1, y1, x2, y2 = bbox
        if fill is None: fill = Theme.CARD_BG
        
        # Draw main rectangle
        draw.rectangle([(x1 + radius, y1), (x2 - radius, y2)], fill=fill)
        draw.rectangle([(x1, y1 + radius), (x2, y2 - radius)], fill=fill)
        # Draw corners
        draw.ellipse([(x1, y1), (x1 + 2*radius, y1 + 2*radius)], fill=fill)
        draw.ellipse([(x2 - 2*radius, y1), (x2, y1 + 2*radius)], fill=fill)
        draw.ellipse([(x1, y2 - 2*radius), (x1 + 2*radius, y2)], fill=fill)
        draw.ellipse([(x2 - 2*radius, y2 - 2*radius), (x2, y2)], fill=fill)
        
        if outline:
             # Basic outline support if needed
             pass

    @staticmethod
    def center_text(draw, width, y, text, font, fill=None):
        if fill is None: fill = Theme.TEXT_PRIMARY
        bbox = draw.textbbox((0, 0), text, font=font)
        text_w = bbox[2] - bbox[0]
        x = (width - text_w) // 2
        draw.text((x, y), text, font=font, fill=fill)
        return bbox[3] - bbox[1]

    @staticmethod
    def draw_card(draw, x, y, w, h, fill=None, radius=16):
        Theme.draw_rounded_rect(draw, (x, y, x + w, y + h), radius=radius, fill=fill)

    @staticmethod
    def draw_progress_bar(draw, x, y, w, h, progress, color=None, bg_color=None):
        if color is None: color = Theme.ACTIVE
        if bg_color is None: bg_color = Theme.GRAY_5
        
        # Background track
        Theme.draw_rounded_rect(draw, (x, y, x + w, y + h), radius=h//2, fill=bg_color)
        
        # Fill
        fill_w = max(0, min(w, int(w * progress)))
        if fill_w > h: # Only draw if wide enough to have rounded corners
             Theme.draw_rounded_rect(draw, (x, y, x + fill_w, y + h), radius=h//2, fill=color)
        elif fill_w > 0:
             # Fallback for very small progress
             draw.rectangle((x, y, x + fill_w, y + h), fill=color)

    @staticmethod
    def draw_circle_progress(draw, x, y, radius, progress, color, width=12):
        """Draws an 'Activity Ring' style circular progress."""
        box = (x - radius, y - radius, x + radius, y + radius)
        
        # Background dim ring
        # Dim color: darkened version of the main color or just gray
        # Apple uses opacity, but we simulate with dark gray/color mix
        # Simpler: just dark gray
        draw.arc(box, start=0, end=360, fill=Theme.GRAY_5, width=width)
        
        # Progress Arc (start from top -90)
        if progress > 0.01:
            end_angle = -90 + (360 * progress)
            draw.arc(box, start=-90, end=end_angle, fill=color, width=width)
            
            # Rounded caps (optional, can be tricky with simple PIL arc)
            # For now, simple arc is cleaner than messy manual caps

