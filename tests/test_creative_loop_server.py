from pathlib import Path

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi.testclient import TestClient

from scripts.creative_loop import server as srv


@pytest.fixture(autouse=True)
def reset_state():
    srv.STATE.clear()
    yield
    srv.STATE.clear()


@pytest.fixture
def fake_assets():
    """Stub _resolve_assets so tests never touch the filesystem for ad photos."""
    with patch.object(
        srv, "_resolve_assets",
        new=MagicMock(return_value=(Path("logo.png"), Path("photo.jpg"))),
    ):
        yield


def _fake_variations(n=6):
    return [
        {
            "primary_text": f"primary {i}",
            "headline": f"headline {i}",
            "description": f"desc {i}",
            "cta": "ส่ง LINE หาเรา",
            "angle": ["community", "bilingual", "urgency"][i % 3],
            "image_prompt": f"prompt {i}",
        }
        for i in range(n)
    ]


def _render_stub(with_bytes=False):
    """Mock replacement for _render_designs. Matches the real 4-arg signature."""
    def _inner(variations, *_args, **_kwargs):
        out = []
        for i, v in enumerate(variations):
            design = {"copy": v, "image_url": f"data:image/png;base64,fake{i}", "error": None}
            if with_bytes:
                design["image_bytes"] = b"\x89PNGfake" + str(i).encode()
            out.append(design)
        return out
    return AsyncMock(side_effect=_inner)


def test_root_returns_form_html():
    client = TestClient(srv.app)
    r = client.get("/")
    assert r.status_code == 200
    assert "Open House" in r.text or "creative" in r.text.lower() or "form" in r.text.lower()


def test_generate_calls_claude_and_stores_state(fake_assets):
    payload = {
        "event_name": "Open House — May 15",
        "factual": {
            "date": "2026-05-15",
            "time": "09:00–12:00",
            "location": "โรงเรียนนอร์ธเกต",
            "capacity": "30",
            "activities": "tour",
            "cta_url_ref": "fb-openhouse",
        },
        "aesthetic": {
            "theme": "warm",
            "mood": "welcoming",
            "color_hint": "cream",
            "image_subject": "children",
        },
    }
    with patch.object(srv, "generate_ad_copy_batch", new=AsyncMock(return_value=_fake_variations(6))), \
         patch.object(srv, "_render_designs", new=_render_stub()):
        client = TestClient(srv.app)
        r = client.post("/generate", json=payload)
        assert r.status_code == 200
        body = r.json()
        assert body["session_id"]
        assert len(body["designs"]) == 6
        assert body["round"] == 1
        sid = body["session_id"]
        assert sid in srv.STATE
        assert srv.STATE[sid]["round"] == 1


def test_iterate_uses_picks_as_seeds_and_increments_round(fake_assets):
    payload = {
        "event_name": "E",
        "factual": {"date": "x", "time": "x", "location": "x", "capacity": "x", "activities": "x", "cta_url_ref": "r"},
        "aesthetic": {"theme": "x", "mood": "x", "color_hint": "x", "image_subject": "x"},
    }
    with patch.object(srv, "generate_ad_copy_batch", new=AsyncMock(return_value=_fake_variations(6))), \
         patch.object(srv, "_render_designs", new=_render_stub()):
        client = TestClient(srv.app)
        sid = client.post("/generate", json=payload).json()["session_id"]
        r = client.post("/iterate", json={"session_id": sid, "picks": [0, 2]})
        assert r.status_code == 200
        body = r.json()
        assert body["round"] == 2
        assert len(body["designs"]) == 6
        # confirm seeds were passed to claude
        call_kwargs = srv.generate_ad_copy_batch.call_args[1]
        assert "seeds" in call_kwargs
        assert len(call_kwargs["seeds"]) == 2


def test_finalize_writes_three_pngs(tmp_path, monkeypatch, fake_assets):
    monkeypatch.chdir(tmp_path)
    payload = {
        "event_name": "Open House Final",
        "factual": {"date": "x", "time": "x", "location": "x", "capacity": "x", "activities": "x", "cta_url_ref": "r"},
        "aesthetic": {"theme": "x", "mood": "x", "color_hint": "x", "image_subject": "x"},
    }
    with patch.object(srv, "generate_ad_copy_batch", new=AsyncMock(return_value=_fake_variations(6))), \
         patch.object(srv, "_render_designs", new=_render_stub(with_bytes=True)):
        client = TestClient(srv.app)
        sid = client.post("/generate", json=payload).json()["session_id"]
        r = client.post("/finalize", json={"session_id": sid, "picks": [0, 1, 2]})
        assert r.status_code == 200
        body = r.json()
        assert body["saved_count"] == 3
        out_dir = tmp_path / "ads" / "open-house-final" / "final"
        files = list(out_dir.glob("ad_*.png"))
        assert len(files) == 3


def test_finalize_rejects_wrong_pick_count(fake_assets):
    payload = {
        "event_name": "E",
        "factual": {"date": "x", "time": "x", "location": "x", "capacity": "x", "activities": "x", "cta_url_ref": "r"},
        "aesthetic": {"theme": "x", "mood": "x", "color_hint": "x", "image_subject": "x"},
    }
    with patch.object(srv, "generate_ad_copy_batch", new=AsyncMock(return_value=_fake_variations(6))), \
         patch.object(srv, "_render_designs", new=_render_stub(with_bytes=True)):
        client = TestClient(srv.app)
        sid = client.post("/generate", json=payload).json()["session_id"]
        r = client.post("/finalize", json={"session_id": sid, "picks": [0, 1]})
        assert r.status_code == 400
