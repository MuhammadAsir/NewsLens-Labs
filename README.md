# Bangla NewsLens

Bengali news article classification with a PyTorch LSTM, a data story and a Django website.
Course project for CSE 466, East Delta University (Fall 2026). Team: NewsLens Labs.

An article is classified into one of seven categories: Business, Technology, Crime, Entertainment,
International Affairs, Sports, Lifestyle.

## Results

| Model | Test accuracy | Test macro F1 | Fresh-data accuracy (35 articles) |
|---|---|---|---|
| Bidirectional LSTM (4.1M parameters) | 92.42% | 0.9239 | 82.86% |
| TF-IDF + Logistic Regression (baseline) | 93.66% | 0.9364 | 88.57% |

The simple baseline scores higher than the LSTM on both the test split and the fresh articles.
With only 35 fresh articles, one wrong answer changes accuracy by about 3 points, so treat the fresh
numbers as a rough guide. See `MODEL_CARD.md` for limitations.

## What is in this repository

| Path | Contents |
|---|---|
| `Bangla_NewsLens_Fixed.ipynb` | Cleaning, EDA, LSTM training, evaluation, fresh-data test, Logistic Regression baseline |
| `newslens_predict.py` | Loads the saved models and classifies one article (used by the Django site) |
| `ml_artifacts/model/` | Trained LSTM weights, vocabulary, Logistic Regression pipeline, config, library versions |
| `ml_artifacts/metrics/` | Test and fresh-data metrics, classification report, confusion matrix, error examples |
| `ml_artifacts/data_story/` | Counts, article lengths and top words used by the data-story pages |
| `ml_artifacts/fresh/fresh_predictions.csv` | Model predictions on the 35 fresh articles (article text is not included) |

## Use the model

```python
from newslens_predict import NewsLensPredictor
predictor = NewsLensPredictor("ml_artifacts/model")   # create once
print(predictor.predict(article_text))                # LSTM
print(predictor.predict(article_text, model="lr"))    # Logistic Regression
```

Install the libraries in `requirements.txt` first. Use the scikit-learn version listed there,
because the saved Logistic Regression file was made with it.

## Fresh-data test

35 recent full articles (5 per category) from prothomalo.com and bangla.thedailystar.net,
published between 2026-10-09 and 2026-12-02, none of them in the training dataset.
The article texts are not published here because the articles belong to their publishers.

## Dataset and licence

BLUGE-NCC: Bangla News Classification, 62,300 articles in 7 categories
(Hugging Face: `nahid-hub/BLUGE-bengali-news-classification`). Licence: CC BY 4.0 for the dataset
compilation, labels and splits. The underlying news articles may carry separate copyright, so the data
is used here for a course project only and is not redistributed.

Citation: Hossain and Faisal Kabir, IEEE Access, 2026, vol. 14, pp. 91979-92003,
doi 10.1109/ACCESS.2026.3701520.

## Team

- Muhammad Asir Hossain Chowdhury (233021512)
- Sumaita Islam (233004012)
- Tamij Mahmud Mahi (233010912)
- SM Gazi Salauddin Chy (233014612)
