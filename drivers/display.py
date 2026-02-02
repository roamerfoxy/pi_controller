from luma.core.interface.serial import spi
from luma.lcd.device import st7789
import core.logger as logger

logger_drivers = logger.get_logger(__name__)

class DisplayManager:
    """
    Wraps the ST7789 library and Pillow. Provides a clean 240x240 canvas.
    """
    def __init__(self, port=None, device=None, gpio_DC=None, gpio_RST=None, bus_speed_hz=None):
        from core.config import config
        p = port if port is not None else config.get('hardware.display.port', 0)
        d = device if device is not None else config.get('hardware.display.device', 0)
        dc = gpio_DC if gpio_DC is not None else config.get('hardware.display.gpio_dc', 25)
        rst = gpio_RST if gpio_RST is not None else config.get('hardware.display.gpio_rst', 27)
        speed = bus_speed_hz if bus_speed_hz is not None else config.get('hardware.display.bus_speed_hz', 52000000)

        self.serial = spi(
            port=p, device=d, gpio_DC=dc, gpio_RST=rst, bus_speed_hz=speed
        )
        self.device = st7789(self.serial, rotate=0)
        self.width = self.device.width
        self.height = self.device.height
        logger_drivers.info(f"Display initialized: {self.width}x{self.height}")

    def get_device(self):
        return self.device

    def flush(self, image):
        """
        Displays the given image on the screen.
        """
        self.device.display(image)

    def cleanup(self):
        self.device.cleanup()
