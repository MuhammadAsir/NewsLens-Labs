# rules.md — Bangla NewsLens

## প্রকল্প / Project
Bangla NewsLens, CSE 466, East Delta University। বাংলা সংবাদ ৭টা category তে:
Business, Technology, Crime, Entertainment, International Affairs, Sports, Lifestyle।

## টিম / Team
- Tamij = Django backend, frontend, Git, deploy
- Asir = model আর notebook
- Sumaita = Data Story ব্যাখ্যা আর individual reflection
- Gazi = testing

## Stack
Django + DRF, PostgreSQL (production) / SQLite (local), daisyUI + Tailwind v4, React নেই, Render।

## Model
- LSTM মূল model, LR শুধু তুলনার জন্য।
- LSTM থেকে LR এ নীরবে ফিরে যাওয়া নিষেধ।

## Protected (বদলাবে না — rename / move / regenerate নয়)
- `newslens_predict.py`
- `ml_artifacts/**`
- `Bangla_NewsLens_Fixed.ipynb`
- `MODEL_CARD.md`
- `README.md` এর বিদ্যমান অংশ
- `requirements.txt` এ শুধু "Django site" অংশ বদলানো যাবে

## কপিরাইটযুক্ত ফাইল
`ml_artifacts/fresh/fresh_samples.csv` = কপিরাইটযুক্ত খবরের পুরো লেখা।
কখনো পড়বে না; commit, দেখানো বা test এ ব্যবহার নয়।
`fresh_predictions.csv` (লেখা ছাড়া) ব্যবহার করা যাবে।

## Git
- commit করবে (ছোট, পরিষ্কার message)।
- push, force push, history বদল, rebase নিষেধ।
- কোনো secret, `.env`, db ফাইল commit নয়। `.env.example` commit হবে।

## কোড
- কোনো সংখ্যা (accuracy, F1, count) কোডে hardcode নয়, ফাইল থেকে পড়ো। কোনো metric বানাবে না।
- কোড সহজ রাখবে; viva তে প্রতিটা লাইন ব্যাখ্যা করতে হবে। অপ্রয়োজনীয় জটিলতা নয়।
- যা লেখা নেই ধরে নেবে না। সন্দেহ হলে থামো আর প্রশ্ন করো।
- Data Story ব্যাখ্যা আর individual reflection টিম লিখবে; তুমি placeholder রাখবে।

## Test আর progress
- প্রতিটা ধাপ শেষে test চালাও আর আসল ফল দেখাও। "পাস" বলার আগে চালিয়ে দেখাও। ফল বানাবে না।
- প্রতিটা ধাপের এক লাইন `PROGRESS.md` তে (AI Usage Log এর জন্য): তারিখ, ধাপ, কী করলে, কোন skill।
- UI ধাপে `docs/DESIGN.md` পড়বে (ধাপ ৬ এর পর)।

## Logging
ব্যবহারকারীর লেখা, পাসওয়ার্ড বা token কখনো log এ নয়।

## সিদ্ধান্ত D1–D9 (ডিফল্ট ধরো, যতক্ষণ না বদলাতে বলা হয়)
- D1: Django 5.2 LTS
- D2: Data Story CSV থেকে সরাসরি
- D3: Enter = submit
- D4: `requirements.txt` এর Django অংশ বদলানো যাবে
- D5: Python 3.12 (Render)
- D6: prediction এর লেখা সংরক্ষিত হবে
- D7: `MODEL_CARD.md` Python-Markdown এ দেখানো হবে
- D8: CDN ব্যবহার
- D9: হার সীমা (rate limit) নেই
