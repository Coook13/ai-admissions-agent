"""Creative loop FastAPI server.

Run:  python -m scripts.creative_loop.server

Renders ad variations with HTML template + Playwright at 1080x1350.
"""

import asyncio
import base64
import json
import re
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel

from app.claude_client import generate_ad_copy_batch
from app.config import settings
from app.render_html import AdSpec, render_ad
from scripts.creative_loop.state import STATE


PROJECT_ROOT = Path(__file__).resolve().parents[2]
SCHOOLS_PATH = Path(__file__).parent / "schools.json"
TEMPLATE_PATH = Path(__file__).parent / "templates" / "index.html"

with SCHOOLS_PATH.open(encoding="utf-8") as f:
    _schools_cfg = json.load(f)
SCHOOL = _schools_cfg["schools"][_schools_cfg["default"]]


app = FastAPI(title="AI Admissions Agent — Creative Loop")


def _resolve_assets(payload: dict) -> tuple[Path, Path]:
    """Return (logo_path, photo_path). Defaults to the event's Open House assets."""
    factual = payload.get("factual", {})
    event_slug = _slugify(payload.get("event_name", "open-house"))
    ads_dir = PROJECT_ROOT / "ads" / event_slug
    logo = factual.get("logo_path") or ads_dir / "logo.png"
    photo = factual.get("photo_path") or next(
        (ads_dir / "photos").glob("*.[jJ][pP][gG]"), None
    )
    if photo is None:
        raise HTTPException(status_code=500, detail=f"no photos in {ads_dir / 'photos'}")
    return Path(logo), Path(photo)


class GeneratePayload(BaseModel):
    event_name: str
    factual: dict
    aesthetic: dict


class IteratePayload(BaseModel):
    session_id: str
    picks: list[int]


class FinalizePayload(BaseModel):
    session_id: str
    picks: list[int]


@app.get("/", response_class=HTMLResponse)
async def index() -> str:
    return TEMPLATE_PATH.read_text(encoding="utf-8")


async def _render_one(
    variation: dict,
    logo_path: Path,
    photo_path: Path,
    event_payload: dict,
) -> dict[str, Any]:
    """Render one ad variant via HTML template + Playwright.

    Maps Claude-generated `variation` (primary_text/headline/description/cta)
    onto AdSpec fields, then screenshots to PNG. Returns image_url as a base64
    data URL so the front-end can preview without writing to disk.
    """
    factual = event_payload.get("factual", {})
    spec = AdSpec(
        photo_path=photo_path,
        logo_path=logo_path,
        kicker=variation.get("kicker") or factual.get("kicker") or "OPEN HOUSE 2569",
        headline_th=variation.get("headline") or "เปิดบ้าน<br>นอร์ธเกต",
        subhead=variation.get("primary_text") or variation.get("description") or "",
        date_th=factual.get("date") or "วันเสาร์ที่ 15 พฤษภาคม 2569",
        time_th=factual.get("time") or "09:00 – 12:00 น.",
        location_th=factual.get("location") or "ใจกลางกรุงเทพฯ · เดินทางสะดวก",
        capacity_th=factual.get("capacity") or "รับเฉพาะ 30 ครอบครัว",
        cta_text=variation.get("cta") or "ส่ง LINE จองที่นั่ง",
    )
    try:
        png = await render_ad(spec)
        data_url = "data:image/png;base64," + base64.b64encode(png).decode("ascii")
        return {"copy": variation, "image_url": data_url, "image_bytes": png, "error": None}
    except Exception as exc:
        return {"copy": variation, "image_url": "", "image_bytes": b"", "error": str(exc)}


async def _render_designs(
    variations: list[dict], logo_path: Path, photo_path: Path, event_payload: dict
) -> list[dict[str, Any]]:
    return await asyncio.gather(
        *[_render_one(v, logo_path, photo_path, event_payload) for v in variations]
    )


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "event"


@app.post("/generate")
async def generate(payload: GeneratePayload) -> JSONResponse:
    sid = STATE.new_session(payload.model_dump())
    logo_path, photo_path = _resolve_assets(payload.model_dump())
    variations = await generate_ad_copy_batch(
        SCHOOL,
        payload.model_dump(),
        payload.aesthetic,
        count=6,
        seeds=None,
    )
    designs = await _render_designs(variations, logo_path, photo_path, payload.model_dump())
    round_num = STATE.add_round(sid, designs)
    return JSONResponse({
        "session_id": sid,
        "round": round_num,
        "designs": [_design_view(d) for d in designs],
    })


@app.post("/iterate")
async def iterate(payload: IteratePayload) -> JSONResponse:
    if payload.session_id not in STATE:
        raise HTTPException(status_code=404, detail="session not found")
    seeds = STATE.picks_to_seeds(payload.session_id, payload.picks)
    if not seeds:
        raise HTTPException(status_code=400, detail="no valid picks")
    sess = STATE[payload.session_id]
    logo_path, photo_path = _resolve_assets(sess["payload"])
    variations = await generate_ad_copy_batch(
        SCHOOL,
        sess["payload"],
        sess["payload"].get("aesthetic", {}),
        count=6,
        seeds=seeds,
    )
    designs = await _render_designs(variations, logo_path, photo_path, sess["payload"])
    round_num = STATE.add_round(payload.session_id, designs)
    return JSONResponse({
        "session_id": payload.session_id,
        "round": round_num,
        "designs": [_design_view(d) for d in designs],
    })


@app.post("/finalize")
async def finalize(payload: FinalizePayload) -> JSONResponse:
    if payload.session_id not in STATE:
        raise HTTPException(status_code=404, detail="session not found")
    if len(payload.picks) != 3:
        raise HTTPException(status_code=400, detail="finalize requires exactly 3 picks")
    sess = STATE[payload.session_id]
    latest = STATE.latest_designs(payload.session_id)
    event_slug = _slugify(sess["payload"]["event_name"])
    out_dir = Path("ads") / event_slug / "final"
    out_dir.mkdir(parents=True, exist_ok=True)

    saved = []
    for n, idx in enumerate(payload.picks, start=1):
        if not (0 <= idx < len(latest)):
            continue
        design = latest[idx]
        png = design.get("image_bytes") or b""
        path = out_dir / f"ad_{n}.png"
        path.write_bytes(png)
        saved.append({"path": str(path), "copy": design["copy"]})

    copy_path = out_dir / "copy.json"
    copy_path.write_text(
        json.dumps([s["copy"] for s in saved], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    return JSONResponse({
        "saved_count": len(saved),
        "output_dir": str(out_dir),
        "files": [s["path"] for s in saved],
    })


def _design_view(d: dict) -> dict:
    """Strip raw bytes before sending to client."""
    return {
        "copy": d["copy"],
        "image_url": d["image_url"],
        "error": d["error"],
    }


def main() -> None:
    import uvicorn
    import webbrowser
    import threading

    def _open():
        webbrowser.open("http://localhost:8001")

    threading.Timer(1.5, _open).start()
    uvicorn.run(app, host="127.0.0.1", port=8001)


if __name__ == "__main__":
    main()
