import asyncio
from typing import List, Any
from core.logger import get_logger

logger = get_logger(__name__)

class ServiceManager:
    """
    Manages the lifecycle of background services.
    """
    def __init__(self):
        self.services: List[Any] = []
        self.tasks: List[asyncio.Task] = []
        
    def register_service(self, service):
        """
        Registers a service instance. 
        Services are expected to have a `run()` awaitable method and a `cleanup()` awaitable method.
        """
        self.services.append(service)
        logger.info(f"Service registered: {service.__class__.__name__}")
        
    def start_all(self):
        """
        Starts all registered services as asyncio tasks.
        """
        for service in self.services:
            if hasattr(service, 'run'):
                logger.info(f"Starting service: {service.__class__.__name__}")
                task = asyncio.create_task(service.run())
                self.tasks.append(task)
            else:
                logger.warning(f"Service {service.__class__.__name__} has no 'run' method.")
                
    async def stop_all(self):
        """
        Stops all services and cleans up resources.
        """
        logger.info("Stopping all services...")
        
        # Cancel running tasks
        for task in self.tasks:
            task.cancel()
            
        # Wait for tasks to cancel (optional, but good practice)
        if self.tasks:
            await asyncio.gather(*self.tasks, return_exceptions=True)
            self.tasks.clear()
            
        # Call cleanup on services
        for service in self.services:
            if hasattr(service, 'cleanup'):
                try:
                    await service.cleanup()
                except Exception as e:
                    logger.error(f"Error cleaning up service {service.__class__.__name__}: {e}")
            else:
                logger.warning(f"Service {service.__class__.__name__} has no 'cleanup' method.")
        
        logger.info("All services stopped.")
