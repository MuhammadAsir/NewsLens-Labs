# Model card: Bangla NewsLens LSTM

## Model
Word-level bidirectional LSTM in PyTorch, trained from scratch. 30,000-word vocabulary built from
training text only, at most 300 words per article, 128-dimensional embeddings and hidden size,
dropout, packed sequences and masked max-pooling. Adam optimiser with early stopping; best epoch 6.
4,105,991 trainable parameters.

Text is normalised to Unicode NFC before tokenising. Some Bangla letters (য়, ড়, ঢ়) can be stored in
two ways that look identical, and without this step the same word would get two vocabulary entries.

## Data
BLUGE-NCC, 62,300 articles, 7 categories. After removing blank texts, duplicates, articles repeated
across splits and identical texts with conflicting labels: 61,774 articles
(49,481 train / 6,158 validation / 6,135 test). The cleaned splits have no text overlap.

## Results
| | Accuracy | Macro F1 |
|---|---|---|
| Test split (6,135) | 92.42% | 0.9239 |
| Fresh articles (35) | 82.86% | 0.8271 |

Per-class test F1 ranges from 0.98 (Crime) to 0.86 (Technology) and 0.85 (Lifestyle).
A TF-IDF + Logistic Regression baseline scores higher: 93.66% test, 88.57% fresh.

## Known limitations
- **Technology and Lifestyle are confused.** 76 Lifestyle articles were predicted as Technology and
  59 Technology articles as Lifestyle on the test split.
- **Confidence is not accuracy.** On fresh articles the model made wrong predictions with confidence
  above 0.94. A high score does not mean the answer is right.
- **Some dataset labels look wrong**, which limits both training and measured accuracy.
- **Old training news.** The training articles seem to be from about 2012 to 2018. Fresh articles
  from late 2026 scored lower than the test split.
- **Long articles are cut.** Only the first 300 words are read. About 28% of articles are longer,
  and 48% of Lifestyle articles.
- **Full articles only.** Headlines and very short texts were not tested. The website warns when the
  input is short.
- **Small fresh test.** 35 articles, so the fresh scores are rough. Each wrong answer is about 3 points.
- **Bangla only.** Text without Bangla words is rejected.

## Data rights
The dataset compilation is CC BY 4.0. The underlying news articles may carry separate copyright. The
data is used for this course project only. Please cite the source paper (see `README.md`).

## Intended use
A teaching project for Bangla text classification. Not for automatic publishing decisions without a
human check, especially for Technology and Lifestyle.
