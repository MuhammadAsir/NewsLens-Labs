"""Run this to check the Django-side predictor matches the notebook.

1. In the notebook, run predict_category() on 3-5 articles and paste the
   outputs into EXPECTED below (text + category + confidence).
2. Run:  python test_predictor.py
"""
from predictor import Predictor

EXPECTED = [
    # ("full Bangla article text ...", "Sports", 0.9876),
]

p = Predictor("ml_artifacts/model")

if not EXPECTED:
    print("Fill EXPECTED with notebook outputs first.")
for text, cat, conf in EXPECTED:
    r = p.predict(text)
    ok = r["category"] == cat and abs(r["confidence"] - conf) < 0.001
    print("OK  " if ok else "FAIL", r["category"], r["confidence"],
          "| notebook:", cat, conf)
