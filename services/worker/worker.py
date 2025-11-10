
"""
Background worker for async tasks
Currently placeholder - can be extended for:
- Long-running agent tasks
- Scheduled jobs
- Background processing
"""

import logging
from celery import Celery

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize Celery
app = Celery(
    'worker',
    broker='redis://redis:6379/0',
    backend='redis://redis:6379/0'
)

app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
)


@app.task(name='worker.example_task')
def example_task(x, y):
    """Example task"""
    logger.info(f"Running example task: {x} + {y}")
    return x + y


if __name__ == '__main__':
    app.start()
