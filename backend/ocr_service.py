"""Optional number plate OCR helpers.

The app works without OCR dependencies. If pytesseract or easyocr is installed,
this module will use it and otherwise returns an empty plate value.
"""
import re
from typing import Optional

import cv2
import numpy as np


PLATE_RE = re.compile(r"\b([A-Z]{2}[0-9]{1,2}[A-Z]{1,3}[0-9]{3,4})\b")
MONTH_RE = re.compile(r"\b(JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)\b")
CONFUSABLES = str.maketrans({
    "O": "0",
    "I": "1",
    "L": "1",
    "Z": "2",
    "S": "5",
    "B": "8",
    "G": "6",
})


def normalize_plate(text: str) -> Optional[str]:
    text = re.sub(r"[^A-Za-z0-9]", "", text or "").upper()
    if not text:
        return None

    match = PLATE_RE.search(text)
    if match:
        return match.group(1)

    translated = text.translate(CONFUSABLES)
    match = PLATE_RE.search(translated)
    if match:
        return match.group(1)

    if len(translated) >= 8 and len(translated) <= 12:
        return translated
    return None


def _candidate_regions(frame: np.ndarray) -> list[np.ndarray]:
    height, width = frame.shape[:2]
    lower = frame[int(height * 0.50):height, :]
    candidates = []

    try:
        gray = cv2.cvtColor(lower, cv2.COLOR_BGR2GRAY)
        gray = cv2.GaussianBlur(gray, (5, 5), 0)
        edges = cv2.Canny(gray, 70, 180)
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 3))
        edges = cv2.dilate(edges, kernel, iterations=2)
        edges = cv2.morphologyEx(edges, cv2.MORPH_CLOSE, kernel, iterations=2)

        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        h, w = lower.shape[:2]
        frame_area = h * w
        scored_boxes: list[tuple[float, tuple[int, int, int, int]]] = []

        for contour in contours:
            area = cv2.contourArea(contour)
            if area < frame_area * 0.0015 or area > frame_area * 0.12:
                continue

            x, y, bw, bh = cv2.boundingRect(contour)
            if bw < 40 or bh < 18:
                continue

            aspect = max(bw, bh) / max(1, min(bw, bh))
            if aspect < 1.0 or aspect > 6.5:
                continue

            center_x = x + bw / 2.0
            center_y = y + bh / 2.0
            horizontal_penalty = abs(center_x - (w / 2.0)) / w
            vertical_bonus = center_y / h
            score = (area / frame_area) + (vertical_bonus * 0.12) - (horizontal_penalty * 0.08)
            scored_boxes.append((score, (x, y, bw, bh)))

        scored_boxes.sort(key=lambda item: item[0], reverse=True)
        for _, (x, y, bw, bh) in scored_boxes[:8]:
            pad_x = int(bw * 0.18)
            pad_y = int(bh * 0.22)
            x1 = max(0, x - pad_x)
            y1 = max(0, y - pad_y)
            x2 = min(w, x + bw + pad_x)
            y2 = min(h, y + bh + pad_y)
            crop = lower[y1:y2, x1:x2]
            if crop.size:
                candidates.append(crop)
    except Exception:
        pass

    center_x1 = int(width * 0.28)
    center_x2 = int(width * 0.72)
    center_y1 = int(height * 0.58)
    center_y2 = int(height * 0.93)
    candidates.append(frame[center_y1:center_y2, center_x1:center_x2])
    candidates.append(frame[int(height * 0.62):int(height * 0.90), int(width * 0.34):int(width * 0.68)])
    candidates.append(frame[int(height * 0.66):int(height * 0.88), int(width * 0.32):int(width * 0.66)])
    return [candidate for candidate in candidates if candidate.size]


def _preprocess_variants(region: np.ndarray) -> list[np.ndarray]:
    gray = cv2.cvtColor(region, cv2.COLOR_BGR2GRAY)
    gray = cv2.resize(gray, None, fx=2.0, fy=2.0, interpolation=cv2.INTER_CUBIC)
    blur = cv2.bilateralFilter(gray, 11, 75, 75)
    sharpen = cv2.filter2D(blur, -1, np.array([[0, -1, 0], [-1, 5, -1], [0, -1, 0]], dtype=np.float32))
    otsu = cv2.threshold(sharpen, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
    adaptive = cv2.adaptiveThreshold(
        sharpen,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        31,
        15,
    )
    inverted = cv2.bitwise_not(otsu)
    return [sharpen, otsu, adaptive, inverted]


def _score_plate(text: str) -> int:
    cleaned = re.sub(r"[^A-Za-z0-9]", "", text or "").upper()
    if not cleaned:
        return 0

    if MONTH_RE.search(cleaned):
        return 0

    match = PLATE_RE.search(cleaned)
    if match:
        plate = match.group(1)
        score = 100 + len(plate)
        if 8 <= len(plate) <= 12:
            score += 10
        return score

    translated = cleaned.translate(CONFUSABLES)
    match = PLATE_RE.search(translated)
    if match:
        plate = match.group(1)
        score = 85 + len(plate)
        if 8 <= len(plate) <= 12:
            score += 8
        return score

    letters = sum(ch.isalpha() for ch in cleaned)
    digits = sum(ch.isdigit() for ch in cleaned)
    if 6 <= len(cleaned) <= 12 and letters >= 2 and digits >= 3:
        return letters + digits
    return 0


def detect_plate_text(frame: np.ndarray) -> Optional[str]:
    """Try OCR on likely plate regions and return a normalized plate string."""
    candidates = _candidate_regions(frame)
    best_plate = None
    best_score = 0

    try:
        import pytesseract

        for region in candidates:
            for image in _preprocess_variants(region):
                for psm in (7, 8, 6, 11):
                    text = pytesseract.image_to_string(
                        image,
                        config=(
                            f"--psm {psm} "
                            "-c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
                        ),
                    )
                    score = _score_plate(text)
                    plate = normalize_plate(text)
                    if plate and score >= 30 and score > best_score:
                        best_score = score
                        best_plate = plate
                        if score >= 110:
                            return best_plate
    except Exception:
        pass

    try:
        import easyocr

        reader = easyocr.Reader(["en"], gpu=False)
        for region in candidates:
            for image in _preprocess_variants(region):
                results = reader.readtext(image, detail=0)
                joined = " ".join(results)
                plate = normalize_plate(joined)
                score = _score_plate(joined)
                if plate and score >= 30 and score > best_score:
                    best_score = score
                    best_plate = plate
                    if score >= 110:
                        return best_plate
    except Exception:
        pass

    return best_plate
