import json
import os

import redis

MAX_MESSAGES = 10        # last 10 messages = 5 question/answer pairs
TTL_SECONDS = 86400      # conversation expires after 24 hours

_client = redis.Redis.from_url(
    os.getenv("REDIS_URL", "redis://localhost:6379/0"),
    decode_responses=True,
)


def _key(session_id: str) -> str:
    return f"docmind:chat:{session_id}"


def get_history(session_id: str) -> list[dict]:
    return [json.loads(x) for x in _client.lrange(_key(session_id), 0, -1)]


def add_message(session_id: str, role: str, content: str, sources=None) -> None:
    message = {"role": role, "content": content}
    if sources:
        message["sources"] = sources
    key = _key(session_id)
    pipe = _client.pipeline()
    pipe.rpush(key, json.dumps(message))
    pipe.ltrim(key, -MAX_MESSAGES, -1)
    pipe.expire(key, TTL_SECONDS)
    pipe.execute()


def clear_history(session_id: str) -> None:
    _client.delete(_key(session_id))