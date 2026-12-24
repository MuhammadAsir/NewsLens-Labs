# Testing (ধাপ ১৫)

Gazi র জন্য: কী যাচাই হয়েছে, কীভাবে, আর কী বাকি। শেষ যাচাই: ২০২৬-১২-২৩, Windows 10, Python 3.12.10, `torch 2.15.0+cpu`।
সব কমান্ড repo র root থেকে, venv চালু করে (README এর "Run the Django site" দেখো)।

## ১. Unit আর integration test

```
python manage.py test                  # সব (প্রায় ৪–৫ মিনিট)
python manage.py test --exclude-tag model   # আসল LSTM ছাড়া, দ্রুত
python manage.py test newslens_site.test_integration   # শুধু integration
```

ফল: **321 tests, OK** (কোনো skip নেই)।

`@tag("model")` দেওয়া test আসল model load করে (`ml_artifacts/model` লাগে): `predictor/test_model.py`, `predictor/test_views.py` এর `RealModelFlowTests`, `newslens_site/test_integration.py` এর journey।

### Integration test (`newslens_site/test_integration.py`)
একটা পুরো যাত্রা, আসল model আর ডাটাবেস দিয়ে, কিছু stub নয়:
guest লেখে → Classify → login পাতায় যায় (লেখা session এ থাকে) → login → Home নিজে classify করে → ফলের পাতা → History তে আছে → মোছা (POST) → History তে নেই → logout (POST) → History আবার login চায়।

## ২. Deploy check (DEBUG=false)

```
DEBUG=false SECRET_KEY=<যেকোনো লম্বা মান> ALLOWED_HOSTS=example.com python manage.py check --deploy
```

ফল: ২টা সতর্কতা, দুটোই জেনেশুনে রাখা:
- `security.W005` (`SECURE_HSTS_INCLUDE_SUBDOMAINS`) আর `security.W021` (`SECURE_HSTS_PRELOAD`)।
- সাইট চলে `*.onrender.com` এ। ওই domain আমাদের না, তাই সব subdomain এর হয়ে HSTS বা browser এর preload তালিকায় নাম দেওয়া আমাদের কাজ নয়, সম্ভবও নয়।
- `SECURE_HSTS_SECONDS` এখন 3600 (ছোট)। HTTPS ঠিক চলছে নিশ্চিত হলে বাড়ানো যায় (`docs/DEPLOY.md`)।

## ৩. কোড grep (ফল: সব পাস)

| কী খোঁজা | ফল |
|---|---|
| `csrf_exempt` | নেই |
| `\|safe` | শুধু `templates/partials/newspaper.html` এর একটা মন্তব্যে ("never \|safe") |
| `mark_safe` | শুধু দুই অনুমোদিত জায়গায়: `analysis/team_text.py` (দলের Data Story লেখা) আর `analysis/model_card.py` (`MODEL_CARD.md`)। দুটোতেই raw HTML বন্ধ |
| হেক্স রঙ | শুধু `frontend/src/app.css` (আর তার build `static/css/app.built.css`) |
| hardcode করা accuracy | কোডে নেই। test এ প্রত্যাশিত সংখ্যা ফাইল থেকে পড়া হয় |
| TODO / FIXME, `print(`, `breakpoint()`, `pdb`, `console.log` | নেই। ব্যতিক্রম `scripts/ui_check.mjs` এর `console.log`: ওটা command-line টুল, OK/FAIL ছাপে |

খোঁজার জায়গা: `.py`, `.html`, `.js`, `.css`, `.mjs`; `.venv`, `node_modules`, `staticfiles`, `ml_artifacts` বাদ।

## ৪. Git এ কী আছে

`git ls-files --error-unmatch <ফাইল>` দিয়ে:

| ফাইল | অবস্থা |
|---|---|
| `.env` | tracked নয় (`.gitignore`) |
| `db.sqlite3` | tracked নয় (`.gitignore`) |
| `.env.example` | tracked (থাকার কথা) |
| `ml_artifacts/fresh/fresh_samples.csv` | **tracked**: সমস্যা, নিচে "বাকি" দেখো |

## ৫. নিরাপত্তা

| শর্ত | কোন test |
|---|---|
| অন্যের prediction 404 (দেখা আর মোছা) | `predictor/test_views.py` `test_someone_elses_prediction_is_404`, `predictor/test_history.py` `test_someone_elses_prediction_is_404_and_stays` |
| অন্যের batch job 404 (পাতা আর download) | `predictor/test_batch.py` আর `predictor/test_batch_download.py` এর `test_someone_elses_job_is_404` |
| Analyst পাতায় সাধারণ user 403, guest login এ | `accounts/test_permissions.py`, `analysis/test_model_card.py` `FreshPageTests` |
| `?next` এ বাইরের host প্রত্যাখ্যাত | `accounts/test_views.py` `test_external_next_is_rejected`, `test_login_rejects_external_next`; `predictor/test_views.py` `test_login_ignores_a_next_to_another_site`, `test_register_ignores_a_next_to_another_site` |
| Session কুকি Secure, HttpOnly, SameSite=Lax | `newslens_site/test_integration.py` `SessionCookieTests` (login এর পর browser যে কুকি পায়); settings: `newslens_site/tests.py` |
| Log এ লেখা নেই | `predictor/test_views.py` `test_log_has_numbers_but_never_the_text`, `predictor/test_services.py` `test_failure_log_does_not_contain_the_article_text`, `predictor/test_batch.py` `test_unexpected_error_marks_the_job_failed_and_logs_no_text` |
| Log এ পাসওয়ার্ড নেই | `newslens_site/test_integration.py` `NoPasswordInLogsTests` (register, ভুল আর ঠিক login; SQL log সহ সব log ধরা হয়) |
| `javascript:` link হয় না, MODEL_CARD.md এ raw HTML নেই | `analysis/test_model_card.py` |

## ৬. CSS

```
bash scripts/check_css.sh
```
CSS আবার build করে দেখে commit করা `static/css/app.built.css` এর সাথে মেলে কিনা। ফল: `up to date`।

## ৭. চালু সাইটে

- `bash scripts/smoke.sh http://127.0.0.1:8000`: প্রধান পাতাগুলোর status (local এ ২০২৬-১২-২৩: failures 0)। Deploy এর পর Render এর URL দিয়ে একই কমান্ড।
- `scripts/ui_check.mjs` (Playwright, Chromium আর Firefox; চালানোর নিয়ম ফাইলের মাথায়): Home, Result আর flip, Data Story, Model Card, Fresh-data; 360–1440px প্রস্থ। শেষ ফল failures 0 (ধাপ ১০, ১৩, ১৪)।

## বাকি (যাচাই হয়নি বা সমস্যা)

- **`fresh_samples.csv` git এ আছে।** খবরের পুরো লেখা (কপিরাইট পত্রিকার), commit `708cce3` থেকে, GitHub এর `main` আর `dev-work` এ। `.gitignore` এ নাম থাকলেও আগে থেকে tracked ফাইলকে git ignore করে না। সরানো দলের সিদ্ধান্ত: শুধু `git rm --cached` করলে পরের commit থেকে যায়, কিন্তু পুরনো history তে থেকে যায়।
- **Safari:** কোনো পাতা Safari তে দেখা হয়নি (flip এ বাংলা লেখা ঝাপসা কিনা সহ)।
- **Postgres:** সব test SQLite এ। Render এর Postgres এখনো চালু হয়নি (`docs/DEPLOY.md` "এখনো যাচাই হয়নি")।
- **Render এ পুরো সাইট:** শুধু ধাপ ১৭ এর `newslens-test` (২০২৬-১২-১৫) চালানো হয়েছে। PROGRESS.md এর ক্রমে তার পরের কাজ (Data Story, Batch, Model Card, Fresh-data) Render এ চলেনি।
- **একসঙ্গে অনেক user, বড় batch এর সময় Render এ:** মাপা হয়নি।
- **Screen reader:** `aria` attribute test এ আছে, কিন্তু আসল screen reader দিয়ে শোনা হয়নি।
- **হাতে করা পরীক্ষা (Gazi):** তিন রোল (`demo_user`, `demo_analyst`, `demo_admin`) দিয়ে login করে drawer, Home → ফল → History → মোছা, Batch CSV (ভালো আর খারাপ ফাইল), Model Card, Fresh-data (শুধু analyst/admin), phone এর প্রস্থে।
