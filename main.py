import asyncio
from core.dependency_container import DependencyContainer

async def main():
    """
    Main entry point.
    """
    container = DependencyContainer()
    app = container.create_app()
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
