# PROGRESS

AI Usage Log — প্রতিটা ধাপের এক লাইন: তারিখ | ধাপ | কী করা হলো | কোন skill

- 2026-12-11 | ধাপ ১ | Django skeleton, production-safe settings, /healthz, 404/500, DRF error handler, ৯টা test | grill-me
- 2026-12-11 | ধাপ ২ | accounts.UserProfile; predictor ModelVersion/Prediction/BatchJob/BatchResult (constraint, index); admin; ২৪টা নতুন test (মোট ৩৩) | skill নেই
- 2026-12-11 | ধাপ ৩ | register/login/logout, UserProfile signal, is_analyst + analyst_required, open-redirect প্রতিরোধ, create_demo_users, ২৬টা নতুন test (মোট ৫৯) | skill নেই
- 2026-12-11 | ধাপ ৪ | predictor service (singleton + lock, classify, ফল যাচাই, PredictionError), seed_model_version (যাচাই, hash, --dry-run), CPU torch pin, ৩৪টা নতুন test (মোট ৯৩) | grill-me
- 2026-12-11 | ধাপ ৫ | Tailwind 4.3.5 + daisyUI 5.8.3 toolchain, newslens theme (hex ঠিক, dark mode এ অপরিবর্তিত), --color-info-content যোগ, check_css.sh, /_dev/toolchain/ (শুধু DEBUG), Playwright screenshot | grill-me
- 2026-12-11 | ধাপ ৬ | DESIGN.md, base.html + বাম drawer (role অনুযায়ী item, 72px rail, Esc), drawer.js, plotly_theme.js, নিজের CSS class, page গুলো base এ, is_analyst context processor, ১১টা নতুন test (মোট ১০৬), Playwright UI যাচাই | grill-me
- 2026-12-12 | ধাপ ৬ (polish) | DESIGN.md মেনে audit: drawer group নামের contrast ~2.5 থেকে 5.86 (--muted), link --color-info, form error field এর নিচে (partials/form_fields.html), label এর কোলন আর ছোট লেখার দাঁড়ি বাদ, ২টা নতুন test (মোট ১০৮) | unslop
- 2026-12-12 | ধাপ ৭ | rules.md এ "Design নিয়ম" অংশ (DESIGN.md আগে পড়া, নতুন রঙ/font/component নয়, §৩ এ নেই এমন daisyUI রঙ নয়, হেক্স শুধু app.css এ, class জোড়া নয়, build:css commit, /unslop আর /apple-design কখন, DESIGN.md জিতবে) | skill নেই
- 2026-12-12 | ধাপ ৮ | validate_article_text (≥20 বাংলা অক্ষরযুক্ত শব্দ, ≤20,000 অক্ষর, settings থেকে) + ArticleForm, home view (guest এর লেখা session এ ৩০ মিনিট, login/register এর পর একবার নিজে classify, ব্যর্থ হলে লেখা থাকে), save_prediction (transaction, log এ লেখা নয়), prediction_detail (অন্যের 404), PRG, ৩৮টা নতুন test (মোট ১৪৬) | grill-me
- 2026-12-12 | ধাপ ৯ | history (শুধু নিজের, নতুন আগে, ২০ করে page, ?category= ৭টার একটা নইলে উপেক্ষা, query সংখ্যা স্থির ৬), নিজের prediction মোছা (শুধু POST + CSRF, অন্যের 404), drawer History এ {% url 'history' %}, ১৮টা নতুন test (মোট ১৬৪) | skill নেই
- 2026-12-12 | ধাপ ১০ | Home (hero, বাংলা placeholder, শব্দ গোনা server এর মতো, desktop এ Enter/phone এ Ctrl+Enter, IME এ নয়, দুবার submit নয়, bfcache), ফলাফল newspaper পাতা (headline = নিজের লেখার প্রথম বাক্য, Other sections, সতর্কতা), flip (CSS 3D, inert + aria-pressed, reduced motion এ fade, JS ছাড়া দুই পিঠ নিচে নিচে), সংখ্যা ml_artifacts থেকে template tag এ, scripts/ui_check.mjs (chromium + firefox, failures 0), ২৬টা নতুন test (মোট ১৯০) | grill-me, unslop, apple-design
