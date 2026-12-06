// 발행본.test.js — 시험 원고로 발행본을 만들어 진짜 크롬에서 읽어 본다(관리자용).
// 표지 · 화 목록 · 읽기 · 이전/다음 · 이어 보기 · 꺾쇠가 마크업이 안 되는지 · 폰 폭에서 옆으로 안 밀리는지.
// 필요한 것: puppeteer-core 와 크롬. 없으면 건너뛴다.
const path = require("path"), fs = require("fs"), os = require("os"), { execFileSync } = require("child_process");
let puppeteer;
try { puppeteer = require(fs.existsSync(path.join(os.homedir(), "node_modules/puppeteer-core")) ? path.join(os.homedir(), "node_modules/puppeteer-core") : "puppeteer-core"); }
catch (e) { console.log("건너뜀: puppeteer-core 가 없어요."); process.exit(0); }
const CHROME = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/usr/bin/google-chrome", "/usr/bin/chromium"].find(fs.existsSync);
if (!CHROME) { console.log("건너뜀: 크롬이 없어요."); process.exit(0); }
// 화면은 보는 사람 언어를 따른다(2026-12-07). 이 시험은 한국어 화면을 본다 — 브라우저 언어를 ko-KR 로 못 박는다.
const 한국어 = pg => pg.evaluateOnNewDocument(() => { for (const [k, v] of [["language", "ko-KR"], ["languages", ["ko-KR", "ko"]]]) Object.defineProperty(Navigator.prototype, k, { get: () => v, configurable: true }); });

const ROOT = path.resolve(__dirname, "..");
const T = fs.mkdtempSync(path.join(os.tmpdir(), "발행본-"));
const ex = fs.readFileSync(path.join(ROOT, "시험/재료/시험 원고.md"), "utf8");
fs.writeFileSync(path.join(T, "1화 예시.md"), ex);
// 2화: 장면 전환 · 굵게 · 꺾쇠(마크업이 되면 안 된다) · 끝표시
fs.writeFileSync(path.join(T, "2화 둘째 밤.md"), "# 2화 — 둘째 밤\n\n> 머리말은 안 실린다\n\n---\n\n첫 문단이다.\n\n**\n\n장면이 바뀌었다. **굵은 말**도 있다.\n\n+***+\n\n<img src=x onerror=window.__xss=1> 꺾쇠는 글이다.\n\n**2화 끝**\n");
fs.writeFileSync(path.join(T, "3화a 갈래.md"), ex.replace(/^# 1화/m, "# 3화a"));
fs.writeFileSync(path.join(T, "4화 — 다음편.md"), ex.replace(/^# 1화.*$/m, "# 4화 — 다음편"));
fs.writeFileSync(path.join(T, "발행 정보.md"), "# 발행 정보\n\n제목: 비 오는 <학교>\n필명: 하늘새\n태그: 학원, #판타지\n주소:\n\n## 소개\n\n첫 줄.\n\n둘째 줄.\n");
const GEN = path.join(ROOT, "작업시 필독/도구/발행본생성.py");
const out = execFileSync("python3", [GEN], { cwd: T, encoding: "utf8" });
const FILE = path.join(T, "발행본/발행본.html");

let pass = 0, fail = 0;
const ok = (c, what) => { if (c) pass++; else { fail++; console.log("✗", what); } };
ok(/2화/.test(out) && /뺀 원고.*3화a/.test(out) && /다음편/.test(out), "생성기 출력: 2화까지 · 갈래 · 다음편 뺌");
// 발행 정보가 비면 멈춘다
const T2 = fs.mkdtempSync(path.join(os.tmpdir(), "발행본-빈-"));
fs.writeFileSync(path.join(T2, "1화 예시.md"), ex);
let code = 0; try { execFileSync("python3", [GEN], { cwd: T2, stdio: "pipe" }); } catch (e) { code = e.status; }
ok(code === 1 && fs.existsSync(path.join(T2, "발행 정보.md")) && !fs.existsSync(path.join(T2, "발행본")), "발행 정보가 없으면 빈 양식을 만들고 멈춘다");

// 발행하며 숨기기 · 발행 뒤 고쳐 확정하면 발행본도 갱신(--refresh, 한바퀴) · 숨김.py 꺼내기
{
  const T3 = fs.mkdtempSync(path.join(os.tmpdir(), "발행본-숨김-"));
  for (const f of ["1화 예시.md", "2화 둘째 밤.md", "발행 정보.md"]) fs.copyFileSync(path.join(T, f), path.join(T3, f));
  const run = (args, tool = GEN) => execFileSync("python3", [tool, ...args], { cwd: T3, encoding: "utf8" });
  const HIDE = path.join(T3, "작업시 필독/교정지 숨김.txt"), REC = path.join(T3, "발행본/기록.json"), HTML = path.join(T3, "발행본/발행본.html");
  const o1 = run(["--upto", "2", "--hide"]);
  ok(/교정지에서 숨김: 없음 → 1-2화/.test(o1) && /1-2/.test(fs.readFileSync(HIDE, "utf8")), "--hide: 실은 화를 숨김 파일에 적는다");
  ok(JSON.parse(fs.readFileSync(REC, "utf8")).upto === 2, "기록.json: 몇 화까지");
  const t0 = fs.statSync(HTML).mtimeMs;
  const o2 = run(["--refresh"]);
  ok(/바뀐 화가 없다/.test(o2) && fs.statSync(HTML).mtimeMs === t0, "--refresh: 바뀐 화가 없으면 아무것도 안 쓴다");
  const TOOL = n => path.join(ROOT, "작업시 필독/도구", n);
  const o3 = run(["빼기", "2"], TOOL("숨김.py"));
  ok(/1-2화 → 1화/.test(o3) && fs.readdirSync(path.join(T3, "쓰레기통")).some(f => f.startsWith("교정지 숨김.txt.bak")), "숨김.py 빼기: 꺼내고 전 판은 쓰레기통에");
  fs.writeFileSync(path.join(T3, "2화 둘째 밤.md"), fs.readFileSync(path.join(T3, "2화 둘째 밤.md"), "utf8").replace("첫 문단이다.", "고쳐 확정한 첫 문단이다."));
  const o4 = run(["1화 예시.md", "2화 둘째 밤.md", "--no-spell", "--out", "교정지.html"], TOOL("한바퀴.py"));
  ok(/발행본 갱신/.test(o4) && /발행 뒤 바뀐 화: 2화/.test(o4) && fs.readFileSync(HTML, "utf8").includes("고쳐 확정한 첫 문단이다."), "한바퀴: 발행된 화가 바뀌면 발행본을 다시 만든다");
  const o5 = run(["--upto", "1"]);
  ok(/1화/.test(o5) && JSON.parse(fs.readFileSync(REC, "utf8")).upto === 1 && /^1$/m.test(fs.readFileSync(HIDE, "utf8")), "--hide 없이: 숨김은 그대로");
  const T4 = fs.mkdtempSync(path.join(os.tmpdir(), "발행본-기록없음-"));
  fs.copyFileSync(path.join(T, "1화 예시.md"), path.join(T4, "1화 예시.md"));
  ok(execFileSync("python3", [GEN, "--refresh"], { cwd: T4, encoding: "utf8" }) === "" && !fs.existsSync(path.join(T4, "발행 정보.md")), "발행한 적이 없으면 --refresh 는 조용히 끝난다");
}

(async () => {
  const b = await puppeteer.launch({ executablePath: CHROME, headless: "new" });
  for (const w of [375, 1200]) {
    const p = await b.newPage(); await 한국어(p); const errs = [];
    p.on("pageerror", e => errs.push(e.message.split("\n")[0]));
    await p.setViewport({ width: w, height: 800 });
    await p.goto("file://" + FILE); await p.evaluate(() => localStorage.clear());   // 앞 폭에서 읽은 기록을 지운다
    await p.reload(); await new Promise(r => setTimeout(r, 300));
    const tag = w + "px ";
    const cover = await p.evaluate(() => ({
      h1: document.querySelector(".work h1").textContent, eps: [...document.querySelectorAll(".ep .n")].map(e => e.textContent),
      tags: [...document.querySelectorAll(".tag")].map(e => e.textContent), intro: document.querySelectorAll(".intro p").length,
      cta: [...document.querySelectorAll(".cta .btn")].map(e => e.textContent), bot: document.getElementById("bot").hidden,
      wide: document.documentElement.scrollWidth > innerWidth }));
    ok(cover.h1 === "비 오는 <학교>", tag + "표지 제목(꺾쇠는 글 그대로): " + cover.h1);
    ok(JSON.stringify(cover.eps) === '["1화","2화"]', tag + "화 목록: " + cover.eps);
    ok(JSON.stringify(cover.tags) === '["#학원","#판타지"]' && cover.intro === 2, tag + "태그 · 소개");
    ok(cover.cta.length === 1 && cover.bot, tag + "처음엔 「1화부터」 하나, 아래 막대 없음");
    ok(!cover.wide, tag + "표지가 옆으로 안 밀린다");

    await p.click('.ep[href="#/2"]'); await new Promise(r => setTimeout(r, 200));
    const r2 = await p.evaluate(() => ({
      h1: document.querySelector(".art h1").textContent, ps: [...document.querySelectorAll(".art p")].map(e => e.textContent),
      scene: document.querySelectorAll(".art .scene").length, bold: (document.querySelector(".art p b") || {}).textContent,
      xss: !!window.__xss, imgs: document.querySelectorAll(".art img").length, next: document.getElementById("next").getAttribute("aria-disabled"),
      prev: document.getElementById("prev").getAttribute("href"), fin: !!document.querySelector(".end .fin"), bot: document.getElementById("bot").hidden,
      wide: document.documentElement.scrollWidth > innerWidth }));
    ok(r2.h1 === "둘째 밤", tag + "2화 제목: " + r2.h1);
    ok(r2.ps.length === 3 && !r2.ps.some(s => /머리말|끝\*\*|\+\*\*\*\+/.test(s)), tag + "머리말 · 비트 구분선 · 끝표시 빠짐: " + JSON.stringify(r2.ps));
    ok(r2.scene === 1 && r2.bold === "굵은 말", tag + "장면 전환 · 굵게");
    ok(!r2.xss && r2.imgs === 0 && r2.ps[2].startsWith("<img"), tag + "꺾쇠는 글로 보인다(마크업 안 됨)");
    ok(r2.next === "true" && r2.prev === "#/1" && r2.fin && !r2.bot, tag + "마지막 화: 다음 막힘 · 이전은 1화 · 「여기까지」");
    ok(!r2.wide, tag + "읽기 화면이 옆으로 안 밀린다");

    await p.click("#prev"); await new Promise(r => setTimeout(r, 200));
    ok(await p.evaluate(() => location.hash === "#/1" && document.querySelector(".art .eh span").textContent === "1화"), tag + "이전 화로");
    await p.keyboard.press("ArrowRight"); await new Promise(r => setTimeout(r, 200));
    ok(await p.evaluate(() => location.hash === "#/2"), tag + "→ 키로 다음 화");
    await p.click("#list"); await new Promise(r => setTimeout(r, 200));
    const back = await p.evaluate(() => ({ cta: [...document.querySelectorAll(".cta .btn")].map(e => e.textContent),
      now: (document.querySelector(".ep.now .n") || {}).textContent, read: document.querySelectorAll(".ep.read").length }));
    ok(back.cta.includes("이어 보기 · 2화") && back.now === "2화" && back.read === 1, tag + "목록: 이어 보기 · 읽는 중 · 읽음 " + JSON.stringify(back));
    await p.click(".lh button"); await new Promise(r => setTimeout(r, 100));
    ok(await p.evaluate(() => document.querySelector(".ep .n").textContent === "2화"), tag + "최신 화부터 정렬");
    await p.goto("file://" + FILE + "#/99"); await new Promise(r => setTimeout(r, 200));
    ok(await p.evaluate(() => location.hash === "#/" && !!document.querySelector(".work")), tag + "없는 화는 표지로");
    ok(!errs.length, tag + "스크립트 오류 없음 " + errs.join(" / "));
    if (w === 375) await p.screenshot({ path: path.join(T, "읽기-375.png") });
    await p.close();
  }
  // 교정지의 「발행」 단추: 고를 수 있는 화 · 확정 안 된 고침 경고 · 콘솔로 가는 글
  fs.writeFileSync(path.join(T, "표시.json"), JSON.stringify({ "e2-b01": { fix: "고친 첫 문단." } }));
  execFileSync("python3", [path.join(ROOT, "작업시 필독/도구/통합교정지생성.py"), "1화 예시.md", "2화 둘째 밤.md", "3화a 갈래.md", "4화 — 다음편.md",
    "--state", "표시.json", "--out", "교정지.html", "--style", path.join(ROOT, "작업시 필독/문체 예시포함.md")], { cwd: T, stdio: "pipe" });
  for (const fixd of [true, false]) {
    const q = await b.newPage(); await 한국어(q); const errs = [];
    q.on("pageerror", e => errs.push(e.message.split("\n")[0]));
    await q.evaluateOnNewDocument(() => { localStorage.clear(); window.claude = { use: async n => n === "artifact" ? { publish: async () => { window.__pub = 1; } }
      : n === "comments" ? { canSendToClaude: async () => "available", anchorFor: async () => ({}), sendToClaude: async o => { window.__ping = o.text; } } : null }; });
    await q.goto("file://" + path.join(T, "교정지.html")); await new Promise(r => setTimeout(r, 500));
    if (!fixd) await q.evaluate(() => { const u = document.getElementById("upd"); u.click(); u.click(); });   // 표시 지우기(두 번 눌러야 지운다)
    await new Promise(r => setTimeout(r, 200));
    await q.click("#pub"); await new Promise(r => setTimeout(r, 200));
    const d = await q.evaluate(() => ({ open: document.getElementById("pdlg").open, opts: [...document.querySelectorAll("#pupto option")].map(o => o.textContent),
      val: document.getElementById("pupto").value, warn: !document.getElementById("pwarn").hidden }));
    ok(d.open && JSON.stringify(d.opts) === '["1화","2화"]' && d.val === "2", "교정지 발행 창: 본편만 고르고 마지막 화가 기본 " + JSON.stringify(d));
    ok(d.warn === fixd, "확정 안 된 고침 경고 " + (fixd ? "보임" : "숨김"));
    await q.select("#pupto", "1"); await q.click("#pgo"); await new Promise(r => setTimeout(r, 300));
    const sent = await q.evaluate(() => ({ ping: window.__ping || "", pub: !!window.__pub, open: document.getElementById("pdlg").open }));
    ok(/^\[발행\] 1화까지 · 교정지에서 숨김 예\n/.test(sent.ping) && /--upto 1 --hide/.test(sent.ping) && !sent.pub && !sent.open, "발행 요청: 콘솔 알림만 · 페이지는 발행 안 함 " + JSON.stringify(sent));
    await q.click("#pub"); await q.click("#phide"); await q.click("#pgo"); await new Promise(r => setTimeout(r, 300));
    ok(await q.evaluate(() => /숨김 아니오/.test(window.__ping) && !/--hide/.test(window.__ping)), "숨기기 체크를 끄면 --hide 없이");
    ok(!errs.length, "교정지 발행 창 오류 없음 " + errs.join(" / "));
    await q.close();
  }
  // 숨긴 화: 탭 끝 「숨김 n」 · 고를 수 있는 화에는 남는다 · 꺼내기
  fs.mkdirSync(path.join(T, "작업시 필독"), { recursive: true });
  fs.writeFileSync(path.join(T, "작업시 필독/교정지 숨김.txt"), "1\n");
  execFileSync("python3", [path.join(ROOT, "작업시 필독/도구/통합교정지생성.py"), "1화 예시.md", "2화 둘째 밤.md",
    "--out", "숨김.html", "--style", path.join(ROOT, "작업시 필독/문체 예시포함.md")], { cwd: T, stdio: "pipe" });
  {
    const q = await b.newPage(); await 한국어(q); const errs = [];
    q.on("pageerror", e => errs.push(e.message.split("\n")[0]));
    await q.evaluateOnNewDocument(() => { localStorage.clear(); window.claude = { use: async n => n === "artifact" ? { publish: async () => {} }
      : n === "comments" ? { canSendToClaude: async () => "available", anchorFor: async () => ({}), sendToClaude: async o => { window.__ping = o.text; } } : null }; });
    await q.goto("file://" + path.join(T, "숨김.html")); await new Promise(r => setTimeout(r, 500));
    const t = await q.evaluate(() => [...document.querySelectorAll("#tabs button")].map(b => b.textContent));
    ok(JSON.stringify(t) === '["2화","숨김 1"]', "숨긴 화는 탭에서 빠지고 끝에 「숨김 1」 " + JSON.stringify(t));
    await q.click("#nav-hid"); await new Promise(r => setTimeout(r, 200));
    const d = await q.evaluate(() => ({ open: document.getElementById("pdlg").open, opts: [...document.querySelectorAll("#pupto option")].map(o => o.textContent),
      list: [...document.querySelectorAll("#phlist li span")].map(s => s.textContent) }));
    ok(d.open && JSON.stringify(d.opts) === '["1화","2화"]' && JSON.stringify(d.list) === '["1화 · 비 오는 날의 우체부"]', "숨김 칩 → 발행 창 · 숨긴 화 목록 " + JSON.stringify(d));
    await q.click("#phlist button"); await new Promise(r => setTimeout(r, 300));
    ok(await q.evaluate(() => /^\[꺼내기\] 1화\n/.test(window.__ping) && /숨김.py 빼기 1/.test(window.__ping)), "꺼내기 → 콘솔 알림");
    ok(!errs.length, "숨긴 화 오류 없음 " + errs.join(" / "));
    await q.close();
  }
  // 저장소가 막혀도 돈다
  const p = await b.newPage(); await 한국어(p); const errs = [];
  p.on("pageerror", e => errs.push(e.message));
  await p.evaluateOnNewDocument(() => { Object.defineProperty(window, "localStorage", { get() { throw new Error("blocked"); } }); });
  await p.goto("file://" + FILE + "#/1"); await new Promise(r => setTimeout(r, 300));
  ok(!errs.length && await p.evaluate(() => document.querySelectorAll(".art p").length > 3), "localStorage 가 막혀도 읽힌다 " + errs.join(" / "));
  await b.close();
  console.log(`\n${pass} 통과 · ${fail} 실패   (임시 폴더 ${T})`);
  process.exit(fail ? 1 : 0);
})();
