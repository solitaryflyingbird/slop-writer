// 언어.test.js — 화면 말(ko · en · ja · zh)을 진짜 크롬에서 본다(관리자용).
//   1 틀마다 사전: 네 언어 모두 같은 키 · 빈 글 없음 · {0} 자리 같음, 한국어 값은 마크업 글과 똑같음
//   2 en · ja · zh 브라우저로 교정지 · 발행본을 열면 단추 · 안내가 그 언어고, 머리 · 창에 한국어 화면 말이 안 남는다
//   3 en 화면에서 명령 칸에 「Accept」 → 콘솔 알림은 한국어 정본 「확정」, 발행된 문서는 한국어 화면에서 보낸 것과 바이트까지 같다
//     (고른 언어가 STATE · 자기복제 문서에 안 들어간다). 틀 문자열은 자기 페이지를 바이트 그대로 다시 만든다
//   4 언어 칸으로 바꾸면 바로 바뀌고, 다시 열어도 남는다. 저장소가 막혀도 돈다
// 필요한 것: puppeteer-core 와 크롬. 없으면 건너뛴다.
const path = require("path"), fs = require("fs"), os = require("os"), { execFileSync } = require("child_process");
let puppeteer;
try { puppeteer = require(fs.existsSync(path.join(os.homedir(), "node_modules/puppeteer-core")) ? path.join(os.homedir(), "node_modules/puppeteer-core") : "puppeteer-core"); }
catch (e) { console.log("건너뜀: puppeteer-core 가 없어요."); process.exit(0); }
const CHROME = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/usr/bin/google-chrome", "/usr/bin/chromium"].find(fs.existsSync);
if (!CHROME) { console.log("건너뜀: 크롬이 없어요."); process.exit(0); }

const ROOT = path.resolve(__dirname, "..");
const TOOLS = path.join(ROOT, "작업시 필독/도구");
const T = fs.mkdtempSync(path.join(os.tmpdir(), "언어-"));
const ex = fs.readFileSync(path.join(ROOT, "시험/재료/시험 원고.md"), "utf8");
fs.writeFileSync(path.join(T, "1화 예시.md"), ex);
fs.writeFileSync(path.join(T, "2화 둘째 밤.md"), "# 2화 — 둘째 밤\n\n> 머리말\n\n---\n\n첫 문단이다.\n\n+***+\n\n둘째 비트다.\n");
fs.writeFileSync(path.join(T, "3화 셋째 밤.md"), "# 3화 — 셋째 밤\n\n> 머리말\n\n---\n\n셋째 화 문단.\n");
fs.writeFileSync(path.join(T, "발행 정보.md"), "# 발행 정보\n\n제목: Rain\n필명: Sky\n태그: test\n주소:\n\n## 소개\n\nIntro.\n");
fs.mkdirSync(path.join(T, "작업시 필독"));
fs.writeFileSync(path.join(T, "작업시 필독/교정지 숨김.txt"), "3\n");
fs.writeFileSync(path.join(T, "표시.json"), JSON.stringify({ "e1-b02": { memo: "한 줄 더", fix: "배는 지나가지 않았다.\n\n고친 문단." } }));
const py = args => execFileSync("python3", args, { cwd: T, encoding: "utf8", stdio: ["ignore", "pipe", "pipe"] });
const STYLE = ["--style", path.join(ROOT, "작업시 필독/문체 예시포함.md"), "--types", path.join(ROOT, "작업시 필독/문체 타입.md")];
const EPS = ["1화 예시.md", "2화 둘째 밤.md", "3화 셋째 밤.md"];
py([path.join(TOOLS, "통합교정지생성.py"), ...EPS, "--title", "Test", "--out", "교정지.html", ...STYLE]);           // 생성기 점검(페이지점검.js 포함)이 같이 돈다
py([path.join(TOOLS, "통합교정지생성.py"), ...EPS, "--title", "Test", "--out", "표시.html", "--state", "표시.json", ...STYLE]);
py([path.join(TOOLS, "발행본생성.py"), "--upto", "2"]);                                                             // 발행본 점검도 같이 돈다
fs.writeFileSync(path.join(T, "beats.txt"), "첫 비트\t" + ex.split("\n---\n")[1].trim().split("\n\n")[0] + "\n");
py([path.join(TOOLS, "교정지생성.py"), "1화 예시.md", "--beats", "beats.txt", "--out", "구판.html"]);
fs.writeFileSync(path.join(T, "1화 고친판.md"), ex.replace("우체부는 한 명이었다", "집배원은 한 명이었다"));
py([path.join(TOOLS, "대조본생성.py"), "1화 예시.md", "1화 고친판.md", "--out", "대조본.html"]);
const F = n => path.join(T, n);
const PAGES = { 교정지: F("교정지.html"), 표시: F("표시.html"), 발행본: F("발행본/발행본.html"), 구판: F("구판.html"), 대조본: F("대조본.html") };
// 구판 · 대조본은 생성기에 점검이 없다 — 여기서 페이지점검.js 를 돌린다
for (const n of ["구판", "대조본"]) {
  try { execFileSync("node", [path.join(TOOLS, "페이지점검.js"), PAGES[n]], { stdio: "pipe" }); }
  catch (e) { console.log("✗", n, "페이지점검 실패", String(e.stdout || e.message)); process.exit(1); }
}

let pass = 0, fail = 0;
const ok = (c, msg) => { if (c) pass++; else { fail++; console.log("✗", msg); } };
const HANGUL = /[가-힣]/;
const sleep = ms => new Promise(r => setTimeout(r, ms));

(async () => {
  const b = await puppeteer.launch({ executablePath: CHROME, headless: "new" });
  // 언어마다 새 문맥(저장소 빈 채) — keep 이면 같은 문맥에서 다시 연다
  async function open(file, lang, { ctx, blocked } = {}) {
    const c = ctx || await b.createBrowserContext();
    const p = await c.newPage(); const errs = [];
    p.on("pageerror", e => errs.push(e.message.split("\n")[0]));
    await p.evaluateOnNewDocument((lang, blocked) => {
      Object.defineProperty(Navigator.prototype, "language", { get: () => lang, configurable: true });
      Object.defineProperty(Navigator.prototype, "languages", { get: () => [lang], configurable: true });
      if (blocked) Object.defineProperty(window, "localStorage", { get() { throw new Error("blocked"); } });
      window.__pub = null; window.__ping = null;
      window.claude = { use: async n => n === "artifact" ? { publish: async html => { window.__pub = html; } }
        : n === "comments" ? { canSendToClaude: async () => "available", anchorFor: async () => ({}), sendToClaude: async o => { window.__ping = o.text; } } : null };
      HTMLDialogElement.prototype.showModal = function () { this.open = true; };
      HTMLDialogElement.prototype.close = function () { this.open = false; };
    }, lang, !!blocked);
    await p.setViewport({ width: 1200, height: 900 });
    await p.goto("file://" + file); await sleep(400);
    return { p, errs, ctx: c };
  }

  // ── 1 사전 ──────────────────────────────────────────────
  for (const [name, file] of Object.entries(PAGES)) {
    if (name === "표시") continue;
    const { p, errs, ctx } = await open(file, "ko-KR");
    const r = await p.evaluate(raw => {
      const out = { bad: [], keys: Object.keys(I18N.ko).length, lang: LANG, markup: 0 };
      const ph = s => (String(s).match(/\{\d\}/g) || []).sort().join("");
      for (const l of ["en", "ja", "zh"]) {
        const a = Object.keys(I18N.ko).sort(), d = I18N[l] || {}, k = Object.keys(d).sort();
        if (a.join("\n") !== k.join("\n")) out.bad.push(l + " 키가 다르다: 빠짐 " + a.filter(x => !(x in d)).join(",") + " / 남음 " + k.filter(x => !(x in I18N.ko)).join(","));
        for (const x of a) {
          if (typeof d[x] !== "string" || !d[x].trim()) out.bad.push(l + " 빈 글: " + x);
          else if (ph(d[x]) !== ph(I18N.ko[x])) out.bad.push(l + " 자리표 다름: " + x);
        }
      }
      for (const x of Object.keys(I18N.ko)) if (typeof I18N.ko[x] !== "string" || !I18N.ko[x].trim()) out.bad.push("ko 빈 글: " + x);
      // 한국어 값 = 마크업 글. 생성된 파일 원문을 그대로 파싱해 맞대 본다(한국어 화면은 전과 같아야 한다)
      const doc = new DOMParser().parseFromString(raw, "text/html"), tmp = document.createElement("div");
      const same = (el, at, got) => { out.markup++; const k = el.getAttribute(at); if (!(k in I18N.ko)) { out.bad.push("마크업 키가 사전에 없다: " + k); return; }
        if (got !== I18N.ko[k]) out.bad.push("한국어가 마크업과 다르다: " + k + " | " + JSON.stringify(got).slice(0, 80)); };
      doc.querySelectorAll("[data-i18n]").forEach(el => same(el, "data-i18n", el.textContent));
      doc.querySelectorAll("[data-i18n-html]").forEach(el => { tmp.innerHTML = I18N.ko[el.getAttribute("data-i18n-html")] || ""; out.markup++;
        if (tmp.innerHTML !== el.innerHTML) out.bad.push("한국어가 마크업과 다르다(html): " + el.getAttribute("data-i18n-html")); });
      doc.querySelectorAll("[data-i18n-title]").forEach(el => same(el, "data-i18n-title", el.getAttribute("title")));
      doc.querySelectorAll("[data-i18n-ph]").forEach(el => same(el, "data-i18n-ph", el.getAttribute("placeholder")));
      doc.querySelectorAll("[data-i18n-aria]").forEach(el => same(el, "data-i18n-aria", el.getAttribute("aria-label")));
      return out;
    }, fs.readFileSync(file, "utf8"));
    ok(!r.bad.length, name + " 사전: " + r.bad.slice(0, 8).join(" / "));
    ok(r.keys > 0 && r.markup > 0 || name === "대조본", name + " 사전이 비었거나 마크업에 단 키가 없다");
    ok(r.lang === "ko", name + " ko-KR 브라우저인데 화면이 " + r.lang);
    ok(!errs.length, name + " 오류 " + errs.join(" / "));
    await ctx.close();
  }

  // 언어 고르기 — ko* · ja* · zh* , 나머지 en
  for (const [loc, want] of [["ko", "ko"], ["ja-JP", "ja"], ["zh-TW", "zh"], ["zh-Hans-CN", "zh"], ["fr-FR", "en"], ["en-GB", "en"], ["", "en"]]) {
    const { p, ctx } = await open(PAGES.발행본, loc);
    ok((await p.evaluate(() => LANG)) === want, "브라우저 " + JSON.stringify(loc) + " → " + want);
    await ctx.close();
  }

  // ── 2 en · ja · zh 화면 ─────────────────────────────────
  for (const lang of ["en", "ja", "zh"]) {
    const loc = { en: "en-US", ja: "ja-JP", zh: "zh-CN" }[lang];
    const { p, errs, ctx } = await open(PAGES.표시, loc);
    const D = await p.evaluate(l => I18N[l], lang);
    const g = await p.evaluate(() => ({
      send: document.getElementById("send").textContent, rcopy: document.getElementById("rcopy").textContent,
      copy: document.getElementById("copy").textContent, pub: document.getElementById("pub").textContent,
      bon: document.getElementById("bon").textContent, upd: document.getElementById("upd").textContent,
      styl: document.getElementById("styl").textContent, mode: [...document.querySelectorAll("#mode button")].map(x => x.textContent),
      tabs: [...document.querySelectorAll("#tabs button")].map(x => x.textContent), ph: document.getElementById("cmd").placeholder,
      list: [...document.querySelectorAll("#cmdlist option")].map(o => o.value), lang: document.getElementById("lang").value,
      html: document.documentElement.lang, lede: document.querySelector(".lede").textContent, sub: document.getElementById("stampsub").textContent }));
    const tag = lang + " 교정지 ";
    ok(g.send === D.send && g.rcopy === D.rcopy && g.copy === D.copy && g.pub === D.pub && g.bon === D.bon && g.upd === D.upd && g.styl.startsWith(D.styl),
      tag + "머리 단추: " + JSON.stringify(g));
    ok(JSON.stringify(g.mode) === JSON.stringify([D["mode.edit"], D["mode.read"], D["mode.sum"]]), tag + "보기 단추 " + g.mode);
    const ep = n => D["ep.n"].replace("{0}", n);
    ok(g.tabs[0].startsWith(ep(1)) && g.tabs[1] === ep(2) && g.tabs[2] === D["tab.hid"].replace("{0}", 1), tag + "탭 " + JSON.stringify(g.tabs));
    ok(g.ph === D["cmd.확정"] && g.list.length === 5 && g.list[0] === D["cmd.확정"], tag + "명령 칸 자리글 · 고르기 " + g.ph + " " + g.list);
    ok(g.lang === lang && g.html.startsWith(lang), tag + "언어 칸 · html lang " + g.lang + " " + g.html);
    ok(!HANGUL.test(g.lede) && !HANGUL.test(g.sub), tag + "도움말 · 판본 줄에 한국어: " + g.sub);
    // 머리 · 탭 · 창 · 열린 비트 칸에 한국어 화면 말이 남지 않는다(원고 글 · 제목 · 문체 정의는 뺀다)
    await p.evaluate(() => { document.querySelectorAll(".beat .hd")[1].click(); });
    await p.click("#styl"); await p.click("#pub");
    const left = await p.evaluate(() => {
      const H = /[가-힣]/, out = [];
      const look = (el, what) => { if (el && H.test(el.textContent)) out.push(what + ": " + el.textContent.trim().slice(0, 60)); };
      [...document.querySelectorAll(".bar .top > *")].filter(e => e.tagName !== "H1" && e.id !== "lang").forEach(e => look(e, "머리 " + (e.id || e.className)));
      look(document.getElementById("tabs"), "탭");
      const pan = document.querySelector(".beat .panel");
      if (!pan) out.push("비트 칸이 안 열렸다");
      else { [...pan.querySelectorAll("label, button")].forEach(e => look(e, "비트 칸")); pan.querySelectorAll("textarea").forEach(x => { if (H.test(x.placeholder)) out.push("비트 칸 자리글"); }); }
      document.querySelectorAll(".beat .gut, .beat .hd .flag, .beat .hd label, .beat .hd button").forEach(e => look(e, "비트 머리"));
      for (const id of ["sdlg", "bdlg", "pdlg", "dlg"]) {
        const d = document.getElementById(id).cloneNode(true);
        d.querySelectorAll("#srules, #lvdesc, #t6, #phlist, textarea").forEach(x => x.remove());
        look(d, "창 " + id);
        d.querySelectorAll("[placeholder]").forEach(x => { if (H.test(x.getAttribute("placeholder"))) out.push("창 자리글 " + x.id); });
      }
      [...document.querySelectorAll("#phlist button")].forEach(e => look(e, "꺼내기"));
      [...document.querySelectorAll("[title], [aria-label]")].forEach(e => { const v = (e.getAttribute("title") || "") + (e.getAttribute("aria-label") || "");
        if (H.test(v) && e.id !== "lang") out.push("title/aria " + (e.id || e.className) + ": " + v); });
      return out;
    });
    ok(!left.length, tag + "한국어가 남았다: " + left.slice(0, 6).join(" / "));
    ok(await p.evaluate(l => [...document.querySelectorAll("#lvrow button")][0].textContent === "1 " + I18N[l]["lv.묘사 깎기"], lang), tag + "문체 타입 단추 이름");
    ok(!errs.length, tag + "오류 " + errs.join(" / "));
    await ctx.close();

    // 발행본
    const r = await open(PAGES.발행본, loc);
    const P = await r.p.evaluate(l => I18N[l], lang);
    const c = await r.p.evaluate(() => ({ k: document.querySelector(".work .k").textContent, cta: [...document.querySelectorAll(".cta .btn")].map(e => e.textContent),
      lh: document.querySelector(".lh").textContent, n: [...document.querySelectorAll(".ep .n")].map(e => e.textContent),
      s: [...document.querySelectorAll(".ep .s")].map(e => e.textContent), back: document.getElementById("back").getAttribute("aria-label"),
      wide: document.documentElement.scrollWidth > innerWidth }));
    const pt = lang + " 발행본 ";
    ok(c.cta[0] === P.from.replace("{0}", 1) && c.n[0] === P["ep.n"].replace("{0}", 1) && c.back === P.back, pt + "표지 " + JSON.stringify(c));
    ok(![c.k, c.lh, ...c.cta, ...c.n, ...c.s].some(x => HANGUL.test(x)), pt + "표지에 한국어: " + JSON.stringify(c));
    await r.p.click('.ep[href="#/1"]'); await sleep(200);
    const rd = await r.p.evaluate(() => ({ bot: document.getElementById("bot").textContent, eh: document.querySelector(".art .eh span").textContent,
      next: document.querySelector(".end .next").firstChild.textContent, back: document.querySelector(".end .btn:not(.next)").textContent }));
    ok(rd.eh === P["ep.n"].replace("{0}", 1) && rd.next === P.next && rd.back === P.back && !HANGUL.test(rd.bot), pt + "읽기 " + JSON.stringify(rd));
    ok(!r.errs.length, pt + "오류 " + r.errs.join(" / "));
    await r.ctx.close();

    // 구판 교정지 · 대조본 — 단추만
    const o = await open(PAGES.구판, loc);
    const og = await o.p.evaluate(l => ({ want: [I18N[l].reset, I18N[l].export], got: [document.getElementById("reset").textContent, document.getElementById("export").textContent],
      lede: document.querySelector(".lede").textContent, stat: document.getElementById("stat").textContent }), lang);
    ok(JSON.stringify(og.want) === JSON.stringify(og.got) && !HANGUL.test(og.lede + og.stat), lang + " 구판 교정지 " + JSON.stringify(og));
    ok(!o.errs.length, lang + " 구판 오류 " + o.errs.join(" / "));
    await o.ctx.close();
    const cp = await open(PAGES.대조본, loc);
    ok(await cp.p.evaluate(l => document.getElementById("all").textContent === I18N[l].all.replace("{0}", LAB_A), lang), lang + " 대조본 단추");
    await cp.p.click("#all");
    ok(await cp.p.evaluate(l => document.getElementById("all").textContent === I18N[l].all.replace("{0}", LAB_B) && document.querySelectorAll(".edit.was").length === document.querySelectorAll(".edit").length, lang), lang + " 대조본 전부 뒤집기");
    ok(!cp.errs.length, lang + " 대조본 오류 " + cp.errs.join(" / "));
    await cp.ctx.close();
  }

  // ── 3 명령 칸 · 보낸 문서 ───────────────────────────────
  const sendWith = async (loc, typed) => {
    const r = await open(PAGES.표시, loc);
    await r.p.type("#cmd", typed);
    await r.p.click("#send"); await sleep(400);
    const out = await r.p.evaluate(() => ({ ping: window.__ping, pub: window.__pub }));
    await r.ctx.close();
    return Object.assign(out, { errs: r.errs });
  };
  const en = await sendWith("en-US", "Accept"), ko = await sendWith("ko-KR", "확정");
  ok(/^\[보내기\] 명령: 확정\n/.test(en.ping || ""), "en 「Accept」 → 알림은 「확정」: " + JSON.stringify((en.ping || "").split("\n")[0]));
  ok(en.ping === ko.ping, "en 과 ko 의 콘솔 알림이 같아야 한다");
  ok(!!en.pub && en.pub === ko.pub, "en 화면에서 보낸 문서가 ko 화면에서 보낸 문서와 다르다(언어가 문서에 들어갔다)");
  ok(en.pub && !en.pub.includes('"slop-lang":') && !/let STATE = \{[^\n]*"(lang|LANG)"/.test(en.pub), "보낸 문서 STATE 에 언어가 들어갔다");
  ok(!en.errs.length && !ko.errs.length, "보내기 오류 " + en.errs.concat(ko.errs).join(" / "));
  {
    const r = await open(PAGES.표시, "ja-JP");
    const m = await r.p.evaluate(() => [["accept", "확정"], ["ACCEPT", "확정"], [" Revise ", "수정"], ["Suggest", "제안"], ["Roll back", "롤백"], ["rollback", "롤백"],
      ["Guide", "지침"], ["Publish", "발행"], ["Check", "점검"], ["Review", "평가"], ["修正", "수정"], ["確定", "확정"], ["提案", "제안"], ["ロールバック", "롤백"],
      ["指示", "지침"], ["発行", "발행"], ["修改", "수정"], ["确定", "확정"], ["建议", "제안"], ["回滚", "롤백"], ["指南", "지침"], ["发布", "발행"],
      ["확정", "확정"], ["3, 4 합체", "3, 4 합체"], ["merge 3 and 4", "merge 3 and 4"], ["", ""]].filter(([a, w]) => canonCmd(a) !== w).map(([a, w]) => a + "→" + canonCmd(a) + "(≠" + w + ")"));
    ok(!m.length, "명령 말 바꾸기: " + m.join(", "));
    // 비운 칸은 기본 명령(한국어)으로 — 화면에는 그 언어 이름
    await r.p.click("#send"); await sleep(400);
    ok(/^\[보내기\] 명령: 확정\n/.test(await r.p.evaluate(() => window.__ping || "")), "빈 명령 칸 → 기본 「확정」");
    await r.ctx.close();
  }
  // 틀 문자열이 자기 페이지를 바이트 그대로 다시 만든다(생성기가 쓴 것과 같다) — 화면 언어와 상관없이
  for (const loc of ["ko-KR", "en-US", "zh-CN"]) {
    const r = await open(PAGES.교정지, loc);
    ok(await r.p.evaluate(raw => buildDoc({}) === raw, fs.readFileSync(PAGES.교정지, "utf8")), loc + " 자기복제: buildDoc({}) 가 생성기 출력과 다르다");
    await r.ctx.close();
  }

  // ── 4 언어 칸 ───────────────────────────────────────────
  {
    const r = await open(PAGES.표시, "en-US");
    await r.p.select("#lang", "ja");
    const a = await r.p.evaluate(() => ({ send: document.getElementById("send").textContent, want: I18N.ja.send, tab: document.querySelector("#tabs button").textContent,
      ph: document.getElementById("cmd").placeholder, saved: localStorage.getItem("slop-lang"), state: JSON.stringify(STATE), html: document.documentElement.lang }));
    ok(a.send === a.want && a.tab.startsWith("1話") && a.ph === "確定" && a.html === "ja", "언어 칸 → ja 바로 바뀜 " + JSON.stringify(a));
    ok(a.saved === "ja" && !/slop-lang|"ja"/.test(a.state), "고른 언어는 이 브라우저에만(STATE 에 없음) " + a.saved);
    await r.p.reload(); await sleep(400);
    ok(await r.p.evaluate(() => LANG === "ja" && document.getElementById("send").textContent === I18N.ja.send && document.getElementById("lang").value === "ja"), "다시 열어도 ja (브라우저는 en)");
    await r.p.select("#lang", "ko");
    ok(await r.p.evaluate(() => document.getElementById("send").textContent === "클로드에게 보내기" && document.querySelector(".lede b").textContent === "지침"), "언어 칸 → ko 로 돌아옴");
    ok(!r.errs.length, "언어 칸 오류 " + r.errs.join(" / "));
    // 같은 문맥에서 발행본도 그 값을 쓴다(파일 주소는 저장소를 같이 쓴다) — 발행본 칸도 따로 돈다
    const q = await open(PAGES.발행본, "en-US", { ctx: r.ctx });
    ok(await q.p.evaluate(() => LANG === "ko"), "같은 저장소의 발행본도 고른 값(ko)을 쓴다");
    await q.p.select("#lang", "zh");
    ok(await q.p.evaluate(() => document.querySelector(".cta .btn").textContent === I18N.zh.from.replace("{0}", 1) && localStorage.getItem("slop-lang") === "zh"), "발행본 언어 칸 → zh");
    await q.p.reload(); await sleep(300);
    ok(await q.p.evaluate(() => LANG === "zh"), "발행본 다시 열어도 zh");
    ok(!q.errs.length, "발행본 언어 칸 오류 " + q.errs.join(" / "));
    await r.ctx.close();
  }
  // 저장소가 막혀도 돈다 — 브라우저 언어를 쓰고, 언어 칸도 그 자리에서는 바뀐다
  for (const file of [PAGES.표시, PAGES.발행본]) {
    const r = await open(file, "ja-JP", { blocked: true });
    await r.p.select("#lang", "en");
    ok(await r.p.evaluate(() => LANG === "en"), path.basename(file) + " 저장소가 막혀도 언어 칸이 돈다");
    ok(!r.errs.length, path.basename(file) + " 저장소 막힘 오류 " + r.errs.join(" / "));
    await r.ctx.close();
  }

  await b.close();
  console.log(`\n${pass} 통과 · ${fail} 실패   (임시 폴더 ${T})`);
  process.exit(fail ? 1 : 0);
})();
