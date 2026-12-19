import html
from pathlib import Path

import streamlit as st

from checks import analyse, guess_company
from reports import configured, redact, save_report
from share import (
    report_link,
    result_card,
    scam_sender,
    share_links,
    share_text,
    verify_messages,
)

st.set_page_config(page_title="Recruiter scam check", page_icon="🛡️", layout="wide")
# Arabic and other right-to-left text reads in its own direction, line by line
st.html("<style>textarea, input[type=text]{unicode-bidi:plaintext;text-align:start}</style>")

MAX_SHOTS = 4  # screenshots per upload
MAX_REPORTS = 5  # reports per browser session
MAX_OCR_RUNS = 20  # screenshot reads per browser session
EXAMPLE = (Path(__file__).parent / "examples" / "taqa_scam.txt").read_text()
VERDICT = {
    "red": (
        "Likely a scam",
        "Several strong warning signs. Don't reply with your CV, ID or money.",
        "LIKELY SCAM",
        "#c8102e",
    ),
    "amber": (
        "Be careful",
        "Some warning signs. Check the sender before you share anything.",
        "CHECK FIRST",
        "#9a5b00",
    ),
    "green": (
        "No strong warning signs",
        "Nothing obvious stood out, but that doesn't prove it's safe. Still check the sender and apply through the company's own site.",
        "NO RED FLAGS",
        "#13795b",
    ),
}

LETTER_CSS = """
<style>
h1{font-weight:800;letter-spacing:-0.5px}
.letter{position:relative;unicode-bidi:plaintext;text-align:start;background:#f6f6f4;border:1px solid #e2e0dc;border-radius:4px;padding:28px 32px;
 font-family:Georgia,serif;font-size:17px;line-height:1.65;white-space:pre-wrap;overflow-wrap:anywhere;color:#1d1d1f}
.letter mark{background:#fde8eb;border-bottom:2px solid #c8102e;color:inherit;padding:0 1px}
.letter sup{font-family:sans-serif;font-weight:800;color:#c8102e;font-size:11px;margin-left:2px}
.stamp{float:right;transform:rotate(-8deg);border:4px solid;border-radius:8px;padding:6px 14px;
 font:800 20px/1.1 sans-serif;margin:0 0 12px 12px;background:#f6f6f4;text-align:center}
.stamp small{display:block;font-size:12px;font-weight:600}
</style>"""

st.title("Is this recruiter real?")
st.write(
    "Paste a recruiter email or job offer, or upload screenshots of it. The suspicious lines get marked like a red-pen review, "
    "and you get a verdict with reasons."
)

if "form" not in st.session_state:
    st.session_state.form = {"sender": "", "company": "", "mine": "", "body": ""}

left, right = st.columns([5, 7], gap="large")
with left:
    if st.button("Load a real example"):
        st.session_state.form = {
            "sender": "████@globalcarehire.org",
            "company": "TAQA",
            "mine": "Calix, AZSM Enterprises, Guhyata",
            "body": EXAMPLE,
        }
        st.session_state.run = True
        st.session_state.from_photo = False
    shots = st.file_uploader(
        "Can't copy the email? Upload screenshots or photos of it",
        type=["png", "jpg", "jpeg", "webp"],
        accept_multiple_files=True,
        help="Some scam emails block copying and printing. A screenshot or a phone photo of the screen works. Crop out anything personal you don't want to share, such as your own phone number.",
    )
    if shots:
        sig = tuple((s.name, s.size) for s in shots)
        if st.session_state.get("ocr_sig") != sig:
            from PIL import Image

            from ocr import read_images

            st.session_state.ocr_runs = st.session_state.get("ocr_runs", 0) + 1
            text, found = "", ""
            if len(shots) > MAX_SHOTS:
                st.error(f"Please upload up to {MAX_SHOTS} screenshots at a time.")
            elif st.session_state.ocr_runs > MAX_OCR_RUNS:
                st.error(
                    "You've read a lot of screenshots in this session. Refresh the page to keep going."
                )
            else:
                try:
                    with st.spinner("Reading your screenshots..."):
                        text, found = read_images([Image.open(s) for s in shots])
                except (
                    OSError,
                    ValueError,
                    RuntimeError,
                    Image.DecompressionBombError,
                ):
                    # bad or unreadable file, huge image or OCR timeout: fall back, never crash
                    st.error(
                        "Couldn't read that image. Try a clearer screenshot, or paste the text instead."
                    )
                if not text.strip():
                    st.warning(
                        "No text found in the screenshot. Try a clearer, straight-on photo, or paste the text."
                    )
            st.session_state.ocr_sig = sig
            if text.strip():
                st.session_state.form = {
                    "sender": found,
                    "company": guess_company(text),
                    "mine": st.session_state.form["mine"],
                    "body": text,
                }
                st.session_state.run = True
                st.session_state.from_photo = True
    if st.session_state.get("from_photo"):
        st.info(
            "Read from your screenshots. Photos can misread letters, so check the sender's address "
            "and the company below, fix anything wrong, then click Check this email."
        )
    f = st.session_state.form
    sender = st.text_input(
        "Sender's email address", f["sender"], placeholder="name@company.com"
    )
    if not sender.strip():
        st.caption(
            "**Add the sender's address if you can see it.** It's the strongest clue: "
            "without it, some scams only show as \"Be careful\"."
        )
    company = st.text_input(
        "Company they say they're hiring for (optional)",
        f["company"],
        placeholder="Company name in the message",
    )
    mine = st.text_input(
        "Where you've actually worked (optional, comma-separated)",
        f["mine"],
        placeholder="Your current and past employers",
    )
    body = st.text_area(
        "The email or job offer",
        f["body"],
        height=300,
        placeholder="Paste the whole message here, including any footer text.",
    )
    if st.button("Check this email", type="primary"):
        st.session_state.form = {
            "sender": sender,
            "company": company,
            "mine": mine,
            "body": body,
        }
        st.session_state.run = True
    if f["body"] == EXAMPLE:
        st.caption(
            "Example: a scam email received in Dubai in December 2026, with the sender's name removed."
        )

run = st.session_state.get("run") and body.strip()
claimed = company or guess_company(body)
with right:
    if not run:
        st.info("Your email will appear here with the warning signs marked.")
    else:
        r = analyse(body, sender, claimed, mine)
        if claimed and not company:
            st.caption(
                f"Company detected from the email: {claimed}. Type a different one on the left if that's wrong."
            )
        title, sub, stamp, colour = VERDICT[r.level]
        out, pos = [], 0
        for s, e, tag in r.marks:
            if s < pos:
                continue
            out.append(html.escape(body[pos:s]))
            out.append(
                f"<mark>{html.escape(body[s:e])}<sup>{html.escape(tag)}</sup></mark>"
            )
            pos = e
        out.append(html.escape(body[pos:]))
        n_bad = sum(c.level == "bad" for c in r.checks)
        st.html(
            LETTER_CSS
            + f'<div class="letter"><div class="stamp" style="color:{colour}">{stamp}'
            f"<small>{n_bad} red flags</small></div>{''.join(out)}</div>"
        )

if run:
    st.divider()
    st.header(title)
    st.write(sub)
    c1, c2 = st.columns(2, gap="large")
    with c1:
        st.subheader("What was checked")
        icon = {"bad": "🔴", "warn": "🟠", "good": "🟢"}
        for c in r.checks:
            st.markdown(f"{icon[c.level]} **{c.label}**  \n{c.why}")
    with c2:
        st.subheader("Machine-learning score")
        st.markdown(f"The wording reads **{round(r.ml * 100)}% like a fake job post**.")
        st.progress(r.ml)
        st.caption(
            "A TF-IDF + logistic regression model trained on 17,880 real and fake job posts "
            "(the public EMSCAD dataset, 866 fake). It scored 0.988 AUC on held-out posts. "
            "It was trained on job posts, not emails, so treat it as one signal among several."
        )
        st.subheader("What to do now")
        steps = (
            [
                "Apply or reply through the company's official careers page if you can.",
                "Never pay a fee or send ID before a signed offer.",
            ]
            if r.level == "green"
            else [
                "Don't send your CV, passport, Emirates ID or bank details yet.",
                "Look up the recruiter on LinkedIn yourself and ask them directly whether they sent it.",
                "Find the job on the company's own careers site.",
                'Never pay any fee. Report it to Dubai Police at ecrime.ae, and use "Report phishing" in Gmail.',
            ]
        )
        st.markdown("\n".join(f"{i}. {s}" for i, s in enumerate(steps, 1)))

        st.subheader("Before you share: check with them")
        st.markdown(
            "**Ask the person or company named in the email whether they really sent it.** "
            "The name on a scam email often belongs to a real person who is a victim too. "
            "Find them yourself on LinkedIn or the company's official website, not through "
            "any link or number in the email."
        )
        to_person, to_company = verify_messages(sender, claimed)
        with st.expander("Message to the person named in the email (LinkedIn)"):
            st.code(to_person, language=None, wrap_lines=True)
        with st.expander("Email to the company's official HR or careers address"):
            st.code(to_company, language=None, wrap_lines=True)
        st.caption(
            "Give them 24 to 48 hours to reply before you share anything publicly."
        )

        flags_bad = [c.label for c in r.checks if c.level == "bad"]
        who = scam_sender(sender)
        reports_on = configured(st.secrets)
        st.subheader("Share your result")
        verified = st.checkbox(
            "I've checked with the person or company, or waited 24 to 48 hours for a reply"
        )
        if not verified:
            st.caption(
                "Sharing unlocks once you've checked. It protects you and anyone whose name was misused."
            )
        else:
            confirmed = False
            if claimed:
                confirmed = st.checkbox(
                    f"{claimed} confirmed the email wasn't from them"
                )
            flags = [c.label for c in r.checks if c.level == "bad"]
            who = scam_sender(sender)
            text = share_text(r.level, flags, sender, claimed if confirmed else "")
            st.caption(
                "Shared: the verdict, the warning signs"
                + (
                    f" and the scammer's sender ({who})"
                    if who and r.level != "green"
                    else ""
                )
                + ". Never the email, or the name of the person it pretended to come from."
            )
            if who and r.level != "green":
                st.caption(
                    "Make sure the sender's address on the left is exactly right before you share it."
                )
            links = share_links(text)
            cols = st.columns(4)
            for col, (name, url) in zip(cols, links.items()):
                col.link_button(name, url, use_container_width=True)
            st.download_button(
                "Download result image (for Instagram or WhatsApp status)",
                result_card(r.level, flags),
                file_name="recruiter-scam-check-result.png",
                mime="image/png",
                use_container_width=True,
            )
            with st.expander("Copy the post text"):
                st.code(text, language=None, wrap_lines=True)
                st.caption(
                    "Facebook and Instagram don't let apps fill in your post text, so paste this in yourself."
                )


        st.subheader("Report this to us")
        if reports_on:
            st.markdown(
                "Reports are reviewed by hand. Confirmed scam senders are added to the warning list, "
                "and real examples are used to **train the model on real UAE scam emails**."
            )
            kinds = {
                "It's a scam": "scam",
                "It's a scam the app missed": "missed_scam",
                "It's genuine, the app wrongly flagged it": "false_alarm",
            }
            choice = st.radio("What are you reporting?", list(kinds), index=0 if r.level != "green" else 1)
            give_text = st.checkbox(
                "Also send the email text to help train the model. Email addresses, phone numbers, "
                "long numbers and the greeting name are removed first."
            )
            note = st.text_input("Anything else we should know? (optional)", max_chars=500)
            if st.button("Send report", type="primary"):
                sent = st.session_state.get("reports_sent", 0)
                if sent >= MAX_REPORTS:
                    st.warning("Thanks, you've sent several reports already. Refresh the page to send more.")
                else:
                    ok = save_report(
                        st.secrets,
                        {
                            "kind": kinds[choice],
                            "verdict": r.level,
                            "sender": scam_sender(sender) or None,
                            "claimed_company": (claimed or "")[:100] or None,
                            "flags": [c.label for c in r.checks if c.level != "good"][:20],
                            "confirmed_by_company": bool(st.session_state.get("confirmed")),
                            "email_text": redact(body) if give_text else None,
                            "note": redact(note)[:1000] or None,
                        },
                    )
                    if ok:
                        st.session_state.reports_sent = sent + 1
                        st.success("Report sent. Thank you, it helps protect the next person.")
                    else:
                        st.error("Couldn't send the report right now. Please try again in a minute.")
            st.caption("Your report is private to the app's owner. Don't add your own name or contact details.")
        elif who and r.level != "green":
            st.link_button("Report this sender on GitHub", report_link(sender, flags_bad, False), use_container_width=True)
            st.caption("Reports are public on GitHub and are added to the warning list only after review.")

st.divider()
st.subheader("Job hunting in the UAE? Keep these rules")
do_col, dont_col = st.columns(2, gap="large")
with do_col:
    st.success(
        "**Do**\n\n"
        "- **Check the sender's domain** matches the company's own website.\n"
        "- **Message the recruiter yourself** on LinkedIn and ask if they really sent it.\n"
        "- **Wait 24 to 48 hours for a reply** before you share it publicly, and don't name the person.\n"
        "- **Apply through the company's own careers site.**\n"
        "- **Expect interviews** before any offer.\n"
        '- **Report fake emails**: "Report phishing" in Gmail, and Dubai Police at ecrime.ae.'
    )
with dont_col:
    st.error(
        "**Don't**\n\n"
        '- **Never pay a fee** for a visa, training, medical or "processing". Recruiters can\'t charge job seekers in the UAE.\n'
        "- **Don't send your passport, Emirates ID or bank details** before a signed offer.\n"
        "- **Don't move to WhatsApp or Telegram** with a recruiter you can't verify.\n"
        "- **Don't trust \"you've been selected\"** or a big salary with no interview.\n"
        "- **Don't click links or open attachments** from a recruiter you haven't checked."
    )

with st.expander("Privacy, limits and how this works"):
    st.markdown(
        "- **Nothing is stored.** The text and screenshots you add are checked in memory and gone when you close the page. No account, no tracking.\n"
        "- **Sharing is your choice.** Share buttons send only the verdict, the warning signs and the scammer's sender, never the email or anyone's name.\n"
        "- **Reports you send are private** to the app's owner and reviewed by a person before a sender is added to the warning list. The email text is included only if you tick the box, with email addresses, phone numbers and names removed first.\n"
        "- **It's a guide, not a guarantee.** It can miss new tricks, and a clean result doesn't prove an email is safe. "
        "It checks English and Arabic wording (the machine-learning part reads English only), and photos can misread letters.\n"
        "- **How it decides:** fixed rule checks (domains, fees, ID requests, chat apps, self-destruct notices, reported senders) "
        "plus a machine-learning model trained on 17,880 public job posts. The rules decide; the model only adds weight.\n"
        "- **Open source:** [github.com/syedhusain-max/recruiter-scam-check](https://github.com/syedhusain-max/recruiter-scam-check)"
    )

st.divider()
st.caption(
    "This tool gives a guide, not a guarantee. Nothing you paste is stored. "
    "In the UAE, recruiters may not charge job seekers fees; report recruitment fraud to Dubai Police at ecrime.ae."
)
