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
| Session key | `pending_article` (আর `pending_article_at`, `pending_article_tried`) |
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
