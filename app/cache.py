import os
import json
from datetime import datetime
from redis import Redis

REDIS_URL = os.getenv('REDIS_URL', 'redis://localhost:6379/0')
redis_client = Redis.from_url(REDIS_URL)
CACHE_TTL = 300

def cache_get(key: str):
    data = redis_client.get(key)
    if data:
        return json.loads(data)
    return None

def cache_set(key: str, value: dict, ttl: int = CACHE_TTL):
    def default(o):
        if isinstance(o, datetime):
            return o.isoformat()
        raise TypeError
    redis_client.setex(key, ttl, json.dumps(value, default=default))

def cache_delete(key: str):
    redis_client.delete(key)

def cache_delete_pattern(pattern: str):
    for key in redis_client.scan_iter(match=pattern):
        redis_client.delete(key)