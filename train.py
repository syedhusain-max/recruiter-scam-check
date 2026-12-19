"""Train the scam classifier and export it to model.json.

Data: EMSCAD "Real or Fake Job Postings" (17,880 postings, 866 fraudulent), CC0.
Run:  python train.py
"""

import json
import urllib.request
from pathlib import Path

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import precision_recall_fscore_support, roc_auc_score
from sklearn.model_selection import train_test_split

URL = "https://raw.githubusercontent.com/abbylmm/fake_job_posting/main/data/fake_job_postings.csv"
CSV = Path("data/fake_job_postings.csv")

if not CSV.exists():
    CSV.parent.mkdir(exist_ok=True)
    urllib.request.urlretrieve(URL, CSV)

df = pd.read_csv(CSV).fillna("")
X = (
    df.title
    + " "
    + df.company_profile
    + " "
    + df.description
    + " "
    + df.requirements
    + " "
    + df.benefits
).str.lower()
y = df.fraudulent.values
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, stratify=y, random_state=42
)

vec = TfidfVectorizer(
    ngram_range=(1, 2), max_features=4000, sublinear_tf=True, min_df=3
)
clf = LogisticRegression(C=4, class_weight="balanced", max_iter=2000).fit(
    vec.fit_transform(X_train), y_train
)

p = clf.predict_proba(vec.transform(X_test))[:, 1]
print("ROC AUC:", round(roc_auc_score(y_test, p), 3))
for t in (0.5, 0.7, 0.85):
    pr, rc, f1, _ = precision_recall_fscore_support(y_test, p >= t, average="binary")
    print(f"threshold {t}: precision {pr:.2f}  recall {rc:.2f}  f1 {f1:.2f}")

vocab = vec.get_feature_names_out()
model = {
    "vocab": {w: i for i, w in enumerate(vocab)},
    "idf": [round(float(v), 4) for v in vec.idf_],
    "coef": [round(float(v), 4) for v in clf.coef_[0]],
    "intercept": round(float(clf.intercept_[0]), 4),
}
Path("model.json").write_text(json.dumps(model, separators=(",", ":")))
print("Saved model.json")
