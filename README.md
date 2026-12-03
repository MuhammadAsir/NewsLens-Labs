# Bangla NewsLens: Bengali News Article Classification

**Team NewsLens Labs** · East Delta University · CSE 466 Python Based Project Development · Fall 2026

Bangla NewsLens classifies a full Bangla news article into one of seven categories using a
word-level bidirectional PyTorch LSTM trained from scratch. The project has three parts:
the model (notebook), a data story (interactive Plotly pages) and a Django website with a
live prediction page and a REST API.

**Categories:** Business · Technology · Crime · Entertainment · International Affairs · Sports · Lifestyle

---

## 1. Dataset

| | |
|---|---|
| Name | BLUGE-NCC: Bangla News Classification |
| Source | Hugging Face: `nahid-hub/BLUGE-bengali-news-classification` |
| Original size | 62,300 articles, 7 categories (49,840 train / 6,230 validation / 6,230 test) |
| After cleaning | 61,774 articles (49,481 / 6,158 / 6,135) |
| Licence | CC BY 4.0 for the dataset compilation, labels and splits. The underlying news articles may carry separate copyright, so the data is used only for this course project. |
| Citation | Hossain and Faisal Kabir, IEEE Access, 2026, vol. 14, pp. 91979-92003, doi 10.1109/ACCESS.2026.3701520 |

The raw dataset is **not** stored in this repository. Download it from Hugging Face.

### Cleaning (done in the notebook)
- Removed missing or blank texts.
- Removed exact and normalised duplicates inside each split.
- Removed validation/test articles already present in an earlier split.
- Removed identical texts that had conflicting labels.
- Overlap checks between train, validation and test all pass.

---

## 2. Model

- **Type:** PyTorch word-level bidirectional LSTM, about 4.1 million trainable parameters.
- **Input:** Bangla-script word tokens (regex `[\u0980-\u09FF\u200c\u200d]+`), 30,000-word vocabulary built from training text only, maximum 300 words per article, right-padded.
- **Layers:** embedding (128) → BiLSTM (hidden 128, packed sequences) → masked max-pooling → dropout → linear (7 classes). Padding never counts as real words.
- **Training:** Adam optimiser, early stopping on validation accuracy. Best epoch: 5 (validation accuracy 0.9256).

### Test results (held-out test split)

| Metric | Value |
|---|---|
| Accuracy | 0.9255 |
| Macro F1 | 0.9252 |
| Weighted F1 | 0.9254 |
| Test loss | 0.2317 |

Per-class F1 ranges from 0.98 (Crime) to 0.87 (Technology) and 0.85 (Lifestyle).
The main confusion is between Technology and Lifestyle.

---

## 3. Fresh-data test (outside the original dataset)

To check how the model behaves on new articles, we collected 35 full Bangla news articles
that are not in the original dataset.

- **Sources:** Prothom Alo (19 articles) and The Daily Star Bangla (16 articles)
- **Published:** 9 October 2026 to 2 December 2026
- **Size:** 35 articles, 5 per category, taken from the matching section of each site
- **Validation passed:** 0 missing fields, 0 invalid labels, URLs or dates, 0 duplicates,
  0 overlaps with the original dataset
- **Files:** `ml_artifacts/fresh/fresh_samples.csv` and `ml_artifacts/fresh/fresh_predictions.csv`

| Category | Precision | Recall | F1 | Articles |
|---|---|---|---|---|
| Business | 0.62 | 1.00 | 0.77 | 5 |
| Technology | 1.00 | 0.60 | 0.75 | 5 |
| Crime | 1.00 | 0.80 | 0.89 | 5 |
| Entertainment | 0.62 | 1.00 | 0.77 | 5 |
| International Affairs | 0.80 | 0.80 | 0.80 | 5 |
| Sports | 1.00 | 1.00 | 1.00 | 5 |
| Lifestyle | 1.00 | 0.40 | 0.57 | 5 |
| **Overall** | **0.86 (macro)** | **0.80 (macro)** | **0.7927 (macro)** | **35** |

**Fresh accuracy: 0.8000 · Fresh macro F1: 0.7927**, compared with 0.9255 and 0.9252 on the
original test split.

### Interpretation
- 28 of 35 articles were correct. The 7 errors were: 3 Lifestyle, 2 Technology, 1 Crime and
  1 International Affairs article.
- Many of the errors are articles whose subject overlaps another category. Examples are a
  court case against a TV actor (labelled Crime, predicted Entertainment), an EU rule about
  a technology company (Technology, predicted International Affairs) and an article about
  savings (Lifestyle, predicted Business). The model appears to follow topic words more than
  the section the website filed the article under. This was read from the opening lines of
  each article and is a likely explanation, not a proven one.
- The training articles appear to date from about 2012 to 2018, so some drop on 2026 news
  is expected.
- With only 5 articles per category, one article changes a category's recall by 20 points,
  so small differences should not be over-interpreted.

> **TODO (Sumaita):** read the 7 wrong articles in full (`correct == False` in
> `fresh_predictions.csv`) and confirm or correct the explanation above.

---

## 4. Repository contents

```
NewsLens-Labs/
  Bangla_NewsLens_Updated.ipynb   notebook: cleaning, EDA, training, evaluation, fresh-data test
  predictor.py                    inference class used by Django
  test_predictor.py               checks Django predictions match the notebook
  notebook_export_cell.py         the export cell (also at the end of the notebook)
  requirements.txt
  README.md
  HANDOVER.md                     notes for the Django developer
  ml_artifacts/
    model/        bangla_news_lstm_state_dict.pt, vocab.json, model_config.json
    metrics/      test_metrics.json, classification_report.json, confusion_matrix.csv,
                  error_examples.csv, fresh_metrics.json
    data_story/   split_counts.csv, category_counts.csv, article_lengths.csv,
                  top_words_overall.csv, top_words_by_category.csv
    fresh/        fresh_samples.csv, fresh_predictions.csv
```

---

## 5. How to reproduce

1. Open the notebook in Google Colab and choose **Runtime → Run all**.
2. The notebook downloads the dataset, cleans it, trains the LSTM, evaluates it and saves the
   model to `artifacts_lstm_experiment/`.
3. Put the fresh articles in `fresh/fresh_samples.csv` (columns: `text`, `true_label`,
   `source_url`, `publication_date`) and run the fresh-data cells.
4. Run the final export cell. It creates `ml_artifacts/` and `ml_artifacts.zip`.

## 6. Using the model in Django

```python
from predictor import Predictor

predictor = Predictor("ml_artifacts/model")   # load once at server start
result = predictor.predict(article_text)
# result: category, confidence, probabilities (all 7), bangla_word_count, warnings
```

Install CPU-only PyTorch first: `pip install torch --index-url https://download.pytorch.org/whl/cpu`,
then `pip install -r requirements.txt`.

---

## 7. Limitations

- Technology and Lifestyle are the most confused categories, and some dataset labels look
  doubtful.
- Training news is dated (about 2012 to 2018). Fresh-data accuracy on 2026 articles was 0.80.
- The model was trained and tested on full articles. Headlines and very short text were not
  tested, so the website warns on short input.
- The confidence score is the model's softmax value and is not a guarantee of correctness.
- The fresh-data set is small (35 articles), so its results have wide uncertainty.
- The model reads only the first 300 words of an article.

---

## 8. Team

| Member | ID | Responsibilities |
|---|---|---|
| Muhammad Asir Hossain Chowdhury | 233021512 | Data preprocessing, PyTorch LSTM, training and evaluation, error analysis, model artifacts, model card |
| Sumaita Islam | 233004012 | EDA, statistical summaries, data-story findings and charts, fresh-data evaluation, interpretation |
| Tamij Mahmud Mahi | 233010912 | Frontend, backend, Git, deployment |
| SM Gazi Salauddin Chy | 233014612 | Testing and debugging, sample collection, project validation |

Repository: https://github.com/MuhammadAsir/NewsLens-Labs
