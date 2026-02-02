import asyncio
import httpx
import core.logger as logger
from core.events import EventBus, EventType
from core.state import SystemState

logger_desk = logger.get_logger(__name__)

class DeskService:
    """
    Centralized service for controlling the desk via REST API.
    """
    def __init__(self, event_bus: EventBus, state_machine=None, api_url: str = None):
        from core.config import config
        self.event_bus = event_bus
        self.state_machine = state_machine
        self.api_url = api_url or config.get('desk.api_url', "http://raspb-home-server.local:8000/desk/preset")
        self.timeout = config.get('desk.timeout', 30.0)
        self.client = httpx.AsyncClient()
        
        # Subscribe to requests
        self.event_bus.subscribe(EventType.DESK_PRESET_REQUESTED, self._on_preset_requested)
        logger_desk.info(f"DeskService initialized (API: {self.api_url})")

    def _on_preset_requested(self, preset_name: str):
        if self.state_machine and self.state_machine.current_state not in [SystemState.IDLE, SystemState.PENDING_CONFIRMATION]:
            logger_desk.warning(f"Ignored request for {preset_name}: system in state {self.state_machine.current_state.name}")
            return

        logger_desk.info(f"Desk preset requested: {preset_name}")
        if self.state_machine:
            self.state_machine.transition_to(SystemState.MOVING, context=f"Preset: {preset_name}")
        
        asyncio.create_task(self._apply_preset(preset_name))

    async def _apply_preset(self, preset_name: str):
        self.event_bus.emit(EventType.MOVEMENT_START, preset_name)
        try:
            response = await self.client.put(self.api_url, json={"name": preset_name}, timeout=self.timeout)
            response.raise_for_status()
            logger_desk.info(f"Successfully triggered desk move to: {preset_name}")
        except Exception as e:
            logger_desk.error(f"Failed to communicate with desk server: {e}")
        finally:
            if self.state_machine:
                self.state_machine.transition_to(SystemState.IDLE, context="Movement finished")
            self.event_bus.emit(EventType.MOVEMENT_END)

    async def cleanup(self):
        await self.client.aclose()
        logger_desk.info("DeskService cleaned up")
