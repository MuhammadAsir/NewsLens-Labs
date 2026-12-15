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

১. সব commit GitHub এ আছে কিনা দেখো। পরীক্ষার জন্য branch `dev-work`। Region `singapore` (`render.yaml` এ web আর ডাটাবেস দুটোরই লেখা; একই region এ থাকতে হয়)।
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
- **Render এর free web service এ Shell নেই** (docs/free: shell আর one-off job free তে নেই)। তাই নিজের কম্পিউটার থেকে Render ডাটাবেসের **External** connection string দিয়ে একবার চালাও (টিমের সিদ্ধান্ত, ২০২৬-১২-১৫)।
- **ডাটাবেসের URL আর পাসওয়ার্ড শুধু ওই terminal সেশনে থাকবে, কোনো ফাইলে নয়:** `.env`, script, নোট, chat বা commit এ লিখবে না। কাজ শেষে `unset` করে terminal বন্ধ করো।
  ```bash
  # শুধু এই terminal সেশনে; কোনো ফাইলে নয়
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

**Render এ মাপা (২০২৬-১২-১৫, `newslens-test`: free, singapore, `dev-work`, SQLite):** প্রথম prediction এর পর প্রায় **২৯৮ MB** (সীমা 512 MB), শুধু LSTM, একবারে একটা prediction। Log এ error নেই।

তুলনার জন্য ধাপ ৪ এ মাপা সর্বোচ্চ মান, **সবই Windows এর**:

| প্রক্রিয়া | সর্বোচ্চ |
| --- | --- |
| শুধু Django | 43 MB |
| LR load + prediction | 168 MB |
| LSTM load + prediction | 253 MB |

- সাইট এখন শুধু LSTM চালায়। Windows এ 253 MB, Render (Linux, gunicorn সহ) এ প্রায় ২৯৮ MB: হাতে আছে প্রায় ২১৪ MB।
- একসঙ্গে দুটো prediction (২টা thread) এর memory মাপা হয়নি।
- পরের কোনো ধাপে একই process এ LR ও load হলে সংখ্যা বাড়বে; তখন আবার মাপতে হবে।
- `WARM_MODEL`:
  - ডিফল্ট `0`: LSTM প্রথম prediction এ load হয় (lazy)।
  - Render এ prediction চালিয়ে memory ৫১২ এর অনেক নিচে থাকলে তবেই `1` করার কথা ভাবো।
  - মনে রেখো, `1` থাকলে `build.sh` এর প্রতিটা `manage.py` কমান্ডেও model load হবে (AppConfig.ready চলে)।

## যাচাই হয়েছে (Render এ `newslens-test`, ২০২৬-১২-১৫, Tamij)

`newslens-test`: free, singapore, `dev-work`, ডাটাবেস ছাড়া (SQLite)।

- PYTHON_VERSION 3.12.10।
- Linux এ CPU torch: `torch==2.15.0+cpu` বসেছে।
- `build.sh` সফল।
- gunicorn start command চলেছে। `/healthz` আর `/` 200।
- Memory: প্রথম prediction এর পর প্রায় ২৯৮ MB, 512 MB এর নিচে (শুধু LSTM)।
- Log এ error নেই।

## এখনো যাচাই হয়নি

- **Postgres:** সব test আর `newslens-test` SQLite এ চলেছে। Blueprint এর ডাটাবেস অংশ কখনো apply হয়নি।
- **একসঙ্গে দুই prediction:** ২টা thread একসঙ্গে predict করলে memory আর সময় কত হয়, মাপা হয়নি।
- **LSTM আর LR একসঙ্গে load:** এখন সাইট শুধু LSTM চালায়। পরের ধাপে একই process এ LR ও load হলে আবার মাপতে হবে।
- **ডাটাবেস বদল:** নতুন ডাটাবেসের পর `DATABASE_URL` নিজে থেকে বদলায় কিনা যাচাই হয়নি।
- **Health check আর redirect:** Render এর health check `X-Forwarded-Proto` পাঠায় কিনা docs এ লেখা নেই।
  - তাই `/healthz` কে HTTPS redirect থেকে বাদ রাখা হয়েছে (`SECURE_REDIRECT_EXEMPT`, test সহ)।
  - ফলে health check সবসময় ডাটাবেস পরীক্ষা করে আসল উত্তর পায়।
  - এই পরিবর্তনের পর Render এ চালিয়ে দেখা হয়নি।
