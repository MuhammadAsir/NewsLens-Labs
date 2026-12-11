# Design_Prompt_NewsLens_daisyUI_v4 — Bangla NewsLens: design system, frontend toolchain, Home → newspaper → flip

এই document `Claude_Code_Prompts_NewsLens_Skills_v3.md` এর সাথে একসাথে চলে। দুটোতে **ধাপের ক্রম, নাম আর ফাইল পথ হুবহু এক**। কোথাও অমিল পেলে থামো আর প্রশ্ন করো।

**ধাপ ৫ এর আগে একবার:** এই পুরো file টা repo তে `docs/DESIGN_SPEC.md` নামে রেখে আলাদা commit করো ("Add design spec")। Claude Code এই file দেখতে পায় না, repo তে না থাকলে §৩–§৬ এর রঙ আর নিয়ম তার কাছে পৌঁছায় না। `docs/DESIGN.md` ধাপ ৬ এ এর থেকে বানানো হয়, দুটো আলাদা file।

আগের সংস্করণের (`..._daisyUI.md`) সাথে যা বদলেছে তার তালিকা `Audit_Report_NewsLens.md` এ আছে।

---

## ১. মূল ক্রম (দুই document এ এক, ধাপ নম্বর বদলাবে না)

| ধাপ | কাজ | Document |
|---|---|---|
| ০ | Context: rules.md, CLAUDE.md, PROGRESS.md | A |
| ১ | Django skeleton, settings, requirements, health | A |
| ২ | Models আর admin | A |
| ৩ | Accounts আর roles | A |
| ৪ | ML service layer আর metrics ingestion | A |
| ৫ | Frontend toolchain যাচাই | **B** |
| ৬ | Design system আর left drawer | **B** |
| ৭ | Design নিয়ম rules.md এ স্থায়ী করা | **B** |
| ৮ | Prediction backend (form, view, guest session) | A |
| ৯ | History আর নিজের prediction মোছা | A |
| ১০ | Home, newspaper, flip | **B** |
| ১১ | Batch CSV | A |
| ১২ | Data Story API | A |
| ১৩ | Data Story page | A |
| ১৪ | Model card আর fresh-data page | A |
| ১৫ | Integration, security, accessibility যাচাই | A |
| ১৬ | README আর docs | A |
| ১৭ | Render deploy | A |

আগের "D0, D, D২, H" নামগুলো এখন ধাপ ৫, ৬, ৭, ১০।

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
| Session key | `pending_article` (আর `pending_article_at`) |
| Template: layout | `templates/base.html`, `templates/partials/drawer.html` |
| Template: newspaper | `templates/partials/newspaper.html` |
| CSS source | `frontend/src/app.css` |
| CSS output (commit থাকবে) | `static/css/app.built.css` |
| JS | `static/js/drawer.js`, `home.js`, `flip.js`, `plotly_theme.js` |
| Design doc | `docs/DESIGN.md` |

**বাদ গেছে:** আলাদা `tokens.css` (নিচে "Token এর একমাত্র উৎস" দেখো), `predict_text()`, `ValidatedArticleForm`।

## ৩. Token এর একমাত্র উৎস
- সব রঙ, radius, font আর মাপ থাকবে **শুধু `frontend/src/app.css` এ**: daisyUI theme block + একই file এর `:root` এ বাড়তি custom property। আর কোনো file এ হেক্স রঙ নয়।
- Plotly রঙ নেবে চলার সময় `getComputedStyle(document.documentElement).getPropertyValue("--cat-business")` ইত্যাদি থেকে (`plotly_theme.js` এ হেক্স নেই)।
- Template এ Tailwind class শুধু daisyUI/Tailwind এর নির্দিষ্ট নাম। Python বা JS এ class নাম জোড়া লাগিয়ে বানানো নিষেধ (যেমন `"bg-" + category`), কারণ Tailwind তা খুঁজে পাবে না। Category রঙ দিতে `style="--c: var(--cat-sports)"` বা `data-cat="sports"` আর app.css এ `[data-cat="sports"] { ... }`।

### Font
Google Fonts (preconnect, display=swap): Source Serif 4 (600, 700), Noto Serif Bengali (600, 700), Inter (400, 500, 600), Noto Sans Bengali (400, 500, 600)।
`--font-heading: "Source Serif 4", "Noto Serif Bengali", Georgia, serif;`
`--font-body: "Inter", "Noto Sans Bengali", system-ui, sans-serif;`
মাপ: body 1rem, small 0.875rem, h1 2rem (Home hero 3rem), h2 1.5rem, h3 1.25rem; body line-height 1.7, heading 1.3। অনুচ্ছেদ max 70ch (newspaper column ছাড়া)। বাংলায় letter-spacing বদলাবে না। সংখ্যা `tabular-nums`। ঝুঁকি: Google Fonts না পেলে system font এ ফিরবে (demo তে ইন্টারনেট দরকার)।

### রঙ (daisyUI theme নাম `newslens`, শুধু light)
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

## ৭. ধাপ ৫ — Frontend toolchain যাচাই

```
Skill: grill-me (toolchain নিয়ে প্রশ্ন)। 
উদ্দেশ্য: Tailwind v4 + daisyUI Django তে চলে, তা প্রমাণ করা। কোনো page বদলাবে না।
পূর্বশর্ত: ধাপ ১ শেষ (Django চলছে, `templates/` আছে), Node ≥ ২২ আছে (`node --version` দেখাও), আর `docs/DESIGN_SPEC.md` repo তে আছে।
সুরক্ষিত ফাইল: `newslens_predict.py`, `ml_artifacts/**`, notebook, `MODEL_CARD.md`, Asir এর `README.md` অংশ।

ধাপ ৫ করো। rules.md আগে পড়ো। docs/DESIGN_SPEC.md এর §৩, §৪ আর §৫ মেনে চলো (ফাইলটা না থাকলে থামো, ধরে নেবে না)। ওই ফাইল বদলাবে না। এই ধাপে শুধু যাচাই।

কাজের পরিধি:
১. frontend/ এ package.json, .nvmrc। install (সঠিক version pin, npm ci এর জন্য lock file)।
২. frontend/src/app.css: @import, @plugin "daisyui", @plugin "daisyui/theme" (newslens, §৩ এর মান), @source "../../templates", @source "../../static/js"।
৩. npm script build:css আর scripts/check_css.sh।
৪. templates/_toolchain_test.html (শুধু DEBUG এ, URL /_dev/toolchain/): নমুনা — drawer, menu, textarea, tabs, badge, progress, table, alert, button, card, কয়েকটা বাংলা লাইন। একটা class শুধু template এ আছে (যেমন lg:grid-cols-3) যাতে বোঝা যায় @source কাজ করছে।
৪.১. যাচাই: (ক) hex theme রঙ ঠিক আসছে; (খ) browser dark mode এ চেহারা বদলায় না; (গ) @source ছাড়া/সহ তফাত (এক মিনিটে দেখাও); (ঘ) app.built.css এর আকার।
৫. runserver চালিয়ে দেখো (সম্ভব হলে Playwright screenshot, ডেস্কটপ 1440 আর মোবাইল 360)।
৬. ফল না মিললে থামো আর আমাকে জানাও: কোন রঙ/variable কাজ করেনি।

গ্রহণযোগ্যতার শর্ত: build ত্রুটিহীন; _toolchain_test পাতায় theme রঙ ঠিক; dark mode এ অপরিবর্তিত; scripts/check_css.sh পাস; Render এ Node লাগে না (শুধু commit করা CSS)।
Test: python manage.py check; check_css.sh; DEBUG=false এ /_dev/toolchain/ 404।
প্রত্যাশিত ফল: frontend/ folder, static/css/app.built.css, ছোট রিপোর্ট (কী কাজ করল, কী না, কোন version)।
Commit: "Add Tailwind and daisyUI toolchain" (frontend/ আর built CSS আলাদা commit)। push নয়।
বাংলায় বোঝাও: Tailwind কীভাবে class খুঁজে CSS বানায় (@source), daisyUI theme কী, built CSS কেন commit।
```

---

## ৮. ধাপ ৬ — Design system আর left drawer

```
Skill: grill-me; শেষে `/unslop` (শুরুতে: "docs/DESIGN.md মেনে, এর বাইরে রঙ বা font নয়")।
উদ্দেশ্য: layout আর design ভাষা।
পূর্বশর্ত: ধাপ ৩ (login/register পাতা আছে), ধাপ ৫ পাস।
সুরক্ষিত ফাইল: ধাপ ৫ এর তালিকা; এছাড়া views/models/services বদলাবে না (শুধু template আর static)।

ধাপ ৬ করো। rules.md আর docs/DESIGN_SPEC.md এর §২ থেকে §৬ পড়ো। নতুন feature নয়।

কাজের পরিধি:
১. docs/DESIGN.md: §২–§৬ এর সব সিদ্ধান্ত হুবহু, শুরুতে "এখানে যা নেই ধরে নেওয়া যাবে না, প্রশ্ন করতে হবে।" আর "daisyUI থেকে নেওয়া" / "নিজের বানানো" দুই তালিকা।
২. frontend/src/app.css এ বাড়তি :root property আর নিজের ছোট class (drawer active দাগ, category [data-cat], pill, glow)। CSS rebuild করে commit।
৩. templates/base.html: <html lang="en" data-theme="newslens">; ব্যবহারকারীর বাংলা লেখার উপাদানে lang="bn"; Google Fonts, Bootstrap Icons, app.built.css, drawer.js, messages block, block content। আর templates/partials/drawer.html (§৫)।
৪. static/js/drawer.js (§৫: collapse, localStorage try/catch, Esc), static/js/plotly_theme.js (রঙ CSS variable থেকে, হেক্স নেই)।
৫. বিদ্যমান সব page (login, register, logout পাতা) base.html এ আনো, inline রঙ মুছো।
৬. Role অনুযায়ী item: accounts এর is_analyst helper ব্যবহার, নতুন helper বানাবে না।

গ্রহণযোগ্যতার শর্ত (UI): 360, 768, 1024, 1440px এ আড়াআড়ি scroll নেই; lg এর নিচে hamburger দিয়ে drawer খোলে, overlay বা Esc এ বন্ধ; lg তে সবসময় খোলা, collapse বোতামে 72px rail; keyboard এ সব item এ যাওয়া যায়; focus ring দেখা যায়; active এ aria-current; touch লক্ষ্য ≥ 44px; guest এ Predict গ্রুপ নেই; normal user এ Analyst গ্রুপ নেই।
Test (Django test client): guest/user/analyst/staff এ drawer এর HTML এ কোন item আছে/নেই; active এ aria-current; logout একটা POST form; scripts/check_css.sh পাস।
গ্রেপ যাচাই: tokens ছাড়া অন্য কোথাও (app.css বাদে) হেক্স রঙ নেই; Bootstrap/btn-primary/bg-light ইত্যাদি নেই; |safe নেই; class নাম জোড়া লাগানো নেই।
প্রত্যাশিত ফল: docs/DESIGN.md, base.html, drawer.html, app.built.css, drawer.js, plotly_theme.js।
Commit: ছোট ছোট (DESIGN.md; CSS; base+drawer; JS; page পরিবর্তন)। push নয়।
বাংলায় বোঝাও: drawer কীভাবে কাজ করে (checkbox + label), active item কীভাবে ঠিক হয়, token এর এক উৎস কেন, viva প্রশ্ন।
```

---

## ৯. ধাপ ৭ — Design নিয়ম rules.md এ স্থায়ী করা

```
উদ্দেশ্য: পরের সব UI ধাপ যেন DESIGN.md মানে।
পূর্বশর্ত: ধাপ ৬।
সুরক্ষিত ফাইল: শুধু rules.md ছাড়া কিছু বদলাবে না।

ধাপ ৭ করো। rules.md তে "Design নিয়ম" শিরোনামে (বাংলায়) যোগ করো:
- যেকোনো UI, template, CSS, chart বানানো বা বদলানোর আগে docs/DESIGN.md পড়বে।
- DESIGN.md তে নেই এমন রঙ, font, মাপ বা component নিজে বানাবে না। দরকার হলে প্রশ্ন করো; উত্তর পেলে আগে DESIGN.md আপডেট, তারপর কোড।
- রঙ শুধু frontend/src/app.css এ। অন্য কোথাও হেক্স নয়। Plotly রঙ CSS variable থেকে।
- Tailwind class নাম জোড়া লাগিয়ে বানাবে না। Template কোড কেবল templates/ এ।
- CSS বদলালে npm run build:css চালিয়ে static/css/app.built.css commit করবে।
- UI ধাপ শেষে /unslop; /apple-design শুধু ছোট transition (drawer, newspaper আসা, flip)।
- Skill এর পরামর্শ DESIGN.md এর সাথে না মিললে DESIGN.md জিতবে, আমাকে জানাবে।
শুধু rules.md বদলাও, commit করো ("Add design rules")।
গ্রহণযোগ্যতার শর্ত: rules.md তে অংশটি আছে; অন্য কোনো ফাইল বদলায়নি (git status দেখাও)।
```

---

## ১০. ধাপ ১০ — Home, newspaper আর flip

Backend ঠিক করেছে (ধাপ ৮): validation, session, redirect, ফল। এই ধাপ শুধু **দৃশ্য আর ছোট JS**।

```
Skill: grill-me (flow নিয়ে); শেষে `/unslop`, তারপর `/apple-design` (শুধু fade/ ৮px ওঠা আর flip)।
উদ্দেশ্য: Home এ বড় text box, ফল newspaper আকারে, flip করে উল্টো পিঠ।
পূর্বশর্ত: ধাপ ৮ (`home` view, `ArticleForm`, `prediction_detail`, guest session) আর ধাপ ৯ (history) পাস।
সুরক্ষিত ফাইল: `classify()` এর ভেতরের যুক্তি আর models বদলাবে না (প্রয়োজন হলে থামো)। ML ফাইল সুরক্ষিত।

ধাপ ১০ করো। rules.md আর docs/DESIGN.md আগে পড়ো। Backend এর লজিক (validation, session, redirect) বদলাবে না, শুধু template, CSS আর ছোট JS।

## Home (/ , template: templates/predictor/home.html)
- Hero: h1 "Paste a Bangla article. See which page it belongs on." (text-wrap: balance), বর্ণনা এক লাইন, পেছনে শুধু --glow।
- বড় box (card, radius 20px): ArticleForm এর text textarea (min-height 150px, label দৃশ্যমান না হলে sr-only, placeholder "এখানে একটি পুরো বাংলা সংবাদ paste করুন…"), ছোট লেখা "Bangla only · at least 20 words · the model reads the first 300 words" আর শব্দ গণনা (static/js/home.js, ২০ লাইন; গণনা শুধু আনুমানিক, সার্ভারের যাচাই-ই চূড়ান্ত), ডানে গোল submit বোতাম (aria-label "Classify")।
- Submit: Tamij এর সিদ্ধান্ত অনুযায়ী Enter = submit, Shift+Enter = নতুন লাইন; গোল বোতাম আর Ctrl/Cmd+Enter ও কাজ করবে। (ঝুঁকি: লম্বা লেখা টাইপ করার সময় অনিচ্ছায় submit হতে পারে। paste এ হয় না। ২০ শব্দের কম হলে শুধু error দেখায়, তাই ক্ষতি নেই। Tamij চাইলে এটা "শুধু Ctrl/Cmd+Enter" এ বদলাতে পারে, তখন DESIGN.md আগে বদলাও।)
- Error: box লাল border, নিচে ⚠ + বাংলা বার্তা (aria-describedby, aria-invalid), লেখা মুছবে না।
- Box এর নিচে pill toggle "Article | CSV batch" (daisyUI tabs; CSV batch → /predict/batch/, guest এ login) আর এক লাইনের pill note: guest এ "You can type without an account. Pressing Enter asks you to log in, and your text is kept." (বাক্যটি শুধু ধাপ ৮ এ session সংরক্ষণ কাজ করলে রাখো), login করা থাকলে "Predictions you make are saved to your History."
- সার্ভারে error "প্রক্রিয়া ব্যর্থ" (PredictionError) হলে লেখা বক্সে থাকে আর বার্তা "এখন ফল দেওয়া যাচ্ছে না, আবার চেষ্টা করুন।"

## Result (/predict/<id>/, templates/predictor/prediction_detail.html, partial: templates/partials/newspaper.html)
- উপরে ছোট এক-লাইন সারাংশ (কেটে) আর "Another article" বোতাম।
- Masthead: উপরে 3px double দাগ, মাঝে "NewsLens" (heading font), নিচে এক লাইনে বাঁয়ে তারিখ (prediction এর created_at, ইংরেজি, উদাহরণ Thursday, 10 December 2026), মাঝে "The page for your article", ডানে model নাম (ModelVersion.name যেমন আছে, লম্বা হলে কাটা + title attribute; নাম নিজে বানাবে না)।
- Lead: category label (বিন্দু + নাম, বড় হাতের, নিচে ওই রঙের 3px দাগ), "NN% sure", শিরোনাম = user এর লেখার প্রথম বাক্য (view/template tag এ গণনা: প্রথম "।", "?", "!" বা নতুন লাইন পর্যন্ত, সর্বোচ্চ 160 অক্ষর; নিজে শিরোনাম বানাবে না; নিচে ছোট লেখা "The headline is the first sentence of your own text. NewsLens does not write headlines."), তারপর পুরো লেখা দুই column এ (Tailwind columns-2, ছোট screen এ 1, column rule 1px base-300, 16px, line-height 1.95)।
- Aside "Other sections": বাকি ৬ category, প্রতিটায় বিন্দু + নাম + %, ছোট bar, "No article in this section"। Probability সার্ভার থেকে (prediction.probabilities), JS এ গণনা নয়।
- Warnings: prediction.warnings যেমন আছে (--warning), নিজে নতুন সীমা বা বার্তা নয়।
- "Flip the page" বোতাম (ধাপ নিচে)।
- আসার animation: opacity + 8px নিচ থেকে, 250ms, prefers-reduced-motion এ বন্ধ।
- ব্যবহারকারীর লেখা শুধু autoescape এ ({{ }}), |safe নয়।

## Flip (static/js/flip.js, ৩০ লাইনের মধ্যে)
- দুই পিঠ একই grid cell (grid-area: 1/1) যাতে উচ্চতা বড়টার সমান হয়। CSS 3D rotateY(180deg), backface-visibility: hidden, 500ms, বোতাম চাপলে .is-flipped টগল (hover এ নয়), বোতামে aria-pressed, লুকানো পিঠে inert + aria-hidden, ফোকাস নতুন পিঠের heading এ যায়।
- prefers-reduced-motion: ঘোরা নেই, শুধু fade। JS বন্ধ থাকলে দুই পিঠ উপর-নিচে দেখাবে (progressive fallback)।
- উল্টো পিঠ "Behind the page": (১) "What NN% means" (মডেলের নিজের score, নিশ্চয়তা নয়; fresh news এ ভুল prediction এও উচ্চ confidence পেয়েছে, সংখ্যা MODEL_CARD বা metrics থেকে, hardcode নয়); (২) "What the model read": word_count, ৩০০ এর বেশি হলে কত বাদ (সংখ্যা prediction.word_count থেকে, 300 settings থেকে/ model_config.max_len); (৩) "The model": ModelVersion এর নাম, test accuracy, fresh accuracy (DB থেকে); (৪) "Be careful when": লেখা ছোট, মিশ্র বিষয়, নতুন খবর; Model Card এর link; "Flip back" বোতাম।
- "কেন এই category" ব্যাখ্যা বা top words বানাবে না।
- Safari এ বাংলা লেখা 3D transform এ ঝাপসা হয় কিনা: Chrome আর Firefox এ screenshot দিয়ে দেখো; Safari না থাকলে স্পষ্ট লিখে দাও "Safari যাচাই হয়নি"।

গ্রহণযোগ্যতার শর্ত (UI): 360/768/1024/1440 এ আড়াআড়ি scroll নেই; কীবোর্ডে textarea → submit → flip → flip back চলে; screen reader এ flip বোতামের অবস্থা ঘোষিত হয়; reduced-motion এ ঘোরা নেই; লেখা ≥ 4.5:1; 300 শব্দের বেশি লেখায় warning দেখা যায়; খুব লম্বা article (১৫,০০০ অক্ষর) এ layout ভাঙে না।
Test: Django test client — guest এ Home 200 আর form আছে; login করা user এ prediction_detail এ newspaper partial, ৭টা category নাম, aria-pressed; অন্যের prediction 404 (ধাপ ৮ এর test আবার চলে); লেখার HTML escape (<script> দিলে বাইরে আসে না); scripts/check_css.sh পাস।
প্রত্যাশিত ফল: home.html, prediction_detail.html, newspaper.html, home.js, flip.js, CSS rebuild, screenshot তালিকা।
Commit: (home), (newspaper), (flip), (CSS rebuild) আলাদা। push নয়।
বাংলায় বোঝাও: flip কীভাবে কাজ করে (CSS 3D + inert), কেন শিরোনাম বানাই না, viva প্রশ্ন, কী যাচাই হয়নি।
```

## ১১. UI-এর গ্রহণযোগ্যতার তালিকা (শেষে ধাপ ১৫ এ আবার মেলানো হবে)
- [ ] ৩৬০/৭৬৮/১০২৪/১৪৪০px এ কোথাও আড়াআড়ি scroll নেই।
- [ ] কীবোর্ড দিয়ে সব কাজ (drawer, form, flip, table filter)।
- [ ] দৃশ্যমান focus ring, সব ক্লিকযোগ্য ≥ 44px।
- [ ] প্রতিটা form field এ label, error `aria-describedby`।
- [ ] reduced-motion এ কোনো ঘোরা/উঠা নেই।
- [ ] `app.css` ছাড়া কোথাও হেক্স রঙ নেই।
- [ ] category সবসময় নামসহ; রঙ একা অর্থ বহন করে না।
- [ ] dark mode চালু করলেও চেহারা বদলায় না।
- [ ] `scripts/check_css.sh` পাস।

## ১২. যা যাচাই করা হয়নি
- হেক্স রঙ daisyUI theme এ ঠিক আসে কিনা (ধাপ ৫ এ যাচাই)।
- Safari এ বাংলা লেখা flip এর সময় (যন্ত্র নেই)।
- Google Fonts/CDN বন্ধ থাকলে চেহারা (শুধু fallback font এ ফিরবে)।
