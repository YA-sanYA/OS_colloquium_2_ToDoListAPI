import time
import logging
from extensions import celery_app

@celery_app.task(name="process_heavy_task")
def process_heavy_task(task_title):
    logging.info(f"--- Начало обработки задачи: {task_title} ---")
    time.sleep(10) 
    logging.info(f"--- Задача {task_title} успешно обработана в фоне! ---")
    return True