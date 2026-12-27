// UI check with Playwright: step 10 (Home -> newspaper -> flip), step 13 (Data Story), step 14 (Model Card, Fresh-data)
// U2 (History, Batch CSV, Log in: no side scroll, 44px targets, visible focus, Danger errors)
// and U3 (the Data Story dashboard: 7 charts with the donut, Model Card and Fresh-data cards).
// Layout fix: Home, Batch, Log in and Create account are centred in the content area, the Batch file button,
// and the sidebar's guest buttons (open and on the 72px rail).
// Not a unit test: it drives a running site.
//
// How to run (Playwright is NOT in frontend/package.json on purpose):
//   1. Install Playwright in any folder outside the repo, for example:
//        mkdir C:\tools\pw && cd C:\tools\pw && npm init -y && npm i playwright@1.66.0
//        npx playwright install chromium firefox
//   2. Start the site with a database that has a seeded model and a user:
//        set DEBUG=true
//        python manage.py migrate && python manage.py seed_model_version
//        python manage.py create_demo_users --password <pw>
//        python manage.py runserver 8000
//   3. From the repo root:
//        set PLAYWRIGHT_DIR=C:\tools\pw
//        node scripts/ui_check.mjs --base http://127.0.0.1:8000 --user demo_user --password <pw>
//      Options: --out <folder for screenshots> (default: <temp>/newslens-ui-check), --browsers chromium,firefox,
//               --pages home,result,story,modelcard,fresh,history,batch,login (default: all; story, modelcard and login need no login),
//               --analyst <user with the analyst role, same password> (default demo_analyst, for fresh)
// It prints OK/FAIL per check and exits with 1 if anything failed. It creates a few predictions for the user.
import { createRequire } from "node:module";
import { mkdirSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const arg = (name, fallback) => { const i = process.argv.indexOf(`--${name}`); return i > 0 ? process.argv[i + 1] : fallback; };
const BASE = arg("base", "http://127.0.0.1:8000"), USER = arg("user", "demo_user"), PASSWORD = arg("password");
const OUT = arg("out", join(tmpdir(), "newslens-ui-check")), BROWSERS = arg("browsers", "chromium,firefox").split(",");
const PAGES = arg("pages", "home,result,story,modelcard,fresh,history,batch,login").split(","), ANALYST = arg("analyst", "demo_analyst");
if (!process.env.PLAYWRIGHT_DIR || (!PASSWORD && PAGES.some((p) => !["story", "modelcard", "login"].includes(p)))) {
  console.error("Set PLAYWRIGHT_DIR and pass --password (see the comment at the top of this file).");
  process.exit(2);
}
const playwright = createRequire(join(process.env.PLAYWRIGHT_DIR, "package.json"))("playwright");
mkdirSync(OUT, { recursive: true });

let failures = 0;
const check = (ok, label) => { if (!ok) failures++; console.log(`${ok ? "OK  " : "FAIL"} ${label}`); };
const WORDS = "ক্রিকেট আজ ম্যাচ এই মাঠ সেই দল ও খেলোয়াড় এবং জয় কিন্তু গোল তাই টুর্নামেন্ট খুব কোচ নতুন দর্শক বড়".split(" ");
const bangla = (n) => Array.from({ length: n }, (_, i) => WORDS[i % WORDS.length]).join(" ");
const WIDTHS = [360, 768, 1024, 1440];
const noSideScroll = (page) => page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth);
const homeUrl = (url) => url.pathname === "/";
const wordCount = (page) => page.textContent("[data-word-count]");

async function login(page, user = USER) {
  await page.goto(`${BASE}/login/`);
  await page.fill("#id_username", user);
  await page.fill("#id_password", PASSWORD);
  await page.click("form.form-fields button[type=submit]");
  await page.waitForURL((url) => !url.pathname.startsWith("/login/"));
}

async function classify(page, text) {  // logged in: type and press Enter, wait for the result page
  await page.goto(`${BASE}/`);
  await page.fill("#id_text", text);
  await page.press("#id_text", "Enter");
  await page.waitForURL(/\/predict\/\d+\/$/);
}

async function homeChecks(browser, name) {
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await ctx.newPage();
  for (const w of WIDTHS) {
    await page.setViewportSize({ width: w, height: 900 });
    await page.goto(`${BASE}/`);
    check(await noSideScroll(page), `${name} ${w}px: Home has no horizontal scroll`);
    await page.screenshot({ path: join(OUT, `${name}_home_${w}.png`), fullPage: true });
  }
  await centreChecks(page, name, "Home", "/", "main .hero-form");
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto(`${BASE}/`);
  await page.fill("#id_text", "১২৩ ৪৫৬");
  check((await wordCount(page)) === "0 Bangla words", `${name}: "১২৩ ৪৫৬" counts 0 words`);
  await page.fill("#id_text", bangla(20));
  check((await wordCount(page)) === "20 Bangla words", `${name}: 20 Bangla words counted`);

  await page.press("#id_text", "Shift+Enter");
  check((await page.inputValue("#id_text")).endsWith("\n") && new URL(page.url()).pathname === "/", `${name}: Shift+Enter adds a new line`);

  const composing = await page.evaluate(() => {
    const e = new KeyboardEvent("keydown", { key: "Enter", isComposing: true, bubbles: true, cancelable: true });
    document.querySelector("#id_text").dispatchEvent(e);
    return e.defaultPrevented;
  });
  await page.waitForTimeout(300);
  check(!composing && new URL(page.url()).pathname === "/", `${name}: Enter during IME composition does not submit`);

  // Both Enters and the state read happen in one evaluate: the submit handler runs at once, before the page leaves.
  // (Playwright cannot evaluate while a navigation is pending, and page.press waits for the navigation.)
  let posts = 0;
  await page.route(homeUrl, (route) => { if (route.request().method() === "POST") posts++; route.continue(); });
  const busy = await page.evaluate(() => {
    const box = document.querySelector("#id_text"), b = document.querySelector("[data-submit]");
    const enter = () => box.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", bubbles: true, cancelable: true }));
    enter();
    const state = [b.disabled, b.getAttribute("aria-label")];
    enter();  // a second Enter right after the first
    return state;
  });
  await page.waitForURL(/\/login\/\?next=\/$/);
  check(busy[0] && busy[1] === "Classifying…", `${name}: button is disabled and says "Classifying…" after submit`);
  check(posts === 1, `${name}: two Enters send one POST (got ${posts})`);
  await page.unroute(homeUrl);

  await page.goBack();
  await page.waitForURL(`${BASE}/`);
  const back = await page.evaluate(() => { const b = document.querySelector("[data-submit]"); return [b.disabled, b.getAttribute("aria-label")]; });
  check(!back[0] && back[1] === "Classify", `${name}: after Back the button works again`);
  const pageshow = await page.evaluate(() => {
    const b = document.querySelector("[data-submit]"); b.disabled = true;
    window.dispatchEvent(new PageTransitionEvent("pageshow", { persisted: true }));
    return b.disabled;
  });
  check(!pageshow, `${name}: pageshow (bfcache) turns the button back on`);
  await ctx.close();

  const phone = await browser.newContext({ viewport: { width: 360, height: 800 }, hasTouch: true, isMobile: name === "chromium" });
  const p = await phone.newPage();
  await p.goto(`${BASE}/`);
  const coarse = await p.evaluate(() => matchMedia("(pointer: coarse)").matches);
  if (coarse) {
    await p.fill("#id_text", bangla(20));
    await p.press("#id_text", "Enter");
    await p.waitForTimeout(300);
    check((await p.inputValue("#id_text")).endsWith("\n") && new URL(p.url()).pathname === "/", `${name} touch: Enter is a new line`);
    await p.press("#id_text", "Control+Enter");
    await p.waitForURL(/\/login\//);
    check(true, `${name} touch: Ctrl+Enter submits`);
  } else {
    console.log(`SKIP ${name} touch: this browser does not report pointer: coarse here`);
  }
  await phone.close();
}

async function resultChecks(browser, name) {
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await ctx.newPage();
  await login(page);
  await classify(page, bangla(400));
  const url = page.url();
  check((await page.textContent("main")).includes("Only the first 300 of 400 words were read."), `${name}: over 300 words shows the warning`);
  for (const w of WIDTHS) {
    await page.setViewportSize({ width: w, height: 900 });
    check(await noSideScroll(page), `${name} ${w}px: result page has no horizontal scroll`);
    await page.screenshot({ path: join(OUT, `${name}_result_${w}.png`), fullPage: true });
  }
  await page.setViewportSize({ width: 1440, height: 900 });

  await page.focus("[data-flip-toggle]");
  await page.keyboard.press("Enter");
  await page.waitForTimeout(600);
  const flipped = await page.evaluate(() => ({
    pressed: document.querySelector("[data-flip-toggle]").getAttribute("aria-pressed"),
    focus: document.activeElement.id,
    frontInert: document.querySelector('[data-side="front"]').inert,
    frontHidden: document.querySelector('[data-side="front"]').getAttribute("aria-hidden"),
    frontPainted: getComputedStyle(document.querySelector('[data-side="front"]')).visibility,
    heights: ["front", "back"].map((s) => Math.round(document.querySelector(`[data-side="${s}"] > .newspaper`).getBoundingClientRect().height)),
  }));
  check(flipped.frontPainted === "hidden" && flipped.heights[0] === flipped.heights[1],
    `${name}: the turned front is not painted and the back sheet is as tall as the front (${flipped.heights})`);
  check(flipped.pressed === "true" && flipped.focus === "back-title" && flipped.frontInert && flipped.frontHidden === "true",
    `${name}: keyboard flip sets aria-pressed, moves focus to "Behind the page", front is inert`);
  await page.screenshot({ path: join(OUT, `${name}_flipped_1440.png`) });
  await page.focus("[data-flip-back]");
  await page.keyboard.press("Enter");
  await page.waitForTimeout(600);
  const unflipped = await page.evaluate(() => [document.querySelector("[data-flip-toggle]").getAttribute("aria-pressed"), document.activeElement.id]);
  check(unflipped[0] === "false" && unflipped[1] === "front-title", `${name}: Flip back returns focus to the headline`);
  await page.screenshot({ path: join(OUT, `${name}_front_1440.png`) });

  const long = bangla(3000).slice(0, 15000);  // a normal article of 15,000 characters
  for (const [label, text] of [["a 15,000-character article", long], ["one unbroken 2,000-character string", bangla(30) + " " + "ক".repeat(2000)]]) {
    await classify(page, text);
    for (const w of [360, 1440]) {
      await page.setViewportSize({ width: w, height: 900 });
      check(await noSideScroll(page), `${name} ${w}px: ${label} does not break the layout`);
    }
    await page.setViewportSize({ width: 1440, height: 900 });
  }
  await ctx.close();

  const calm = await browser.newContext({ viewport: { width: 1440, height: 900 }, reducedMotion: "reduce" });
  const c = await calm.newPage();
  await login(c);
  await c.goto(url);
  await c.click("[data-flip-toggle]");
  await c.waitForTimeout(400);
  const motion = await c.evaluate(() => [getComputedStyle(document.querySelector(".flip-inner")).transform,
    getComputedStyle(document.querySelector(".newspaper-enter")).animationName]);
  check(motion[0] === "none" && motion[1] === "none", `${name}: reduced motion has no turn and no rise (${motion})`);
  await calm.close();

  const nojs = await browser.newContext({ viewport: { width: 1440, height: 900 }, javaScriptEnabled: false });
  const n = await nojs.newPage();
  await login(n);
  await n.goto(url);
  const stacked = await n.evaluate(() => {
    const f = document.querySelector('[data-side="front"]').getBoundingClientRect(), b = document.querySelector('[data-side="back"]').getBoundingClientRect();
    return b.top >= f.bottom && document.querySelector("[data-flip-toggle]").hidden;
  });
  check(stacked, `${name}: without JS both sides are shown one under the other, no flip button`);
  await nojs.close();
}

async function storyChecks(browser, name) {
  const chartsDrawn = (page) => page.waitForFunction(
    () => [...document.querySelectorAll("[data-chart]")].every((el) => el.querySelector(".main-svg")), null, { timeout: 30000 });
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await ctx.newPage();
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
  await page.goto(`${BASE}/story/`);
  await chartsDrawn(page);
  const boxes = await page.evaluate(() => [...document.querySelectorAll("[data-chart]")].map((el) => !el.querySelector(".story-chart-fallback")));
  check(boxes.length === 7 && boxes.every(Boolean), `${name}: Data Story draws 7 charts (6 and the U3 donut)`);
  const donut = await page.evaluate(() => ({
    middle: [...document.querySelectorAll('[data-chart="category-balance"] .annotation-text')].map((t) => t.textContent),
    total: document.querySelector("[data-balance-total]").textContent,
    target: !!document.querySelector(document.querySelector("#category-balance .card-link").getAttribute("href")),
  }));
  check(donut.middle[0] === donut.total && donut.middle[1] === "articles" && !donut.middle.join().includes("%"),
    `${name}: the donut's middle shows the real total (${donut.middle.join(" ")}), not "~25% per class"`);
  check(donut.target, `${name}: "View Details" goes to a part of the page that exists`);
  check(await page.evaluate(() => [...document.querySelectorAll("[data-apply]")].every((b) => b.hidden)), `${name}: with JS the Apply buttons are hidden`);

  for (const w of WIDTHS) {
    await page.setViewportSize({ width: w, height: 900 });
    await page.waitForTimeout(500);  // Plotly resizes on the window resize event
    const inside = await page.evaluate(() => [...document.querySelectorAll("[data-chart]")].every((el) => {
      const frame = el.parentElement.classList.contains("overflow-x-auto") ? el.parentElement : el.querySelector(".main-svg");
      const chart = frame.getBoundingClientRect(), card = el.closest("section").getBoundingClientRect();  // the heatmap may scroll inside its frame
      return chart.left >= card.left - 1 && chart.right <= card.right + 1;
    }));
    check(await noSideScroll(page) && inside, `${name} ${w}px: Data Story has no horizontal scroll and every chart fits its card`);
    await page.screenshot({ path: join(OUT, `${name}_story_${w}.png`), fullPage: true });
  }
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.waitForTimeout(500);

  // Each heatmap cell's text is whichever of white and ink has more contrast on that cell (colours from the CSS tokens).
  const heat = await page.evaluate(() => {
    const css = (n) => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
    const probe = document.createElement("span"); document.body.append(probe);
    const rgb = (c) => { probe.style.color = c; return getComputedStyle(probe).color.match(/\d+/g).slice(0, 3).map(Number); };
    const lum = (c) => { const [r, g, b] = c.map((v) => { v /= 255; return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
    const ratio = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((m, n) => n - m); return (x + 0.05) / (y + 0.05); };
    const light = rgb(css("--color-base-100")), dark = rgb(css("--color-primary"));
    const white = rgb(css("--color-primary-content")), ink = rgb(css("--color-base-content"));
    const cells = [...document.querySelectorAll('[data-chart="confusion-matrix"] .annotation-text')].map((t) => {
      const pct = parseFloat(t.textContent), cell = light.map((v, i) => Math.round(v + (dark[i] - v) * pct / 100));
      const want = ratio(white, cell) > ratio(ink, cell) ? white : ink;
      return rgb(getComputedStyle(t).fill).join() === want.join();
    });
    probe.remove();
    return { count: cells.length, good: cells.filter(Boolean).length };
  });
  check(heat.count === 49 && heat.good === 49, `${name}: heatmap text takes the better of white and ink on each cell (${heat.good} of ${heat.count})`);

  const lengths = (query) => page.waitForResponse((r) => r.url().includes("/api/story/article-length-bins/") && r.url().includes(query));
  await Promise.all([lengths("category=Sports"), page.selectOption("#lengths-category", "Sports")]);
  await Promise.all([lengths("bin=100"), page.selectOption("#lengths-bin", "100")]);
  await page.waitForTimeout(300);
  const after = await page.evaluate(() => ({
    rows: document.querySelectorAll("[data-length-rows] tr[data-bin]").length,
    url: location.search + location.hash,
    bar: getComputedStyle(document.querySelector('[data-chart="article-length-bins"] .point path')).fill,
    sports: getComputedStyle(document.documentElement).getPropertyValue("--cat-sports").trim(),
  }));
  const hex = (rgb) => "#" + rgb.match(/\d+/g).slice(0, 3).map((n) => Number(n).toString(16).padStart(2, "0")).join("").toUpperCase();
  check(after.rows === 15 && after.url.includes("lengths_category=Sports") && after.url.includes("lengths_bin=100") && after.url.endsWith("#article-lengths"),
    `${name}: length controls redraw the table and update the URL (${after.rows} rows, ${after.url})`);
  check(hex(after.bar) === after.sports.toUpperCase(), `${name}: one category draws the bars in its colour (${hex(after.bar)})`);

  await Promise.all([page.waitForResponse((r) => r.url().includes("/api/story/top-words/?category=Crime")), page.selectOption("#words-category", "Crime")]);
  await page.waitForTimeout(300);
  const api = await page.evaluate(() => fetch("/api/story/top-words/?category=Crime").then((r) => r.json()));
  const first = await page.textContent("[data-word-rows] tr td");
  check(first === api.words[0].word, `${name}: top words follow the category (${first})`);

  await page.reload();
  await chartsDrawn(page);
  const kept = await page.evaluate(() => [document.querySelector("#lengths-category").value, document.querySelector("#lengths-bin").value,
    document.querySelector("#words-category").value, document.querySelectorAll("[data-length-rows] tr[data-bin]").length]);
  check(kept.join() === "Sports,100,Crime,15", `${name}: a reload keeps the choices from the URL (${kept})`);
  check(errors.length === 0, `${name}: no script errors on the Data Story (${errors.join(" | ")})`);
  await targetsAndFocus(page, name, "Data Story");
  await ctx.close();

  const blocked = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const b = await blocked.newPage();
  await b.route("**/plotly.min.js", (route) => route.abort());
  await b.goto(`${BASE}/story/`);
  await b.waitForTimeout(1500);
  const fallbacks = await b.evaluate(() => [...document.querySelectorAll(".story-chart-fallback")].filter((p) => p.offsetParent).length);
  check(fallbacks === 7, `${name}: without Plotly each chart box says it could not load (${fallbacks})`);
  const numbers = await b.evaluate(() => document.querySelectorAll("details table tbody tr").length);
  check(numbers > 0, `${name}: without Plotly the numbers tables are still there (${numbers} rows)`);
  await blocked.close();

  const nojs = await browser.newContext({ viewport: { width: 360, height: 800 }, javaScriptEnabled: false });
  const n = await nojs.newPage();
  await n.goto(`${BASE}/story/`);
  await n.selectOption("#lengths-bin", "100");
  await Promise.all([n.waitForURL(/lengths_bin=100/), n.click('[data-story-form="article-length-bins"] [data-apply]')]);
  const plain = await n.evaluate(() => ({
    rows: document.querySelectorAll("[data-length-rows] tr[data-bin]").length, hash: location.hash,
    scroll: document.documentElement.scrollWidth <= window.innerWidth,
  }));
  check(plain.rows === 15 && plain.hash === "#article-lengths" && plain.scroll,
    `${name} 360px: without JS, Apply reloads the table at #article-lengths (${plain.rows} rows)`);
  const nojsTables = await n.evaluate(() => ({
    overview: document.querySelectorAll("#split-counts tbody tr").length,
    donut: document.querySelector("[data-balance-total]").textContent,
    quick: document.querySelector('[data-quick="ratio"]').textContent,
  }));
  check(nojsTables.overview === 3 && /\d/.test(nojsTables.donut) && /%/.test(nojsTables.quick),
    `${name} 360px: without JS the split table, the donut's numbers and Quick Info are there (${JSON.stringify(nojsTables)})`);
  await n.screenshot({ path: join(OUT, `${name}_story_nojs_360.png`), fullPage: true });
  await nojs.close();
}

async function widthChecks(page, name, label) {
  for (const w of WIDTHS) {
    await page.setViewportSize({ width: w, height: 900 });
    await page.waitForTimeout(500);
    check(await noSideScroll(page), `${name} ${w}px: ${label} has no horizontal scroll`);
    await page.screenshot({ path: join(OUT, `${name}_${label.toLowerCase().replace(/\W+/g, "-")}_${w}.png`), fullPage: true });
  }
}

async function modelCardChecks(browser, name) {
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await ctx.newPage();
  const errors = [], api = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
  page.on("request", (r) => { if (r.url().includes("/api/story/")) api.push(new URL(r.url()).pathname); });
  await page.goto(`${BASE}/model-card/`);
  await page.waitForFunction(() => document.querySelector('[data-chart="model-comparison"] .main-svg'), null, { timeout: 30000 });
  check(true, `${name}: Model Card draws the comparison chart`);
  check(api.length === 1 && api[0] === "/api/story/model-comparison/", `${name}: Model Card asks the API for that chart only (${api.join(", ")})`);
  const yRange = await page.evaluate(() => document.querySelector('[data-chart="model-comparison"]').layout.yaxis.range);
  check(yRange[0] === 0, `${name}: comparison y axis starts at 0`);
  await widthChecks(page, name, "Model Card");
  await page.setViewportSize({ width: 1440, height: 900 });
  await targetsAndFocus(page, name, "Model Card");
  check(errors.length === 0, `${name}: Model Card has no console errors ${errors.join(" | ")}`);
  await ctx.close();
}

async function freshChecks(browser, name) {
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await ctx.newPage();
  await login(page, ANALYST);
  const response = await page.goto(`${BASE}/predict/fresh/`);
  check(response.status() === 200, `${name}: Fresh-data is 200 for ${ANALYST}`);
  check(await page.locator("[data-fresh-row]").count() > 0, `${name}: Fresh-data lists rows`);
  await widthChecks(page, name, "Fresh-data");
  await page.setViewportSize({ width: 1440, height: 900 });
  await targetsAndFocus(page, name, "Fresh-data");
  await ctx.close();
}

// U2 (DESIGN.md U.10): every control in <main> is at least 44px high, and Tab shows a focus ring.
async function targetsAndFocus(page, name, label) {
  const small = await page.evaluate(() => [...document.querySelectorAll(
    "main a.btn, main button:not([hidden]), main .tab, main .cell-link, main .card-link, main input:not([type=hidden]), main select, main textarea")]
    .filter((el) => el.offsetParent && el.getBoundingClientRect().height < 44)
    .map((el) => `${el.tagName.toLowerCase()} "${(el.textContent || el.name).trim().slice(0, 20)}" ${Math.round(el.getBoundingClientRect().height)}px`));
  check(small.length === 0, `${name}: ${label} controls are at least 44px high ${small.join(", ")}`);
  await page.focus("main a, main button, main input:not([type=hidden])");
  await page.keyboard.press("Tab");
  const ring = await page.evaluate(() => {
    const cs = getComputedStyle(document.activeElement);
    return document.activeElement.matches(":focus-visible") && cs.outlineStyle !== "none" && parseFloat(cs.outlineWidth) >= 2;
  });
  check(ring, `${name}: ${label} shows a focus ring on Tab`);
}

// Layout fix: at 1024px and wider the box's centre is within 2px of the content area's centre
// (<main> without its padding; the sidebar is not part of the page). The numbers are printed.
async function centreChecks(page, name, label, path, box) {
  for (const w of WIDTHS.filter((x) => x >= 1024)) {
    await page.setViewportSize({ width: w, height: 900 });
    await page.goto(`${BASE}${path}`);
    const m = await page.evaluate((sel) => {
      const main = document.querySelector("main"), cs = getComputedStyle(main), r = main.getBoundingClientRect();
      const left = r.left + parseFloat(cs.paddingLeft), right = r.right - parseFloat(cs.paddingRight);
      const b = document.querySelector(sel).getBoundingClientRect(), h1 = document.querySelector("main h1").getBoundingClientRect();
      return { page: (left + right) / 2, box: (b.left + b.right) / 2, h1: (h1.left + h1.right) / 2, width: b.width, window: innerWidth / 2 };
    }, box);
    const off = Math.abs(m.box - m.page), offH1 = Math.abs(m.h1 - m.page);
    check(off <= 2 && offH1 <= 2, `${name} ${w}px: ${label} is centred (content centre ${m.page.toFixed(1)}, box ${m.box.toFixed(1)} ` +
      `[off ${off.toFixed(1)}px, ${Math.round(m.width)}px wide], title ${m.h1.toFixed(1)} [off ${offH1.toFixed(1)}px]; window centre ${m.window})`);
  }
}

// Layout fix: guests get "Log In" and "Create Account" at the foot of the sidebar; on the 72px rail
// they are 44px icon buttons with an aria-label, still reachable with Tab.
async function sidebarGuestChecks(page, name) {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto(`${BASE}/`);
  const read = () => page.evaluate(() => [...document.querySelectorAll(".sidebar-guest a")].map((a) => {
    const r = a.getBoundingClientRect();
    const box = a.parentElement, cs = getComputedStyle(box);
    const inner = box.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight);
    return { label: a.getAttribute("aria-label"), w: Math.round(r.width), h: Math.round(r.height), inner: Math.round(inner),
             shown: r.width > 0 && getComputedStyle(a).visibility !== "hidden" };
  }));
  // The open/closed state is remembered between pages, so set it here; then wait out the width transition.
  const setOpen = async (open) => {
    if (await page.isChecked("#app-drawer") !== open) await page.click(".sidebar-collapse");
    await page.waitForTimeout(600);
  };
  await setOpen(false);
  const rail = await read();
  check(rail.length === 2 && rail.every((b) => b.shown && b.w === 44 && b.h === 44 && b.label),
    `${name}: on the rail the guest buttons are 44px icons with a label ${JSON.stringify(rail)}`);
  await page.focus(".sidebar-guest a");
  await page.keyboard.press("Shift+Tab");
  await page.keyboard.press("Tab");
  const ring = await page.evaluate(() => {
    const el = document.activeElement, cs = getComputedStyle(el);
    return el.closest(".sidebar-guest") && el.matches(":focus-visible") && cs.outlineStyle !== "none" && parseFloat(cs.outlineWidth) >= 2;
  });
  check(!!ring, `${name}: a rail guest button shows a focus ring on Tab`);
  await setOpen(true);
  const open = await read();
  check(open.length === 2 && open.every((b) => b.shown && b.w === b.inner && b.w > 44 && b.h >= 44),
    `${name}: in the open sidebar the guest buttons are full width ${JSON.stringify(open)}`);
}

// Layout fix: the Batch file button is a 44px Primary outline button and shows a focus ring on Tab.
async function fileButtonChecks(page, name) {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto(`${BASE}/predict/batch/`);
  await page.focus("main form.form-fields input[type=file]");
  await page.keyboard.press("Shift+Tab");
  await page.keyboard.press("Tab");
  const r = await page.evaluate(() => {
    const el = document.activeElement, cs = getComputedStyle(el);
    const btn = getComputedStyle(el, "::file-selector-button");
    const probe = document.createElement("span"); probe.style.color = "var(--color-primary)"; document.body.append(probe);
    const primary = getComputedStyle(probe).color; probe.remove();
    return { file: el.type === "file", h: Math.round(el.getBoundingClientRect().height), ring: el.matches(":focus-visible") && cs.outlineStyle !== "none",
             border: btn.borderTopColor === primary, colour: btn.color === primary };
  });
  check(r.file && r.h >= 44 && r.ring && r.border && r.colour, `${name}: the Batch file button is 44px, Primary outline, focus ring on Tab ${JSON.stringify(r)}`);
}

async function pageChecks(page, name, label, path) {
  for (const w of WIDTHS) {
    await page.setViewportSize({ width: w, height: 900 });
    await page.goto(`${BASE}${path}`);
    check(await noSideScroll(page), `${name} ${w}px: ${label} has no horizontal scroll`);
    await page.screenshot({ path: join(OUT, `${name}_${label.toLowerCase().replace(/\W+/g, "-")}_${w}.png`), fullPage: true });
  }
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto(`${BASE}${path}`);
  await targetsAndFocus(page, name, label);
}

async function historyChecks(browser, name) {
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await ctx.newPage();
  await login(page);
  await classify(page, bangla(40));  // at least one row in the table
  await pageChecks(page, name, "History", "/predict/history/");
  check(await page.locator("main table .cell-link").count() > 0, `${name}: History lists predictions`);
  await ctx.close();
}

async function batchChecks(browser, name) {
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await ctx.newPage();
  await login(page);
  const file = join(OUT, "ui_check_batch.csv");  // one good row and one too short, so the error cell shows
  writeFileSync(file, `text\n"${bangla(30)}"\n"${bangla(5)}"\n`);
  await page.goto(`${BASE}/predict/batch/`);
  await page.setInputFiles("input[type=file]", file);
  await page.click("form.form-fields button[type=submit]");
  await page.waitForURL(/\/predict\/batch\/\d+\/$/);
  const job = new URL(page.url()).pathname;
  check(await page.locator(".page-head .badge-success").count() === 1, `${name}: a finished job shows the Success badge`);
  const errorCell = await page.evaluate(() => {
    const el = document.querySelector("main td .text-error");
    const danger = getComputedStyle(document.documentElement).getPropertyValue("--color-error").trim();
    const probe = document.createElement("span"); probe.style.color = danger; document.body.append(probe);
    const same = el && getComputedStyle(el).color === getComputedStyle(probe).color; probe.remove();
    return !!el && el.textContent.trim().startsWith("⚠") && same;
  });
  check(errorCell, `${name}: a row error starts with ⚠ in the Danger colour`);
  await pageChecks(page, name, "Batch CSV", "/predict/batch/");
  await centreChecks(page, name, "Batch CSV", "/predict/batch/", "main .page-column .card");
  await fileButtonChecks(page, name);
  await pageChecks(page, name, "Batch job", job);
  await ctx.close();
}

async function loginChecks(browser, name) {
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await ctx.newPage();
  await pageChecks(page, name, "Log in", "/login/");
  await page.fill("#id_username", "nobody-here");
  await page.fill("#id_password", "wrong-password-1");
  await page.click("form.form-fields button[type=submit]");
  const error = await page.evaluate(() => {
    const el = document.querySelector(".form-fields .errorlist li");
    if (!el) return null;
    const danger = getComputedStyle(document.documentElement).getPropertyValue("--color-error").trim();
    const probe = document.createElement("span"); probe.style.color = danger; document.body.append(probe);
    const same = getComputedStyle(el).color === getComputedStyle(probe).color; probe.remove();
    return { icon: getComputedStyle(el, "::before").content, same };
  });
  check(error && error.icon.includes("⚠") && error.same, `${name}: a wrong password shows ⚠ and the message in the Danger colour`);
  await centreChecks(page, name, "Log in", "/login/", "main .page-center-inner .card");
  await pageChecks(page, name, "Create account", "/register/");
  await centreChecks(page, name, "Create account", "/register/", "main .page-center-inner .card");
  await sidebarGuestChecks(page, name);
  await ctx.close();
}

for (const name of BROWSERS) {
  const browser = await playwright[name].launch();
  if (PAGES.includes("home")) await homeChecks(browser, name);
  if (PAGES.includes("result")) await resultChecks(browser, name);
  if (PAGES.includes("story")) await storyChecks(browser, name);
  if (PAGES.includes("modelcard")) await modelCardChecks(browser, name);
  if (PAGES.includes("fresh")) await freshChecks(browser, name);
  if (PAGES.includes("history")) await historyChecks(browser, name);
  if (PAGES.includes("batch")) await batchChecks(browser, name);
  if (PAGES.includes("login")) await loginChecks(browser, name);
  await browser.close();
}
console.log(`\nscreenshots: ${OUT}\nfailures: ${failures}`);
process.exit(failures ? 1 : 0);
