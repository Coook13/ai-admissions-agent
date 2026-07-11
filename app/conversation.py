from collections import defaultdict

MAX_PAIRS = 20

_store: dict[str, list[dict]] = defaultdict(list)


def get(user_id: str) -> list[dict]:
    """Return conversation history for user (empty list if new)."""
    return list(_store[user_id])


def append(user_id: str, user_msg: str, assistant_reply: str) -> None:
    """Append a user/assistant message pair. Truncates to MAX_PAIRS."""
    _store[user_id].append({"role": "user", "content": user_msg})
    _store[user_id].append({"role": "assistant", "content": assistant_reply})
    if len(_store[user_id]) > MAX_PAIRS * 2:
        _store[user_id] = _store[user_id][-MAX_PAIRS * 2:]


def clear(user_id: str) -> None:
    """Remove all history for a user."""
    _store[user_id] = []
