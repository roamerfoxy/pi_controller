from abc import ABC, abstractmethod
from PIL import ImageDraw

class BaseWindow(ABC):
    """
    An abstract class providing a draw(draw) interface.
    """
    @abstractmethod
    def draw(self, draw: ImageDraw.ImageDraw, width: int, height: int):
        pass

    def handle_input(self, event: str):
        """
        Optional input handler for the window.
        """
        pass
