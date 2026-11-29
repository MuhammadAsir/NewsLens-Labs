# Bangla NewsLens - Bengali News Article Classification

Team NewsLens Labs - East Delta University, CSE 466 (Fall 2026)

A word-level bidirectional PyTorch LSTM (trained from scratch) that classifies a full
Bangla news article into one of seven categories, plus a Django website with a data
story, a live prediction page and a REST API.

## Categories
0 Business · 1 Technology · 2 Crime · 3 Entertainment · 4 International Affairs · 5 Sports · 6 Lifestyle

## Dataset
BLUGE-NCC: Bangla News Classification  
Hugging Face: `nahid-hub/BLUGE-bengali-news-classification`  
Licence: CC BY 4.0 for the dataset compilation, labels and splits. The underlying news
articles may carry separate copyright; used only for this course project.  
Citation: Hossain and Faisal Kabir, IEEE Access, 2026, vol. 14, pp. 91979-92003,
doi 10.1109/ACCESS.2026.3701520.

Rows: 62,300 originally (49,840 / 6,230 / 6,230). After cleaning: 61,774
(49,481 / 6,158 / 6,135).

## Model card
- **Architecture:** embedding (128) -> bidirectional LSTM (hidden 128) with packed
  sequences -> masked max-pooling -> dropout -> linear (7 classes). About 4.1M parameters.
- **Input:** Bangla-script word tokens (regex `[\u0980-\u09FF\u200c\u200d]+`), vocabulary of
  30,000 words built from training text only, max 300 words, right-padded.
- **Training:** Adam (lr 0.001), early stopping on validation accuracy, best epoch 5.
- **Test results:** accuracy 0.9255, macro F1 0.9252, weighted F1 0.9254, loss 0.2317.
  Per-class F1 from 0.98 (Crime) to 0.87 (Technology) and 0.85 (Lifestyle).
- **Cleaning:** removed blank texts, exact/normalised duplicates, cross-split overlaps and
  texts with conflicting labels.

### Limitations
- Technology and Lifestyle are the most confused categories; some dataset labels look wrong.
- Training articles appear to date from about 2012-2018, so recent news may be classified worse.
- Trained and tested on full articles; headlines and very short text were not tested.
- Confidence is the model's softmax score, not a guarantee of correctness.
- Fresh-data results: see `ml_artifacts/metrics/fresh_metrics.json` (fill in after the fresh test).

## Project files
- `predictor.py` - inference class used by Django
- `ml_artifacts/` - model weights, vocabulary, config, metrics and chart data
- `requirements.txt`

## Team
Muhammad Asir Hossain Chowdhury (model), Sumaita Islam (EDA, fresh data),
Tamij Mahmud Mahi (Django, deployment), SM Gazi Salauddin Chy (testing).
