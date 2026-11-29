# Handover checklist: model -> Django (for Tamij)

## Folder layout to expect
```
ml_artifacts/
  model/        bangla_news_lstm_state_dict.pt, vocab.json, model_config.json
  metrics/      test_metrics.json, classification_report.json, confusion_matrix.csv,
                error_examples.csv, fresh_metrics.json
  data_story/   split_counts.csv, category_counts.csv, article_lengths.csv,
                top_words_overall.csv, top_words_by_category.csv
  fresh/        fresh_samples.csv, fresh_predictions.csv
predictor.py   test_predictor.py   requirements.txt   README.md
```

## How to use
1. Install: `pip install torch --index-url https://download.pytorch.org/whl/cpu`, then `pip install -r requirements.txt`.
2. Load once at startup: `predictor = Predictor("ml_artifacts/model")`.
3. `predictor.predict(text)` returns category, confidence, all 7 probabilities,
   Bangla word count and a list of warnings (short input / low confidence).
4. Load the CSV/JSON files from `data_story/` and `metrics/` into Django models
   (management command) and serve them as JSON to the Plotly pages and the DRF endpoint.
5. Run `test_predictor.py` with sample outputs from the notebook to confirm
   predictions match.

## Rules
- Do not change `tokenize()` or the padding logic; it must match training.
- Use CPU only: `map_location="cpu"` (already done).
- Keep the raw dataset out of the repo. Files over 100 MB need Git LFS.
