"""Read email text from screenshots or phone photos of a screen.

Some scam emails block copying and printing (Gmail confidential mode), so a
photo of the screen is often the only way to check them. Two OCR passes are
run: a plain one for the body text, and a high-contrast one that reads small
grey text such as the sender's address more reliably.
"""

from __future__ import annotations

import re

import pytesseract
from PIL import Image, ImageFilter, ImageOps

Image.MAX_IMAGE_PIXELS = 40_000_000  # refuse "decompression bomb" images
OCR_TIMEOUT = 20  # seconds per pass; a stuck read is stopped, not left running

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)*\.[a-z]{2,}", re.IGNORECASE)
KEY_LINE = re.compile(
    r"content expires|option to forward|confidential mode|whats ?app|telegram|passport|fee\b",
    re.IGNORECASE,
)


def _prepare(img: Image.Image, scale: float, threshold: int | None) -> Image.Image:
    g = ImageOps.exif_transpose(img).convert("L")
    g = g.resize((int(g.width * scale), int(g.height * scale)), Image.LANCZOS)
    g = ImageOps.autocontrast(g, cutoff=2).filter(ImageFilter.SHARPEN)
    if threshold:
        g = g.point(lambda p: 255 if p > threshold else 0)
    return g


def read_images(images: list[Image.Image]) -> tuple[str, str]:
    """Return (body_text, sender_address_or_empty) read from the images."""
    bodies, senders = [], []
    for img in images:
        if max(img.size) > 3000:  # keep phone photos fast
            img = img.copy()
            img.thumbnail((3000, 3000))
        plain = pytesseract.image_to_string(_prepare(img, 1.5, None), timeout=OCR_TIMEOUT)
        sharp = pytesseract.image_to_string(_prepare(img, 2, 150), timeout=OCR_TIMEOUT)
        # faint grey notices (e.g. "Content expires...") often only show up in the high-contrast pass
        extra = [
            ln.strip()
            for ln in sharp.splitlines()
            if KEY_LINE.search(ln) and ln.strip().lower()[:20] not in plain.lower()
        ]
        bodies.append("\n".join([plain.strip(), *extra]))
        for text in (sharp, plain):
            senders += [m.group(0) for m in EMAIL.finditer(text)]
    body = "\n\n".join(b for b in bodies if b)
    # "via gmail.com" sits next to the sender; keep it in the body so the check sees it
    if (
        re.search(r"via\s+gmail\.com", " ".join(bodies), re.IGNORECASE)
        and "via gmail.com" not in body.lower()
    ):
        body = "via gmail.com\n" + body
    return body, (senders[0] if senders else "")
