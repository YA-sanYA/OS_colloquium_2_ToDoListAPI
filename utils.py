from extensions import cache

def invalidate_task_cache(user_id, task_id=None):
    cache.delete(f"task_list_{user_id}")

    if task_id:
        cache.delete(f"task_detail_{user_id}_{task_id}")