"""In-memory session state for the creative loop.

Each session tracks: form inputs, current round, all variations + images by round.
"""

from typing import Any
import uuid


class SessionStore(dict):
    def new_session(self, payload: dict) -> str:
        sid = uuid.uuid4().hex[:12]
        self[sid] = {
            "round": 0,
            "payload": payload,
            "rounds": [],
        }
        return sid

    def add_round(self, sid: str, designs: list[dict]) -> int:
        sess = self[sid]
        sess["round"] += 1
        sess["rounds"].append(designs)
        return sess["round"]

    def picks_to_seeds(self, sid: str, picks: list[int]) -> list[dict]:
        sess = self[sid]
        last_round = sess["rounds"][-1]
        return [last_round[i]["copy"] for i in picks if 0 <= i < len(last_round)]

    def latest_designs(self, sid: str) -> list[dict[str, Any]]:
        return self[sid]["rounds"][-1]


STATE = SessionStore()
