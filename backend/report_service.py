"""Report rendering and notification template helpers."""
import csv
import html
import io
import hashlib
from datetime import datetime
from pathlib import Path
from urllib.parse import quote

from PIL import Image, ImageDraw, ImageFont, ImageOps

try:
    import qrcode
except Exception:  # pragma: no cover - optional dependency
    qrcode = None


def format_currency(amount: int) -> str:
    return f"Rs. {int(amount or 0):,}"


def _get_font(size: int, bold: bool = False):
    candidates = [
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/calibri.ttf",
    ]
    for candidate in candidates:
        try:
            return ImageFont.truetype(candidate, size=size)
        except Exception:
            continue
    return ImageFont.load_default()


def _verification_code(violation: dict) -> str:
    seed = "|".join([
        str(violation.get("id", "")),
        str(violation.get("timestamp", "")),
        str(violation.get("plate", "")),
        str(violation.get("type", "")),
        str(violation.get("fine_amount", "")),
    ])
    return hashlib.sha256(seed.encode()).hexdigest()[:12].upper()


def _qr_image(text: str, size: int = 240) -> Image.Image:
    if qrcode is not None:
        qr = qrcode.QRCode(border=2, box_size=8)
        qr.add_data(text)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white").convert("RGB")
        return img.resize((size, size), Image.Resampling.NEAREST)

    # Fallback: visually QR-like deterministic grid.
    grid = 29
    module = size // grid
    img = Image.new("RGB", (module * grid, module * grid), "white")
    draw = ImageDraw.Draw(img)
    digest = hashlib.sha256(text.encode()).digest()

    def draw_finder(x0: int, y0: int):
        draw.rectangle([x0, y0, x0 + 6 * module, y0 + 6 * module], fill="black")
        draw.rectangle([x0 + module, y0 + module, x0 + 5 * module, y0 + 5 * module], fill="white")
        draw.rectangle([x0 + 2 * module, y0 + 2 * module, x0 + 4 * module, y0 + 4 * module], fill="black")

    draw_finder(0, 0)
    draw_finder(img.width - 6 * module, 0)
    draw_finder(0, img.height - 6 * module)

    for y in range(grid):
        for x in range(grid):
            if x < 7 and y < 7 or x >= grid - 7 and y < 7 or x < 7 and y >= grid - 7:
                continue
            bit_index = (x * 31 + y * 17) % (len(digest) * 8)
            byte = digest[bit_index // 8]
            on = (byte >> (bit_index % 8)) & 1
            if on:
                draw.rectangle(
                    [x * module, y * module, (x + 1) * module - 1, (y + 1) * module - 1],
                    fill="black",
                )
    return img.resize((size, size), Image.Resampling.NEAREST)


def build_report_pdf(violation: dict) -> bytes:
    verification_code = _verification_code(violation)
    verification_url = f"http://localhost:8000/reports/{violation.get('id')}"
    evidence_path = violation.get("image_path")
    page = Image.new("RGB", (1654, 2339), "white")
    draw = ImageDraw.Draw(page)

    title_font = _get_font(40, bold=True)
    heading_font = _get_font(28, bold=True)
    body_font = _get_font(20)
    small_font = _get_font(16)

    draw.rectangle([60, 60, 1594, 160], fill="#0f172a")
    draw.text((90, 88), "Traffic Violation Report", fill="white", font=title_font)
    draw.text((90, 140), f"Case #{violation.get('id', 'N/A')}", fill="#cbd5e1", font=small_font)

    y = 210
    fields = [
        ("Violation Type", str(violation.get("type", "N/A")).replace("_", " ").title()),
        ("Status", str(violation.get("status", "pending")).title()),
        ("Timestamp", str(violation.get("timestamp") or datetime.now().isoformat())),
        ("Plate", str(violation.get("plate") or "Not detected")),
        ("Confidence", f"{float(violation.get('confidence') or 0) * 100:.1f}%"),
        ("Fine", format_currency(violation.get("fine_amount", 0))),
        ("Law", str(violation.get("law_section") or "N/A")),
        ("Reviewer", str(violation.get("reviewed_by") or "Pending")),
    ]
    for idx, (label, value) in enumerate(fields):
        x = 80 + (idx % 2) * 750
        row_y = y + (idx // 2) * 115
        draw.rounded_rectangle([x, row_y, x + 680, row_y + 92], radius=18, outline="#dbe3ee", width=2, fill="#f8fbff")
        draw.text((x + 24, row_y + 16), label, fill="#64748b", font=small_font)
        draw.text((x + 24, row_y + 44), value, fill="#0f172a", font=heading_font if idx < 2 else body_font)

    notice_y = 560
    draw.rounded_rectangle([80, notice_y, 1574, notice_y + 170], radius=20, outline="#fdba74", width=2, fill="#fff7ed")
    draw.text((108, notice_y + 18), "Legal basis", fill="#9a3412", font=heading_font)
    draw.multiline_text(
        (108, notice_y + 62),
        str(violation.get("law_description") or "N/A"),
        fill="#7c2d12",
        font=body_font,
        spacing=8,
    )

    qr = _qr_image(verification_url, size=260)
    page.paste(qr, (1320, 770))
    draw.text((1320, 1048), "Verification QR", fill="#334155", font=small_font)
    draw.text((1320, 1080), verification_code, fill="#0f172a", font=heading_font)
    draw.text((1320, 1130), "Scan to verify this case report", fill="#64748b", font=small_font)

    if evidence_path and Path(evidence_path).exists():
        try:
            evidence = Image.open(evidence_path).convert("RGB")
            evidence = ImageOps.contain(evidence, (1180, 780))
            frame = Image.new("RGB", (1220, 820), "#f8fbff")
            frame_draw = ImageDraw.Draw(frame)
            frame_draw.rounded_rectangle([0, 0, 1219, 819], radius=18, outline="#dbe3ee", width=2)
            frame.paste(evidence, ((1210 - evidence.width) // 2, (800 - evidence.height) // 2))
            page.paste(frame, (80, 1240))
            draw.text((80, 1190), "Evidence", fill="#0f172a", font=heading_font)
        except Exception:
            pass
    else:
        draw.rounded_rectangle([80, 1240, 1300, 2060], radius=18, outline="#dbe3ee", width=2, fill="#f8fbff")
        draw.text((108, 1280), "Evidence image not available", fill="#64748b", font=body_font)

    draw.text((80, 2110), f"Generated at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", fill="#64748b", font=small_font)
    draw.text((80, 2142), verification_url, fill="#0284c7", font=small_font)

    buffer = io.BytesIO()
    page.save(buffer, format="PDF", resolution=150.0)
    return buffer.getvalue()


def build_report_html(violation: dict) -> str:
    timestamp = violation.get("timestamp") or datetime.now().isoformat()
    confidence = violation.get("confidence")
    confidence_text = f"{confidence * 100:.1f}%" if isinstance(confidence, (int, float)) else "N/A"
    image_block = ""
    if violation.get("id") and violation.get("image_path"):
        image_block = f'<img src="/images/{violation["id"]}" alt="Violation evidence" class="evidence">'

    return f"""<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <title>Traffic Violation Report #{violation.get("id")}</title>
  <style>
    body {{ font-family: Arial, sans-serif; margin: 32px; color: #172033; }}
    .header {{ border-bottom: 3px solid #0f766e; padding-bottom: 16px; margin-bottom: 24px; }}
    h1 {{ margin: 0 0 6px; font-size: 28px; }}
    .muted {{ color: #64748b; }}
    .grid {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; }}
    .field {{ border: 1px solid #d8dee9; padding: 12px; border-radius: 8px; }}
    .label {{ color: #64748b; font-size: 12px; text-transform: uppercase; }}
    .value {{ font-size: 17px; font-weight: 700; margin-top: 4px; }}
    .evidence {{ width: 100%; max-height: 520px; object-fit: contain; border: 1px solid #d8dee9; border-radius: 8px; margin-top: 18px; }}
    .notice {{ margin-top: 22px; background: #fff7ed; border: 1px solid #fed7aa; padding: 14px; border-radius: 8px; }}
    @media print {{ body {{ margin: 18mm; }} .no-print {{ display: none; }} }}
  </style>
</head>
<body>
  <div class="header">
    <h1>Traffic Violation Report</h1>
    <div class="muted">AI-generated evidence summary. Review before official enforcement.</div>
  </div>
  <div class="grid">
    <div class="field"><div class="label">Violation ID</div><div class="value">#{html.escape(str(violation.get("id", "N/A")))}</div></div>
    <div class="field"><div class="label">Status</div><div class="value">{html.escape(str(violation.get("status", "pending")).title())}</div></div>
    <div class="field"><div class="label">Violation</div><div class="value">{html.escape(str(violation.get("type", "N/A")).replace("_", " ").title())}</div></div>
    <div class="field"><div class="label">Timestamp</div><div class="value">{html.escape(str(timestamp))}</div></div>
    <div class="field"><div class="label">Number Plate OCR</div><div class="value">{html.escape(str(violation.get("plate") or "Not detected"))}</div></div>
    <div class="field"><div class="label">AI Confidence</div><div class="value">{confidence_text}</div></div>
    <div class="field"><div class="label">Fine</div><div class="value">{format_currency(violation.get("fine_amount", 0))}</div></div>
    <div class="field"><div class="label">Law</div><div class="value">{html.escape(str(violation.get("law_section") or "N/A"))}</div></div>
  </div>
  <div class="notice">
    <strong>Legal basis:</strong> {html.escape(str(violation.get("law_description") or "N/A"))}
  </div>
  {image_block}
  <p class="muted">Generated at {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}</p>
</body>
</html>"""


def build_csv(violations: list[dict]) -> str:
    output = io.StringIO()
    fields = [
        "id", "type", "timestamp", "plate", "confidence", "fine_amount",
        "law_section", "status", "created_at",
    ]
    writer = csv.DictWriter(output, fieldnames=fields)
    writer.writeheader()
    for violation in violations:
        writer.writerow({field: violation.get(field, "") for field in fields})
    return output.getvalue()


def build_notification_text(violation: dict) -> str:
    confidence = violation.get("confidence")
    confidence_text = f"{confidence * 100:.1f}%" if isinstance(confidence, (int, float)) else "N/A"
    return "\n".join([
        "Traffic Violation Report",
        f"ID: #{violation.get('id', 'N/A')}",
        f"Violation: {str(violation.get('type', 'N/A')).replace('_', ' ').title()}",
        f"Plate: {violation.get('plate') or 'Not detected'}",
        f"Confidence: {confidence_text}",
        f"Fine: {format_currency(violation.get('fine_amount', 0))}",
        f"Law: {violation.get('law_section') or 'N/A'}",
        f"Case code: {_verification_code(violation)}",
        "Please review the evidence before enforcement.",
    ])


def build_whatsapp_url(phone_number: str, violation: dict) -> str:
    text = quote(build_notification_text(violation))
    if phone_number:
        return f"https://wa.me/{phone_number}?text={text}"
    return f"https://wa.me/?text={text}"
