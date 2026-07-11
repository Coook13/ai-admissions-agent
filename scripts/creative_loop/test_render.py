"""Render 3 final ad variants for a ship.

All 3 share the same EVENT headline (เปิดบ้านนอร์ธเกต) — that's THE message.
Each variant has a different SUPPORTING hook and matching photo.

Usage:  venv/Scripts/python.exe -m scripts.creative_loop.test_render
"""

import asyncio
from pathlib import Path

from app.render_html import AdSpec, render_ad


PROJECT_ROOT = Path(__file__).resolve().parents[2]
ADS_DIR = PROJECT_ROOT / "ads" / "open-house-may-15"
PHOTOS = ADS_DIR / "photos"
FINAL_DIR = ADS_DIR / "final"
LOGO = ADS_DIR / "logo.png"


COMMON = dict(
    school_name_en="Northgate International School",
    school_name_th="โรงเรียนนอร์ธเกต",
    est_year="2549",
    years_count="20",
    kicker="เปิดบ้าน · OPEN HOUSE 2569",
    headline_th="เปิดบ้าน<br>นอร์ธเกต",
    date_th="วันเสาร์ที่ 15 พฤษภาคม 2569",
    time_th="09:00 – 12:00 น.",
    location_th="ใจกลางกรุงเทพฯ · เดินทางสะดวก",
    capacity_th="รับเฉพาะ 30 ครอบครัว",
    cta_text="ส่ง LINE จองที่นั่ง",
    phone="02-000-0000",
    qr_caption="สแกนเพิ่มเพื่อน LINE",
    qr_payload="https://northgate.example",
)


VARIANTS = [
    # A — Heritage / Trust
    dict(
        photo_path=PHOTOS / "photo_1.jpg",
        hook='20 ปีใจกลางกรุงเทพฯ · IEP · Phonics · <b>เห็นห้องเรียนจริงก่อนตัดสินใจฝากลูก</b>',
    ),
    # B — Small classes / Care
    dict(
        photo_path=PHOTOS / "photo_2.jpg",
        hook='ห้องเรียนละไม่เกิน 25 คน · <b>ครูจำชื่อลูกคุณได้ทุกคน</b> · ผลสอบ O-NET ดีต่อเนื่อง',
    ),
    # C — English / IEP
    dict(
        photo_path=PHOTOS / "photo_3.jpg",
        hook='IEP + Phonics ตั้งแต่อนุบาล · เด็กของเรา <b>พูดอังกฤษได้จริง</b> ตั้งแต่ ป.1',
    ),
]


async def main() -> None:
    FINAL_DIR.mkdir(parents=True, exist_ok=True)
    for i, variant in enumerate(VARIANTS, start=1):
        spec = AdSpec(logo_path=LOGO, **COMMON, **variant)
        png = await render_ad(spec)
        out = FINAL_DIR / f"ad_{i}.png"
        out.write_bytes(png)
        print(f"  ad_{i}: {out.name}  ({len(png):,} bytes)  photo={Path(variant['photo_path']).name}")


if __name__ == "__main__":
    asyncio.run(main())
