// 누르기.test.js — 시험 원고로 교정지를 만들어 진짜 크롬에서 연 뒤, 단추 · 번호 · 칸을 전부 눌러 본다(관리자용).
// 누른 뒤 새로 생긴 것도 한 번씩 더 누른다. 페이지 스크립트 오류가 하나라도 나면 실패.
// 생성기의 「누르기」 점검(페이지점검.js, 가짜 DOM)보다 무겁지만 진짜 브라우저라 더 정확하다.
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
const T = fs.mkdtempSync(path.join(os.tmpdir(), "누르기-"));
fs.copyFileSync(path.join(ROOT, "시험/재료/시험 원고.md"), path.join(T, "1화 예시.md"));
fs.writeFileSync(path.join(T, "표시.json"), JSON.stringify({ "e1-b02": { memo: "한 줄 더", fix: "배는 지나가지 않았다.\n\n고친 문단." } }));
const GEN = path.join(ROOT, "작업시 필독/도구/통합교정지생성.py");
const pages = [["빈", []], ["표시", ["--state", "표시.json"]]].map(([n, extra]) => {
  execFileSync("python3", [GEN, "1화 예시.md", "--title", "누르기", "--out", n + ".html", "--style", path.join(ROOT, "작업시 필독/문체 예시포함.md"), ...extra], { cwd: T, stdio: "pipe" });
  return path.join(T, n + ".html");
});

const SEL = "button, .tap, input[type=checkbox], summary";
const FIRE = e => { const r = e.getBoundingClientRect(), o = { bubbles: true, cancelable: true, clientX: r.x + r.width / 2, clientY: r.y + r.height / 2, pointerId: 1, isPrimary: true };
  for (const t of ["pointerdown", "mousedown", "pointerup", "mouseup"]) e.dispatchEvent(new (t.startsWith("p") ? PointerEvent : MouseEvent)(t, o));
  e.dispatchEvent(new MouseEvent("click", o)); };

(async () => {
  const b = await puppeteer.launch({ executablePath: CHROME, headless: "new" });
  let pass = 0, fail = 0;
  for (const file of pages) for (const w of [420, 1200]) {
    const p = await b.newPage(); await 한국어(p); let errs = [];
    p.on("pageerror", e => errs.push(e.message.split("\n")[0])); p.on("dialog", d => d.dismiss());
    await p.evaluateOnNewDocument(() => { localStorage.clear(); window.claude = { use: async n => n === "artifact" ? { publish: async () => {} } : null };
      HTMLDialogElement.prototype.showModal = function () { this.open = true; }; });
    await p.setViewport({ width: w, height: 900 });
    const load = async () => { await p.goto("file://" + file); await new Promise(r => setTimeout(r, 500)); };
    await load(); const n = await p.evaluate(s => document.querySelectorAll(s).length, SEL);
    for (let i = 0; i < n; i++) {
      await load(); errs = [];
      const label = await p.evaluate((s, i, F) => { const e = document.querySelectorAll(s)[i]; if (!e || e.id === "send") return null; eval("(" + F + ")")(e); return (e.textContent || e.id || e.className).trim().slice(0, 16); }, SEL, i, FIRE.toString());
      await new Promise(r => setTimeout(r, 100));
      const m = await p.evaluate(s => document.querySelectorAll(s).length, SEL);
      for (let j = 0; j < m; j++) await p.evaluate((s, j, F) => { const e = document.querySelectorAll(s)[j]; if (e && e.id !== "send" && !/삭제|지우기|비우기/.test(e.textContent)) eval("(" + F + ")")(e); }, SEL, j, FIRE.toString());
      await new Promise(r => setTimeout(r, 100));
      if (label === null) continue;
      if (errs.length) { fail++; console.log("✗", path.basename(file), w + "px", JSON.stringify(label), [...new Set(errs)].join(" / ")); } else pass++;
    }
    await p.close();
  }
  await b.close();
  console.log(`\n${pass} 통과 · ${fail} 실패   (임시 폴더 ${T})`);
  process.exit(fail ? 1 : 0);
})();
