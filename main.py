import asyncio
from core.controller import AppController

async def main():
    """
    Main entry point.
    """
    app = AppController()
    await app.run()

def entry_point():
    """
    Synchronous entry point for the console script.
    """
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass

if __name__ == "__main__":
    entry_point()
