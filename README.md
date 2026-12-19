# Recruiter scam check

Paste a recruiter email or job offer, or upload screenshots of it, and get a red, amber or green verdict, with the suspicious lines marked like a red-pen review.

I built this after a fake recruiter emailed me in December 2026. The email used a real company employee's name, offered AED 20,000–35,000 a month, came from an unrelated domain routed through Gmail, and was set to self-destruct. The full email is in [`examples/taqa_scam.txt`](examples/taqa_scam.txt), with the sender's name removed.

**Live app:** [recruiter-scam-check.streamlit.app](https://recruiter-scam-check.streamlit.app)

## How it works

Three layers, each doing what it's good at:

1. **Rule checks** for the signs that are facts, not opinions:
   - sender's domain vs the company it claims to hire for
   - free email accounts, and mail routed "via gmail.com"
   - requests for fees, passport, Emirates ID or bank details
   - moves to WhatsApp or Telegram
   - pressure to hurry, offers with no interview, big salary up front
   - self-destructing or no-forward emails
   - employers it says you worked at that aren't on your list
2. **A machine-learning model** that scores how much the wording reads like a fake job post.
3. **A verdict** that weighs both, so one odd phrase can't flag a genuine email by itself.

### Check before you share

After a verdict, the app gives you two ready-to-send, neutral messages: one to the person named in the email, one to the company's official HR address. It asks them to confirm within 48 hours. The share buttons only unlock once you've checked or waited, and shared posts never name a person or company. The name on a scam email often belongs to a real person who is a victim too.

### Screenshots and photos

The email that started this was sent in Gmail's confidential mode, so it couldn't be copied, forwarded or printed. That's common in scams, so the app also reads screenshots and phone photos of a screen with Tesseract OCR. It runs two passes (a plain one for the body, and a high-contrast one for small grey text such as the sender's address and "Content expires" notices), fills in the sender and the company the email claims to be from, and asks you to check them, because photos can misread letters.

### The model

- TF-IDF (words and word pairs, 4,000 features) + logistic regression, with class weights to handle the imbalance.
- Trained on the public [EMSCAD "Real or Fake Job Postings"](https://huggingface.co/datasets/victor/real-or-fake-fake-jobposting-prediction) dataset: 17,880 postings, 866 fake (CC0).
- On a held-out 20% of postings: **0.988 ROC AUC**. At a 0.7 threshold, precision 0.81 and recall 0.82.
- Exported to plain JSON (`model.json`), so the app loads it without pickle and needs no scikit-learn at runtime.

**Limitation:** it was trained on job posts, not recruiter emails. That's why it's one signal among several, not the whole verdict.

## Run it yourself

```bash
pip install -r requirements.txt   # screenshot reading also needs Tesseract: apt install tesseract-ocr / brew install tesseract
streamlit run app.py
```

To retrain the model: `pip install pandas scikit-learn`, then `python train.py`.

## Files

| File | What it does |
|---|---|
| `app.py` | Streamlit interface |
| `checks.py` | Rule checks, ML scoring and the verdict |
| `ocr.py` | Reads email text from screenshots and photos |
| `tests/` | Genuine and scam emails the verdict must get right (`python -m pytest tests`) |
| `model.json` | Trained model weights |
| `train.py` | Downloads the data, trains and evaluates the model, writes `model.json` |
| `examples/taqa_scam.txt` | The real scam email that started this |

## If you're job hunting in the UAE

Check the sender's domain, look the recruiter up yourself, and apply through the company's own careers site. Never pay a fee or send your passport before a signed offer. Recruiters may not charge job seekers fees in the UAE. Report fraud to Dubai Police at [ecrime.ae](https://www.ecrime.ae).

This tool is a guide, not a guarantee.

---

Built by [Syed Mudassir Husain](https://www.linkedin.com/in/syedmudassirhusain/).

Commits in this repo show as **syed1027**, my second GitHub account. My main account is [syedhusain-max](https://github.com/syedhusain-max).
