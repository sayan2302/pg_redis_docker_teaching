import json
import redis
from app.config import settings

redis_client = redis.from_url(settings.redis_url,decode_responses=True)

CACHE_TTL = 60  # seconds


def get_cached_todo(todo_id:int) -> dict | None:
    data = redis_client.get(f"todo:{todo_id}")
    if data:
        return json.loads(data)
    return None

def set_cached_todo(todo_id:int, todo_data:dict) -> None:
    redis_client.set(f"todo:{todo_id}",json.dumps(todo_data, default=str), ex=CACHE_TTL)


def delete_cached_todo(todo_id: int) -> None:
    redis_client.delete(f"todo:{todo_id}")