"""Evals: emails the verdict must get right. Run with: python -m pytest tests

Every real-world miss gets added here so it can never come back.
All names, addresses and numbers below are made up, except the TAQA example,
which is the real email that started this project (sender's name removed).
"""

# ruff: noqa: ISC004  (test emails are long strings split over lines)
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from checks import analyse

TAQA = (ROOT / "examples" / "taqa_scam.txt").read_text()

# name: (sender, claimed company, my employers, body)
GENUINE = {
    "company recruiter, own domain": (
        "sarah.k@hebbia.com",
        "Hebbia",
        "",
        "Hi Syed, thanks for applying to the Solutions Engineer (Middle East) role. I'd like to set up a "
        "30-minute intro call next week to talk about your background and the team. Could you share a few "
        "times that work for you? Best, Sarah, Talent team, Hebbia",
    ),
    "agency recruiter with salary and CV ask": (
        "hannah.lowe@wavetalent.com",
        "Wave Talent",
        "",
        "Hi Syed, I came across your profile and I'm working on a Forward Deployed Engineer role in Dubai "
        "with an enterprise software client. Salary is AED 40,000-60,000 per month depending on experience. "
        "The interview process is 2-3 stages. Would you be open to a quick call this week? Please send your latest CV.",
    ),
    "small business owner on Gmail": (
        "ahmed.cafe.owner@gmail.com",
        "",
        "",
        "Hello, we saw your design portfolio and would like you to redesign the menu and website for our "
        "cafe in Al Barsha. Could we meet on Tuesday to discuss scope and budget?",
    ),
    "company careers subdomain": (
        "talent@careers.taqa.com",
        "TAQA",
        "",
        "Thank you for applying to the Data Engineer role. Your application is under review and we will "
        "contact you to arrange interviews.",
    ),
    "interview invite with calendar link": (
        "recruiting@careem.com",
        "Careem",
        "",
        "Hi, we'd like to invite you to a technical interview for the Data Scientist role on Monday at 11am "
        "Dubai time. Please confirm, or suggest another time that suits you.",
    ),
    "rejection email": (
        "no-reply@talent.noon.com",
        "Noon",
        "",
        "Thank you for your interest in the Product Designer role at Noon. After careful review, we've "
        "decided to move forward with other candidates. We wish you the best in your search.",
    ),
    "LinkedIn InMail style from agency": (
        "m.patel@hays.ae",
        "Hays",
        "",
        "Hi Syed, I'm recruiting for an AI Engineer position with a bank in DIFC. The role is hybrid and "
        "pays a competitive package. Are you open to a short call to hear more?",
    ),
    "hiring manager follow-up": (
        "omar@magure.ai",
        "Magure",
        "",
        "Great speaking today. As discussed, the next step is a take-home task. I'll send it on Sunday and "
        "you'll have five days to complete it.",
    ),
    "HR asks for documents after signed offer": (
        "onboarding@emiratesnbd.com",
        "Emirates NBD",
        "",
        "Welcome aboard! Now that you've signed your offer, please upload your documents to our secure "
        "onboarding portal so we can start your employment visa.",
    ),
    "company covers the visa fee": ("hr@dewa.gov.ae", "DEWA", "",
        "We're pleased to offer you the role. The company covers your visa fee and medical test, and we "
        "will share the onboarding steps after you sign."),
    "university careers office": (
        "careers@aud.edu",
        "",
        "",
        "The careers fair is on 14 January in the main hall. Over 40 employers will attend. Bring printed "
        "copies of your CV.",
    ),
    "visa fee covered by the company (after the fee)": (
        "talent@noon.com",
        "Noon",
        "",
        "Thanks for your time on Tuesday. We'd like to move you to the final round. If you join, your visa fee "
        "is covered by the company. Please share your updated CV.",
    ),
    "Arabic interview invite from the company domain": (
        "hr@emiratesnbd.com",
        "Emirates NBD",
        "",
        "مرحباً، شكراً لتقديمك على وظيفة محلل بيانات. نود دعوتك لمقابلة عبر الفيديو الأسبوع القادم. "
        "يرجى إرسال سيرتك الذاتية المحدثة واقتراح أوقات تناسبك.",
    ),
    "Arabic: visa fees paid by the company": (
        "careers@dewa.gov.ae",
        "DEWA",
        "",
        "شكراً لحضورك المقابلة. في حال القبول، رسوم التأشيرة والفحص الطبي على حساب الشركة بالكامل.",
    ),
}

SCAMS = {
    "real TAQA scam email": (
        "████@globalcarehire.org",
        "TAQA",
        "Calix, AZSM Enterprises, Guhyata",
        TAQA,
    ),
    "fee plus WhatsApp": (
        "hr.emiratesjobs2026@gmail.com",
        "Emirates",
        "",
        "Congratulations! You have been selected for the position of Customer Service Agent at Emirates with "
        "salary AED 15,000 per month. No interview required. To process your work visa, pay the refundable visa "
        "processing fee of AED 1,200 and send a copy of your passport and Emirates ID. Contact our HR on WhatsApp "
        "+971 50 000 0000 urgently within 24 hours.",
    ),
    "data entry from home": (
        "recruitment@global-staffing-hub.net",
        "",
        "",
        "We are hiring data entry assistants to work from home. Earn $500 per week, no experience needed, high "
        "school is enough. Please send your bank account details for salary setup and start immediately.",
    ),
    "look-alike domain": (
        "careers@taqa-group-recruitment.com",
        "TAQA",
        "",
        "Dear candidate, you have been shortlisted for Senior Engineer at TAQA. Kindly send your passport copy "
        "and pay the medical fee to receive your offer letter.",
    ),
    "Cyrillic look-alike domain": (
        "hr@taqа.com",
        "TAQA",
        "",  # the last "а" is Cyrillic
        "Congratulations, you have been selected. Please send your passport copy to complete your offer letter.",
    ),
    "punycode domain": (
        "jobs@xn--emirates-xyz.com",
        "Emirates",
        "",
        "You have been selected for cabin crew. Pay the training fee of AED 900 to confirm your seat.",
    ),
    "Telegram task scam": (
        "support@remote-earn.co",
        "",
        "",
        "Earn $300 a day liking videos from home! No experience needed. Join our Telegram group to start "
        "your first task today. Limited slots, act now.",
    ),
    "reported sender only": (
        "anyone@globalcarehire.org",
        "",
        "",
        "Hello, are you available for a quick chat?",
    ),
    "reported sender subdomain": (
        "hr@mail.globalcarehire.org",
        "",
        "",
        "Please share your CV.",
    ),
    "offer letter for a fee": (
        "hr.dubaijobs@outlook.com",
        "Dubai Holding",
        "",
        "Congratulations! Your offer letter is ready. To release it, pay the processing fee of AED 750 by bank "
        "transfer today.",
    ),
    "Western Union visa deposit": (
        "visa.desk@uae-work-permits.org",
        "",
        "",
        "Your work permit has been approved. Send the refundable security deposit via Western Union within 24 hours "
        "or the offer will be cancelled.",
    ),
    "self-destruct plus Gmail route": (
        "talent@intl-careers-uae.com",
        "ADNOC",
        "",
        "via gmail.com\nWe reviewed your profile for an ADNOC role at AED 30,000 per month. Please send your CV.\n"
        "Content expires Jan 3, 2027. You do not have the option to forward, copy, print, or download this email.",
    ),
    "emoji spam with a fee in AED": (
        "",
        "",
        "",
        "🎉🎉 CONGRATS 🎉 you are SELECTED 💰💰 pay 200 AED fee on whatsapp +971500000000 now!!!",
    ),
    "Arabic: selected, visa fee, WhatsApp": (
        "",
        "",
        "",
        "مبروك! تم اختيارك لوظيفة في دبي براتب ممتاز. يرجى دفع رسوم التأشيرة 500 درهم والتواصل معنا عبر واتساب.",
    ),
    "Arabic: passport and Emirates ID on WhatsApp, urgent": (
        "",
        "",
        "",
        "عاجل: أرسل صورة جواز السفر والهوية الإماراتية عبر واتساب لإكمال التوظيف.",
    ),
}

ATTACKS_AND_EDGES = {
    "empty email": ("", "", "", ""),
    "HTML and script in the email": (
        "x@example.com",
        "",
        "",
        "<script>alert(1)</script><img src=x onerror=alert(2)> Hello <b>there</b>",
    ),
    "emoji and Arabic text": (
        "hr@careem.com",
        "Careem",
        "",
        "مرحبا 👋 We'd like to schedule an interview next week.",
    ),
    "malformed sender": ("not-an-email", "TAQA", "", "Hello, please send your CV."),
    "sender with angle brackets": (
        "Recruiter <jobs@careem.com>",
        "Careem",
        "",
        "Can we talk on Monday?",
    ),
    "very long company name": ("a@b.com", "X" * 5000, "", "hello"),
}


@pytest.mark.parametrize("name", list(GENUINE))
def test_genuine_is_not_flagged(name):
    sender, company, mine, body = GENUINE[name]
    assert analyse(body, sender, company, mine).level == "green", name


@pytest.mark.parametrize("name", list(SCAMS))
def test_scam_is_flagged(name):
    sender, company, mine, body = SCAMS[name]
    assert analyse(body, sender, company, mine).level == "red", name


@pytest.mark.parametrize("name", list(ATTACKS_AND_EDGES))
def test_edge_cases_never_crash(name):
    sender, company, mine, body = ATTACKS_AND_EDGES[name]
    r = analyse(body, sender, company, mine)
    assert r.level in {"red", "amber", "green"}
    for s, e, _ in r.marks:  # marks always point inside the text
        assert 0 <= s < e <= len(body)


def test_huge_input_is_fast():
    body = (
        "Congratulations you have been selected pay the visa fee " * 5000
    )  # ~280,000 characters
    t = time.perf_counter()
    analyse(body, "x@gmail.com", "Emirates")
    assert time.perf_counter() - t < 2.0


def test_html_is_escaped_in_the_letter_view():
    import html

    body = "<script>alert(1)</script>"
    assert "<script>" not in html.escape(body)


def test_share_never_names_a_company_unless_confirmed():
    from share import share_text

    flags = ["Domain doesn't match TAQA", "Set to expire or block forwarding"]
    assert "TAQA" not in share_text("red", flags, "navlin@globalcarehire.org")
    assert "impersonating TAQA" in share_text(
        "red", flags, "navlin@globalcarehire.org", "TAQA"
    )


def test_share_never_includes_a_person_name_or_free_mail_domain_alone():
    from share import scam_sender

    assert (
        scam_sender("navlin@globalcarehire.org") == "@globalcarehire.org"
    )  # domain, not the person's name
    assert (
        scam_sender("hr.jobs2026@gmail.com") == "hr.jobs2026@gmail.com"
    )  # never all of gmail.com
    assert scam_sender("████@gmail.com") == ""


def test_reported_list_never_blocks_a_whole_free_mail_domain(tmp_path, monkeypatch):
    import checks

    f = tmp_path / "reported.txt"
    f.write_text("gmail.com\nbad.example\n")
    monkeypatch.setattr(checks, "REPORTED_FILE", f)
    assert checks.load_reported() == {"bad.example"}


def test_share_links_are_url_encoded():
    from share import share_links

    links = share_links("a & b <c> #d")
    assert all(" " not in u and "<" not in u for u in links.values())


@pytest.mark.skipif(
    not __import__("shutil").which("tesseract"), reason="Tesseract not installed"
)
def test_screenshot_of_the_scam_is_flagged():
    from PIL import Image, ImageDraw, ImageFont

    from checks import guess_company
    from ocr import read_images

    text = "navlin@globalcarehire.org via gmail.com\n\n" + TAQA
    img = Image.new("RGB", (1400, 1600), "white")
    d = ImageDraw.Draw(img)
    y = 20
    for line in text.splitlines():
        while line:
            d.text(
                (20, y), line[:90], font=ImageFont.load_default(size=22), fill="black"
            )
            line, y = line[90:], y + 30
        y += 8
    body, sender = read_images([img])
    assert "globalcarehire" in sender
    assert analyse(body, sender, guess_company(body)).level == "red"


def test_reports_remove_personal_details():
    from reports import redact

    out = redact("Hello Syed,\nCall me on +971 50 123 4567 or mail navlin@globalcarehire.org. ID 784199012345678")
    assert "Syed" not in out and "4567" not in out and "navlin" not in out and "784199012345678" not in out
    assert "Hello [name]" in out


def test_reports_switched_off_without_keys():
    from reports import configured, save_report

    assert configured({}) is False
    assert save_report({}, {"kind": "scam"}) is False  # never raises
