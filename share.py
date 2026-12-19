"""Share links and a result card image. Nothing from the email itself is shared,
only the verdict, the names of the warning signs and the app link."""
from __future__ import annotations

import io
from urllib.parse import quote

from PIL import Image, ImageDraw, ImageFont

APP_URL = "https://recruiter-scam-check.streamlit.app"
COLOURS = {"red": "#c8102e", "amber": "#9a5b00", "green": "#13795b"}
STAMP = {"red": "LIKELY SCAM", "amber": "CHECK FIRST", "green": "LOOKS OK"}


def anonymise(flags: list[str]) -> list[str]:
    """Shared posts never name a person or company: the named one is often a victim too."""
    out = []
    for f in flags:
        if f.startswith("Domain doesn't match"):
            f = "Domain doesn't match the company it claims"
        out.append(f)
    return out


def verify_messages(sender: str, company: str) -> tuple[str, str]:
    """Neutral messages asking the named person and the company to confirm."""
    who = company or "[company]"
    addr = sender or "[sender's email address]"
    to_person = (
        "Hi [their name],\n\n"
        f"I received an email signed with your name about a role at {who}. "
        f"It was sent from {addr}.\n\n"
        "Before I reply or share any documents, could you confirm whether it came from you? "
        "If it didn't, someone may be using your name, and you may want to let your team know.\n\n"
        "A reply within the next 48 hours would really help.\n\n"
        "Thanks,\n[your name]"
    )
    to_company = (
        f"Subject: Is this recruitment email from {who}?\n\n"
        "Hello,\n\n"
        f"I received a job offer email that says it is from {who}. It was sent from {addr} "
        "and signed by [name in the email]. Before I reply or share any personal documents, "
        "could you confirm whether this email and role are genuine?\n\n"
        "I've attached a screenshot. I'd be grateful for a reply within 48 hours.\n\n"
        "Kind regards,\n[your name]"
    )
    return to_person, to_company


def share_text(level: str, flags: list[str]) -> str:
    if level == "green":
        head = "I checked a recruiter email with Recruiter Scam Check: no strong warning signs."
    else:
        verdict = "likely a scam" if level == "red" else "worth a closer look"
        head = f"I just checked a recruiter email with Recruiter Scam Check. Verdict: {verdict}."
    lines = [head]
    flags = anonymise(flags)
    if flags:
        lines += ["", "Red flags it found:"] + [f"🚩 {f}" for f in flags[:5]]
    lines += ["", "Job hunting in the UAE? Check yours before you send a CV, passport or any fee:", APP_URL]
    return "\n".join(lines)


def share_links(text: str) -> dict[str, str]:
    t = quote(text)
    return {
        "LinkedIn": f"https://www.linkedin.com/feed/?shareActive=true&text={t}",
        "X": f"https://x.com/intent/post?text={t}",
        "WhatsApp": f"https://wa.me/?text={t}",
        "Facebook": f"https://www.facebook.com/sharer/sharer.php?u={quote(APP_URL)}",
    }


def result_card(level: str, flags: list[str]) -> bytes:
    """A 1080x1080 image for Instagram, WhatsApp status or any post."""
    w = h = 1080
    img = Image.new("RGB", (w, h), "#ffffff")
    d = ImageDraw.Draw(img)
    colour = COLOURS[level]
    flags = anonymise(flags)

    def font(size: int):
        return ImageFont.load_default(size=size)

    d.rectangle([0, 0, w, 18], fill=colour)
    d.text((80, 90), "Is this recruiter real?", font=font(64), fill="#1d1d1f")
    # stamp
    stamp = Image.new("RGBA", (620, 170), (0, 0, 0, 0))
    sd = ImageDraw.Draw(stamp)
    sd.rounded_rectangle([6, 6, 614, 164], radius=18, outline=colour, width=10)
    sd.text((310, 70), STAMP[level], font=font(84), fill=colour, anchor="mm")
    sd.text((310, 132), f"{len(flags)} warning signs", font=font(30), fill=colour, anchor="mm")
    stamp = stamp.rotate(6, expand=True, resample=Image.BICUBIC)
    img.paste(stamp, (80, 200), stamp)
    y = 470
    if flags:
        d.text((80, y), "What it found:", font=font(40), fill="#1d1d1f")
        y += 70
        for f in flags[:6]:
            d.ellipse([84, y + 12, 104, y + 32], fill=colour)
            d.text((124, y), f, font=font(38), fill="#1d1d1f")
            y += 62
    else:
        d.text((80, y), "No strong warning signs found.", font=font(40), fill="#1d1d1f")
    d.rectangle([0, h - 170, w, h], fill="#f6f6f4")
    d.text((80, h - 140), "Never pay a fee. Never send your passport before a signed offer.", font=font(30), fill="#1d1d1f")
    d.text((80, h - 90), "Check yours: recruiter-scam-check.streamlit.app", font=font(34), fill=colour)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()
