# Render এ Deploy (ধাপ ১৭)

Render এর docs থেকে যাচাই করা (২০২৬-১২-১৫): render.com/docs/deploy-django, /deploys, /python-version, /health-checks, /free, /blueprint-spec।
Render ড্যাশবোর্ডের কাজ Tamij নিজে করবে; এই ফাইল শুধু ধাপগুলো লিখে রাখে।

## ফাইলগুলো

| ফাইল | কাজ |
| --- | --- |
| `build.sh` | Render এর build: CPU torch, requirements, collectstatic, migrate, clearsessions, seed_model_version |
| `render.yaml` | Blueprint: একটা free web service আর একটা free Postgres। কোনো গোপন মান নেই |
| `scripts/smoke.sh` | deploy এর পর প্রধান পাতাগুলো উত্তর দিচ্ছে কিনা: `scripts/smoke.sh https://<service>.onrender.com` |

Render এ Node চলে না। `static/css/app.built.css` commit করা থাকে (`git ls-files static/css/app.built.css`)।

## তারিখ

- জমা: ২৫ ডিসেম্বর ২০২৬। Demo: ১৭ জানুয়ারি ২০২৭।
- Render এর free Postgres তৈরির **৩০ দিন পরে মেয়াদ শেষ** হয়। তারপর ১৪ দিন শুধু paid plan এ নেওয়ার সুযোগ থাকে, তারপর Render ডাটাবেস (সব data সহ) মুছে ফেলে।
- একটা workspace এ একসঙ্গে **একটাই** free Postgres চলতে পারে।
- Blueprint (`render.yaml`) apply করলে web service আর ডাটাবেস **একসঙ্গে** তৈরি হয়। তাই blueprint apply করবে ১০ জানুয়ারির কাছাকাছি, আগে নয়।

**Postgres তৈরির তারিখ: ____________**  (মেয়াদ শেষ: তারিখ + ৩০ দিন = ____________)

### ১০ জানুয়ারির নিয়ম
১. উপরের তারিখ + ৩০ দিন যদি ১৭ জানুয়ারির (demo) আগে পড়ে, তাহলে ১০ জানুয়ারির আগে নতুন ডাটাবেস বানাও।
২. নতুন ডাটাবেস: পুরনো free ডাটাবেস মুছে নতুনটা বানাও (একটাই free চলে)। নতুনটার connection string web service এর `DATABASE_URL` এ যায় কিনা দেখো।
৩. তারপর web service এ Manual Deploy চালাও, যাতে `build.sh` আবার migrate আর seed_model_version চালায়।
৪. Demo user আবার বানাও (নিচের নিয়মে, নতুন ডাটাবেসে একবার)।
৫. উপরে নতুন তারিখ লেখো।

পুরনো ডাটাবেস মুছলে সব prediction আর user চলে যায়। ধাপ ২ এর ঠিক কোন বোতাম চাপতে হবে, তা যাচাই হয়নি।

## প্রথম deploy (১০ জানুয়ারির কাছে)

১. সব commit GitHub এ আছে কিনা দেখো। কোন branch থেকে deploy হবে (`main` না `dev-work`), টিম ঠিক করবে।
২. Render Dashboard → New → Blueprint → repo আর branch বেছে নাও। Render `render.yaml` পড়ে `newslens` (web) আর `newslens-db` (Postgres) দেখাবে।
৩. Apply করো। Build log এ দেখো:
   - `torch==2.15.0+cpu` বসেছে। `+cpu` না থাকলে `build.sh` নিজেই ব্যর্থ হয়।
   - collectstatic, migrate আর seed_model_version ত্রুটি ছাড়া শেষ হয়েছে।
৪. উপরে "Postgres তৈরির তারিখ" লেখো।
৫. Demo user বানাও (নিচে)।
৬. `scripts/smoke.sh https://<service>.onrender.com` চালাও। শেষ লাইন `failures: 0` হতে হবে।
৭. ব্রাউজারে লগইন করে একটা prediction চালাও।

`render.yaml` এর মান:
- `PYTHON_VERSION=3.12.10`। এই env var এ Render পুরো version (major.minor.patch) চায়, আর না দিলে নতুন service এ 3.14 চলে।
- `WEB_CONCURRENCY=1`, `DEBUG=false`, `LOG_LEVEL=INFO`, `WARM_MODEL=0`।
- `SECRET_KEY` Render নিজে বানায় (`generateValue`)।
- `DATABASE_URL` ডাটাবেস থেকে আসে (`fromDatabase`)।

## Demo user (`create_demo_users`)

- কমান্ডটা প্রতিবার চালালে তিনজন demo user এর **পাসওয়ার্ড আবার বসায় (রিসেট করে)**। তাই Render এ **একবারই** চালাবে: প্রথম deploy এর পর, আর নতুন ডাটাবেসের পর একবার। `build.sh` এ এটা নেই, আর রাখা যাবে না।
- পাসওয়ার্ড আসে `DEMO_PASSWORD` env থেকে (বা `--password`)। `render.yaml` এ বা git এ কখনো নয়।
- **Render এর free web service এ Shell নেই** (docs/free: shell আর one-off job free তে নেই)। তাই প্রস্তাবিত উপায় (টিমের সম্মতি বাকি): নিজের কম্পিউটার থেকে Render ডাটাবেসের **External** connection string দিয়ে একবার চালানো।
  ```bash
  # শুধু এই terminal এ; .env এ বা কোথাও লিখে রেখো না
  export DATABASE_URL='<Render ডাটাবেসের External Database URL>'
  export DEMO_PASSWORD='<টিমের demo পাসওয়ার্ড>'
  .venv/Scripts/python.exe manage.py create_demo_users
  unset DATABASE_URL DEMO_PASSWORD
  ```

## Demo র আগে

- Free web service ১৫ মিনিট কোনো request না পেলে ঘুমিয়ে পড়ে। জাগতে প্রায় এক মিনিট লাগে (cold start)।
- তাই **demo র ১০–১৫ মিনিট আগে সাইট খুলে একটা prediction চালাও।** এতে সার্ভিস জাগে, আর প্রথম prediction এ LSTM load হয়ে যায় (প্রথমটা ধীর)।
- Demo র মাঝে ১৫ মিনিটের বেশি বিরতি হলে আবার একটা পাতা খুলে নাও।
- Render free service যেকোনো সময় restart করতে পারে। তখন model আবার প্রথম prediction এ load হয়।

## ফল না এলে কোথায় দেখবে

- **Build ব্যর্থ:** Dashboard → `newslens` → Events → deploy টা খোলো → build log। `build.sh` এর প্রথম ব্যর্থ লাইন ওখানে থাকে (torch `+cpu`, collectstatic, migrate)।
- **সাইট চলছে কিন্তু prediction ব্যর্থ:** Dashboard → `newslens` → Logs।
  - `predictor` logger লেখে "Prediction failed (model=lstm, error=…)" আর "First lstm prediction took … s"।
  - ব্যবহারকারীর লেখা log এ কখনো থাকে না।
- **Health check ব্যর্থ বা instance restart:** Events এ দেখা যায়। Memory ৫১২ MB ছাড়ালে instance বন্ধ হয়ে restart হয় বলে ধরে নিচ্ছি; এটা যাচাই হয়নি।
- **ডাটাবেস:** Dashboard → `newslens-db`, মেয়াদ শেষের তারিখ ওখানে দেখা যায়।

## Memory (free = 512 MB RAM, 0.1 CPU)

ধাপ ৪ এ মাপা সর্বোচ্চ মান, **সবই Windows এর**:

| প্রক্রিয়া | সর্বোচ্চ |
| --- | --- |
| শুধু Django | 43 MB |
| LR load + prediction | 168 MB |
| LSTM load + prediction | 253 MB |

- সাইট এখন শুধু LSTM চালায়, তাই সবচেয়ে কাছের তুলনা 253 / 512 MB, প্রায় অর্ধেক।
- কিন্তু এগুলো Render (Linux) এর সংখ্যা নয়। Linux এ torch এর memory আলাদা হতে পারে। gunicorn এর master process আর ২টা thread এর একসঙ্গে prediction এর memory এখানে মাপা হয়নি।
- পরের কোনো ধাপে একই process এ LR ও load হলে সংখ্যা বাড়বে; তখন আবার মাপতে হবে।
- `WARM_MODEL`:
  - ডিফল্ট `0`: LSTM প্রথম prediction এ load হয় (lazy)।
  - Render এ prediction চালিয়ে memory ৫১২ এর অনেক নিচে থাকলে তবেই `1` করার কথা ভাবো।
  - মনে রেখো, `1` থাকলে `build.sh` এর প্রতিটা `manage.py` কমান্ডেও model load হবে (AppConfig.ready চলে)।

## যা যাচাই হয়নি

- **PYTHON_VERSION=3.12.10:** Render এ চালিয়ে দেখা হয়নি।
- **Linux এ CPU torch:** PyTorch index এ `torch-2.15.0+cpu-cp312-cp312-manylinux_2_28_x86_64.whl` আছে (দেখেছি)। কিন্তু Render এর build এ install হওয়া দেখা হয়নি। `manylinux_2_28` এর জন্য glibc ২.২৮ বা নতুন লাগে।
- **512 MB:** উপরের সংখ্যা Windows এর।
- **gunicorn:** start command লোকালে চালানো যায়নি (gunicorn Windows এ চলে না)।
- **Postgres:** সব test SQLite এ চলেছে।
- **Blueprint:** কখনো apply করা হয়নি; `render.yaml` এর বানান Render যাচাই করেনি।
- **Health check:** Render এর health check proxy র পেছন থেকে HTTP তে আসে নাকি `X-Forwarded-Proto` header পাঠায়, docs এ লেখা নেই।
  - লোকালে দেখেছি, `DEBUG=false` এ header ছাড়া `/healthz` 301 (https এ redirect) দেয়।
  - Render 3xx কে "healthy" ধরে। ফলে ডাটাবেস বন্ধ থাকলেও health check পাস করতে পারে।
- **ডাটাবেস বদল:** নতুন ডাটাবেসের পর `DATABASE_URL` নিজে থেকে বদলায় কিনা যাচাই হয়নি।
