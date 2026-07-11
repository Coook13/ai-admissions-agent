"""Build a self-contained editable HTML file the school operator can open in any browser.

Embeds the logo + a default photo as base64. All text fields are contenteditable.
Photo click → file picker → swap. Download button uses html2canvas to export
the canvas as a 1080x1350 PNG.

Output: ads/open-house-may-15/editable_open_house.html  (single file, no deps)

Usage:  venv/Scripts/python.exe -m scripts.creative_loop.build_editable
"""

from __future__ import annotations

import base64
import json
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
ADS_DIR = PROJECT_ROOT / "ads" / "open-house-may-15"
PHOTOS_DIR = ADS_DIR / "photos"
LOGO_PATH = ADS_DIR / "logo.png"
OUT_PATH = ADS_DIR / "editable_open_house.html"


# Default photos to embed for quick swap (the operator can also upload their own)
DEFAULT_PHOTOS = [
    "photo_1.jpg",
    "photo_2.jpg",
    "photo_3.jpg",
    "photo_4.jpg",
    "photo_5.jpg",
]


def b64_data_url(path: Path) -> str:
    ext = path.suffix.lower().lstrip(".")
    mime = {"jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png"}.get(
        ext, "application/octet-stream"
    )
    return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode('ascii')}"


def main() -> None:
    logo_data = b64_data_url(LOGO_PATH)

    photo_options = []
    for fname in DEFAULT_PHOTOS:
        p = PHOTOS_DIR / fname
        if p.exists():
            photo_options.append({"name": fname, "data": b64_data_url(p)})

    html = HTML_TEMPLATE.replace("__LOGO_DATA__", logo_data)
    html = html.replace("__PHOTO_DEFAULT__", photo_options[0]["data"])
    html = html.replace("__PHOTO_OPTIONS_JSON__", json.dumps(photo_options))

    OUT_PATH.write_text(html, encoding="utf-8")
    size_mb = OUT_PATH.stat().st_size / 1024 / 1024
    print(f"Wrote {OUT_PATH}  ({size_mb:.2f} MB)")
    print(f"Open in any browser. No install needed.")


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="th">
<head>
<meta charset="UTF-8">
<title>เปิดบ้านนอร์ธเกต — แก้ไขได้</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+Thai:wght@300;400;500;600;700&family=Prompt:wght@300;400;500;600;700;800;900&family=Inter:wght@500;600;700&display=swap" rel="stylesheet">
<script src="https://cdnjs.cloudflare.com/ajax/libs/html2canvas/1.4.1/html2canvas.min.js"></script>
<style>
  * { margin: 0; padding: 0; box-sizing: border-box; }
  html, body {
    font-family: 'Prompt', 'IBM Plex Sans Thai', sans-serif;
    background: #f3f4f6;
    color: #111;
    -webkit-font-smoothing: antialiased;
    padding: 24px;
  }
  .toolbar {
    max-width: 1080px;
    margin: 0 auto 18px;
    background: #fff;
    border-radius: 14px;
    padding: 16px 20px;
    box-shadow: 0 4px 14px rgba(0,0,0,0.06);
    display: flex;
    gap: 14px;
    align-items: center;
    flex-wrap: wrap;
  }
  .toolbar h1 {
    font-size: 18px;
    font-weight: 700;
    margin-right: auto;
    color: #0E2A4F;
  }
  .toolbar button, .toolbar label {
    background: #0E2A4F;
    color: #fff;
    border: none;
    padding: 10px 18px;
    border-radius: 10px;
    font-family: inherit;
    font-size: 14px;
    font-weight: 600;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    gap: 8px;
  }
  .toolbar button.primary { background: #06C755; }
  .toolbar button.secondary { background: #C49A2C; }
  .toolbar button:hover, .toolbar label:hover { opacity: 0.9; }
  .toolbar input[type="file"] { display: none; }
  .toolbar .hint {
    width: 100%;
    font-size: 13px;
    color: #6b7280;
    margin-top: 8px;
    line-height: 1.5;
  }

  .photo-picker {
    max-width: 1080px;
    margin: 0 auto 18px;
    background: #fff;
    border-radius: 14px;
    padding: 14px 18px;
    box-shadow: 0 4px 14px rgba(0,0,0,0.06);
  }
  .photo-picker .label {
    font-size: 13px;
    font-weight: 600;
    color: #374151;
    margin-bottom: 10px;
  }
  .photo-picker .strip {
    display: flex;
    gap: 10px;
    overflow-x: auto;
    padding-bottom: 6px;
  }
  .photo-picker .strip img {
    height: 70px;
    border-radius: 8px;
    cursor: pointer;
    border: 3px solid transparent;
    object-fit: cover;
    transition: border-color 0.15s;
  }
  .photo-picker .strip img:hover { border-color: #C49A2C; }
  .photo-picker .strip img.active { border-color: #06C755; }

  /* ─── CANVAS (the actual ad) ─── */
  .canvas-wrap {
    max-width: 1080px;
    margin: 0 auto;
    box-shadow: 0 12px 40px rgba(0,0,0,0.18);
    border-radius: 8px;
    overflow: hidden;
  }
  .canvas {
    width: 1080px;
    height: 1350px;
    position: relative;
    overflow: hidden;
    background: #0E2A4F;
    color: #fff;
  }

  .hero {
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 760px;
    overflow: hidden;
    cursor: pointer;
  }
  .hero img {
    width: 100%; height: 100%;
    object-fit: cover;
    object-position: center;
    display: block;
  }
  .hero::before {
    content: "";
    position: absolute;
    top: 0; left: 0; right: 0; height: 280px;
    background: linear-gradient(to bottom, rgba(14,42,79,0.85) 0%, rgba(14,42,79,0) 100%);
    z-index: 2;
    pointer-events: none;
  }
  .hero::after {
    content: "";
    position: absolute;
    bottom: -1px; left: 0; right: 0;
    height: 240px;
    background: linear-gradient(to bottom, rgba(14,42,79,0) 0%, rgba(14,42,79,0.95) 75%, #0E2A4F 100%);
    pointer-events: none;
  }
  .hero-tip {
    position: absolute;
    top: 16px; right: 16px;
    z-index: 5;
    background: rgba(255,255,255,0.92);
    color: #0E2A4F;
    font-size: 12px;
    font-weight: 600;
    padding: 6px 12px;
    border-radius: 999px;
    pointer-events: none;
  }

  .brand {
    position: absolute;
    top: 50px; left: 60px;
    display: flex; align-items: center; gap: 22px;
    z-index: 3;
  }
  .brand img.logo {
    height: 130px; width: auto;
    filter: drop-shadow(0 4px 14px rgba(0,0,0,0.4));
  }
  .brand .id { line-height: 1.1; }
  .brand .id .th {
    font-family: 'Prompt', sans-serif;
    font-weight: 700;
    font-size: 38px;
    color: #fff;
    letter-spacing: -0.5px;
    text-shadow: 0 2px 12px rgba(0,0,0,0.5);
  }
  .brand .id .en {
    font-family: 'Inter', sans-serif;
    font-weight: 600;
    font-size: 14px;
    letter-spacing: 3px;
    color: #C49A2C;
    margin-top: 6px;
    text-transform: uppercase;
  }

  .event-tag {
    position: absolute;
    top: 660px; left: 60px;
    z-index: 4;
    background: #C49A2C;
    color: #0E2A4F;
    font-family: 'Prompt', sans-serif;
    font-weight: 700;
    font-size: 22px;
    letter-spacing: 1px;
    padding: 10px 22px;
    border-radius: 999px;
    box-shadow: 0 8px 24px rgba(0,0,0,0.3);
  }

  .body {
    position: absolute;
    top: 730px; left: 0; right: 0; bottom: 0;
    padding: 50px 60px 50px;
    display: flex;
    flex-direction: column;
  }

  .headline {
    font-family: 'Prompt', sans-serif;
    font-weight: 700;
    font-size: 116px;
    line-height: 0.94;
    letter-spacing: -3px;
    margin-bottom: 18px;
    color: #fff;
  }

  .hook {
    font-family: 'Prompt', sans-serif;
    font-weight: 400;
    font-size: 30px;
    line-height: 1.35;
    color: #C9D6E8;
    margin-bottom: 32px;
    border-left: 4px solid #C49A2C;
    padding-left: 20px;
  }
  .hook b { color: #fff; font-weight: 600; }

  .details {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 14px 30px;
    margin-bottom: 30px;
  }
  .detail {
    display: flex; align-items: center; gap: 14px;
    font-family: 'Prompt', sans-serif;
    font-size: 23px;
    font-weight: 500;
    line-height: 1.3;
    color: #E6EEF9;
  }
  .detail .icon {
    flex-shrink: 0;
    width: 42px; height: 42px;
    background: rgba(196,154,44,0.14);
    border: 1.5px solid #C49A2C;
    border-radius: 11px;
    display: flex; align-items: center; justify-content: center;
  }
  .detail .icon svg {
    width: 22px; height: 22px;
    stroke: #C49A2C;
    fill: none;
    stroke-width: 2.4;
    stroke-linecap: round;
    stroke-linejoin: round;
  }

  .foot {
    margin-top: auto;
    display: flex;
    align-items: center;
    gap: 22px;
  }
  .cta {
    background: #06C755;
    color: #fff;
    font-family: 'Prompt', sans-serif;
    font-weight: 700;
    font-size: 28px;
    padding: 22px 36px;
    border-radius: 14px;
    display: flex; align-items: center; gap: 14px;
    box-shadow: 0 12px 28px rgba(6,199,85,0.4);
  }
  .cta .line-mark {
    width: 38px; height: 38px;
    background: #fff;
    border-radius: 9px;
    color: #06C755;
    font-family: 'Inter', sans-serif;
    font-weight: 800;
    font-size: 17px;
    display: flex; align-items: center; justify-content: center;
  }
  .qr-block {
    margin-left: auto;
    display: flex; align-items: center; gap: 16px;
  }
  .qr-block .qr-placeholder {
    width: 100px; height: 100px;
    background: #fff;
    padding: 7px;
    border-radius: 12px;
    color: #6b7280;
    font-size: 11px;
    text-align: center;
    display: flex;
    align-items: center;
    justify-content: center;
    line-height: 1.2;
  }
  .qr-block .info {
    display: flex; flex-direction: column;
    line-height: 1.25;
  }
  .qr-block .phone {
    font-family: 'Inter', sans-serif;
    font-weight: 700;
    font-size: 24px;
    color: #fff;
    letter-spacing: 0.5px;
  }
  .qr-block .cap {
    font-family: 'Prompt', sans-serif;
    font-size: 17px;
    color: #B7C8DE;
    margin-top: 3px;
  }

  /* editable hint */
  [contenteditable="true"] {
    outline: none;
    transition: background-color 0.15s, box-shadow 0.15s;
    border-radius: 4px;
  }
  [contenteditable="true"]:hover {
    background: rgba(255, 215, 100, 0.15);
  }
  [contenteditable="true"]:focus {
    background: rgba(255, 215, 100, 0.25);
    box-shadow: 0 0 0 2px rgba(196, 154, 44, 0.5);
  }

  .render-mode [contenteditable="true"]:hover,
  .render-mode [contenteditable="true"]:focus {
    background: transparent;
    box-shadow: none;
  }
  .render-mode .hero-tip { display: none; }
</style>
</head>
<body>

<div class="toolbar">
  <h1>เปิดบ้านนอร์ธเกต — แก้ไขข้อความได้ทุกช่อง</h1>
  <label for="photo-upload">อัพโหลดรูปใหม่</label>
  <input type="file" id="photo-upload" accept="image/*">
  <button class="secondary" onclick="resetText()">รีเซ็ตข้อความ</button>
  <button class="primary" onclick="downloadPNG()">⬇ ดาวน์โหลด PNG</button>
  <div class="hint">
    คลิกที่ข้อความใดๆ เพื่อแก้ไข · คลิกที่รูปด้านบน หรือเลือกรูปจากแถบด้านล่าง · กด "ดาวน์โหลด PNG" เพื่อบันทึกเป็นรูป
  </div>
</div>

<div class="photo-picker">
  <div class="label">เลือกรูปจากคลังภาพโรงเรียน:</div>
  <div class="strip" id="photo-strip"></div>
</div>

<div class="canvas-wrap">
  <div class="canvas" id="canvas">

    <div class="hero" onclick="document.getElementById('photo-upload').click()">
      <img id="hero-img" src="__PHOTO_DEFAULT__" alt="">
      <div class="hero-tip">📷 คลิกเพื่อเปลี่ยนรูป</div>
    </div>

    <div class="brand">
      <img class="logo" src="__LOGO_DATA__" alt="">
      <div class="id">
        <div class="th" contenteditable="true">โรงเรียนนอร์ธเกต</div>
        <div class="en" contenteditable="true">EST. 2549 · NORTHGATE INTERNATIONAL SCHOOL</div>
      </div>
    </div>

    <div class="event-tag" contenteditable="true">เปิดบ้าน · OPEN HOUSE 2569</div>

    <div class="body">
      <div class="headline" contenteditable="true">เปิดบ้าน<br>นอร์ธเกต</div>
      <div class="hook" contenteditable="true">20 ปีใจกลางกรุงเทพฯ · IEP · Phonics · <b>เห็นห้องเรียนจริงก่อนตัดสินใจฝากลูก</b></div>

      <div class="details">
        <div class="detail">
          <div class="icon"><svg viewBox="0 0 24 24"><rect x="3" y="5" width="18" height="16" rx="2"/><line x1="3" y1="10" x2="21" y2="10"/><line x1="8" y1="3" x2="8" y2="7"/><line x1="16" y1="3" x2="16" y2="7"/></svg></div>
          <div contenteditable="true">วันเสาร์ที่ 15 พฤษภาคม 2569</div>
        </div>
        <div class="detail">
          <div class="icon"><svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><polyline points="12,7 12,12 15.5,14"/></svg></div>
          <div contenteditable="true">09:00 – 12:00 น.</div>
        </div>
        <div class="detail">
          <div class="icon"><svg viewBox="0 0 24 24"><path d="M12 22s7-7 7-13a7 7 0 0 0-14 0c0 6 7 13 7 13z"/><circle cx="12" cy="9" r="2.5"/></svg></div>
          <div contenteditable="true">ใจกลางกรุงเทพฯ · เดินทางสะดวก</div>
        </div>
        <div class="detail">
          <div class="icon"><svg viewBox="0 0 24 24"><circle cx="12" cy="8" r="3.5"/><path d="M5 21c0-3.5 3-6 7-6s7 2.5 7 6"/></svg></div>
          <div contenteditable="true">รับเฉพาะ 30 ครอบครัว</div>
        </div>
      </div>

      <div class="foot">
        <div class="cta">
          <div class="line-mark">L</div>
          <span contenteditable="true">ส่ง LINE จองที่นั่ง</span>
        </div>
        <div class="qr-block">
          <div class="qr-placeholder">วาง QR<br>LINE OA<br>ที่นี่</div>
          <div class="info">
            <div class="phone" contenteditable="true">02-000-0000</div>
            <div class="cap" contenteditable="true">สแกนเพิ่มเพื่อน LINE</div>
          </div>
        </div>
      </div>
    </div>

  </div>
</div>

<script>
const PHOTO_OPTIONS = __PHOTO_OPTIONS_JSON__;

// Build photo picker strip
const strip = document.getElementById('photo-strip');
PHOTO_OPTIONS.forEach((p, idx) => {
  const img = document.createElement('img');
  img.src = p.data;
  img.title = p.name;
  if (idx === 0) img.classList.add('active');
  img.onclick = () => {
    document.getElementById('hero-img').src = p.data;
    document.querySelectorAll('#photo-strip img').forEach(i => i.classList.remove('active'));
    img.classList.add('active');
  };
  strip.appendChild(img);
});

// Photo upload
document.getElementById('photo-upload').addEventListener('change', (e) => {
  const file = e.target.files[0];
  if (!file) return;
  const reader = new FileReader();
  reader.onload = (ev) => {
    document.getElementById('hero-img').src = ev.target.result;
    document.querySelectorAll('#photo-strip img').forEach(i => i.classList.remove('active'));
  };
  reader.readAsDataURL(file);
});

// Reset text to original
const ORIGINAL_TEXT = {};
document.querySelectorAll('[contenteditable="true"]').forEach((el, i) => {
  ORIGINAL_TEXT[i] = el.innerHTML;
});
function resetText() {
  if (!confirm('รีเซ็ตข้อความทั้งหมดกลับเป็นค่าเริ่มต้น?')) return;
  document.querySelectorAll('[contenteditable="true"]').forEach((el, i) => {
    el.innerHTML = ORIGINAL_TEXT[i];
  });
}

// Download as PNG via html2canvas
async function downloadPNG() {
  const canvas = document.getElementById('canvas');
  document.body.classList.add('render-mode');
  // Brief pause to let style update
  await new Promise(r => setTimeout(r, 100));
  try {
    const result = await html2canvas(canvas, {
      width: 1080,
      height: 1350,
      scale: 2,
      useCORS: true,
      backgroundColor: '#0E2A4F',
      logging: false,
    });
    const link = document.createElement('a');
    link.download = 'northgate_open_house.png';
    link.href = result.toDataURL('image/png');
    link.click();
  } catch (err) {
    alert('Error generating PNG: ' + err.message);
  } finally {
    document.body.classList.remove('render-mode');
  }
}
</script>

</body>
</html>
"""


if __name__ == "__main__":
    main()
