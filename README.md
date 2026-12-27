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

## Run the Django site

The website (Django 5.2) classifies one article or a CSV of articles with the LSTM and shows the data
story and the model card. You need Python 3.12 and Git. Node.js 22 or newer is needed only to change the CSS.

### 1. Get the code

```
git clone https://github.com/MuhammadAsir/NewsLens-Labs.git
cd NewsLens-Labs
git checkout dev-work
```

The site is on the `dev-work` branch until it is merged into `main`.

### 2. Make a virtual environment

Windows, cmd:

```
py -3.12 -m venv .venv
.venv\Scripts\activate.bat
```

Windows, PowerShell:

```
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
```

If PowerShell says that running scripts is disabled, run
`Set-ExecutionPolicy -Scope Process RemoteSigned` in that window first (it lasts only for that window),
or use cmd.

macOS or Linux: `python3.12 -m venv .venv` and then `source .venv/bin/activate`.

Run every command below inside the activated environment. `python` then means its Python 3.12.

### 3. Install the libraries

```
pip install torch==2.15.0 --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
```

The first line installs the CPU-only PyTorch, the same way `build.sh` does on Render. Keep its version
equal to the `torch==` line in `requirements.txt`. The site does not need a GPU, and on Linux the plain
PyPI torch is the much bigger CUDA build. To check: `python -c "import torch; print(torch.__version__)"`
should end in `+cpu`.

### 4. Settings in `.env`

Copy the example file (cmd: `copy .env.example .env`, PowerShell or bash: `cp .env.example .env`), then
open `.env`:

- Keep `DEBUG=true`. Without it the settings use the server mode: they need a `SECRET_KEY`, send every
  page to HTTPS and send the login cookie only over HTTPS. `runserver` has no HTTPS, so pages would not
  open and login would fail. Never use `DEBUG=true` on a public server: it shows error details.
- Set `DEMO_PASSWORD` to a password of your own, for the demo users in step 5.
- Leave the rest empty. Without `DATABASE_URL` the site uses a local SQLite file, `db.sqlite3`.

`.env` is not committed (`.gitignore`).

### 5. Database, model scores and demo users

```
python manage.py migrate
python manage.py seed_model_version
python manage.py create_demo_users
```

`seed_model_version` reads the scores in `ml_artifacts/metrics` and records the LSTM and the Logistic
Regression model in the database. The site cannot classify before this. `create_demo_users` takes the
password from `DEMO_PASSWORD` (or `--password`) and can be run again to reset it.

### 6. Start the site

```
python manage.py runserver
```

Open http://127.0.0.1:8000/. The first prediction loads the LSTM, so it takes a few seconds longer.

### Roles

| Demo user | Role | What it can do |
|---|---|---|
| `demo_user` | User | Classify articles, Batch CSV, its own History |
| `demo_analyst` | Analyst | The same, plus Fresh-data (the model's answers on the fresh articles) |
| `demo_admin` | Superuser | Everything, plus the Django admin at `/admin/` |

Guests can open Home, the Data Story and the Model Card. Pressing Classify asks them to log in, and
their text is kept. A new account from Create account is a User. An admin can change a role in
`/admin/` under User profiles.

Predictions save the article text in the database. Users can delete their own predictions in History.

### Tests

```
python manage.py test
python manage.py test --exclude-tag model
```

The first command runs everything, which takes a few minutes. The second skips the tests that load the
real LSTM. `TESTING.md` lists what is tested and what is not.

### Change the CSS (optional)

The built CSS, `static/css/app.built.css`, is in the repository, so running the site does not need Node.
Only after changing `frontend/src/app.css` or the templates:

```
cd frontend
npm ci
npm run build:css
```

Then commit `static/css/app.built.css` as well (Render does not run Node).

### Deploy

See [`docs/DEPLOY.md`](docs/DEPLOY.md) (Render, free web service and Postgres).

### Article text and copyright

The website never shows the text of the fresh articles. Fresh-data and the Model Card read only
`ml_artifacts/fresh/fresh_predictions.csv` (labels, confidence, dates and links). The full texts,
`ml_artifacts/fresh/fresh_samples.csv`, belong to their publishers and must not be published. That file
is listed in `.gitignore`, the website does not use it, and it is sent separately in the submission zip.

## Team

- Muhammad Asir Hossain Chowdhury (233021512)
- Sumaita Islam (233004012)
- Tamij Mahmud Mahi (233010912)
- SM Gazi Salauddin Chy (233014612)
