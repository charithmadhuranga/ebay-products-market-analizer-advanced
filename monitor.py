import logging
import time
from main import app

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("market_monitor.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("RealTimeMonitor")

def monitor_events():
    """
    Connects to the Celery broker and listens for task events in real-time.
    """
    logger.info("=== Starting Real-time Celery Monitor ===")
    logger.info("Waiting for events from Celery workers...")
    logger.info("Ensure you have a worker running with events enabled: celery -A main worker -E --loglevel=info")
    
    def on_task_received(event):
        logger.info(f"Task RECEIVED: {event.get('name')} [{event.get('uuid')}]")

    def on_task_started(event):
        logger.info(f"Task STARTED: [{event.get('uuid')}]")

    def on_task_succeeded(event):
        logger.info(f"Task SUCCEEDED: [{event.get('uuid')}]")
        if 'result' in event:
            logger.info(f"Result: {event.get('result')}")

    def on_task_failed(event):
        logger.error(f"Task FAILED: [{event.get('uuid')}]")
        logger.error(f"Exception: {event.get('exception')}")

    def on_task_retried(event):
        logger.warning(f"Task RETRIED: [{event.get('uuid')}]")

    # Connect to the broker and capture events
    try:
        with app.connection() as connection:
            recv = app.events.Receiver(connection, handlers={
                'task-received': on_task_received,
                'task-started': on_task_started,
                'task-succeeded': on_task_succeeded,
                'task-failed': on_task_failed,
                'task-retried': on_task_retried,
            })
            recv.capture(limit=None, timeout=None, wakeup=True)
    except KeyboardInterrupt:
        logger.info("Monitor stopped by user.")
    except Exception as e:
        logger.error(f"Connection error: {e}")
        logger.info("Is Redis running?")

if __name__ == "__main__":
    monitor_events()
