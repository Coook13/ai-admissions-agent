"""HTML → PNG ad renderer.

Uses Jinja2 to fill a template, Playwright (Chromium headless) to screenshot
it at 1080x1350. Generates a placeholder QR via the qrcode library.

Public entry: render_ad(spec) -> bytes (PNG).
"""

from __future__ import annotations

import base64
import io
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import qrcode
from jinja2 import Environment, FileSystemLoader, select_autoescape
from playwright.async_api import async_playwright


TEMPLATES_DIR = Path(__file__).parent / "templates_html"
DEFAULT_TEMPLATE = "open_house_v2.html"

CANVAS_W = 1080
CANVAS_H = 1350

_env = Environment(
    loader=FileSystemLoader(str(TEMPLATES_DIR)),
    autoescape=select_autoescape(["html"]),
)


def _data_url(path: Path | str, mime: str | None = None) -> str:
    p = Path(path)
    if mime is None:
        ext = p.suffix.lower().lstrip(".")
        mime = {"jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png"}.get(
            ext, "application/octet-stream"
        )
    return f"data:{mime};base64,{base64.b64encode(p.read_bytes()).decode('ascii')}"


def _qr_data_url(payload: str) -> str:
    qr = qrcode.QRCode(box_size=8, border=2)
    qr.add_data(payload)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#0E2A4F", back_color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return f"data:image/png;base64,{base64.b64encode(buf.getvalue()).decode('ascii')}"


@dataclass
class AdSpec:
    """Everything needed to render one ad. All fields are user-editable."""
    photo_path: str | Path
    logo_path: str | Path

    school_name_en: str = "Northgate International School"
    school_name_th: str = "โรงเรียนนอร์ธเกต"
    est_year: str = "2549"
    years_count: str = "20"

    kicker: str = "เปิดบ้าน 2569 · OPEN HOUSE"
    headline_th: str = "เปิดบ้าน\nนอร์ธเกต"
    hook: str = "พบครูทุกระดับชั้น · ทดลองเรียน · พูดคุยกับผู้ปกครอง <b>ก่อนตัดสินใจฝากลูก</b>"
    subhead: str = ""  # legacy, unused by v2

    date_th: str = "วันเสาร์ที่ 15 พฤษภาคม 2569"
    time_th: str = "09:00 – 12:00 น."
    location_th: str = "โรงเรียนนอร์ธเกต กรุงเทพฯ"
    capacity_th: str = "รับ 30 ครอบครัว"

    cta_text: str = "ทักเราทาง LINE"
    phone: str = "02-000-0000"
    qr_caption: str = "สแกนเพิ่มเพื่อน"
    qr_payload: str = "https://northgate.example"

    template: str = DEFAULT_TEMPLATE


def _spec_to_context(spec: AdSpec) -> dict[str, Any]:
    return {
        "photo_url": _data_url(spec.photo_path),
        "logo_url": _data_url(spec.logo_path),
        "qr_url": _qr_data_url(spec.qr_payload),
        "school_name_en": spec.school_name_en,
        "school_name_th": spec.school_name_th,
        "est_year": spec.est_year,
        "years_count": spec.years_count,
        "kicker": spec.kicker,
        "headline_th": spec.headline_th.replace("\n", "<br>"),
        "hook": spec.hook,
        "subhead": spec.subhead,
        "date_th": spec.date_th,
        "time_th": spec.time_th,
        "location_th": spec.location_th,
        "capacity_th": spec.capacity_th,
        "cta_text": spec.cta_text,
        "phone": spec.phone,
        "qr_caption": spec.qr_caption,
    }


def render_html(spec: AdSpec) -> str:
    template = _env.get_template(spec.template)
    return template.render(**_spec_to_context(spec))


async def render_ad(spec: AdSpec) -> bytes:
    """Render an ad spec to a PNG byte string at 1080x1350."""
    html = render_html(spec)

    async with async_playwright() as p:
        browser = await p.chromium.launch(args=["--font-render-hinting=none"])
        context = await browser.new_context(
            viewport={"width": CANVAS_W, "height": CANVAS_H},
            device_scale_factor=2,
        )
        page = await context.new_page()
        await page.set_content(html, wait_until="networkidle")
        await page.wait_for_timeout(400)
        png = await page.screenshot(
            type="png",
            clip={"x": 0, "y": 0, "width": CANVAS_W, "height": CANVAS_H},
            omit_background=False,
        )
        await browser.close()
    return png
