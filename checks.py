"""Rule checks and ML scoring for recruiter scam emails.

The ML model is a TF-IDF + logistic regression classifier stored as plain JSON
(model.json), so it loads without pickle and scores the same way in Python and
in the browser.
"""

from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass, field
from pathlib import Path

MODEL = json.loads((Path(__file__).parent / "model.json").read_text())
TOKEN = re.compile(r"(?u)\b\w\w+\b")  # scikit-learn's default token pattern

FREE_MAIL = {
    "gmail.com",
    "yahoo.com",
    "outlook.com",
    "hotmail.com",
    "live.com",
    "icloud.com",
    "aol.com",
    "proton.me",
    "protonmail.com",
    "gmx.com",
    "mail.com",
    "yandex.com",
    "zoho.com",
}


@dataclass
class Check:
    level: str  # "bad", "warn" or "good"
    label: str
    why: str


@dataclass
class Phrase:
    id: str
    weight: int
    label: str
    why: str
    pattern: re.Pattern


PHRASES = [
    Phrase(
        "Money",
        5,
        "Asks for money",
        "Real employers and agencies don't charge you to get a job. In the UAE it is illegal for recruiters to charge job seekers.",
        re.compile(
            r"\b(processing|registration|visa|training|medical|application|security)\s+(fee|charge|deposit)s?\b|\bpay(ment)?\s+(of\s+)?(aed|usd|\$|rs|inr)\b|\brefundable\b|western union|money ?gram|\bbank transfer\b|\bpay\s+(\d[\d,.]*\s*)?(aed|usd|dhs?|dirhams?|rs|inr|sar)\b|\b(fee|deposit|charge)s?\s+of\s+(aed|usd|dhs|\$)|\b(aed|dhs|usd)\s?\d[\d,.]*\s+(fee|deposit|charge)|\b\d[\d,.]*\s*(aed|dhs|dirhams?|usd)\s+(fee|deposit|charge)|رسوم|عربون|حوالة|تحويل مبلغ|دفع مبلغ|ادفع|إدفع|ويسترن يونيون",
            re.IGNORECASE,
        ),
    ),
    Phrase(
        "ID or bank",
        3,
        "Wants ID or bank details early",
        "Passport, Emirates ID or bank details are only needed after a signed offer, through the company's own HR system.",
        re.compile(
            r"\bpassport\b|emirates id|\bnational id\b|bank (account|details)|\biban\b|copy of (your )?(id|visa)|جواز السفر|جواز سفر|الهوية الإماراتية|الهوية الاماراتية|رقم الحساب|الحساب البنكي|حسابك البنكي|آيبان|ايبان",
            re.IGNORECASE,
        ),
    ),
    Phrase(
        "Chat app",
        2,
        "Moves you to WhatsApp or Telegram",
        "Scammers move you to chat apps where they're harder to trace.",
        re.compile(r"\bwhats ?app\b|\btelegram\b|واتساب|واتس اب|واتس آب|تيليجرام|تلغرام|تليجرام", re.IGNORECASE),
    ),
    Phrase(
        "Hurry",
        1,
        "Pushes you to hurry",
        "Pressure stops you from checking.",
        re.compile(
            r"\burgent(ly)?\b|\bimmediately\b|within 24 hours|as soon as possible|\basap\b|limited (slots|positions)|act now|will be cancell?ed|عاجل|فوراً|فورا|خلال 24 ساعة",
            re.IGNORECASE,
        ),
    ),
    Phrase(
        "No interview",
        2,
        "Offer without an interview",
        'A real offer follows interviews. "You\'ve been selected" out of nowhere is a classic hook.',
        re.compile(
            r"you (have been|are|were) (selected|shortlisted)|offer letter|congratulations|\bcongrats\b|تم اختيارك|تم ترشيحك|مبروك|تهانينا|خطاب عرض",
            re.IGNORECASE,
        ),
    ),
    Phrase(
        "Self-destruct",
        2,
        "Set to expire or block forwarding",
        "Self-destructing, no-forward emails are hard to check or report. Real recruiters rarely use them.",
        re.compile(
            r"content expires|option to forward,? copy|confidential mode|do not (share|forward) this",
            re.IGNORECASE,
        ),
    ),
    Phrase(
        "Salary bait",
        0,
        "Big salary up front",
        "A large salary in the first message is used as bait. Weigh it against the other signs.",
        re.compile(
            r"\b(aed|usd|\$|inr|sar)\s?\d{1,3}(,\d{3})+(\s?[-–]\s?(aed|usd|\$)?\s?\d{1,3}(,\d{3})+)?(\s*(per month|monthly|/month))?",
            re.IGNORECASE,
        ),
    ),
    Phrase(
        "Task scam",
        3,
        "Paid to like, rate or review",
        "Being paid to like videos, rate products or complete online \"tasks\" is a known scam that ends with you paying them.",
        re.compile(
            r"lik(e|ing) (videos|posts)|rat(e|ing) (products|hotels|apps)|(complete|simple|online|daily) tasks?\b|commission per task|مهام يومية|مهام بسيطة|عمولة لكل مهمة",
            re.IGNORECASE,
        ),
    ),
    Phrase(
        "Easy money",
        2,
        "Too-easy money",
        "No experience, work from home and a big weekly pay are the classic signs of a fake job.",
        re.compile(
            r"no experience (is )?(needed|required)|earn \$?\d[\d,]*\s*(per|a|/)\s*(week|day|hour)|work from home|data entry|العمل من المنزل|بدون خبرة|لا تتطلب خبرة|إدخال بيانات|ادخال بيانات",
            re.IGNORECASE,
        ),
    ),
    Phrase(
        "CV request",
        0,
        "Asks for your CV",
        "Normal on its own, but don't send it until the sender checks out.",
        re.compile(r"(share|send) your (latest |updated )*(cv|resume)|سيرتك الذاتية", re.IGNORECASE),
    ),
]


@dataclass
class Result:
    level: str
    points: int
    ml: float
    domain: str
    checks: list[Check] = field(default_factory=list)
    marks: list[tuple[int, int, str]] = field(default_factory=list)


def ml_score(text: str) -> float:
    """Probability that the text reads like a fake job post (0 to 1)."""
    toks = TOKEN.findall(text.lower())
    tf: dict[int, int] = {}
    for k, t in enumerate(toks):
        for term in (t, f"{toks[k - 1]} {t}" if k else None):
            i = MODEL["vocab"].get(term) if term else None
            if i is not None:
                tf[i] = tf.get(i, 0) + 1
    weights = {i: (1 + math.log(c)) * MODEL["idf"][i] for i, c in tf.items()}
    norm = math.sqrt(sum(v * v for v in weights.values())) or 1.0
    z = MODEL["intercept"] + sum(
        v / norm * MODEL["coef"][i] for i, v in weights.items()
    )
    return 1 / (1 + math.exp(-z))


# "the company covers your visa fee" is normal, not a request for money
EMPLOYER_PAYS = re.compile(r"\b(cover|covers|covered|will pay|pays|paid by|bear|bears|sponsor|sponsors|free of|no)\b|على حساب|مجان|تتحمل|يتحمل|الشركة تدفع", re.IGNORECASE)
# ...and "the visa fee is covered by the company" / "الرسوم على حساب الشركة", where the cover comes after the fee
EMPLOYER_PAYS_AFTER = re.compile(r"\b(is|are) (covered|paid) by\b|\bborne by\b|\bfree of charge\b|على حساب|مجان|تتحمل|يتحمل", re.IGNORECASE)

MAX_CHARS = 20_000  # longer pastes are cut, so one request can't tie up the app

REPORTED_FILE = Path(__file__).parent / "reported_senders.txt"


def load_reported() -> set[str]:
    """Senders confirmed as scams after review. Free-mail domains only ever appear as full addresses."""
    if not REPORTED_FILE.exists():
        return set()
    out = set()
    for line in REPORTED_FILE.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip().lower()
        if line and line not in FREE_MAIL:
            out.add(line)
    return out


REPORTED = load_reported()


def domain_of(s: str) -> str:
    # unicode-aware, so look-alike letters (e.g. Cyrillic "а") are caught, not silently dropped
    m = re.search(r"@([^\s@<>\"'(),;:\[\]]+\.[^\s@<>\"'(),;:\[\].]{2,})", s.lower())
    return m.group(1).rstrip(".") if m else ""


def address_of(s: str) -> str:
    m = re.search(r"[^\s@<>\"'(),;:\[\]]+@[^\s@<>\"'(),;:\[\]]+\.[^\s@<>\"'(),;:\[\].]{2,}", s.lower())
    return m.group(0) if m else ""


def analyse(
    body: str, sender: str = "", company: str = "", my_employers: str = ""
) -> Result:
    body = (body or "")[:MAX_CHARS]
    sender = (sender or "")[:320]
    company = (company or "")[:100]
    my_employers = (my_employers or "")[:500]
    checks: list[Check] = []
    marks: list[tuple[int, int, str]] = []
    pts = 0

    first_addr = re.search(r"[\w.+-]+@[\w.-]+\.[a-z]{2,}", body, re.IGNORECASE)
    dom = domain_of(sender) or domain_of(first_addr.group(0) if first_addr else "")
    via_free = re.search(
        r"via\s+(gmail|yahoo|outlook)\.com", f"{body} {sender}", re.IGNORECASE
    )

    addr = address_of(sender) or address_of(first_addr.group(0) if first_addr else "")
    reported_dom = dom and dom not in FREE_MAIL and any(dom == r or dom.endswith("." + r) for r in REPORTED)
    if (addr and addr in REPORTED) or reported_dom:
        pts += 6
        checks.append(
            Check(
                "bad",
                "Reported scam sender",
                f"{addr if addr in REPORTED else dom} has been reported and confirmed as a scam by other job seekers.",
            )
        )
    if dom and (not dom.isascii() or "xn--" in dom):
        pts += 3
        checks.append(
            Check(
                "bad",
                "Look-alike characters in the domain",
                f"{dom} uses letters from other alphabets that look like English ones. "
                "Scammers use this to copy a real company's domain.",
            )
        )

    if dom in FREE_MAIL:
        pts += 2
        checks.append(
            Check(
                "bad",
                "Sent from a free email account",
                f"{dom} is a personal email service. Large companies hire from their own domain.",
            )
        )
    elif via_free:
        pts += 2
        checks.append(
            Check(
                "bad",
                "Sent through Gmail, not the company's mail server",
                "\"via gmail.com\" means the message didn't come from the company's own system.",
            )
        )
        marks += [
            (m.start(), m.end(), "Gmail route")
            for m in re.finditer(
                r"via\s+(gmail|yahoo|outlook)\.com", body, re.IGNORECASE
            )
        ]
    elif dom:
        checks.append(
            Check("good", "Not from a free email account", f"Sent from {dom}.")
        )

    if company and dom:
        key = re.sub(
            r"[^a-z0-9]",
            "",
            re.sub(r"\b(group|llc|pjsc|ltd|inc|company|co)\b", "", company.lower()),
        )
        parts = dom.split(".")
        base = (
            parts[-3]
            if len(parts) >= 3 and parts[-2] in {"co", "com", "org", "net", "gov", "ac"}
            else parts[-2]
            if len(parts) >= 2
            else dom
        )
        if (
            key
            and key in re.sub(r"[^a-z0-9]", "", base)
            and re.sub(r"[^a-z0-9]", "", base) != key
        ):
            pts += 3
            checks.append(
                Check(
                    "bad",
                    "Look-alike domain",
                    f"{dom} contains \"{company}\" but isn't the company's own domain. Scammers register names like this to look official.",
                )
            )
        elif key and key not in re.sub(r"[^a-z0-9]", "", dom):
            pts += 3
            checks.append(
                Check(
                    "bad",
                    f"Domain doesn't match {company}",
                    f"The email claims to be about {company} but comes from {dom}. Check the company's real careers site and contact it directly.",
                )
            )
        else:
            checks.append(
                Check(
                    "good",
                    f"Domain matches {company}",
                    "A matching domain is a good sign, but domains can be spoofed. Still check the sender.",
                )
            )
        if (
            re.search(r"(hire|career|recruit|jobs?|talent|staffing)", dom)
            and company.lower().split()[0] not in dom
        ):
            pts += 1
            checks.append(
                Check(
                    "warn",
                    "Generic recruiting domain",
                    f"{dom} sounds like a hiring agency, not {company}. Real agencies say who they are.",
                )
            )
    elif not dom:
        checks.append(
            Check(
                "warn",
                "No sender address to check",
                "Add the sender's email address for a domain check.",
            )
        )

    for p in PHRASES:
        found = [
            (m.start(), m.end(), p.id)
            for m in p.pattern.finditer(body)
            if m.group(0)
            and not (
                p.id == "Money"
                and (
                    EMPLOYER_PAYS.search(body[max(0, m.start() - 60) : m.start()])
                    or EMPLOYER_PAYS_AFTER.search(body[m.end() : m.end() + 60])
                )
            )
        ]
        if found:
            marks += found
            pts += p.weight
            checks.append(Check("bad" if p.weight >= 2 else "warn", p.label, p.why))

    known = [s.strip().lower() for s in my_employers.split(",") if s.strip()]
    if known:
        wrong = []
        for m in re.finditer(
            r"\b(?:at|with)\s+([A-Z][\w&.-]+(?:\s+[A-Z][\w&.-]+){0,2})", body
        ):
            name, start = m.group(1), m.start(1)
            low = name.lower()
            if any(k in low or low in k for k in known):
                continue
            if company and company.lower().split()[0] in low:
                continue
            if re.search(
                r"(position|role|experience|work|working|current|previous)",
                body[max(0, start - 120) : start],
                re.IGNORECASE,
            ):
                wrong.append((start, start + len(name), name))
        if wrong:
            pts += 3
            marks += [(s, e, "Wrong history") for s, e, _ in wrong]
            names = ", ".join(dict.fromkeys(n for *_, n in wrong))
            checks.append(
                Check(
                    "bad",
                    "Gets your work history wrong",
                    f"It mentions {names}, which isn't on your list. Mass scam emails are built from scraped or made-up profiles.",
                )
            )
        else:
            checks.append(
                Check(
                    "good",
                    "No wrong employers spotted",
                    "None of the employers it mentions clash with your list.",
                )
            )

    ml = ml_score(f"{body} {company}")
    pts += 1 if ml >= 0.9 else 0
    level = "red" if pts >= 6 else "amber" if pts >= 3 else "green"
    order = {"bad": 0, "warn": 1, "good": 2}
    checks.sort(key=lambda c: order[c.level])
    return Result(
        level, pts, ml, dom, checks, sorted(marks, key=lambda m: (m[0], -m[1]))
    )


_NOT_COMPANIES = {
    "AED", "USD", "INR", "SAR", "UAE", "BI", "CV", "SQL", "UX", "UI", "HR", "AI", "ML", "FWD", "RE",
    "CEO", "CTO", "PM", "AM", "EST", "GST", "ID", "IT", "API", "KPI", "CRM", "ERP", "LLC", "PJSC",
}


def guess_company(text: str) -> str:
    """Best guess at the company an email claims to hire for, or ''."""
    m = re.search(r"\b([A-Z][A-Za-z&]+)\s+(?:Group|Company|Holding|Holdings|PJSC|LLC)\b", text)
    if m and m.group(1).upper() not in _NOT_COMPANIES:
        return m.group(1)
    caps = [w for w in re.findall(r"\b[A-Z]{3,8}\b", text) if w not in _NOT_COMPANIES]
    if caps:
        best = max(set(caps), key=caps.count)
        if caps.count(best) >= 2:
            return best
    return ""
