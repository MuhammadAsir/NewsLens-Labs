# DESIGN.md — Bangla NewsLens design system

**এখানে যা নেই ধরে নেওয়া যাবে না, প্রশ্ন করতে হবে।**

নিচের §২–§৬ `docs/DESIGN_SPEC.md` থেকে হুবহু নেওয়া (ধাপ ৬ এ, info-content সহ)। কিছু বদলাতে হলে আগে এই ফাইল বদলাও, তারপর কোড।

---
## ২. একমাত্র নাম-তালিকা (canonical names)
Backend আর design দুটোতেই এই নাম ব্যবহার হবে। নতুন সমার্থক নাম বানানো নিষেধ।

| বিষয় | নাম |
|---|---|
| Classify service | `predictor.services.classify(text, model="lstm")` |
| Predictor ফেরত | `get_predictor()` |
| Validator | `predictor.validators.validate_article_text(text)` |
| Form | `predictor.forms.ArticleForm` (field: `text`) |
| URL name: Home | `home` (/) |
| URL name: Result | `prediction_detail` (/predict/<int:pk>/) |
| URL name: History | `history` (/predict/history/) |
| URL name: Delete | `prediction_delete` (/predict/<int:pk>/delete/, শুধু POST) |
| URL name: Batch | `batch` (/predict/batch/), `batch_detail` (/predict/batch/<int:pk>/), `batch_download` (/predict/batch/<int:pk>/download/) |
| Batch form | `predictor.forms.BatchUploadForm` (field: `file`) |
| Batch চালানো | `predictor.batch.run_batch(user, filename, texts)` |
| Template: Batch | `templates/predictor/batch.html`, `templates/predictor/batch_detail.html` |
| Session key | `pending_article` (আর `pending_article_at`, `pending_article_tried`) |
| Template: layout | `templates/base.html`, `templates/partials/drawer.html` |
| Template: newspaper | `templates/partials/newspaper.html` |
| CSS source | `frontend/src/app.css` |
| CSS output (commit থাকবে) | `static/css/app.built.css` |
| URL name: Data Story | `story` (/story/) |
| Data Story ডেটা | `analysis.story` (প্রতি chart এ একটা function), ত্রুটি `analysis.story.DataSourceError` |
| Data Story API | `/api/story/<chart>/`, URL name `story_api_<chart>` (`<chart>` এ `-` এর বদলে `_`) |
| Data Story লেখা | `analysis/story_text/<chart>.md`, কমান্ড `story_text_status` |
| Template: Data Story | `templates/analysis/story.html` |
| JS | `static/js/drawer.js`, `home.js`, `flip.js`, `plotly_theme.js`, `story.js` |
| URL name: Model Card | `model_card` (/model-card/) |
| URL name: Fresh-data | `fresh` (/predict/fresh/, analyst বা superuser) |
| Model Card আর Fresh ডেটা | `analysis.model_card` (ত্রুটি `analysis.story.DataSourceError`) |
| Template: Model Card, Fresh | `templates/analysis/model_card.html`, `templates/analysis/fresh.html` |
| Design doc | `docs/DESIGN.md` |

**বাদ গেছে:** আলাদা `tokens.css` (নিচে "Token এর একমাত্র উৎস" দেখো), `predict_text()`, `ValidatedArticleForm`।

## ৩. Token এর একমাত্র উৎস
- সব রঙ, radius, font আর মাপ থাকবে **শুধু `frontend/src/app.css` এ**: daisyUI theme block + একই file এর `:root` এ বাড়তি custom property। আর কোনো file এ হেক্স রঙ নয়।
- Plotly রঙ নেবে চলার সময় `getComputedStyle(document.documentElement).getPropertyValue("--cat-business")` ইত্যাদি থেকে (`plotly_theme.js` এ হেক্স নেই)।
- Template এ Tailwind class শুধু daisyUI/Tailwind এর নির্দিষ্ট নাম। Python বা JS এ class নাম জোড়া লাগিয়ে বানানো নিষেধ (যেমন `"bg-" + category`), কারণ Tailwind তা খুঁজে পাবে না। Category রঙ দিতে `style="--c: var(--cat-sports)"` বা `data-cat="sports"` আর app.css এ `[data-cat="sports"] { ... }`।

### Font
> ⚠ UI refresh (ডিসেম্বর ২০২৬) এ বাতিল: নিচের "UI refresh" অংশের U.২ দেখো।

Google Fonts (preconnect, display=swap): Source Serif 4 (600, 700), Noto Serif Bengali (600, 700), Inter (400, 500, 600), Noto Sans Bengali (400, 500, 600)।
`--font-heading: "Source Serif 4", "Noto Serif Bengali", Georgia, serif;`
`--font-body: "Inter", "Noto Sans Bengali", system-ui, sans-serif;`
মাপ: body 1rem, small 0.875rem, h1 2rem (Home hero 3rem), h2 1.5rem, h3 1.25rem; body line-height 1.7, heading 1.3। অনুচ্ছেদ max 70ch (newspaper column ছাড়া)। বাংলায় letter-spacing বদলাবে না। সংখ্যা `tabular-nums`। ঝুঁকি: Google Fonts না পেলে system font এ ফিরবে (demo তে ইন্টারনেট দরকার)।

### রঙ (daisyUI theme নাম `newslens`, শুধু light)
> ⚠ UI refresh (ডিসেম্বর ২০২৬) এ বাতিল: রং, radius আর contrast এর জন্য U.১, U.৩, U.৪, U.৯ দেখো।

| daisyUI variable | মান | কাজ |
|---|---|---|
| `--color-base-100` | #FFFFFF | card, table, form (surface) |
| `--color-base-200` | #F7F4EE | page পটভূমি (paper) |
| `--color-base-300` | #E3DED3 | border |
| `--color-base-content` | #1B1F2A | মূল লেখা (ink) |
| `--color-primary` / `-content` | #1E2A44 / #FFFFFF | প্রধান বোতাম |
| `--color-info` / `-content` | #2446A8 / #FFFFFF | link আর focus ring (`-content` ধাপ ৫ এ যোগ) |
| `--color-success` | #2E7D32 (content #FFFFFF) | |
| `--color-warning` / `-content` | #FFF4D6 / #7A4B00 | |
| `--color-error` | #B42318 (content #FFFFFF) | |
| `--color-neutral` | #1B1F2A (content #FFFFFF) | |
| `--radius-box` | 1rem (16px) | card |
| `--radius-field` | 0.75rem (12px) | বোতাম, input |
| `--radius-selector` | 0.75rem | |
| `--border` | 1px, `--depth` 0, `--noise` 0 | |

বাড়তি `:root` property (daisyUI তে নেই): `--muted: #5E6573`, `--drawer-hover: #F1EDE4`, `--highlight: #F2D45C` (শুধু drawer active এর বাঁ ৩px দাগ), `--glow: #F8E6D3` (শুধু Home hero র পেছনের একটা radial glow), `--pill-bg: #EFEBE2`।
Category: `--cat-business: #0072B2`, `--cat-technology: #2A86BD`, `--cat-crime: #C4510A`, `--cat-entertainment: #8E5BA8`, `--cat-international: #5C6B73`, `--cat-sports: #00875F`, `--cat-lifestyle: #B87500`। Category সবসময় নামসহ (বিন্দু + নাম), রঙ একা কিছু বোঝাবে না।

**Contrast (আমি Python দিয়ে মেপেছি):** ink/paper 14.99, muted/paper 5.34, muted/surface 5.86, muted/drawer-hover 5.01, muted/pill-bg 4.92, muted/glow 4.81, সাদা/primary 14.29, link/paper 7.60, error/surface 6.57, success/surface 5.13, warning লেখা/পটভূমি 6.76। সব লেখা ≥ 4.5। Category রঙ সাদার উপর 3.76 (Lifestyle, সবচেয়ে কম) থেকে 5.52, শুধু বিন্দু ও bar এর জন্য (≥ 3), লেখা সবসময় ink।
Muted লেখা glow বা pill-bg এর উপর ৪.৫ এর খুব কাছাকাছি (4.81, 4.92), তাই ওখানে ১৪px এর নিচে নয়।

---

## ৪. Frontend toolchain (ধাপ ৫ এ যাচাই, ধাপ ৬ এ ব্যবহার)

যাচাই করা নিয়ম (daisyUI আর Tailwind docs থেকে):
- `app.css` এর শুরু: `@import "tailwindcss"; @plugin "daisyui";` এর পর `@plugin "daisyui/theme" { name: "newslens"; default: true; color-scheme: light; --color-base-100: ...; ... }` (variable তালিকা: colors, `--radius-selector/field/box`, `--size-selector/field`, `--border`, `--depth`, `--noise`)।
- Tailwind v4 এ default এ cwd থেকে file স্ক্যান হয়, `.gitignore` এর file বাদ। আমাদের CSS `frontend/` থেকে build হয়, তাই template খুঁজে পেতে স্পষ্ট লিখতে হবে (stylesheet থেকে আপেক্ষিক পথ):
  `@source "../../templates";`
  `@source "../../static/js";`
- Template কোনো app এর ভেতরে (`accounts/templates/...`) রাখা নিষেধ, সব `templates/` এ (settings এ `DIRS`)।
- `static/css/app.built.css` `.gitignore` এ থাকবে না (commit হবে)। `staticfiles/` থাকবে।
- Build: `npm ci` তারপর `npm run build:css` (`tailwindcss -i ./src/app.css -o ../static/css/app.built.css --minify`)। `package.json` এ সঠিক version (^ বা ~ ছাড়া), `package-lock.json` commit, `.nvmrc` এ Node major, `engines` ক্ষেত্র।
- Version (আমি ১০ ডিসেম্বর ২০২৬ এ npm registry তে দেখেছি): tailwindcss 4.3.5, @tailwindcss/cli 4.3.5, daisyui 5.8.3। install এর সময় `npm view` দিয়ে আবার দেখো, যা পাও সেটাই সঠিক ভাবে pin করো আর আমাকে জানাও।
- Reproducible check: `scripts/check_css.sh` (rebuild করে `git diff --exit-code static/css/app.built.css`)।
- যাচাই করা হয়নি (ধাপ ৫ এ পরীক্ষা করো): (ক) theme variable এ হেক্স রঙ daisyUI ঠিকমতো নেয় কিনা (না নিলে oklch এ বদলাও, আমাকে বলো); (খ) default `@plugin "daisyui"` এর ভেতরের built-in dark theme আমাদের `data-theme="newslens"` এর উপর প্রভাব ফেলে কিনা। `<html data-theme="newslens">` সরাসরি বসাবে, আর browser এর dark mode চালু করে পরীক্ষা করবে।
- Icon: Bootstrap Icons CSS (jsDelivr CDN, version pin)। Plotly: `plotly.js-dist-min` (CDN, version pin)। ঝুঁকি: demo তে ইন্টারনেট লাগে।

## ৫. Left drawer এর কাঠামো (daisyUI docs এর যাচাই করা রূপ)
> ⚠ UI refresh (ডিসেম্বর ২০২৬) এ বাতিল: চেহারা, group, মাপ আর active এর দাগ (U.৪, U.৫, U.৮)। কাঠামো, rail, কীবোর্ড আর aria-current থাকে।

- `<div class="drawer lg:drawer-open">`, ভেতরে `<input id="app-drawer" type="checkbox" class="drawer-toggle" />`, `drawer-content`, আর `drawer-side` (ভেতরে `<label for="app-drawer" aria-label="close sidebar" class="drawer-overlay">` আর `menu`)।
- ছোট screen এ (lg এর নিচে) hamburger `<label for="app-drawer" class="btn btn-square btn-ghost drawer-button lg:hidden" aria-label="open sidebar">`।
- Icon-rail (collapse) সংস্করণ docs এ আছে: `is-drawer-close:` আর `is-drawer-open:` variant, `is-drawer-close:w-14`/`is-drawer-open:w-64` (আমরা 72px আর 264px চাই, নিজস্ব মান বসাও), `is-drawer-close:hidden` দিয়ে লেখা লুকানো, `is-drawer-close:tooltip` দিয়ে tooltip। এটা ব্যবহার করবে। অবস্থা `localStorage` এ (try/catch, না চললে খোলা), `static/js/drawer.js` ৩০ লাইনের মধ্যে।
- **Esc দিয়ে বন্ধ:** daisyUI এর checkbox drawer নিজে Esc এ বন্ধ হয় না, তাই `drawer.js` এ `keydown` শুনে Esc এ (ছোট screen এ খোলা থাকলে) checkbox বন্ধ করো, ফোকাস hamburger এ ফেরাও।
- Active item `request.resolver_match.url_name` দিয়ে (JS নয়), `aria-current="page"`, বাঁ ৩px `--highlight` দাগ, পটভূমি `--drawer-hover`, weight 600। Item এর উচ্চতা ≥ 44px।
- Drawer পটভূমি সাদা, ডানে 1px border; উপরে "NewsLens" (heading font) আর "বাংলা সংবাদ শ্রেণিবিন্যাস" (`--muted`); logo ছবি নেই।
- গ্রুপ: **Explore** (Home `/`, Data Story `/story/`, Model Card `/model-card/`); **Predict** (login করা: Batch CSV `/predict/batch/`, History `/predict/history/`); **Analyst** (analyst বা superuser: Fresh-data `/predict/fresh/`)।
- নিচে: guest এ "Log in" (সাদা) আর "Create account" (primary); login করা থাকলে নাম + role, "Admin" (শুধু `is_staff`), "Logout" (POST form বোতাম, CSRF সহ)।
- Icon (Bootstrap Icons): Home bi-house, Data Story bi-bar-chart-line, Model Card bi-card-checklist, Batch CSV bi-filetype-csv, History bi-clock-history, Fresh bi-clipboard-check, Admin bi-gear, Logout bi-box-arrow-right।
- `<nav aria-label="Main">`, Tab দিয়ে সব item, focus ring (2px, offset 2px, `--color-info`)।

## ৬. Component নিয়ম (সব page একই)
> ⚠ UI refresh (ডিসেম্বর ২০২৬) এ বাতিল: card এর ছায়া/radius, table header, gradient এর নিয়ম (U.৫, U.৮)।

- Page title: h1 (heading font), নিচে ঐচ্ছিক এক লাইন `--muted`।
- Card: base-100, 1px border, `--radius-box`, ছায়া `0 1px 2px rgba(27,31,42,.06), 0 4px 12px rgba(27,31,42,.04)`, padding 24px।
- বোতাম: primary (সাদা লেখা), দ্বিতীয় (সাদা, border), বিপজ্জনক (error)। উচ্চতা ≥ 44px।
- Form: label সবসময় (দৃশ্যমান, বা `sr-only` যেখানে ডিজাইনে লুকানো), input ≥ 44px, error message field এর নিচে `aria-describedby` দিয়ে যুক্ত আর `aria-invalid="true"`, ⚠ icon + লেখা।
- Django messages: icon + লেখা + বাঁ ৪px দাগ, `role="status"` (error এ `role="alert"`)।
- Table: header base-200, সংখ্যা ডানে, `tabular-nums`; ছোট screen এ আড়াআড়ি scroll wrapper।
- Probability bar: ট্র্যাক base-300, ভরা অংশ category রঙ, পাশে সংখ্যা (daisyUI `progress` ব্যবহার করলে `value`/`max` ও `aria-label` দাও)।
- Empty state: একটা বাক্য আর একটা বোতাম।
- Gradient: শুধু Home hero তে `--glow`। Glassmorphism নেই। Animation শুধু ধাপ ১০ এর দুটো।

---

## ধাপ ১০: Home, Result, Flip (`docs/DESIGN_SPEC.md` §১০ থেকে হুবহু)
> ⚠ UI refresh (ডিসেম্বর ২০২৬) এ বাতিল: Hero এর `--glow` আর 3rem, newspaper এর serif চেহারা (U.৮)। আচরণ (Enter, flip, inert) থাকে।


### Home (/ , template: templates/predictor/home.html)
- Hero: h1 "Paste a Bangla article. See which page it belongs on." (text-wrap: balance), বর্ণনা এক লাইন, পেছনে শুধু --glow।
- বড় box (card, radius 20px): ArticleForm এর text textarea (min-height 150px, label দৃশ্যমান না হলে sr-only, placeholder "এখানে একটি পুরো বাংলা সংবাদ paste করুন…"), ছোট লেখা "Bangla only · at least 20 words · the model reads the first 300 words" আর শব্দ গণনা (static/js/home.js, ২০ লাইন; গণনা শুধু আনুমানিক, সার্ভারের যাচাই-ই চূড়ান্ত), ডানে গোল submit বোতাম (aria-label "Classify")।
- Submit: Tamij এর সিদ্ধান্ত অনুযায়ী Enter = submit, Shift+Enter = নতুন লাইন; গোল বোতাম আর Ctrl/Cmd+Enter ও কাজ করবে। (ঝুঁকি: লম্বা লেখা টাইপ করার সময় অনিচ্ছায় submit হতে পারে। paste এ হয় না। ২০ শব্দের কম হলে শুধু error দেখায়, তাই ক্ষতি নেই। Tamij চাইলে এটা "শুধু Ctrl/Cmd+Enter" এ বদলাতে পারে, তখন DESIGN.md আগে বদলাও।)
- Error: box লাল border, নিচে ⚠ + বাংলা বার্তা (aria-describedby, aria-invalid), লেখা মুছবে না।
- Box এর নিচে pill toggle "Article | CSV batch" (daisyUI tabs; CSV batch → /predict/batch/, guest এ login) আর এক লাইনের pill note: guest এ "You can type without an account. Pressing Enter asks you to log in, and your text is kept." (বাক্যটি শুধু ধাপ ৮ এ session সংরক্ষণ কাজ করলে রাখো), login করা থাকলে "Predictions you make are saved to your History."
- সার্ভারে error "প্রক্রিয়া ব্যর্থ" (PredictionError) হলে লেখা বক্সে থাকে আর বার্তা "এখন ফল দেওয়া যাচ্ছে না, আবার চেষ্টা করুন।"

### Result (/predict/<id>/, templates/predictor/prediction_detail.html, partial: templates/partials/newspaper.html)
- উপরে ছোট এক-লাইন সারাংশ (কেটে) আর "Another article" বোতাম।
- Masthead: উপরে 3px double দাগ, মাঝে "NewsLens" (heading font), নিচে এক লাইনে বাঁয়ে তারিখ (prediction এর created_at, ইংরেজি, উদাহরণ Thursday, 10 December 2026), মাঝে "The page for your article", ডানে model নাম (ModelVersion.name যেমন আছে, লম্বা হলে কাটা + title attribute; নাম নিজে বানাবে না)।
- Lead: category label (বিন্দু + নাম, বড় হাতের, নিচে ওই রঙের 3px দাগ), "NN% sure", শিরোনাম = user এর লেখার প্রথম বাক্য (view/template tag এ গণনা: প্রথম "।", "?", "!" বা নতুন লাইন পর্যন্ত, সর্বোচ্চ 160 অক্ষর; নিজে শিরোনাম বানাবে না; নিচে ছোট লেখা "The headline is the first sentence of your own text. NewsLens does not write headlines."), তারপর পুরো লেখা দুই column এ (Tailwind columns-2, ছোট screen এ 1, column rule 1px base-300, 16px, line-height 1.95)।
- Aside "Other sections": বাকি ৬ category, প্রতিটায় বিন্দু + নাম + %, ছোট bar, "No article in this section"। Probability সার্ভার থেকে (prediction.probabilities), JS এ গণনা নয়।
- Warnings: prediction.warnings যেমন আছে (--warning), নিজে নতুন সীমা বা বার্তা নয়।
- "Flip the page" বোতাম (ধাপ নিচে)।
- আসার animation: opacity + 8px নিচ থেকে, 250ms, prefers-reduced-motion এ বন্ধ।
- ব্যবহারকারীর লেখা শুধু autoescape এ ({{ }}), |safe নয়।

### Flip (static/js/flip.js, ৩০ লাইনের মধ্যে)
- দুই পিঠ একই grid cell (grid-area: 1/1) যাতে উচ্চতা বড়টার সমান হয়। CSS 3D rotateY(180deg), backface-visibility: hidden, 500ms, বোতাম চাপলে .is-flipped টগল (hover এ নয়), বোতামে aria-pressed, লুকানো পিঠে inert + aria-hidden, ফোকাস নতুন পিঠের heading এ যায়।
- prefers-reduced-motion: ঘোরা নেই, শুধু fade। JS বন্ধ থাকলে দুই পিঠ উপর-নিচে দেখাবে (progressive fallback)।
- উল্টো পিঠ "Behind the page": (১) "What NN% means" (মডেলের নিজের score, নিশ্চয়তা নয়; fresh news এ ভুল prediction এও উচ্চ confidence পেয়েছে, সংখ্যা MODEL_CARD বা metrics থেকে, hardcode নয়); (২) "What the model read": word_count, ৩০০ এর বেশি হলে কত বাদ (সংখ্যা prediction.word_count থেকে, 300 settings থেকে/ model_config.max_len); (৩) "The model": ModelVersion এর নাম, test accuracy, fresh accuracy (DB থেকে); (৪) "Be careful when": লেখা ছোট, মিশ্র বিষয়, নতুন খবর; Model Card এর link; "Flip back" বোতাম।
- "কেন এই category" ব্যাখ্যা বা top words বানাবে না।
- Safari এ বাংলা লেখা 3D transform এ ঝাপসা হয় কিনা: Chrome আর Firefox এ screenshot দিয়ে দেখো; Safari না থাকলে স্পষ্ট লিখে দাও "Safari যাচাই হয়নি"।

### ধাপ ১০ এর সিদ্ধান্ত (grill, ২০২৬-১২-১২; উপরের লেখার সঙ্গে অমিল হলে এগুলো জিতবে)
- বার্তা English (ধাপ ৮ এর সিদ্ধান্ত); শুধু placeholder বাংলায়, `lang="bn"`।
- Enter: desktop এ Enter = submit, Shift+Enter = নতুন লাইন; touch যন্ত্রে (`pointer: coarse`) Enter = নতুন লাইন, submit গোল বোতাম বা Ctrl/Cmd+Enter। IME লেখার মাঝে (`isComposing`) Enter কখনো submit নয়।
- Submit এর পর বোতাম বন্ধ আর "Classifying…" (দুবার submit নয়); `pageshow` এ আবার চালু (Back/bfcache)।
- গোল submit বোতামের icon: `bi-arrow-right`।
- শব্দ গণনা (home.js): যে টুকরোয় অন্তত একটা বাংলা letter আছে (সংখ্যা নয়), দেখায় "N Bangla words", `aria-live` নয়।
- "CSV batch" tab: সরাসরি `/predict/batch/` (ধাপ ১১ এ `{% url 'batch' %}`), guest এ `login?next=/predict/batch/`।
- Hero এর বর্ণনা: "NewsLens reads up to {max_len} Bangla words and picks one of {category সংখ্যা} news sections." (সংখ্যা template tag থেকে)।
- Result এর উপরের এক-লাইন সারাংশ: লেখার প্রথম ~80 অক্ষর + "Another article"।
- শিরোনাম: প্রথম "।", "?", "!" (চিহ্নসহ) বা নতুন লাইনের আগে; 160 অক্ষরে না থামলে শেষ ফাঁকে কেটে "…"। মূল লেখা পুরোটা (প্রথম বাক্যসহ)।
- Layout: lg এ বাঁয়ে lead + লেখা (২/৩), ডানে "Other sections" (১/৩); lg এর নিচে aside নিচে; লেখা md থেকে columns-2।
- Warnings lead এর নিচে; "Delete this prediction" (`btn-error`) newspaper এর নিচে; probability table এর জায়গায় aside।
- "What NN% means": "On {n} fresh articles the model was wrong {k} times; its most confident wrong answer had {m}% confidence." (`fresh_predictions.csv` থেকে চলার সময়; ফাইল না থাকলে বাক্য লুকানো)।
- "What the model read": `max_len` আসে `model_config.json` থেকে; বাদ = word_count − max_len (০ এর বেশি হলে)।
- "The model": test আর fresh accuracy % এ এক দশমিক; fresh খবরের সংখ্যা `fresh_metrics.json` এর `n_articles` থেকে (না পেলে শুধু সংখ্যা লুকানো)।
- Model Card link সরাসরি `/model-card/` (ধাপ ১৪ এ `{% url 'model_card' %}`)।
- JS ছাড়া: flip বোতাম `hidden`, দুই পিঠ উপর-নিচে।
- আসার animation শুধু Result এর newspaper এ; reduced-motion এ বন্ধ, flip শুধু fade।
- Category label বড় হাতের: `text-transform: uppercase`, বাড়তি letter-spacing নয়।
- UI যাচাই: `scripts/ui_check.mjs` (Playwright, package.json এ নয়)।
- Guest নোট (unslop, ২০২৬-১২-১২): "You can type without an account. Pressing Classify asks you to log in, and your text is kept." (phone এ Enter নতুন লাইন, তাই "Enter" নয়)।
- Flip এর পর পেছনের পাতা সামনের সমান লম্বা (একই কাগজ); লুকানো পিঠ 500ms পরে `visibility: hidden` (Firefox এ উল্টো লেখা দেখা যেত)। লম্বা শব্দ: `.article-columns` আর `.headline` এ `overflow-wrap: anywhere`।

---

## ধাপ ১১: Batch CSV (grill, ২০২৬-১২-১৫)

শুধু login করা ব্যবহারকারী। সব বার্তা English (ধাপ ৮ এর সিদ্ধান্ত)। কাজ request এর ভেতরেই চলে, background job নয়।

### সীমা আর যাচাই (এই ক্রমে; কোনোটা ব্যর্থ হলে কিছু তৈরি হয় না, form আবার দেখায়, status 200)
- সীমা settings এ: `BATCH_MAX_BYTES` (2 MB), `BATCH_MAX_ROWS` (200)।
- আকার `file.size` দিয়ে, পড়ার আগে; তারপর `read(BATCH_MAX_BYTES + 1)` দিয়ে আবার।
- এক্সটেনশন `.csv` (ছোট হাতে বদলে দেখা)। Content-type দিয়ে কিছু ঠিক হয় না, শুধু `<input accept=".csv">`।
- নাম: basename, নিয়ন্ত্রণ অক্ষর বাদ, ≤ 255; বাদ দেওয়ার পর খালি বা শুধু `.csv` হলে প্রত্যাখ্যান।
- `utf-8-sig` এ decode, NUL বাইট নয়, কমা দিয়ে ভাগ।
- Header trim করে ছোট হাতে: ঠিক একটা `text` কলাম (দুটো হলে প্রত্যাখ্যান); বাকি কলাম উপেক্ষা।
- ডেটা সারি ০ টা হলে খালি, `BATCH_MAX_ROWS` এর বেশি হলে পুরো ফাইল প্রত্যাখ্যান (আংশিক নয়)। পুরো ফাঁকা লাইন গোনা হয় না।
- ফাইল ঠিক হলে model প্রস্তুত কিনা (`get_active_model_version("lstm")` আর `get_predictor()`); না হলে Home এর মতো `MODEL_ERROR`, status 503, কোনো job নয়।

### চালানো (`predictor.batch.run_batch`)
- BatchJob (running, total_rows) → প্রতি সারি `validate_article_text` তারপর `classify(text, model="lstm")`।
- `ValidationError`, `InvalidArticle`, `PredictionError` = শুধু ওই সারির error (বার্তা যেমন আছে), বাকি সারি চলে।
- অন্য যেকোনো ব্যতিক্রম = job `failed`, `error_message` ছোট আর নিরাপদ, `logger.exception` লেখা ছাড়া। এ পর্যন্ত সংরক্ষিত ফল থাকে।
- BatchResult ৫০ টা করে `bulk_create`। `row_number` = ডেটা সারির ক্রম, ১ থেকে।
- `text_preview`: trim, ফাঁকা অক্ষর (নতুন লাইন সহ) এক space এ, ≤ 120 অক্ষর, কাটা হলে শেষে "…"।
- try/finally: job কখনো running এ থেকে যায় না।
- Prediction (History) এ batch এর ফল যায় না; BatchJob model version রাখে না।

### পাতা
- `/predict/batch/`: h1 "Batch CSV", নিচে এক লাইন `--muted`। Card এ form (`.form-fields`, `templates/partials/form_fields.html`): সাধারণ `<input type="file" accept=".csv">`, daisyUI `file-input` নয়; help text এক লাইন "CSV · UTF-8 · a text column · up to N rows · up to N MB" (সংখ্যা settings থেকে); primary বোতাম "Classify file"। নিচে "Recent jobs" table (নিজের শেষ ১০ টা: ফাইল, তারিখ, status, সারি, error, link); না থাকলে Empty state এর বাক্য।
- সফল POST এর পর redirect `batch_detail` এ (POST-redirect-GET)।
- `/predict/batch/<id>/`: h1 = ফাইলের নাম, status `badge` (done = `badge-success`, failed = `badge-error`, running = `badge-warning`), এক লাইন সারাংশ (মোট, ঠিক, error), failed এ `error_message` `alert-error` এ। ফল table: Row, Text (`lang="bn"`), Category (`.cat-dot` সহ), Confidence (% ডানে), Error; ৫০ টা করে পাতা, History এর মতো Previous/Next। "Download CSV" বোতাম (দ্বিতীয় ধরনের)।
- অন্যের job (detail বা download) = 404।

### ডাউনলোড
- `text/csv`, `utf-8-sig` (Excel এ বাংলা), নাম স্থির `batch-<id>-results.csv` (ব্যবহারকারীর ফাইলের নাম header এ নয়), `Content-Disposition: attachment`।
- কলাম: row_number, text_preview, category, confidence (০–১, DB তে যেমন), error। `csv.writer` দিয়ে লেখা।
- CSV injection: যে সেলের প্রথম অক্ষর `=` `+` `-` `@` tab বা CR, তার আগে `'`। সব সেলে।
- failed job এর আংশিক ফলও ডাউনলোড হয়।

### লিংক
- Drawer আর Home এর "CSV batch" tab দুটোই `{% url 'batch' %}` (guest এ `login?next=` এর পরেও)।

---

## ধাপ ১২–১৩: Data Story (grill, ২০২৬-১২-১৫)

### ডেটা
- উৎস শুধু এই ফাইলগুলো:
  - `ml_artifacts/data_story/split_counts.csv`, `category_counts.csv`, `article_lengths.csv`, `top_words_by_category.csv`।
  - `ml_artifacts/metrics/confusion_matrix.csv`, `classification_report.json`, `model_comparison.csv`, `fresh_metrics.json` (শুধু `n_articles`)।
  - `ml_artifacts/model/model_config.json` (শুধু `max_len`)।
- **নয়:** `error_examples.csv` (dataset এর খবরের লেখা), `fresh_predictions.csv`, `top_words_overall.csv`।
- `analysis/story.py` এ পড়া হয়: csv `encoding="utf-8-sig"` (BOM), json; `lru_cache`; কোনো DB table নয়।
- লোডের সময় যাচাই: কলামের নাম, আর category নাম `predictor.constants.CATEGORIES` এর সঙ্গে মেলে কিনা। না মিললে `DataSourceError`, API তে 503 (`api_errors.py` এর আকারে), log এ ফাইলের নাম। ব্যবহারকারী ফাইলের path দেখে না।
- % মান সার্ভারে এক দশমিকে গোল হয়; JS নিজে হিসাব করে না।
- LSTM আর LR এর সারি চেনা যায় নামের 'LSTM' আর 'Logistic' দিয়ে (seed_model_version এর মতো)।

### API (শুধু GET, `AllowAny`, সাদা ডেটা, রঙ নেই)
| `<chart>` | Query | অবৈধ হলে |
|---|---|---|
| `split-counts` | নেই | |
| `category-counts` | নেই | |
| `article-length-bins` | `bin` ∈ {25, 50, 100} (ডিফল্ট 50); `max` 500–3000 আর `bin` এর গুণিতক (ডিফল্ট 1500); `category` (ফাঁকা = সব); `split` (ফাঁকা = সব) | 400 |
| `top-words` | `category` বাধ্যতামূলক; `limit` 1–30 (ডিফল্ট 15) | 400 |
| `confusion-matrix` | নেই | |
| `category-scores` | নেই | |
| `model-comparison` | নেই | |

### পাতা `/story/` (সবার জন্য, এই ক্রমে)
১. **Dataset এর আকার:** split অনুযায়ী original আর cleaned। Table, chart হিসেবে গোনা নয়।
২. **Category ভারসাম্য:**
   - x অক্ষে split, প্রতিটা bar ১০০% পর্যন্ত, ভেতরে ৭ category র ভাগ category র রঙে।
   - y অক্ষ 0–100%। আসল সংখ্যা hover আর table এ।
৩. **Article এর দৈর্ঘ্য (interactive):**
   - `word_count` (model এর tokenizer এ গোনা) এর histogram।
   - Control: category, split, bin, max (1000/1500/2000/3000)।
   - `max_len` এ ড্যাশ দাগ, লেবেল "The model reads the first 300 words"।
   - "N% of these articles are longer than 300 words" সার্ভার থেকে।
   - `max` এর বেশি লম্বা article bar এ নয়: নিচে "N articles with 1,500 or more words are not shown", আর table এ আলাদা সারি।
   - রঙ: সব category হলে `--color-primary`, একটা হলে তার রঙ।
৪. **প্রধান শব্দ (interactive):**
   - Category select, ১৫টা শব্দ, আড়াআড়ি bar (বেশিটা ওপরে), category র রঙ, x অক্ষ 0 থেকে।
   - বর্ণনা: "Training articles only. Common words were removed."
৫. **Confusion matrix:**
   - প্রতিটা সারির % (আসল category র কত % কী হিসেবে predict হয়েছে)।
   - ঘরের রঙ `--color-base-100` থেকে `--color-primary`, sRGB তে linear।
   - প্রতিটা ঘরে % লেখা। লেখার রঙ ঘর অনুযায়ী: সাদা আর ink এর মধ্যে যার contrast বেশি। আসল সংখ্যা hover আর table এ।
৬. **Category অনুযায়ী precision/recall/F1:**
   - Dot plot: y অক্ষে category, তিন metric তিন চিহ্নে (বৃত্ত, বর্গ, হীরা), সব ink।
   - x অক্ষ নির্দিষ্ট 0.5 থেকে 1.0, অক্ষে লেখা "Score (axis starts at 0.5)"।
৭. **LSTM বনাম LR:**
   - Test আর fresh accuracy, grouped bar, y অক্ষ 0 থেকে।
   - LSTM আগে, `--color-primary`; LR `--muted` (সাদার বিপরীতে 5.86)।
   - Fresh এর পাশে n (`fresh_metrics.json` এর `n_articles`)।

### Chart এর নিয়ম
- **প্রতিটা অংশ একটা card:** h2, এক লাইনের বর্ণনা `--muted`, control (থাকলে), chart, `<details>` "Show the numbers" (সার্ভার-render করা table), তারপর টিমের ব্যাখ্যা।
- **উচ্চতা:** chart 360px। Heatmap আর আড়াআড়ি bar 480px। প্রস্থ card এর পুরোটা। সব chart 360px প্রস্থে পরীক্ষা হবে।
- **সরু পর্দায় heatmap (সিদ্ধান্ত ২০২৬-১২-১৫):** heatmap এর ন্যূনতম প্রস্থ 560px। তার চেয়ে সরু card এ heatmap একটা আড়াআড়ি scroll wrapper এ থাকে, table এর মতো (§৬)। Wrapper এ `tabindex="0"`, `role="region"` আর `aria-label`, যাতে keyboard দিয়েও scroll করা যায়। লেবেল বা সংখ্যা ছোট করা হয় না।
- **Legend:** chart এর উপরে, আড়াআড়ি (অক্ষের লেবেলের উপর পড়ে না)।
- **Plotly:** `displayModeBar: false`, `dragmode: false`, hover tooltip থাকে, `responsive: true`। রঙ আর font শুধু `plotly_theme.js` থেকে।
- **Accessibility:** chart এর `<div>` এ `role="img"` আর ছোট `aria-label`। JS বা Plotly ছাড়াও table কাজ করে।
- **Plotly CDN:** `plotly.js-dist-min@4.3.1` (jsDelivr)।
  - `integrity="sha384-2dY9TdhIWbG8s33TJPPNN2Yo8Bn2ix8Ju4MmH3wjMYGsISIpKhitUz5QB1NO15i4"` আর `crossorigin="anonymous"`। Hash ফাইল নামিয়ে openssl দিয়ে হিসাব করা।
  - শুধু `/story/` আর `/model-card/` এ load হয় (ধাপ ১৪)।
  - না এলে chart এর জায়গায় লেখা "The chart could not load. The numbers are below."।
- **Interactive (৩, ৪):**
  - control একটা `<form method="get">` এ।
  - JS থাকলে মান বদলালে API থেকে এনে chart আর table নতুন করে আঁকে, reload নয়; URL `history.replaceState` এ বদলায়।
  - JS ছাড়া "Apply" বোতাম, anchor `#article-lengths` / `#top-words`।
  - পাতার URL এর নাম (দুই form এ `category` থাকায় আলাদা): `lengths_bin`, `lengths_max`, `lengths_category`, `lengths_split`, `words_category`। প্রতিটা form অন্য form এর মান hidden input এ রাখে, যাতে একটা বদলালে অন্যটা না হারায়। API এর নাম বদলায় না।
  - পাতার URL এ অবৈধ মান থাকলে সেই chart ডিফল্টে ফেরে, সঙ্গে বার্তা "Unknown value, showing the default."। শুধু API 400 দেয়।
- **টিমের লেখা:**
  - ফাইল `analysis/story_text/<chart>.md`, Python-Markdown এ দেখানো।
  - Raw HTML বন্ধ: HTML লেখা সাধারণ লেখা হিসেবে আসে।
  - বাংলা আর English দুটোই চলে।
  - Placeholder "Explanation to be written by the team." `--muted` রঙে, ইটালিক নয়।
  - `python manage.py story_text_status` দেখায় কোন ফাইলে এখনো placeholder।
- **নিজের লেখা:** শুধু শিরোনাম, অক্ষের নাম, বর্ণনার লাইন আর ফাইল থেকে হিসাব করা সংখ্যা, English এ। কোনো ব্যাখ্যা বা মতামত নয়।

---

## ধাপ ১৪: Model Card আর Fresh-data (২০২৬-১২-২৩)

সব বার্তা English। সংখ্যা শুধু ফাইল বা `ModelVersion` থেকে; নিজের লেখা শুধু শিরোনাম, বর্ণনার লাইন আর ফাইল থেকে পড়া তথ্যের বাক্য, কোনো ব্যাখ্যা নয়। কোনো ফাইল না পেলে বা স্কিমা না মিললে শুধু সেই অংশের জায়গায় এক লাইনের বার্তা (`alert-warning`, icon + লেখা), পাতা 200 থাকে; log এ ফাইলের নাম, ব্যবহারকারী path দেখে না।

### ডেটা (`analysis.model_card`)
- `MODEL_CARD.md` (শুধু পড়া, প্রতি request এ, cache নয়), `fresh/fresh_predictions.csv` (`utf-8-sig`, লেখা ছাড়া), `metrics/confusion_matrix.csv` (`story.confusion_matrix()`), `metrics/model_comparison.csv` (`story.model_comparison()`), `metrics/fresh_metrics.json` (শুধু `n_articles`), `ModelVersion` (active LSTM)।
- **নয়:** `error_examples.csv` (খবরের লেখা), খবরের লেখা আছে এমন যেকোনো ফাইল।
- `fresh_predictions.csv` যাচাই: header ঠিক `true_label, source_url, publication_date, predicted_label, confidence, correct`; দুই label `CATEGORIES` এ; confidence 0–1; correct `True`/`False` আর label দুটো সমান কিনা তার সাথে মেলে; তারিখ `YYYY-MM-DD`; অন্তত একটা সারি। না মিললে `DataSourceError`।
- Link: `source_url` এর scheme `http` বা `https` আর host থাকলে তবেই `<a href>` (`rel="noopener noreferrer nofollow"`, `target="_blank"`); নইলে সাধারণ লেখা। Link এর লেখা URL নিজেই (`overflow-wrap: anywhere`)।
- `MODEL_CARD.md` Python-Markdown এ, ধাপ ১৩ এর মতো raw HTML বন্ধ (`team_text.markdown_to_html`), সঙ্গে `tables` আর `toc` (`baselevel: 2`, যাতে ফাইলের `#` পাতায় h2 হয়; লেখা বদলায় না; শিরোনামের id `card-` দিয়ে শুরু, যাতে পাতার নিজের `id="bias"` ইত্যাদির সাথে না মেলে)। `mark_safe` শুধু এই এক জায়গায়, মন্তব্যসহ।

### `/model-card/` (সবার জন্য, এই ক্রমে)
১. h1 "Model Card", নিচে এক লাইন `--muted`। **Scores** card: model এর নাম (`ModelVersion.name`), Test accuracy, Fresh accuracy (`ModelVersion` থেকে, % এ এক দশমিক), fresh এর পাশে "n = {n_articles}"। Active LSTM না থাকলে বার্তা।
২. **LSTM and Logistic Regression:** Data Story র chart ৭ হুবহু (partial `templates/analysis/model_comparison_chart.html`, `story.js` এর একই function; y অক্ষ 0 থেকে, fresh এর পাশে n)। এখানে numbers table খোলা (`<details open>`)। বর্ণনার লাইন "Test accuracy and accuracy on fresh articles (n = {n})"। নিচে ফাইল থেকে বাক্য: একই model দুটোতে এগিয়ে থাকলে "Higher on both: {name}."; নইলে "Higher on the test split: {name}. Higher on fresh articles: {name}." (সমান হলে "Both score {x}%")। Plotly + `plotly_theme.js` + `story.js` এই পাতাতেও load হয় (একই CDN আর SRI); `story.js` শুধু সেই chart আনে যার box পাতায় আছে।
৩. **MODEL_CARD.md** একটা card এ (`.model-card-text`), যেমন আছে তেমন।
৪. **Limits and failures** card:
   - h3 "Wrong answers on fresh articles": বাক্য "{k} of {n} fresh articles were classified wrongly."; table: True category, Model's answer, Confidence (ডানে, %), Date, Article (link)। Confidence বড় থেকে ছোট। খবরের লেখা নেই। (partial `templates/analysis/fresh_wrong_table.html`)
   - h3 "Technology and Lifestyle": "On the test split: Lifestyle → Technology {n}, the other way {m}." (confusion matrix, সারি = আসল) আর link "See the confusion matrix" → `{% url 'story' %}#confusion-matrix`। নতুন chart নয়।
৫. **Bias**, **Misuse**: `MODEL_CARD.md` এর কোনো শিরোনামে শব্দটা (ছোট-বড় হাত নির্বিশেষে) না থাকলে আলাদা card এ h2 আর placeholder "To be written by the team" (`.story-placeholder`, `--muted`)। ফাইলে এলে placeholder নিজে থেকে চলে যায়।
৬. **Privacy** card: "Predictions save your text; you can delete them from History." (History = `{% url 'history' %}` link)।

### `/predict/fresh/` (analyst বা superuser; সাধারণ user 403, guest login এ)
- h1 "Fresh-data", নিচে এক লাইন `--muted` "The LSTM's answers on {n} fresh articles. Article text is not shown."।
- **Summary** card: দুটো সংখ্যা, প্রতিটায় label, সংখ্যা আর তুলনা: "Accuracy" {x}% (সারি থেকে গোনা: ঠিক ÷ মোট, এক দশমিক); "Wrong answers" {k}, নিচে `--muted` "of {n}" (unslop, ২০২৬-১২-২৩)।
- **Wrong answers** card: model card এর একই partial table।
- **All articles** card: সব সারি ফাইলের ক্রমে; কলাম True label, Predicted, Confidence, Correct (ঠিক হলে সাধারণ লেখা "Yes", ভুল হলে `badge-error` "No", যাতে চোখ ভুলগুলোতে যায়; unslop, ২০২৬-১২-২৩), Date, Source।
- ফাইলে সমস্যা হলে পাতায় `alert-error` "The fresh-data file is not available right now.", status 503 (Data Story র মতো)।

### নিজের বানানো
- `.model-card-text`: `.story-text` এর ফাঁক আর তালিকা, তার উপর h2 1.5rem, h3 1.25rem (heading font, margin-top 1.5rem), table §৬ এর মতো (header base-200, ঘরে 1px base-300 border, padding 0.5rem 0.75rem, `tabular-nums`, `display: block; overflow-x: auto` ছোট পর্দায়)।
- `.url-text`: `overflow-wrap: anywhere` (লম্বা URL)। Table এর ঘরে link এর কলাম `.url-cell`: `min-width: 16rem` (256px), যাতে link কয়েক অক্ষর পরপর না ভাঙে (সারি বড়জোর দুই-তিন লাইন); card এর চেয়ে চওড়া হলে table §৬ এর মতো আড়াআড়ি scroll হয়। Link এর কলাম সবসময় শেষে, যাতে scroll এ শুধু URL এর শেষ অংশ ঢাকে, তারিখ নয় (unslop, ২০২৬-১২-২৩)।

### লিংক
- Drawer এর Model Card আর Fresh-data: `{% url 'model_card' %}`, `{% url 'fresh' %}`। Result এর "Read the Model Card": `{% url 'model_card' %}`।

---

## daisyUI থেকে নেওয়া
- Theme ব্যবস্থা: `@plugin "daisyui/theme"` (`newslens`, শুধু light), `data-theme="newslens"`।
- Drawer: `drawer`, `lg:drawer-open`, `drawer-toggle`, `drawer-content`, `drawer-side`, `drawer-overlay`, `drawer-button`; icon-rail variant `is-drawer-close:` / `is-drawer-open:`।
- `menu`, `menu-title`, `tooltip` (rail এ নাম দেখাতে)।
- `btn` (`btn-primary`, `btn-error`, `btn-ghost`, `btn-square`), `card`, `card-body`, `card-title`।
- `alert` (`alert-success`, `alert-info`, `alert-warning`, `alert-error`), `badge`, `table`, `textarea`, `input`, `progress`, `tabs`।
- শুধু সেই রঙের component, যার variable §৩ এ আছে (secondary/accent নেই, তাই `*-secondary`, `*-accent` নয়)।

## নিজের বানানো (সব `frontend/src/app.css` এ)
- বাড়তি `:root` token: `--font-heading`, `--font-body`, `--muted`, `--drawer-hover`, `--highlight`, `--glow`, `--pill-bg`, `--cat-*`।
- Typography: body/heading font, মাপ, line-height, `tabular-nums`।
- Focus ring: `:focus-visible` এ 2px, offset 2px, `--color-info`।
- `.nav-link`: drawer item (উচ্চতা ≥ 44px, hover `--drawer-hover`); active (`aria-current="page"`) এ বাঁ ৩px `--highlight` দাগ, পটভূমি `--drawer-hover`, weight 600।
- `.font-heading`, `.text-muted`, `.card-shadow` (§৬ এর ছায়া), `.pill`, `.hero-glow`।
- `.btn` আর `.btn-square` এর ন্যূনতম মাপ 44px (touch লক্ষ্য)।
- `.message`: Django message এর বাঁ ৪px দাগ (`--color-base-content`)।
- Category: `[data-cat="..."]` দিয়ে `--c` ঠিক হয়, `.cat-dot` সেই রঙে বিন্দু।
- `.form-fields`: Django form এর input/label/error এর চেহারা (input ≥ 44px, error এ ⚠ আর `--color-error`)।
- `templates/partials/form_fields.html`: form এর field §৬ এর ক্রমে দেখায় (label কোলন ছাড়া, help, input, তার নিচে error); `aria-describedby` আর `aria-invalid` Django নিজে বসায়।
- `.menu-title` (drawer এর group নাম) `--muted` রঙে, কারণ daisyUI এর 40% ink সাদার উপর contrast ~2.5 দিত। `.link` `--color-info` রঙে (§৩: link)।
- Rail এর মাপ: খোলা 264px, বন্ধ 72px (`is-drawer-open:w-[264px]`, `is-drawer-close:w-[72px]`)।
- JS: `static/js/drawer.js` (collapse অবস্থা `localStorage` এ, Esc এ বন্ধ), `static/js/plotly_theme.js` (CSS variable থেকে রঙ)।
- Data Story: `.story-chart` (উচ্চতা 360px), `.story-chart-tall` (480px), `.story-chart-wide` (ন্যূনতম প্রস্থ 560px, heatmap), `.story-placeholder` (`--muted`), `.story-text` (টিমের Markdown: অনুচ্ছেদের ফাঁক, তালিকার বিন্দু, শিরোনামের মাপ body র মাপে)। `.story-controls`: chart এর control এর label আর `<select>`; select দেখতে `.form-fields` এর input এর মতো (উচ্চতা ≥ 44px, base-100, border base-300, `--radius-field`), daisyUI `select` নয়। `static/js/story.js` (API থেকে এনে আঁকা, control, heatmap এর লেখার রঙ)।

---

## UI refresh (ডিসেম্বর ২০২৬)

**মালিকের সিদ্ধান্ত (২০২৬-১২-২৭):** সাইটের চেহারা `ui_reference/data_story_mockup.png` (1536 × 1024 px, repo র বাইরে, commit হয় না) এর হুবহু অনুকরণ। পুরনো design (newspaper চেহারা, পুরনো রং, Source Serif / Inter font, সাদা drawer) এই অংশ দিয়ে বদলে যায়। পুরনো অংশ মোছা হয়নি; বিরোধী জায়গার মাথায় "⚠ UI refresh এ বাতিল" চিহ্ন আছে, আর নিচের "বাতিল হওয়া পুরনো নিয়ম" তালিকায় সব একসাথে। এই অংশ আর পুরনো অংশে অমিল হলে **এই অংশ জেতে**। Skill এর পরামর্শের সাথে বিরোধ হলে এই অংশ জেতে।

**মূল নিয়ম:** mockup হুবহু। **সংশোধন (মালিক, ২০২৬-১২-২৭):** ছবি যেভাবে আসলে দেখা যায় সেটাই মান। ছবির নিচের Palette/Typography লেখার মান আর ছবিতে দেখানো মান আলাদা হলে দেখানো মান (pixel) জেতে। U.১ এর প্যালেট তাই শুধু সেই রংগুলোর জন্য যেগুলো ছবি থেকে আলাদা করে মাপা হয়নি (theme এর `--color-*`)। নিজে কোনো রং, মাপ, font, ফাঁক, কোণ-বাঁকা বা ছায়া "ঠিক" করা নিষেধ। প্যালেটের রং প্যালেট থেকে (নিচে); প্যালেটের বাইরের রং ছবির pixel থেকে Pillow দিয়ে মাপা (কোন pixel তা প্রতিটার পাশে)। মাপ ছবির 1536px প্রস্থ ধরে 1:1 (ছবির 1px = 1536px পর্দায় CSS এর 1px)। ছবিতে app এর ফ্রেম x=10 আর y=3 থেকে শুরু, তাই নিচের "আপেক্ষিক" মাপ সেখান থেকে।

### U.১ প্যালেট (মালিকের দেওয়া, হুবহু)
| নাম | মান | daisyUI / token |
|---|---|---|
| Primary | #4F46E5 | `--color-primary` (content #FFFFFF; বোতাম), `--color-info` (link আর focus ring, content #FFFFFF)। সক্রিয় মেনু pill আর H1 এর শেষ শব্দ Primary নয়, ছবির মান (U.৩) |
| Secondary | #8B5CF6 | `--color-secondary` (content #FFFFFF) |
| Accent | #06B6D4 | `--color-accent` (content #0F172A) |
| Success | #10B981 | `--color-success` (content #FFFFFF, আগের মতো) |
| Warning | #F59E0B | `--color-warning` (content #0F172A) |
| Danger | #EF4444 | `--color-error` (content #FFFFFF, আগের মতো) |
| Neutral 900 | #0F172A | `--color-base-content`, `--color-neutral` (content #FFFFFF) |
| Neutral 600 | #64748B | `--muted` |
| Neutral 200 | #E5E7EB | `--color-base-300` (border) |
| Background | #F8FAFC | `--color-base-200` (পাতার পটভূমি) |
| (সাদা) | #FFFFFF | `--color-base-100` (card; ছবির card এর ভেতর #FDFDFE, (700–800, 380–395) এর median, সাদা ধরা) |

- `-content` রং প্রথমবার ঠিক হলো: Secondary আর Accent এখন theme এ আছে, কিন্তু কোনো component এখনো ব্যবহার করে না; ব্যবহারের আগে contrast দেখো (নিচে U.৯)। Warning এখন গাঢ় কমলা, তাই content Neutral 900 (আগে হালকা হলুদ পটভূমিতে বাদামি লেখা ছিল)।
- `--color-info` = Primary, কারণ mockup এ link ("View Details") আর সক্রিয় নীল সব Primary পরিবারের; আলাদা info রং প্যালেটে নেই।

### U.২ Font (self-host)
- Plus Jakarta Sans (400, 600), latin subset; Noto Sans Bengali (400, 600), bengali subset, **শুধু বাংলা অক্ষরের fallback** (Plus Jakarta Sans এ বাংলা অক্ষর নেই)।
- `font-family: "Plus Jakarta Sans", "Noto Sans Bengali", system-ui, sans-serif;` (`--font-body` আর `--font-heading` দুটোই এটা, যাতে পুরনো class ভাঙে না)।
- ফাইল `@fontsource/plus-jakarta-sans@6.0.1` আর `@fontsource/noto-sans-bengali@6.0.0` (npm, `frontend/package.json` এ exact pin) থেকে `static/fonts/` এ কপি করে commit: `plus-jakarta-sans-latin-{400,600,700}-normal.woff2` (700 শুধু H1 এর জন্য, সংশোধনে যোগ), `noto-sans-bengali-bengali-{400,600}-normal.woff2`, সঙ্গে দুটো OFL লাইসেন্স (`OFL-PlusJakartaSans.txt`, `OFL-NotoSansBengali.txt`)। বাংলা H1 এ 700 চাইলে browser কাছের 600 নেয় (বাংলার 700 ফাইল নেই)।
- `@font-face` `app.css` এ, `font-display: swap`, `unicode-range` fontsource এর CSS থেকে হুবহু (Bengali ফাইল শুধু বাংলা অক্ষরে নামে)। CDN নয়: ইন্টারনেট ছাড়াও demo তে একই চেহারা।
- মাপ: H1 **36px 700, line-height 48px (1.333)**; পাতার বর্ণনার লাইন (H1 এর ঠিক পরের অনুচ্ছেদ) **16px 400, line-height 32px (2), ওপরে margin 0**; H2 20px 600; body 14px 400 (line-height 1.7); caption 12px 400। h3 স্কেলে নেই, h3 = 20px 600। 640px এর নিচে H1 `clamp(26px, calc(6.5vw + 2px), 36px)` (360px এ 26px), কারণ ছবির তুলনা শুধু desktop এর; line-height একই অনুপাত।
- কীভাবে মাপা (Pillow, ছবি থেকে): "Explore Your" অংশ (x 277–494) font render করে মেলানো: 700 weight 36px এ প্রস্থ 217px (ছবিতে 217) আর কালির পরিমাণ 2302 (ছবিতে 2281); 600 এ 36px এ 2040, 800 এ 2549, তাই 700। E এর cap 27px (143–169)। বর্ণনা (x 276–851): 400 weight 16px এ প্রস্থ 575 (ছবিতে 576), কালি 1796 (ছবিতে 1709); 500 এ 2175। Line-height: font এর ascent 1.038 em, descent 0.222 em, cap 0.745 em; ছবিতে পাতার pill এর নিচ (y 131) থেকে H1 এর cap (143) 12px, H1 এর baseline (170) থেকে বর্ণনার cap (190) 20px। মাঝে বাড়তি margin শূন্য ধরলে একমাত্র সমাধান H1 48px আর বর্ণনা 32px।
- মালিকের লেখা স্কেল (H1 28px 600, বর্ণনা body 14px) আর মানা হয় না, U.৭ দেখো।
- Sidebar এর লেখা স্কেলের বাইরে, ছবি থেকে মাপা (Plus Jakarta Sans এর cap-height 0.745 em, Pillow দিয়ে font render করে মাপা; ছবির বড় হাতের অক্ষরের উচ্চতা ÷ 0.745): "NewsLens" 18px 600 ("N" 13px উঁচু); "Data Intelligence" 13px 400; মেনু 15px 400 ("H" 11px); নাম 14px 600; role 13px 400; avatar এর অক্ষর 18px 600 ("G" 14px উঁচু, (49–61, 805–818))। মেনুর লেখা সব 400, সক্রিয়টাও (ছবিতে আলাদা মোটা নয়)।

### U.৩ ছবি থেকে মাপা রং (প্যালেটের বাইরে)
প্রতিটা `app.css` এর `:root` এ token। স্থানাঙ্ক ছবির pixel (x, y); "median" মানে ওই আয়তক্ষেত্রের প্রতি channel এর median।

| Token | মান | কোথা থেকে |
|---|---|---|
| `--sidebar-top` | #0D1B3E | sidebar এর ওপর, median (15–225, 10–30) |
| `--sidebar-bottom` | #0E1C3F | sidebar এর নিচ, median (15–225, 832–840) |
| `--sidebar-wave-1` | #13235A | ওপরের তরঙ্গ ফিতা, ডান কিনারা (216–228, 428–584) এর নমুনা, যেমন (228, 452) |
| `--sidebar-wave-2` | #1B2B78 | নিচের তরঙ্গ ফিতা, সবচেয়ে উজ্জ্বল বাঁ কিনারা (12, 752) |
| `--sidebar-wave-2-end` | #152463 | নিচের ফিতার ডান দিক (84, 728) |
| `--sidebar-line` | #132145 | ব্যবহারকারী কার্ডের ওপরের দাগ (120, 773) |
| `--sidebar-text` | #F2F2F8 | মেনুর লেখা "Home" এর সবচেয়ে উজ্জ্বল ৮ pixel এর median |
| `--sidebar-strong` | #FFFFFF | "NewsLens", নাম, সক্রিয় item আর avatar এর অক্ষর: সবচেয়ে উজ্জ্বল ৮ pixel এর median, যেমন "NewsLens" (93–184, 46–58); hover এও এটা |
| `--sidebar-icon` | #D8E4FA | মেনুর icon (Home, 48–68 × 201–220) একইভাবে |
| `--sidebar-tagline` | #BCC4E1 | "Data Intelligence" (93–186, 71–82) |
| `--sidebar-role` | #A3ADCF | "User" (87–112, 817–826) |
| `--sidebar-logout` | #C6D2F2 | logout icon (189–206, 804–819) |
| `--nav-active` | #143690 | সক্রিয় মেনু pill, (190, 139–175) এর সমান রং (gradient নেই) |
| `--h1-accent` | #364CF8 | H1 এর শেষ শব্দ "Dataset" (x 503–648, y 136–182): গাঢ়তম ২৫% কালির pixel এর median (নিচে "লেখা আর icon এর নিয়ম"); অক্ষর ধরে #3148F6–#3F53F8, gradient নেই |
| `--page-pill-text` | #0C28CA | পাতার pill এর লেখা "Data Story" (306–382, 104–127), একই নিয়মে |
| `--avatar` | #6E5DF6 | avatar, median (45–60, 800–815) |
| `--logo-left-top` / `--logo-left-bottom` | #3A4DDE / #4144D9 | লোগোর বাঁ আকার, (45, 45) আর (42, 72) |
| `--logo-middle` | #3F58E7 | লোগোর মাঝের দণ্ড (58, 70) |
| `--logo-right-top` / `--logo-right-bottom` | #5B6EF6 / #4E61F3 | লোগোর ডান দণ্ড, (70, 42) আর (70, 78) |
| `--blob-core` | #7291FD | blob এর সবচেয়ে গাঢ় নীল, median (1257–1262, 107–112) (এই সারির সব blob রং 6 × 6 median, কেন্দ্র বিন্দুটা; bell icon আর "Dataset Loaded" chip এড়িয়ে) |
| `--blob-band` | #ADB3FD | বেগুনি-নীল ফিতার মাঝ (1215, 50) |
| `--blob-band-top` | #C6C7FD | ফিতার ওপর-বাঁ, ল্যাভেন্ডার (1215, 20) |
| `--blob-band-low` | #8CAFFD | ফিতার নিচ-বাঁ (1035, 200) |
| `--blob-left` | #D4DDFD | বাঁয়ের হালকা ঢিবি (945, 110) |
| `--blob-right` | #C9D5FD | ডানের হালকা ঢিবি (1350, 215) |
| `--page-pill-bg` | #F0F3FE | পাতার pill "Data Story", median (360–375, 105–125) (পুরনো `--pill-bg` এর জায়গায়) |
| `--page-pill-border` | #CFD6FA | pill এর কিনারা (380, 99) |
| `--page-pill-icon` | #1A5AF9 | pill এর icon (280–300, 104–127), একই নিয়মে (আগে সব pixel এর median #2C6EFB, তাতে কিনারার হালকা pixel মিশত) |
| `--card-border` | #ECEEFA | "Dataset Overview" card এর বাঁ কিনারা (273, 500) |
| `--table-head` | #F1F4FC | table header, median (400–520, 428–455) |
| `--table-line` | #E8ECF8 | table এর বাইরের আর সারির দাগ (450, 420) |
| `--stat-blue-bg` | #E6EDFD | "Dataset Size" card এর tint, median (460–500, 240–250) |
| `--stat-violet-bg` / `--stat-violet-bg-end` | #EEE8FD / #F5EEFD | "Original Samples" card, ওপর-বাঁ median (700–740, 240–250) আর নিচ-ডান (1000–1040, 330–340) |
| `--stat-green-bg` / `--stat-green-bg-end` | #DFF3F4 / #F0F9F9 | "After Cleaning" card, (1150–1190, 240–250) আর (1460–1480, 330–340) |
| `--stat-border` | #E0E3F9 | stat card এর নিচের কিনারা (460, 347) |
| `--stat-blue-badge` / `--stat-blue-icon` | #D9E6FE / #1C65FC | গোল ব্যাজ median (300–310, 280–290); icon (305–350, 262–310) একই নিয়মে (আগে #2670FC, পুরো আয়তক্ষেত্রের median) |
| `--stat-violet-badge` / `--stat-violet-icon` | #E5DCFD / #7A52F7 | ব্যাজ (690–700, 265–275); icon (690–730, 262–305) একই নিয়মে |
| `--stat-green-badge` / `--stat-green-icon` | #C6F1E2 / #1FBA7C | ব্যাজ (1115–1125, 265–275); সবুজ বৃত্ত (1110–1160, 262–312), গাঢ়তম ৫০% (ভেতরে সাদা টিক) |
| `--split-train` / `--split-validation` / `--split-test` | #2E6AFC / #845EF6 / #2CBC8B | table এর বিন্দু, median (314–320, 480–487), (314–320, 522–529), (314–320, 564–571) |
| `--cat-technology` | #6CBEFA | Category Balance এর legend বিন্দু (1330–1336, 577–582) |
| `--cat-business` | #3051A5 | legend বিন্দু (1330–1336, 600–605) |
| `--cat-international` | #3773FD | legend বিন্দু (1330–1336, 503–508) |
| `--cat-lifestyle` | #FDB63C | legend বিন্দু (1330–1336, 445–450) |
| `--cat-sports` | #35B98C | legend বিন্দু (1330–1336, 474–479) |
| `--cat-entertainment` | #885EF7 | legend বিন্দু (1330–1336, 528–533) |
| `--cat-crime` | #E54E53 | legend বিন্দু (1330–1336, 553–558) |

লেখা আর icon এর নিয়ম (সংশোধনে): text বা icon এর আয়তক্ষেত্রে পটভূমির চেয়ে অন্তত 60 (luminance) গাঢ় pixel গুলোকে কালি ধরা, তার গাঢ়তম ২৫% (stroke এর পুরো-কালি অংশ, কিনারার মিশ্র pixel বাদ) এর প্রতি channel এর median। বিন্দু আর ভরা আকারের রং (category, sidebar ইত্যাদি) আগের মতো কেন্দ্রের আয়তক্ষেত্রের median।

ছায়া (ছবির ছায়ার রং আর দৈর্ঘ্য থেকে হিসাব; ছায়ার রং বের করা হয়েছে পটভূমি থেকে ছায়ার pixel এর পার্থক্যের অনুপাত থেকে):
- `--shadow-card: 0 8px 20px rgba(40, 60, 170, 0.12)`: "Dataset Overview" এর নিচে (600, 607) এ #E5E8F7, পটভূমি #F6F7FE, ছায়া নিচে ১৮px, ডানে ৪px, বাঁয়ে ২px, ওপরে নেই। পার্থক্য (17, 15, 7) ≈ 0.08 × (পটভূমি − (40, 60, 170))।
- `--shadow-stat: 0 2px 6px rgba(78, 79, 228, 0.10)`: stat card এর নিচে (460, 349–351) #E3E4FB → #EAEBFC, পটভূমি #F0F1FD, ছায়া ~৫px।

### U.৪ ছবি থেকে মাপা মাপ (px, 1:1)
- **Sidebar:** প্রস্থ 222px (x 10–231); collapse rail 72px (আগের মতো)। লোগো icon 39 × 46px, sidebar এর বাঁ থেকে 28px, ওপর থেকে 34px; লেখা বাঁ থেকে 83px। লোগোর নিচ থেকে প্রথম মেনু item 45px।
- **মেনু item:** উচ্চতা 51px (সক্রিয় pill y 127–177), sidebar এর বাঁয়ে 17px আর ডানে 18px ফাঁক (pill প্রস্থ 187px), কোণ 10px; icon 20px, pill এর বাঁ থেকে 21px; icon থেকে লেখা 25px। item গুলোর মাঝে ফাঁক নেই (কেন্দ্র থেকে কেন্দ্র ~51px; ছবির প্রথম দুটোর মাঝে 59px, একবারের ব্যতিক্রম, নেওয়া হয়নি)।
- **ব্যবহারকারী কার্ড:** ওপরে 1px `--sidebar-line`; avatar গোল 39px, বাঁ থেকে 26px; নাম বাঁ থেকে 77px; logout icon 17px, ডান থেকে 25px; অংশের উচ্চতা ~68px।
- **মূল অংশ (lg এবং বড়):** বাঁয়ে 43px (sidebar থেকে card), ডানে 23px (ছবিতে এভাবেই অসমান), ওপরে 19px (ছবিতে ফ্রেম থেকে search bar এর ওপর পর্যন্ত; search bar বাদ, তাই প্রথম জিনিস সেখান থেকে শুরু), নিচে 16px। আগের `max-w-5xl` সীমা নেই, content পুরো প্রস্থ নেয় (ছবিতে 275–1507)। lg এর নিচে আগের মতো (px-4 / sm:px-6, py-6)।
- **ফাঁক:** card থেকে card 19px (ছবির ৫টা ফাঁক 18, 20, 22, 18, 19 এর median)।
- **কোণ (radius, কোণার pixel এর বক্ররেখা বৃত্তের সঙ্গে মিলিয়ে):** card আর stat card 12px (`--radius-box`); input/বোতাম 12px (`--radius-field`, search bar থেকে মাপা; search bar নিজে বাদ); পাতার pill আর ছোট toggle বোতাম 14px (`--radius-selector`); table 10px; সক্রিয় মেনু pill 10px; avatar আর icon ব্যাজ গোল।
- **পাতার pill:** 119 × 32px, ভেতরে icon (`--page-pill-icon`) + লেখা (body 14px, `--page-pill-text`)। pill আর H1 আর বর্ণনার মাঝে margin 0; ফাঁক আসে line-height থেকে (U.২)।
- **stat card:** উচ্চতা 113px; গোল ব্যাজ 76px, card এর বাঁ থেকে 14px; ব্যাজ থেকে লেখা 19px; icon ~34px; লেবেল 15px এর মতো (body স্কেলে 14px), বড় সংখ্যা ~29px 600 ("3" 22px উঁচু ÷ 0.757), নিচে caption 12px।

### U.৫ উপাদান
- **Sidebar:** পটভূমি `linear-gradient(--sidebar-top, --sidebar-bottom)` (ছবিতে প্রায় সমান রং), নিচে দুটো তরঙ্গ ফিতা (`--sidebar-wave-1`, আর `--sidebar-wave-2` → `--sidebar-wave-2-end`) CSS background এ একটা inline SVG হিসেবে (রং `app.css` এ), sidebar এর নিচে লাগানো, 222 × 421px। ফিতার আকার ছবির কিনারার বিন্দু ধরে আঁকা, "Explore More" কার্ডের নিচের ঢাকা অংশ মাঝখানে জোড়া দেওয়া।
- ওপরে লোগো (inline SVG: বাঁয়ে বড় গোল-কোণা আকার, মাঝে ছোট দণ্ড, ডানে লম্বা দণ্ড; রং ওপরের token; আকার ছবির কাছাকাছি, ঠিক নকশা ছবিতে অস্পষ্ট), "NewsLens" (ছবির "NewsJLens" বানান ভুল), নিচে "Data Intelligence" (`--sidebar-tagline`)।
- **মেনু (এই ক্রমে, group শিরোনাম নেই, ছবির মতো):** Data Story (bi-bar-chart-fill: ছবির ভরা তিন দণ্ড), Home (bi-house), Model Card (bi-box: ছবির ঘনক), Predict (bi-lightning: ছবির বিদ্যুৎ চিহ্ন; link `{% url 'home' %}#id_text`, মালিকের সিদ্ধান্ত ২০২৬-১২-২৭; aria-current কখনো নয়, Home পাতায় শুধু Home সক্রিয়), Batch CSV (bi-database: ছবির সিলিন্ডার), History (bi-clock: ছবির সাধারণ ঘড়ি)। Predict, Batch CSV, History শুধু login করা ব্যবহারকারী (আগের Predict group এর মতো)। Fresh-data (bi-clipboard-check) analyst/superuser, Admin (bi-gear) staff: ছবিতে নেই কিন্তু সাইটের feature, তাই থাকে, History এর পরে একই চেহারায়।
- মেনু লেখা `--sidebar-text`, icon `--sidebar-icon`; hover এ লেখা আর icon সাদা (ছবির সক্রিয় লেখার রং; ছবিতে hover দেখানো নেই, তাই নতুন পটভূমি নয়)। সক্রিয় item: `--nav-active` (#143690) pill, সাদা লেখা আর icon, `aria-current="page"`।
- **ব্যবহারকারী কার্ড (login করা):** avatar (`--avatar`, সাদা বড় হাতের প্রথম অক্ষর), নাম = ইমেইলের `@` এর আগের অংশ (ইমেইল না থাকলে username; filter `accounts_extras.email_name`), নিচে role (`--sidebar-role`; superuser হলে "Superuser"), ডানে logout icon বোতাম (POST form, CSRF, `aria-label="Log out"`)। Guest এ একই জায়গায় "Log in" আর "Create account" বোতাম (Primary)।
- Focus ring sidebar এর ভেতরে `--sidebar-text` রঙে (Primary গাঢ় নেভির ওপর মাত্র 2.66:1, দেখা যায় না); বাকি সব জায়গায় Primary।
- **Blob:** `drawer-content` এর ওপর-ডানে একটা `<div class="page-blob" aria-hidden="true">`, `pointer-events: none`, শুধু CSS: background এ একটা inline SVG (data URL) যাতে ছবির blob এর তিনটা স্তর: বাঁয়ের হালকা ঢিবি (`--blob-left`), মাঝের বেগুনি-নীল ফিতা (radial gradient, কেন্দ্র (380, 107): `--blob-core` → `--blob-band-low` → `--blob-band` → `--blob-band-top`), ডানের হালকা ঢিবি (`--blob-right`); কিনারা 4px blur। আকার ছবির কিনারার বিন্দু ধরে আঁকা। বাক্স 650 × 300px (ছবিতে blob x 880–1530, y 0–300)। **অবস্থান (সংশোধন, মালিকের সিদ্ধান্ত ২০২৬-১২-২৭):** ≥1024px এ blob ছবির মতো লেখার কলামের ডানে: ছবিতে blob এর বাঁ কিনারা মূল অংশের বাঁ থেকে 648px (x 880 − sidebar এর ডান 232), তাই blob এর বাঁ কিনারা কখনো এর চেয়ে বাঁয়ে নয় (`left: max(648px, 100% − 650px)`); সরু desktop এ blob এর বাঁ অংশ কাটা পড়ে, আকার আর রং বদলায় না। 1024px এর নিচে blob শুধু ওপরের header ফালিতে (উচ্চতা 64px, নিচে মিলিয়ে যায়), header এর পটভূমি স্বচ্ছ (আগে সাদা, `bg-base-100` বাদ); ওখানে লেখা শুধু "NewsLens" (Neutral 900, blob এর গাঢ়তম রঙেও 6.11) আর hamburger icon। কারণ: Neutral 600 লেখা খালি পটভূমিতেই 4.55, blob এর যেকোনো রং পেছনে পড়লে ৪.৫ এর নিচে নামে, তাই blob কোনো Neutral 600 লেখার পেছনে থাকতে পারে না; নিচে আর বাঁয়ে `mask-image` দিয়ে মিলিয়ে যায় (ছবিতে নিচের কিনারা card এ ঢাকা ছিল, সাইটে কাটা দাগ যাতে না দেখায়)। SVG CSS variable পড়তে পারে না, তাই রং `app.css` এ সরাসরি, token এর সমান রাখতে হবে। Home এর পুরনো `--glow` এর বদলে এটা।
- **পাতার মাথা (U2 থেকে প্রতিটা পাতায়):** `.page-pill` (icon + পাতার নাম), H1 যার শেষ শব্দ `<span class="h1-accent">` (যেমন "Explore Your <span>Dataset</span>", রং `--h1-accent`), নিচে বর্ণনার এক লাইন `--muted` (16px, U.২)।
- **Card:** সাদা, 1px `--card-border`, `--radius-box` 12px, `--shadow-card`। (`.card-shadow` এখন এটাই দেয়।)
- **Stat card (`.stat-card`, U2 তে Data Story):** tint পটভূমি (নীল / বেগুনি / সবুজ, বেগুনি আর সবুজে ওপর-বাঁ থেকে নিচ-ডানে gradient), 1px `--stat-border`, `--shadow-stat`, বাঁয়ে 76px গোল ব্যাজ, লেবেল, বড় সংখ্যা, caption।
- **Table:** header `--table-head`, দাগ `--table-line`, সংখ্যা ডানে, `tabular-nums`; বাঁয়ে রঙিন বিন্দু (`.cat-dot` বা `--split-*`)।

### U.৬ বাদ দেওয়া উপাদান (ভুয়া বা অকার্যকর; এর বাইরে কিছু বাদ নয়)
১. ওপরের search bar ("Search datasets, models..."): সাইটে search নেই।
২. Notification bell: কোনো notification নেই।
৩. Light/dark toggle: সাইট শুধু light।
৪. Sidebar এর "Explore More / Go Pro" কার্ড: Pro plan নেই।
৫. "Dataset Loaded + URL" chip: সত্য অবস্থা দেখায় না।
৬. Stat card এর sparkline: ভুয়া প্রবণতার রেখা, এমন সময়-ধারার ডেটা নেই।
৭. "Dataset Overview" এর "Split View / Chart View" toggle: কাজ করে না।
৮. ছবির নিচের "Colour Palette" আর "Fonts" অংশ: documentation, UI নয় (মান ওপরে U.১, U.২ তে)।
- বাদের পর ফাঁকা জায়গায় মান আন্দাজ নয়। যেমন "Original Samples" এর নিচের "+0.0%": হয় লাইনটাই নেই, নয় সত্য caption ("Before cleaning") একই ছোট ধূসর শৈলীতে। কোনো ভুয়া শতাংশ নয়।
- "After Cleaning" এর পরিবর্তন % (ছবিতে −0.7%): ফাইল থেকে চলার সময় হিসাব (cleaned − original) ÷ original, ছবির সংখ্যা নকল নয়।
- সব সংখ্যা ডেটা বা DB থেকে; নতুন feature নয়।

### U.৭ ছবি বনাম লেখা মান (সংশোধন ২০২৬-১২-২৭: এখন পুরোপুরি ছবির মান)
| বিষয় | লেখা মান (ছবির নিচের documentation বা আগের সিদ্ধান্ত) | এখন (ছবি থেকে মাপা) |
|---|---|---|
| সক্রিয় মেনু pill | Primary #4F46E5 | #143690 (`--nav-active`) |
| H1 | 28px 600 | 36px 700, line-height 48px (<640px এ clamp, 26–36px) |
| H1 এর শেষ শব্দ | Primary #4F46E5 | #364CF8 (`--h1-accent`) |
| পাতার pill এর লেখা / icon | Primary / #2C6EFB | #0C28CA / #1A5AF9 |
| বর্ণনার লাইন | body 14px | 16px 400, line-height 32px |
| মেনু লেখা | (স্কেলে নেই) | 15px (আগেও ছবি) |
| Category: Lifestyle, Sports, Entertainment, Crime | Warning, Success, Secondary, Danger | #FDB63C, #35B98C, #885EF7, #E54E53 |
| Validation / Test বিন্দু | Secondary / Success | #845EF6 / #2CBC8B |
| stat icon: নীল, বেগুনি, সবুজ | #2670FC, Secondary, Success | #1C65FC, #7A52F7, #1FBA7C |
| পাতার pill icon, Train বিন্দু, Technology, Business, International | (আগেও ছবি) | U.৩ |

এখনো প্যালেট থেকে (ছবিতে আলাদা করে মাপা হয়নি বা দেখানো নেই): বোতাম (Primary), link আর focus ring (Primary), Success/Danger/Warning এর alert আর badge, Neutral 600 এর `--muted`, Neutral 900 এর মূল লেখা, পটভূমি, border। **মাপা হয়েছে কিন্তু বদলানো হয়নি (মালিকের সিদ্ধান্ত দরকার):** H1 এর প্রথম অংশ "Explore Your" ছবিতে #020831 (Neutral 900 #0F172A এর চেয়ে গাঢ়), বর্ণনার লেখা ছবিতে #293779 এর কাছাকাছি (গাঢ়তম ২৫%; সরু লেখায় আসল রং এর চেয়েও গাঢ় হতে পারে), কিন্তু এখন `--muted` Neutral 600 #64748B। এ দুটো সংশোধনের তালিকায় ছিল না, তাই ছোঁয়া হয়নি।

আমার (Claude) নেওয়া ছোট সিদ্ধান্ত, মালিকের দেখা দরকার: ওপরের ফাঁক 19px (search bar বাদের পর); বাঁ/ডান ফাঁক অসমান (43/23) যেমন ছবিতে; h3 = 20px; sidebar এ focus ring `--sidebar-text`; hover এ শুধু লেখা সাদা; লোগোর SVG আকার; তরঙ্গের আকার।

### U.৮ বাতিল হওয়া পুরনো নিয়ম
- §৩ Font (Google Fonts, Source Serif 4, Noto Serif Bengali, Inter; মাপ 1rem/2rem/3rem) → U.২। rules.md এর D8 (CDN) font এর জন্য আর খাটে না; Bootstrap Icons আর Plotly এখনো CDN এ।
- §৩ রং (paper, ink, `#1E2A44` primary, `--highlight`, `--glow`, `--drawer-hover`, পুরনো `--cat-*`, contrast এর পুরনো হিসাব) → U.১, U.৩, U.৯। `--highlight`, `--glow`, `--drawer-hover` মুছে ফেলা; `--pill-bg` এখন `--page-pill-bg` এর মান।
- §৩ radius (16px / 12px) আর `--depth`: → U.৪।
- §৫ drawer: সাদা পটভূমি, ডানে border, "বাংলা সংবাদ শ্রেণিবিন্যাস", logo নেই, Explore/Predict/Analyst group, বাঁ ৩px হলুদ দাগ, 264px → U.৪, U.৫। যা থাকে: checkbox drawer, `lg:drawer-open`, 72px rail, localStorage, Esc, hamburger, `aria-current` server থেকে, `<nav aria-label="Main">`, item ≥ 44px।
- §৬ card এর ছায়া আর radius, table header base-200, "Gradient শুধু Home hero তে `--glow`" → U.৫ (blob সব পাতায়)।
- ধাপ ১০ এর newspaper চেহারা (masthead, serif headline): U2+ এ নতুন চেহারায় আসবে; ততদিন পুরনো class থাকে কিন্তু নতুন font আর রঙে।
- Home hero এর কিনারা পর্যন্ত টানা (`-mx-4 px-4 sm:-mx-6 sm:px-6`): glow নেই, তাই `.hero-glow` এ margin আর padding শূন্য (নতুন ডানের 23px এ −24px বেরিয়ে আড়াআড়ি scroll হতো)। U2 তে `.hero-glow` পুরোপুরি বাদ, Home এ এখন `.page-head` (U.১০)।
- Sidebar এর collapse বোতাম (72px rail) থাকে, ছবিতে নেই: brand এর ডানে, sidebar এর ডান কিনারায়।

### U.৯ Contrast (WCAG, Python দিয়ে মাপা; কোনো রং বদলানো হয়নি, মালিক সিদ্ধান্ত নেবে)
লেখা: Neutral 900 / Background 17.06, / সাদা 17.85, / table header 16.23; Neutral 600 / সাদা 4.76, / Background 4.55, / table header 4.33, / page pill 4.30, / stat tint নীল 4.06, বেগুনি 3.99, সবুজ 4.14, / blob এর গাঢ় নীল 1.64 (Neutral 900 / blob 6.16); Primary / সাদা 6.29, / Background 6.01; H1 শেষ শব্দ #364CF8 / Background 5.66 (blob এর গাঢ় নীলে 2.03); pill লেখা #0C28CA / pill 8.73; সাদা / Primary 6.29; সাদা / সক্রিয় pill #143690 10.71; sidebar লেখা / sidebar 14.99, / তরঙ্গ 11.32; tagline / sidebar 9.65; role / sidebar 7.51, / তরঙ্গ 6.66; সাদা নাম / sidebar 16.71; সাদা অক্ষর / avatar 4.61; Secondary / সাদা 4.23; Danger / সাদা 3.76; Success / সাদা 2.54; Accent / সাদা 2.43; Warning / সাদা 2.15; সাদা / Success 2.54; সাদা / Danger 3.76; Neutral 900 / Warning 8.31; সাদা / Neutral 900 17.85।
লেখা নয় (≥ 3 দরকার): sidebar icon 13.05, logout icon 11.06, page pill icon 4.89 (#1A5AF9 / pill); সক্রিয় pill #143690 / sidebar 1.56 (তবে pill এর ভেতরের সাদা লেখা 10.71, আর `aria-current` আছে); category বিন্দু সাদার ওপর: Business 7.38, International 4.17, Entertainment 4.21, Crime 3.79, Sports 2.48, **Lifestyle 1.76**, **Technology 2.02**; Validation 4.27, Test 2.42; stat icon তার ব্যাজে: নীল 3.87, বেগুনি 3.65, সবুজ 2.04; focus ring Primary / সাদা 6.29, / sidebar 2.66 (তাই sidebar এ `--sidebar-text`)।
**৪.৫ এর নিচে ছোট লেখা (কোথায় ঘটতে পারে):** Neutral 600 caption table header (4.33), page pill (4.30) আর তিন stat tint এ (3.99–4.14); Success লেখা (2.54, যেমন পরিবর্তনের %); Danger লেখা (3.76, form error); সাদা লেখা Success (2.54) আর Danger (3.76) পটভূমিতে (badge, alert, `btn-error`); Secondary লেখা (4.23); Accent (2.43) আর Warning (2.15) লেখা হিসেবে ব্যবহার হয় না।
**Blob এর ওপর লেখা (সংশোধন, মাপা ২০২৬-১২-২৭):** মাপার পদ্ধতি: Playwright (chromium) এ পাতার সব লেখা লুকিয়ে screenshot, তারপর প্রতিটা লেখার লাইনের আয়তক্ষেত্রে লেখার রং আর পেছনের প্রতিটা pixel এর contrast, সবচেয়ে খারাপ ১% (Home guest, login, Data Story আর History login করা)। **আগে** (blob সব পর্দায় 650px, ডানে লাগানো): blob এর ওপরের সবচেয়ে খারাপ লেখা 360px এ 1.78 (login আর History এর বর্ণনা), 768px এ 1.99 (Home এর বর্ণনা), 1024px এ 1.70 (Home এর বর্ণনা)। **পরে:** blob এর ওপর পড়া লেখা 360px এ শুধু header এর "NewsLens" 7.68, 768px এ 17.06, 1024px এ শুধু card এর ভেতরের লেখা 17.85 (card blob ঢাকে; Home আর login এ কিছুই নয়), 1440px এ Home এর H1 (Neutral 900) 6.55। সব পাতার সব মাপে সবচেয়ে কম মান এখন blob এর বাইরে: বর্ণনা (Neutral 600 / Background) 4.55, Home এর নোট (Neutral 600 / page pill) 4.30, যা blob এর সাথে সম্পর্কহীন (ওপরের তালিকায় আছে)। সতর্কতা: H1 এর শেষ শব্দ (`--h1-accent`) blob এর গাঢ় নীলে মাত্র 2.03; 1440px এর মতো পর্দায় লম্বা H1 blob পর্যন্ত যায় (Home এর H1 যায়), তাই U2 তে শেষ শব্দ যেন blob এর ওপর না পড়ে তা মেপে দেখতে হবে।

### U.১০ U2: বাকি পাতা (২০২৬-১২-২৭)
Data Story আর Model Card বাদে বাকি পাতা একই চেহারায়। ছবিতে এই পাতাগুলো নেই, তাই **নতুন শৈলী নয়**: শুধু U1 এর পাতার মাথা, card, বোতাম, table, badge আর alert। রং, font আর মাপ শুধু U1 এর (U.১–U.৪)। Backend, URL, form আর test এর অর্থ বদলায় না।

**পাতার মাথা (`.page-head`):** `.page-pill`, তারপর H1, তারপর বর্ণনার লাইন। মাঝে margin 0 (U.৪)। pill আর H1 এর মাপ ছবি থেকে, Pillow দিয়ে (ছবির (273–392, 99–131)):
- `.page-pill`: বাইরের মাপ 119 × 32px (U.৪), 1px `--page-pill-border`, পটভূমি `--page-pill-bg`, কোণ `--radius-selector` 14px। ভেতরের ফাঁক বাঁয়ে 8px আর ডানে 12px: icon এর কালি বাঁ কিনারা থেকে 9px (x 283), লেখার কালি ডান কিনারার 13px আগে শেষ (x 378)। icon থেকে লেখা 9px।
- pill এর icon 18px, রং `--page-pill-icon`। ছবিতে icon এর কালি 16 × 20px (x 283–298, y 105–124), আর Bootstrap icon এর কালি তার font-size এর প্রায় 14/16, তাই 18px।
- pill এর লেখা body 14px 400, রং `--page-pill-text` (U.৪)। মাপা: "Data Story" এর প্রস্থ 69px (14px এ 400 আর 500 দুটোই 70, 600 হলে 75)। কালির পরিমাণ 254, যা 500 (234) আর 600 (276) এর মাঝে। 500 weight self-host করা নেই আর U1 বলে body, তাই 400 রাখা হয়েছে। **মালিকের সিদ্ধান্ত দরকার।**
- pill এর নাম = sidebar এর ওই পাতার নাম আর icon: Home (bi-house), History (bi-clock), Batch CSV (bi-database; job এর পাতায়ও)। যে পাতা sidebar এ নেই: Log in আর Create account এ "Account" (bi-person), 404 আর 500 এ "Error" (bi-exclamation-triangle)।
- H1 এর শেষ শব্দ `<span class="h1-accent">` (U.৫); H1 এক শব্দের হলে পুরো শব্দ। H1 যখন ব্যবহারকারীর লেখা (Result এর শিরোনাম, job এর ফাইলের নাম), তখন accent নেই।
- **প্রস্থ:** `.page-head` সর্বোচ্চ 605px। ≥1024px এ blob এর বাঁ কিনারা মূল অংশের বাঁ থেকে 648px (U.৫), আর মূল অংশের বাঁ ফাঁক 43px, তাই লেখার কলাম 648 − 43 = 605px। এ সীমার কারণ U.৯ এর সতর্কতা: H1 এর শেষ শব্দ blob এর গাঢ় নীলে মাত্র 2.03। ছবিতেও মাথার লেখা blob এর বাঁয়ে শেষ হয় (বর্ণনা x 851, blob 880)। ফলে Home এর লম্বা H1 এখন দুই লাইনে ভাঙে (`text-wrap: balance`)। এটা আমার (Claude) সিদ্ধান্ত, নতুন মাপ নয়, U.৫ এর মাপ থেকে হিসাব।
- মাথা থেকে প্রথম card 22px (`.page-head` এর নিচে margin): ছবিতে বর্ণনার লাইনের নিচ y 211.4 (cap 190, line-height 32px থেকে হিসাব) থেকে stat card এর ওপরের কিনারা y 233। তাই প্রথম জিনিসের নিজের `mt-*` বাদ।
- বর্ণনার লাইনের শৈলী (16px, line-height 32px, margin 0) এখন `.page-lead` class এও আছে, যাতে H1 এর পাশে badge থাকলেও (job এর পাতা) একই শৈলী পায়।

**প্রতিটা পাতার লেআউট (এক লাইনে):**
- **Home:** মাথা (Home; H1 "Paste a Bangla article. See which page it belongs <accent>on.</accent>"; বর্ণনা আগের মতো) → লেখার card (`.article-box` = U1 card: সাদা, 1px `--card-border`, কোণ `--radius-box` 12px, `--shadow-card`; আগের 20px কোণ আর base-300 border বাতিল; error এ border Danger) → tab "Single article | CSV batch" (daisyUI `tabs-box`; আগের লেখা "Article", মালিকের দেওয়া নাম "Single article") আর নোটের pill। আচরণ (Enter, শব্দ গণনা, Classifying…) বদলায় না।
- **Result:** নতুন মাথা নেই (H1 = শিরোনাম, flip আর test আগের মতো)। শুধু U1 token: newspaper = U1 card (আগেই), শিরোনাম H1 এর মাপ নেয় (36px 700, <640px এ clamp) আগের 2rem এর বদলে, masthead এর "NewsLens" H2 এর মাপ (20px 600) আগের 2rem এর বদলে (দুটো 2rem মান U1 এর স্কেলে নেই)। U1 এর বর্ণনার নিয়ম (`h1 + p`, 16px) শিরোনামের নিচের ছোট নোটেও লাগছিল; এখন `h1:not(.headline) + p`, তাই নোট আবার body 14px (`text-sm`)। "Another article" দ্বিতীয় ধরনের বোতাম, "Flip the page" Primary, "Delete this prediction" `btn-error` (Danger)। flip, inert, Firefox এর `visibility: hidden` আগের মতো।
- **History:** মাথা (History; H1 "<accent>History</accent>") → filter বোতাম (বাছাই করা Primary, বাকি দ্বিতীয় ধরনের, `aria-current`) → table card (U1 table) → Previous/Next দ্বিতীয় ধরনের বোতাম। মোছার বার্তা (Django message) আগের মতো; মোছার বোতাম Result এ।
- **Batch CSV:** মাথা (Batch CSV; H1 "Batch <accent>CSV</accent>") → upload card (`.form-fields`, Primary "Classify file") → H2 "Recent jobs" → table card, status badge।
- **Batch job (`batch_detail`):** মাথা (Batch CSV pill; H1 = ফাইলের নাম, accent নেই, পাশে status badge: done = `badge-success`, failed = `badge-error`, running = `badge-warning`, U1 এর Success/Danger/Warning; `.page-lead` সারাংশ) → বোতামের সারি: "Batch CSV" (দ্বিতীয় ধরনের, bi-arrow-left; আগে মাথার ওপরে ছোট link, এখন 44px বোতাম, একই href আর লেখা) আর "Download CSV" (দ্বিতীয় ধরনের) → failed হলে `alert-error` → ফল table card → Previous/Next।
- **Log in / Create account:** মাথা (Account; H1 "Log <accent>in</accent>" / "Create <accent>account</accent>") → card (max-w-md) এ form, Primary বোতাম পুরো প্রস্থে, নিচে link।
- **Logout:** নিজের পাতা নেই (POST, তারপর Home এ, `LOGOUT_REDIRECT_URL`)। শুধু sidebar এর logout বোতাম (U.৫)।
- **404:** মাথা (Error; H1 "Page not <accent>found</accent>"; বর্ণনা আগের মতো) → Primary বোতাম। **500:** একই, কিন্তু আগের মতো একা দাঁড়ানো পাতা (drawer, blob নেই); pill এর icon এর জন্য Bootstrap Icons এর link যোগ; body তে `min-h-screen`, যাতে Background পুরো পর্দা ভরে (আগে লেখার নিচে daisyUI এর সাদা root দেখা যেত)।

**সব পাতায়:**
- বোতাম: Primary (সাদা লেখা); দ্বিতীয় ধরনের = সাদা পটভূমি আর base-300 border; বিপজ্জনক = `btn-error`। উচ্চতা ≥ 44px।
- Error বার্তা: ⚠ সহ, রং Danger হুবহু। field এর নিচে `.errorlist` (`--color-error`, আগে "⚠ "), পাতার ওপরে `alert-error` (Danger পটভূমি, সাদা লেখা, `bi-exclamation-triangle`), batch এর সারিতে `text-error` "⚠ …"। Form এর label আর error আগের নিয়মে (§৬, `partials/form_fields.html`)।
- Touch target ≥ 44px: বোতাম, tab, input আগেই। Table এর ভেতরের link (History এর লেখা, Recent jobs এর ফাইল) এখন `.cell-link`: `display: inline-block`, ওপরে-নিচে 10px padding, সঙ্গে −10px margin, আর `min-height: 44px` (লাইন 14 × 1.7 = 23.8px, তাই padding দিয়ে 43.8 হতো): ছোঁয়ার জায়গা 44px, সারি মাত্র 0.2px উঁচু হয়।
- Focus ring দৃশ্যমান: আগের মতো 2px Primary (sidebar এ `--sidebar-text`)।

**Contrast (U2, মাপা ২০২৬-১২-২৭; কোনো রং বদলানো হয়নি, মালিক সিদ্ধান্ত নেবে):** U.৯ এর পদ্ধতিতে (Playwright chromium, লেখা লুকিয়ে screenshot, প্রতিটা লেখার লাইনের পেছনের pixel, সবচেয়ে খারাপ ১%): Home, Log in, Create account (guest); Result, History, Batch CSV, Batch job (login করা); 360/768/1024/1440px। Blob এর ওপর খালি পটভূমিতে কোনো লেখা নেই: শুধু 1024px এর নিচে header এর "NewsLens" (7.68 / 17.06)। ≥1024px এ blob এর ওপর পড়া সব লেখা card বা বোতামের ভেতরে (সাদার ওপর মান: 4.76, 6.29, 17.85)। মাথার H1 এর শেষ শব্দ কোনো পাতায় blob এর ওপর পড়ে না (`.page-head` 605px)।
**৪.৫ এর নিচে ছোট লেখা (14px):** "Done" badge, সাদা / Success **2.54** (Batch CSV, Batch job); "Delete this prediction", সাদা / Danger **3.76** (Result); batch এর সারির error "⚠ …", Danger / সাদা **3.76** (Batch job); Home এর নোট, Neutral 600 / pill **4.30**। হিসাব করা (মাপার সময় পর্দায় ছিল না): ভুল পাসওয়ার্ডের error, Danger / সাদা 3.76; Home এর field error, Danger / Background 3.60; "Failed" badge আর `alert-error`, সাদা / Danger 3.76। ৪.৫ এর ওপরে: "Running" badge, Neutral 900 / Warning 8.31; pill এর লেখা 8.73; pill এর icon 4.89 (লেখা নয়, ≥ 3); H1 এর শেষ শব্দ / Background 5.66; বর্ণনা 4.55।

### U.১১ U3: chart এর পাতা (Data Story, Model Card, Fresh-data; ২০২৬-১২-২৭)
Data Story ছবির হুবহু; Model Card আর Fresh-data একই card এর শৈলীতে। API, ডেটার ফাইল, validation, `analysis/story_text/*.md` আর তার আচরণ (placeholder, Markdown, raw HTML বন্ধ) বদলায় না। মাপ ছবি থেকে Pillow দিয়ে, 1:1 (U.৪)।

**মাপার নিয়ম (লেখা):** ছবির font Plus Jakarta Sans এর চেয়ে একটু সরু, তাই বড় হাতের অক্ষরের উচ্চতা আর প্রস্থ সবসময় এক মাপে মেলে না (যেমন "Cleaned Successfully": উচ্চতায় ~15px, প্রস্থে 12px)। U.১০ এর pill এর মতো **প্রস্থ জেতে**: লেখাটা Pillow এ প্রতিটা মাপ আর weight (400/500/600/700) এ এঁকে কালির প্রস্থ ছবির ±2px এর মধ্যে, তার মধ্যে কালির পরিমাণ যেটার সবচেয়ে কাছে। শুধু self-host করা weight (400, 600, 700)। ছবির কালি সবসময় একটু বেশি (ঝাপসা), তাই তুলনা অনুপাতে।

**নতুন রং (U.৩ এর নিয়মে; `app.css` এর `:root`):**
| Token | মান | কোথা থেকে |
|---|---|---|
| `--card-icon` | #2A5CEA | card এর শিরোনামের icon: "Category Balance" এর pie icon (1095–1125, 380–408), গাঢ়তম ২৫%। বাকি icon গুলো ছবিতে দুই রঙা (bar এর icon #2B4CA3–#2B58CF, Quick Info এর বিদ্যুৎ #1E3B87, সরু রেখা বলে গাঢ়), এক token এ সব |
| `--card-link` | #1947F8 | "View Details" (1388–1490, 384–404) |
| `--change-text` | #29AD80 | পরিবর্তনের % ("↓ 0.7%", table (950–1010, 474–494); stat card এ #30B283, একই ধরা) |
| `--quick-check` | #4CB98F | Quick Info এর টিক (1100–1122, 700–722) |
| `--quick-wave-light` / `--quick-wave-mid` / `--quick-wave-dark` | #E3E4FD / #C7C0FD / #AFA1FC | Quick Info card এর নিচের ঢেউ, (1200, 818), (1300, 822), (1490, 812) |

**Category র রং (মালিক: ছবির legend/chart থেকে pixel, তারপর `constants.CATEGORIES` এর নামে):** legend বিন্দুর কেন্দ্র 5 × 5 median (1331–1335, y ± 2) আবার মাপা, U.৩ এর মানের সঙ্গে ±1 এর মধ্যে মেলে, তাই U.৩ এর মান থাকে। Class Distribution এর bar এর ওপর থেকে নিচে একই ক্রম (Lifestyle 685–698 … Business 778–790), তাই নিচে Business, ওপরে Lifestyle, মানে `CATEGORIES` এর ক্রমে নিচ থেকে ওপরে; legend তার উল্টো (ছবির মতো)।
| `CATEGORIES` | ছবির রং | Token | মান | legend বিন্দু (x 1331–1335) |
|---|---|---|---|---|
| Business | গাঢ় নেভি | `--cat-business` | #3051A5 | y 602 |
| Technology | হালকা আকাশি | `--cat-technology` | #6CBEFA | y 580 |
| Crime | লাল | `--cat-crime` | #E54E53 | y 555 |
| Entertainment | বেগুনি | `--cat-entertainment` | #885EF7 | y 530 |
| International Affairs | নীল | `--cat-international` | #3773FD | y 505 |
| Sports | সবুজ | `--cat-sports` | #35B98C | y 476 |
| Lifestyle | amber | `--cat-lifestyle` | #FDB63C | y 447 |

**Data Story `/story/` (ছবির ক্রমে):**
- **মাথা:** pill "Data Story" (icon `bi-database-fill`: ছবির pill এ নীল সিলিন্ডার, sidebar এর bar icon নয়), H1 "Explore Your <accent>Dataset</accent>", বর্ণনা "Understand the data, explore the distribution and see the model performance."।
- **Stat card এর সারি (≥768px এ তিন কলাম, ছবিতে x 275–641, 661–1071, 1092–1507, তাই কলাম 368fr 410fr 415fr, ফাঁক 20px; ছোট পর্দায় এক কলাম):**
  - Dataset Size (নীল, `bi-database-fill`): split এর সংখ্যা (`split_counts.csv` এর সারি), caption "Total splits"।
  - Original Samples (বেগুনি, `bi-flask-fill`): `original_rows` এর যোগফল, caption "Before cleaning" (ছবির "+0.0%" ভুয়া, U.৬)। ছবির 49,840 শুধু train; এখানে সব split, মালিকের নির্দেশে।
  - After Cleaning (সবুজ, `bi-check-circle-fill`): `cleaned_rows` এর যোগফল, নিচে পরিবর্তন `↓ -0.8%` (`--change-text`, (cleaned − original) ÷ original, এক দশমিক, চলার সময়)।
  - মাপ: উচ্চতা 113px, ব্যাজ 76px বাঁ থেকে 14px, ব্যাজ থেকে লেখা 19px, icon 34px; লেবেল 13px 700, সংখ্যা 26px 700, caption 11px 400 `--muted` (U.৪ এর "~29px 600" উচ্চতা থেকে ছিল; প্রস্থে "49,840" 90px = 26px 700)।
- **নিচে দুই কলাম (≥1280px; ছবিতে বাঁ x 273–1058, ডান 1080–1507, তাই 785fr 428fr, ফাঁক 22px; কলাম দুটো আলাদা, ছবির মতো উচ্চতা মেলে না; card থেকে card 19px):** বাঁয়ে Dataset Overview, তার নিচে Class Distribution; ডানে Category Balance, তার নিচে Quick Info। ছোট পর্দায় এই ক্রমে এক কলাম।
- **Dataset Overview** (`id="split-counts"`): table Split / Original / After Cleaning / Change; split এর পাশে `--split-*` বিন্দু (12px, লেখা থেকে 17px); Change `↓ 0.7%` (`--change-text`, bi-arrow-down; বাড়লে bi-arrow-up আর "+", সমান হলে শুধু "0.0%")। Toggle নেই (U.৬)। Table: আলাদা বাক্স, কোণ 10px, 1px `--table-line`, কলামের মাঝে খাড়া দাগ, header 41px (14px 600), সারি 42px (15px 400), কলাম 251/185/202/111 (33.5% / 24.7% / 27% / 14.8%), লেখা বাঁয়ে (ছবিতে সংখ্যাও বাঁয়ে; U.৫ এর "সংখ্যা ডানে" এই table এ নয়), ঘরের বাঁয়ে 23px (প্রথম কলামে 19px); 560px এর চেয়ে সরু হলে আড়াআড়ি scroll। নিচে টিমের লেখা (`split-counts.md`)।
- **Category Balance** (`id="category-balance"`, নতুন): ডোনাট (Plotly pie, ব্যাস 176px, বলয় 24px, তাই `hole` 0.727; card এর বাঁ ভেতর থেকে 10px) সব split মিলিয়ে category অনুযায়ী, ১২টা থেকে ঘড়ির কাঁটার দিকে legend এর ক্রমে। **কেন্দ্রে** ছবির "~25% per class (avg)" মিথ্যা (৭ category র গড় ~১৪%), তাই সত্য সংখ্যা: মোট article (চলার সময় যোগফল) 23px 600, নিচে "articles" 14px `--muted`। পাশে HTML legend (৭ category, বিন্দু 10px, লেখা 14px 400, সারি 26px, বিন্দু থেকে লেখা 13px; সার্ভারে আঁকা, তাই JS ছাড়াও থাকে)। নিচে `<details>` "Show the numbers": Category, Articles, Share (%), শেষে Total। ডোনাটের ডেটা সার্ভারে হিসাব করে পাতায় `json_script` এ (API বদলায় না, JS নিজে যোগ করে না)। "View Details →" (`--card-link`, 12px 600) এর গন্তব্য `#category-counts` (নিচের Class Distribution: একই ভাগ, split ধরে), তাই রাখা।
- **Class Distribution** (`id="category-counts"`, আগের chart ২): শিরোনাম ছবিতে ছোট, 13px 700; legend একই সারিতে ডানে, HTML (বিন্দু 7px, লেখা 10px 400, ছবির মতো উল্টো ক্রমে)। Chart বাক্স 150px (ছবিতে plot 685–790, লেবেল 815 পর্যন্ত): margin ওপরে 17, নিচে 28, বাঁয়ে 49, ডানে 0; y 0–100% (25 এর ধাপে), অক্ষের নাম নেই; bar এর ফাঁক 0.28; লেখা 10px। মালিকের "chart উচ্চতা বহাল" নিয়ম বাকি chart এর জন্য; এই chart টা মালিক আলাদা করে "ছবির মতো" বলেছেন, তাই ছবির উচ্চতা। নিচে আগের table আর টিমের লেখা (`category-counts.md`)।
- **Quick Info** (`id="quick-info"`): শিরোনামের icon `bi-lightning-charge`; তিন সারি, প্রতিটায় `bi-check2-circle` (`--quick-check`), লেবেল 12px 400, মান ডানে 11px (প্রথমটা 600): "Cleaned Successfully" = cleaned যোগফল + " samples"; "Split Ratio" = প্রতিটা split এর cleaned ÷ মোট, পূর্ণ সংখ্যায় গোল ("80% / 10% / 10%" ফাইল থেকে এভাবেই আসে; ফাইল বদলালে সংখ্যাও বদলায়); "Task" = "Text Classification"। সারি 30px, ওপরে 1px `--table-line`। নিচে ঢেউ (inline SVG, 428 × 36px, `--quick-wave-*`; blob এর মতো রং SVG এ সরাসরি, token এর সমান)।
- **Card (`.dash-card`):** U.৫ এর card (সাদা, 1px `--card-border`, 12px কোণ, `--shadow-card`), ভেতরে ফাঁক 18px (নিচে 19px)। মাথার সারি (`.dash-card-head`): উচ্চতা 24px, নিচে 13px; icon 20px `--card-icon`, বাঁয়ে 3px; icon থেকে শিরোনাম 13px; শিরোনাম 17px 700 (H2; U.২ এর 20px ছিল লেখা মান; ছবিতে "Dataset Overview" এর প্রস্থ 18px 600 আর 17px 700 দুটোতেই মেলে, "Category Balance" শুধু 17px এ, আর কালির পরিমাণ 700 এর কাছে)।
- **বাকি chart (দৈর্ঘ্য, প্রধান শব্দ, confusion matrix, precision/recall/F1, LSTM বনাম LR):** আগের ক্রম, আচরণ, control, উচ্চতা (360/480px), fallback লেখা, numbers table আর টিমের লেখা হুবহু; শুধু `.dash-card` আর তার মাথা (icon: দৈর্ঘ্য `bi-text-paragraph`, প্রধান শব্দ `bi-fonts`, matrix `bi-grid-3x3`, precision/recall/F1 `bi-bullseye`, LSTM বনাম LR `bi-bar-chart-fill`), পুরো প্রস্থে, card থেকে card 19px।

**Model Card `/model-card/`:** মাথা (pill "Model Card" `bi-box`, H1 "Model <accent>Card</accent>", বর্ণনা আগের)। Scores: তিনটা stat card (Data Story র মতো; Model নীল `bi-box`, নাম 16px 600; Test accuracy বেগুনি `bi-bullseye`; Fresh accuracy সবুজ `bi-newspaper`, caption "n = … fresh articles"), h2 "Scores" `sr-only`। বাকি সব `.dash-card`: LSTM and Logistic Regression (`bi-bar-chart-fill`; y অক্ষ 0 থেকে, numbers খোলা), MODEL_CARD.md (`.model-card-text`; ফাইলের h2 এখন 18px 600, h3 16px 600, card এর শিরোনামের স্কেলে), Limits and failures (`bi-exclamation-triangle`; h3 16px 600; table U.৫ এর), Bias আর Misuse (placeholder `--muted`), Privacy (`bi-shield-lock`)।

**Fresh-data `/predict/fresh/`:** মাথা (pill "Fresh-data" `bi-clipboard-check`, H1 "Fresh-<accent>data</accent>", বর্ণনা আগের)। Summary: দুটো stat card (Accuracy নীল `bi-bullseye`; Wrong answers বেগুনি `bi-x-circle`, caption "of {n} articles"), h2 "Summary" `sr-only`। Wrong answers আর All articles `.dash-card` (`bi-x-circle`, `bi-list-ul`), table U.৫ এর।

**Plotly (`static/js/plotly_theme.js`):** রং আর font শুধু CSS variable থেকে (হেক্স নেই): লেখা `--color-base-content`, অক্ষের সংখ্যা `--muted` 12px (Class Distribution এ 10px), grid আর অক্ষের দাগ `--table-line`, পটভূমি `--color-base-100`, font `--font-body`। `layout()` এখন অক্ষের মান গভীরে মেলায় (আগে chart এর `xaxis` দিলে theme এর grid এর রং হারাত)। `dragmode: false` আর `config` (`displayModeBar: false`, `responsive: true`) এখন theme থেকে; উচ্চতা CSS এ (360/480px)।

**৪.৫ এর নিচে (হিসাব, বদলানো হয়নি):** পরিবর্তনের % `--change-text` / সাদা 2.84, / সবুজ tint 2.47–2.66; caption `--muted` / stat tint 3.99–4.20 (U.৯); Quick Info এর টিক `--quick-check` / সাদা 2.43 (icon, ≥ 3 দরকার); সবুজ stat icon / ব্যাজ 2.04 (U.৯)। ওপরে: "View Details" 6.37, card icon 5.50, লেখা Neutral 900 / সাদা 17.85, / table header 16.23।
**ঝুঁকি:** 10–11px লেখা (Class Distribution এর legend আর অক্ষ, stat caption, Quick Info এর মান) ছবির মাপ, U.২ এর caption 12px এর চেয়ে ছোট; মালিকের সিদ্ধান্ত দরকার।

**ছবির সাথে পাশাপাশি তুলনা (1520px, chromium, ২০২৬-১২-২৭):** U.৬ এর ভুয়া অংশ বাদ ছাড়া যা আলাদা, আর কেন:
- সংখ্যা আসল: Original Samples 62,300 আর After Cleaning 61,774 (সব split, ছবিতে শুধু train), পরিবর্তন −0.8%; ডোনাটের ভাগ প্রায় সমান (~১৪% করে, ছবির ভাগ বানানো); Class Distribution এর bar এর ভাগও প্রায় সমান।
- ডোনাটের কেন্দ্রে "61,774 articles" (ছবির "~25% per class (avg)" মিথ্যা)।
- card লম্বা হয়েছে: টিমের লেখার জায়গা (Dataset Overview, Class Distribution) আর "Show the numbers" (Category Balance, Class Distribution), যা আগের নিয়মে বাধ্যতামূলক; তাই দুই কলামের নিচের card ছবির চেয়ে নিচে শুরু হয়।
- stat card এর বড় সংখ্যা ছবির চেয়ে নিচু দেখায় (26px, প্রস্থে মেলানো; উচ্চতায় মেলালে ~31px আর লেখা ছবির চেয়ে চওড়া)। মালিকের সিদ্ধান্ত দরকার।
- ওপরের search bar বাদ, তাই সব কিছু ~77px ওপরে (U.৪); sidebar এ guest বা login অনুযায়ী মেনু।

---

## Layout fix (ডিসেম্বর ২০২৬)

**মালিকের নির্দেশ (২০২৬-১২-২৮):** তিনটা বিন্যাসের বদল, branch `ui-layout`। Reference ছবি `ui_reference/layout_reference.png` (1920 × 894, repo র বাইরে, commit হয় না) **শুধু বিন্যাসের নমুনা**: তার লোগো, নাম, মেঘ, লেখা, রং, ব্যানার ("Get exclusive …"), "?" বোতাম, voice/attach/model আইকন, "RECENT" তালিকা কিছুই আনা হয় না। রং, font আর মাপ শুধু বিদ্যমান token (U.১–U.১১) থেকে; নতুন রং বা হেক্স নয়। গাঢ় নেভি sidebar আর mockup এর রং বহাল। এই অংশ আর U.১০ এ অমিল হলে এই অংশ জেতে।

**Reference থেকে মাপা অনুপাত (Pillow):** মূল অংশ x 339–1905; লেখার বাক্স x 522–1722 (1200px, পর্দার ৬২%)। Sidebar 339px: ওপরের সারির নিচে 1px রেখা (y 100), নিচের অংশের ওপরে 1px রেখা (y 714); বোতাম পাশে 24px ফাঁক রেখে পূর্ণ প্রস্থ, 58px উঁচু, মাঝে 13px, রেখা থেকে 26px, নিচে 24px।

**(ক) Home: কেন্দ্রে হিরো (`.hero`)**
- ক্রম: H1 (শেষ শব্দ `.h1-accent`, U.৭ এর মাপা রং; মালিকের লেখা "Primary" বলতে এই নীল ধরা হলো, কারণ U.৭ এ H1 এর শেষ শব্দ Primary নয়, ছবির মান), বর্ণনা, লেখার বাক্স, তার নিচে কেন্দ্রে tab "Single article | CSV batch", তার নিচে কেন্দ্রে নোটের pill (লেখা হুবহু)। H1 আর বর্ণনা কেন্দ্র-সারিবদ্ধ; বাক্সের ভেতরের লেখা বাঁয়ে।
- **Home এর page pill বাদ** (ছবির হিরোতে নেই)। অন্য কোনো পাতার pill সরে না।
- প্রস্থ: পুরো হিরো সর্বোচ্চ **760px** (মালিকের মান; reference এ পর্দার ৬২%), মাঝখানে (`margin-inline: auto`)। ছোট পর্দায় পুরো প্রস্থ, মূল অংশের আগের ফাঁক (16/24px) রেখে।
- উল্লম্ব: `drawer-content` এখন `min-height: 100dvh` (আগে `100vh`; মোবাইলে ঠিকানার পট্টি সরলে লাফায় না, সব পাতায়)। Home এ `main` flex কলাম (`.app-main:has(> .hero)`), হিরো `flex: 1`, তার ওপরে আর নিচে দুটো ফাঁকা flex অংশ **৩ : ৪** অনুপাতে (reference: ওপরে ~১৫%, নিচে ~২০%)। কোনো JS বা px এর হিসাব নেই; লেখা লম্বা হলে ফাঁক শূন্যে নামে আর পাতা স্বাভাবিকভাবে নিচে বাড়ে।
- শব্দ গণনা আর তীর বোতাম আগের মতো বাক্সের ভেতরের নিচের সারিতে; Enter, Shift+Enter, aria, ত্রুটি বার্তা, Classifying… সব বহাল।
- Blob: অবস্থান আর রং বহাল। কেন্দ্রে আসা লেখা blob এর ওপর পড়ে কিনা ৩৬০/৭৬৮/১০২৪/১৪৪০px এ আবার মাপা হবে (U.৯ এর পদ্ধতি)। ৪.৫ এর নিচে নামলে blob সরানো বা হালকা করা হবে, আর এখানে লেখা হবে।

**(খ) Batch CSV: মাঝখানের কলাম (`.page-column`)**
- pill, H1, বর্ণনা, upload card আর "Recent jobs" (শিরোনাম + table) একটা 760px কলামে, মাঝখানে। মাথা (pill + H1 + বর্ণনা) কেন্দ্র-সারিবদ্ধ (`.page-head-center`); card এর ভেতর, "Recent jobs" শিরোনাম আর table আগের মতো বাঁয়ে।
- Batch job এর পাতা (`batch_detail`) বদলায় না: table বড়, তাই আগের চওড়া লেআউট।
- **ফাইল বাছাইয়ের বোতাম:** আসল `<input type="file">` থাকে (name, `accept=".csv"`, required, ফর্ম জমা, JS নেই)। Input নিজে আর বাক্স নয় (border আর পটভূমি নেই); তার `::file-selector-button` একটা দ্বিতীয় স্তরের বোতাম: উচ্চতা 44px, কোণ `--radius-field`, 1px Primary border, পটভূমি `--page-pill-bg` (হালকা tint), লেখা Primary 600; hover এ পটভূমি `--stat-blue-bg`। "Classify file" পূর্ণ Primary, তাই দুটো সমান জোরালো নয়। ফাইলের নাম browser নিজে বোতামের পাশে লেখে ("No file chosen" / Firefox এ "No file selected.")। Tab এ input পায়, focus ring আগের মতো 2px Primary, Enter/Space এ ডায়ালগ (browser এর নিজের আচরণ)। daisyUI `file-input` class নয়: form এর widget Python এ (`predictor/forms.py`), তা না ছুঁয়ে `.form-fields input[type="file"]` এ CSS। label, সাহায্যের লেখা আর ত্রুটি বার্তা বহাল।

**(গ) Log in, Create account: মাঝখানে card (`.page-center`)**
- মাথা (pill + H1 + বর্ণনা) কেন্দ্র-সারিবদ্ধ card এর ওপরে, card সর্বোচ্চ **420px**; দুটো একসাথে অনুভূমিক আর উল্লম্ব মাঝখানে: Home এর একই flex ব্যবস্থা, ওপরে-নিচে ফাঁক **১ : ১**। Form, label, ত্রুটি, autocomplete, বোতাম আর link বহাল। Logout এর নিজের পাতা নেই (U.১০), তাই বদল নেই।

**(ঘ) Sidebar এর বিন্যাস (রং বদলায় না)**
- **ওপরের সারি:** লোগো + "NewsLens" + তার নিচে "Data Intelligence" বাঁয়ে, collapse বোতাম ডানে একই সারিতে (আগের মতো)। নিচে 1px `--sidebar-line` রেখা, পুরো প্রস্থে: লোগোর নিচ থেকে 20px, রেখা থেকে মেনু 24px (মেনুর অবস্থান প্রায় আগের মতোই থাকে: আগে লোগো থেকে 44px)।
- **মেনু:** বিদ্যমান item আর ক্রম, সক্রিয় pill আগের মতো। কোনো "RECENT" বা নতুন অংশ নয়।
- **নিচের অংশ:** ওপরে 1px `--sidebar-line` রেখা (আগে থেকে আছে)। অতিথি: দুটো পূর্ণ-প্রস্থ বোতাম, ওপর-নিচে, মাঝে 12px, পাশে 16px (reference এর 24px ÷ 339 × 222), ওপর-নিচে 24px:
  - **"Log In"**: outline, স্বচ্ছ পটভূমি, 1px `--sidebar-strong` (সাদা) border আর লেখা; hover এ পটভূমি `--nav-active`।
  - **"Create Account"**: `btn-primary` (Primary পটভূমি, সাদা লেখা)।
  - লেখা মালিকের দেওয়া ("Log In", "Create Account"; আগে "Log in", "Create account")। উচ্চতা 44px (btn)। Reference এর 58px নয়, কারণ বাকি সব বোতাম 44px।
  - লগইন করা: বিদ্যমান ব্যবহারকারী কার্ড (avatar, নাম, role, logout), বদল নেই।
- **Collapse (72px rail):** অতিথির বোতাম দুটো লুকায় না, 44 × 44 icon বোতাম হয় (Log In `bi-box-arrow-in-right`, Create Account `bi-person-plus`), লেখা `sr-only`, `aria-label` আর tooltip আছে। খোলা অবস্থায় icon লুকানো (reference এর মতো শুধু লেখা)।
- ছোট পর্দার drawer, Esc, কীবোর্ড, `aria-current` বহাল।

**কাজের পরে মাপা ফল আর বদল**
- **Blob সরানো হয়েছে (রং একই, শুধু অবস্থান):** লেখা মাঝখানে আসার পর ১৪৪০px এ Home এর "on." 3.63 আর বর্ণনা 3.88, ১০২৪px এ বর্ণনা 4.25, Create account এর "Email is optional" 4.32 মাপা গেল। হালকা করা যায়নি: Neutral 600 এর সাধারণ পটভূমিতেই মান 4.55, তাই নিচে নামার জায়গা নেই। ≥1024px এ blob এখন মাঝখানের কলামের ডান কিনারা থেকে শুরু হয়: Home আর Batch এ `max(648px, 50% + 390px)`, Log in/Create account এ `max(648px, 50% + 220px)` (মূল অংশের মাঝখান হলো `drawer-content` এর ৫০% + 10px, কারণ padding বাঁয়ে 43px আর ডানে 23px)। ১০২৪px এ Home আর Batch এর কলাম পুরো জায়গা নেয়, তাই সেখানে blob দেখা যায় না। পরে মাপা: blob এর ওপর কোনো লেখা ৪.৫ এর নিচে নেই; ৩৬০ আর ৭৬৮px এ blob এর ওপর শুধু header এর "NewsLens" (7.68 / 17.06)। আগে থেকেই ৪.৫ এর নিচে থাকা দুটো (blob এর কারণে নয়, বদলানো হয়নি): Home এর নোটের pill 4.30, "Done" badge 2.54।
- **মাঝখানে থাকার মাপ (ui_check, chromium + firefox):** ১০২৪ আর ১৪৪০px এ Home এর বাক্স, Batch এর card, Log in আর Create account এর card, আর প্রতিটার H1 এর কেন্দ্র মূল অংশের কেন্দ্র থেকে **0.0px** দূরে (sidebar খোলা বা rail, দুই অবস্থাতেই)। পাতার কেন্দ্র মানে `<main>` এর padding ছাড়া অংশ; sidebar বাদ, তাই জানালার কেন্দ্র থেকে sidebar এর অর্ধেক ডানে।
- **ফাইল বোতাম:** chromium আর firefox এ দেখতে একই (44px, Primary border আর লেখা, tint পটভূমি, Tab এ 2px focus ring)। তফাত শুধু browser এর নিজের লেখায় ("Choose File" / "No file chosen" বনাম "Browse…" / "No file selected.")। Contrast: tint এ Primary 5.68, hover এ 5.36, সাদায় border 6.29।
- **Rail:** অতিথির icon বোতাম 44 × 44 (`.btn-square` এর মাপ `is-drawer-close:` variant এ আসে না, তাই rail এ `width: 2.75rem` আলাদা করে)। লগইন করা ব্যবহারকারীর avatar rail এ লুকানোর কথা ছিল (`is-drawer-close:hidden`), কিন্তু `.sidebar-avatar` এর নিজের `display: grid` (layer এর বাইরে) জিতে যাচ্ছিল, তাই 72px এ avatar আর logout গাদাগাদি হচ্ছিল। এখন rail এ শুধু logout (আগে থেকে থাকা ভুল, এই ধাপে ঠিক করা)।

**Home এর লেখার বাক্স: চ্যাপ্টা আর চওড়া (মালিকের অনুরোধ, "আরেকটু")**
- বাক্স (`.hero-form`) সর্বোচ্চ **880px** (আগে 760px)। H1, বর্ণনা আর নিচের tab/pill আগের মতো 760px এ, মাঝখানে; শুধু বাক্স চওড়া।
- লেখার জায়গা **৪ লাইন** উঁচু (`height: 6.8em` = 4 × line-height 1.7; আগে `rows="6"` থেকে প্রায় ১৬৩px)। `resize: vertical` আছে, তাই ব্যবহারকারী টেনে বড় করতে পারে; লম্বা লেখায় ভেতরে scroll। forms.py এর `rows` বদলায় না (CSS এর height জেতে)।
- Blob: Home এ এখন বাক্সের ডান কিনারা থেকে শুরু, `max(648px, 50% + 450px)` (440 + 10); Batch এর কলাম আগের মতো `50% + 390px`।
