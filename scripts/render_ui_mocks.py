import sys
import os
from PIL import Image, ImageDraw

# Add project root to path
sys.path.append(os.getcwd())

from ui.clock import DateTimeWindow
from ui.system import SystemStatusWindow
from ui.confirmation import ConfirmationWindow
from ui.movement import DeskMovementWindow
from ui.reminder import ReminderWindow
from ui.privacy import PrivacyWindow
from ui.welcome import WelcomeWindow

OUTPUT_DIR = "ui_mocks"
os.makedirs(OUTPUT_DIR, exist_ok=True)

def render_window(name, window, width=240, height=240):
    print(f"Rendering {name}...")
    img = Image.new("RGB", (width, height), (0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    try:
        window.draw(draw, width, height)
        img.save(f"{OUTPUT_DIR}/{name}.png")
        print(f"  Saved {name}.png")
    except Exception as e:
        print(f"  Error rendering {name}: {e}")
        import traceback
        traceback.print_exc()

def main():
    print("Starting UI Mock Render...")
    
    # 1. Clock
    render_window("clock", DateTimeWindow())
    
    # 2. System (Mock psutil if needed, but it might work if present)
    try:
        render_window("system", SystemStatusWindow())
    except Exception as e:
        print(f"Skipping system (deps issues): {e}")

    # 3. Confirmation
    conf = ConfirmationWindow(preset_name="Standing")
    conf.start_time = 0 # Simulate start
    render_window("confirmation", conf)
    
    # 4. Movement
    mov = DeskMovementWindow(preset_name="Sit")
    render_window("movement", mov)
    
    # 5. Reminder
    rem = ReminderWindow()
    rem.set_duration(45)
    render_window("reminder", rem)
    
    # 6. Privacy
    priv = PrivacyWindow()
    render_window("privacy", priv)
    
    # 7. Welcome
    wel = WelcomeWindow()
    render_window("welcome", wel)
    
    print("Done.")

if __name__ == "__main__":
    main()
