import asyncio
import time
import logging
from typing import Optional

from core.events import EventBus, EventType
import core.logger as logger_mod

logger = logger_mod.get_logger(__name__)

class SittingTracker:
    """Tracks sitting duration and emits reminders to stand up."""
    
    def __init__(self, event_bus: EventBus, config: dict):
        self.event_bus = event_bus
        self.enabled = config.get("sitting_tracker.enabled", True)
        self.reminder_seconds = config.get("sitting_tracker.reminder_minutes", 30) * 60
        self.snooze_seconds = config.get("sitting_tracker.snooze_minutes", 5) * 60
        self.min_away_reset_seconds = config.get("sitting_tracker.min_away_reset_seconds", 60.0)
        
        self.current_posture: Optional[str] = None
        self.sitting_start_time: Optional[float] = None
        self.last_reminder_time: Optional[float] = None
        self.last_away_time: Optional[float] = None
        self.running = False
        self._task: Optional[asyncio.Task] = None
        
        # Load posture mapping from config
        self.posture_mapping = config.get("sitting_tracker.posture_mapping", {
            "Sitting": "Sitting",
            "Standing": "Standing",
            "Focus": "Sitting",
            "Social": "Standing"
        })
        
        # Subscribe to events
        # Listen to MOVEMENT_START to catch both button and gesture triggers
        self.event_bus.subscribe(EventType.MOVEMENT_START, self._on_movement_start)
        # We still listen to INTENT for better logging/future features
        self.event_bus.subscribe(EventType.DESK_PRESET_INTENT, self._on_posture_intent)
        
        # User Presence
        self.event_bus.subscribe(EventType.USER_AWAY, self._on_user_away)
        self.event_bus.subscribe(EventType.USER_PRESENT, self._on_user_present)
        
        logger.info(f"SittingTracker initialized (enabled={self.enabled}, reminder={self.reminder_seconds}s)")
    
    def _on_posture_intent(self, preset: str):
        """Called when a posture intent is detected (before confirmation)."""
        logger.debug(f"Posture intent detected: {preset}")

    def _on_user_away(self):
        """Called when user leaves the desk."""
        self.last_away_time = time.time()
        logger.info("User away - pausing sitting tracking implicitly")

    def _on_user_present(self):
        """Called when user returns to the desk."""
        current_time = time.time()
        
        # Check how long user was away
        away_duration = 0
        if self.last_away_time:
            away_duration = current_time - self.last_away_time
            self.last_away_time = None
        
        logger.info(f"User returned after {away_duration:.1f}s away.")

        # Only restart tracking if:
        # 1. We are currently sitting
        # 2. Users was away long enough to count as a "reset" (break)
        if self.current_posture == "Sitting":
            if away_duration >= self.min_away_reset_seconds:
                self.sitting_start_time = current_time
                self.last_reminder_time = None
                logger.info("Sitting timer RESTARTED (Long break detected)")
            else:
                logger.info("Sitting timer RESUMED/CONTINUED (Short break detected)")
                # Ideally we should ADD the away_duration to start_time to effectively "pause" the clock
                # i.e. start_time moves forward by away_duration
                if self.sitting_start_time:
                    self.sitting_start_time += away_duration
                    logger.info(f"Adjusted start time by +{away_duration:.1f}s to exclude break")
        else:
            logger.info(f"User returned - Current posture is {self.current_posture}, timer not started.")

    def _on_movement_start(self, preset_name: str):
        """Called when any desk movement actually begins (button or gesture)."""
        current_time = time.time()
        
        # Resolve preset to posture using mapping
        new_posture = self.posture_mapping.get(preset_name)
        if not new_posture:
            logger.debug(f"Preset {preset_name} has no posture mapping, ignoring.")
            return

        if new_posture == "Sitting":
            if self.current_posture != "Sitting":
                self.sitting_start_time = current_time
                self.current_posture = "Sitting"
                logger.info(f"Started sitting at {time.strftime('%H:%M:%S', time.localtime(current_time))} (preset: {preset_name})")
                self.event_bus.emit(EventType.POSTURE_CHANGED, "Sitting")
        
        elif new_posture == "Standing":
            if self.current_posture == "Sitting":
                sitting_duration = current_time - self.sitting_start_time if self.sitting_start_time else 0
                logger.info(f"Stopped sitting after {sitting_duration/60:.1f} minutes")
                self.current_posture = "Standing"
                self.sitting_start_time = None
                self.last_reminder_time = None
                self.event_bus.emit(EventType.POSTURE_CHANGED, "Standing")
    
    async def run(self):
        """Main loop to check sitting duration and emit reminders."""
        if not self.enabled:
            logger.info("SittingTracker is disabled")
            return
        
        self.running = True
        logger.info("SittingTracker started")
        
        try:
            while self.running:
                await asyncio.sleep(10)  # Check every 10 seconds
                
                if self.current_posture == "Sitting" and self.sitting_start_time:
                    current_time = time.time()
                    sitting_duration = current_time - self.sitting_start_time
                    
                    # Check if we should send a reminder
                    should_remind = False
                    
                    if self.last_reminder_time is None:
                        # First reminder after sitting for reminder_seconds
                        if sitting_duration >= self.reminder_seconds:
                            should_remind = True
                    else:
                        # Subsequent reminders after snooze period
                        time_since_last_reminder = current_time - self.last_reminder_time
                        if time_since_last_reminder >= self.snooze_seconds:
                            should_remind = True
                    
                    if should_remind:
                        minutes_sitting = int(sitting_duration / 60)
                        logger.info(f"Emitting standing reminder (sitting for {minutes_sitting} minutes)")
                        self.event_bus.emit(EventType.STANDING_REMINDER, minutes_sitting)
                        self.last_reminder_time = current_time
        
        except asyncio.CancelledError:
            logger.info("SittingTracker cancelled")
            raise
        except Exception as e:
            logger.error(f"Error in SittingTracker: {e}", exc_info=True)
        finally:
            self.running = False
    
    async def cleanup(self):
        """Stop the tracker."""
        logger.info("SittingTracker cleanup")
        self.running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
