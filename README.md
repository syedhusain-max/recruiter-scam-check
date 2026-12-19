# Recruiter scam check

Paste a recruiter email or job offer and get a red, amber or green verdict, with the suspicious lines marked like a red-pen review.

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

### The model

- TF-IDF (words and word pairs, 4,000 features) + logistic regression, with class weights to handle the imbalance.
- Trained on the public [EMSCAD "Real or Fake Job Postings"](https://huggingface.co/datasets/victor/real-or-fake-fake-jobposting-prediction) dataset: 17,880 postings, 866 fake (CC0).
- On a held-out 20% of postings: **0.988 ROC AUC**. At a 0.7 threshold, precision 0.81 and recall 0.82.
- Exported to plain JSON (`model.json`), so the app loads it without pickle and needs no scikit-learn at runtime.

**Limitation:** it was trained on job posts, not recruiter emails. That's why it's one signal among several, not the whole verdict.

## Run it yourself

```bash
pip install -r requirements.txt
streamlit run app.py
```

To retrain the model: `pip install pandas scikit-learn`, then `python train.py`.

## Files

| File | What it does |
|---|---|
| `app.py` | Streamlit interface |
| `checks.py` | Rule checks, ML scoring and the verdict |
| `model.json` | Trained model weights |
| `train.py` | Downloads the data, trains and evaluates the model, writes `model.json` |
| `examples/taqa_scam.txt` | The real scam email that started this |

## If you're job hunting in the UAE

Check the sender's domain, look the recruiter up yourself, and apply through the company's own careers site. Never pay a fee or send your passport before a signed offer. Recruiters may not charge job seekers fees in the UAE. Report fraud to Dubai Police at [ecrime.ae](https://www.ecrime.ae).

This tool is a guide, not a guarantee.

---

Built by [Syed Mudassir Husain](https://www.linkedin.com/in/syedmudassirhusain/).
