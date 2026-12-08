// 설정집.test.js — 설정집(D: 늘 서 있는 탭 + B: 「＋ 항목 추가」) 한 바퀴를 진짜 크롬에서 돌린다(관리자용).
//   새화.py 가 설정집.md 틀을 만든다(있으면 안 건드림) → --notes 없이도 탭이 선다(「-」 면 끈다)
//   → 탭 맨 아래 「＋ 항목 추가」 → 없는 분류는 「## 분류」 째로, 있는 분류는 그 분류 마지막 칸 끝에 붙는다
//   → 보내기 → 고침확정(--notes 없이) → 설정집.md 에 항목 · 순서 그대로 → 다시 만든 교정지에 칸이 따로 선다.
// 필요한 것: puppeteer-core 와 크롬. 없으면 건너뛴다.
const path = require("path"), fs = require("fs"), os = require("os"), { execFileSync } = require("child_process");
let puppeteer;
try { puppeteer = require(fs.existsSync(path.join(os.homedir(), "node_modules/puppeteer-core")) ? path.join(os.homedir(), "node_modules/puppeteer-core") : "puppeteer-core"); }
catch (e) { console.log("건너뜀: puppeteer-core 가 없어요."); process.exit(0); }
const CHROME = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/usr/bin/google-chrome", "/usr/bin/chromium"].find(fs.existsSync);
if (!CHROME) { console.log("건너뜀: 크롬이 없어요."); process.exit(0); }
const 한국어 = pg => pg.evaluateOnNewDocument(() => { for (const [k, v] of [["language", "ko-KR"], ["languages", ["ko-KR", "ko"]]]) Object.defineProperty(Navigator.prototype, k, { get: () => v, configurable: true }); });

const ROOT = path.resolve(__dirname, "..");
const T = fs.mkdtempSync(path.join(os.tmpdir(), "설정집-"));
fs.cpSync(path.join(ROOT, "작업시 필독"), path.join(T, "작업시 필독"), { recursive: true });
fs.copyFileSync(path.join(ROOT, "시험/재료/시험 원고.md"), path.join(T, "1화 예시.md"));
const TOOLS = path.join(T, "작업시 필독/도구");
const NOTES = path.join(T, "작업시 필독/설정집.md");
const py = (args) => execFileSync("python3", args, { cwd: T, encoding: "utf8", stdio: ["ignore", "pipe", "pipe"] });
const fails = (args) => { try { py(args); return ""; } catch (e) { return String(e.stderr || e.message); } };
const gen = (out, more = []) => py([path.join(TOOLS, "통합교정지생성.py"), "1화 예시.md", "--title", "시험", "--out", out, ...more]);
let pass = 0, fail = 0;
const ok = (c, msg) => { if (c) pass++; else { fail++; console.log("✗", msg); } };
const sleep = ms => new Promise(r => setTimeout(r, ms));

// D — 새화.py 가 틀을 만든다. 이미 있으면 그대로 둔다
if (fs.existsSync(NOTES)) fs.renameSync(NOTES, path.join(T, "저장소의 설정집.md"));   // 저장소에서 새화.py 를 돌려 생긴 것 — 임시 폴더에서만 치운다
ok(py([path.join(TOOLS, "새화.py"), "2", "빈 화"]).includes("설정집 틀"), "새화.py 가 설정집 틀을 만들었다고 안 알린다");
const tpl = fs.readFileSync(NOTES, "utf8");
ok(tpl.startsWith("# 설정집") && tpl.includes("항목 추가"), "설정집 틀 모양이 이상하다:\n" + tpl);
fs.writeFileSync(NOTES, tpl + "\n사람이 적은 줄.\n");
ok(!py([path.join(TOOLS, "새화.py"), "3", "또 빈 화"]).includes("설정집 틀"), "설정집이 있는데 틀을 또 만든다고 한다");
ok(fs.readFileSync(NOTES, "utf8").includes("사람이 적은 줄."), "새화.py 가 있던 설정집을 덮었다");
fs.writeFileSync(NOTES, tpl);
// --notes 없이도 탭이 서고, 「-」 면 안 선다
gen("끔.html", ["--notes", "-"]);
ok(!fs.readFileSync(path.join(T, "끔.html"), "utf8").includes('"tab": "설정집"'), "--notes - 인데 설정집 탭이 섰다");
gen("교정지.html");
ok(fs.readFileSync(path.join(T, "교정지.html"), "utf8").includes('"tab": "설정집"'), "--notes 없이 설정집 탭이 안 선다");

async function openNotes(p, file) {
  await p.goto("file://" + path.join(T, file)); await sleep(500);
  await p.evaluate(() => { cur = EPS.find(e => e.notes).key; render(); });
}
async function fill(p, v) {
  await p.click('[data-a="nadd"]');
  for (const [id, k] of [["ncat", "cat"], ["nname", "name"], ["nkw", "kw"], ["nbody", "body"]]) {
    if (v[k] == null) continue;
    await p.$eval("#" + id, (e, x) => { e.value = x; e.dispatchEvent(new Event("input", { bubbles: true })); }, v[k]);
  }
  if (v.always) await p.click("#nalw");
  await p.click('[data-a="nput"]');
}

(async () => {
  const b = await puppeteer.launch({ executablePath: CHROME, headless: "new" });
  const p = await b.newPage(); await 한국어(p); const errs = [];
  p.on("pageerror", e => errs.push(e.message));
  await p.evaluateOnNewDocument(() => {
    localStorage.clear();
    window.__pub = null;
    window.claude = { use: async n => n === "artifact" ? { publish: async html => { window.__pub = html; } } : null };
    HTMLDialogElement.prototype.showModal = function () { this.open = true; };
    HTMLDialogElement.prototype.close = function () { this.open = false; };
  });
  await p.setViewport({ width: 400, height: 900 });
  await openNotes(p, "교정지.html");
  ok(await p.$('[data-a="nadd"]'), "설정집 탭에 「＋ 항목 추가」 단추가 없다");
  ok(await p.evaluate(() => { cur = EPS[0].key; render(); return !document.querySelector('[data-a="nadd"]'); }), "원고 탭에도 항목 추가가 보인다");
  await p.evaluate(() => { cur = EPS.find(e => e.notes).key; render(); });

  // 빈 칸은 안 들어간다
  await fill(p, { cat: "등장인물", name: "", body: "본문" });
  ok((await p.$eval("#toast", e => e.textContent)).includes("이름"), "이름 없이 넣을 때 까닭을 안 알린다");
  ok(await p.evaluate(() => !Object.values(STATE).some(s => s.fix && s.fix.trim())), "이름 없이 항목이 들어갔다");
  await p.$eval("#nname", e => { e.value = "하린 (주인공)"; e.dispatchEvent(new Event("input", { bubbles: true })); });
  await p.$eval("#nbody", e => { e.value = ""; e.dispatchEvent(new Event("input", { bubbles: true })); });
  await p.click('[data-a="nput"]');
  ok((await p.$eval("#toast", e => e.textContent)).includes("본문"), "본문 없이 넣을 때 까닭을 안 알린다");
  await p.click('[data-a="ncancel"]');
  ok(await p.$('[data-a="nadd"]') && !(await p.$("#nname")), "취소해도 폼이 안 닫힌다");

  // 없는 분류 → 맨 끝 칸에 「## 분류」 째로. 본문 속 ## 은 #### 로 낮춘다
  await fill(p, { cat: "등장인물", name: "하린 (주인공)", kw: "하린, 부관,", always: true, body: "마법 학교 2학년.\n\n## 몰래 제목\n반말만 쓴다." });
  await fill(p, { cat: "등장인물", name: "세라", body: "하린의 룸메이트." });
  await fill(p, { cat: "용어", name: "사과", kw: "사과, 인장", body: "왕가의 인장. 과일이 아니다." });
  const fx = await p.evaluate(() => { const E = EPS.find(e => e.notes); return E.beats.map(b => S(b.id).fix); });
  const last = fx[fx.length - 1];
  ok(last.includes("## 등장인물\n\n### 하린 (주인공)\n키워드: 하린, 부관 · 항상: 예\n\n마법 학교 2학년.\n\n#### 몰래 제목"), "첫 항목 모양이 이상하다:\n" + last);
  ok(last.indexOf("### 세라") > last.indexOf("하린") && last.indexOf("## 용어") > last.indexOf("### 세라") && last.includes("## 용어\n\n### 사과\n키워드: 사과, 인장\n\n왕가의 인장."), "항목 순서 · 분류가 이상하다:\n" + last);
  ok((await p.$$(".beat.fixed")).length === 1, "붙인 칸이 고친 칸(붉은 표시)으로 안 보인다");
  ok((await p.evaluate(() => defCmd())) === "확정", "항목을 넣었는데 기본 명령이 확정이 아니다");
  ok((await p.evaluate(() => report())).includes("### 사과"), "보고서에 넣은 항목이 없다");
  const wide = await p.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  ok(wide <= 0, "폰 폭에서 가로로 넘친다 (" + wide + "px)");

  await p.click("#send"); await sleep(400);
  const pub = await p.evaluate(() => window.__pub);
  ok(!!pub, "보내기가 발행을 안 했다");
  fs.writeFileSync(path.join(T, "받은.html"), pub || "");
  // 고침확정 — --notes 없이 설정집.md 에 쓴다
  let done = fails([path.join(TOOLS, "고침확정.py"), "받은.html", "1화 예시.md"]);
  ok(done === "", "설정집 확정이 죽었다: " + done);
  const md = fs.readFileSync(NOTES, "utf8");
  ok(md.startsWith(tpl.trim()) && md.includes("### 하린 (주인공)\n키워드: 하린, 부관 · 항상: 예") && md.indexOf("### 세라") < md.indexOf("## 용어"), "설정집.md 에 들어간 모양이 이상하다:\n" + md);

  // 다시 만든 교정지 — 항목마다 칸이 따로 선다. 있는 분류에 더하면 그 분류 마지막 칸 끝(다음 분류 앞)에 붙는다
  gen("둘째.html");
  await openNotes(p, "둘째.html");
  const titles = await p.evaluate(() => EPS.find(e => e.notes).beats.map(b => b.title));
  ok(["하린", "세라", "사과"].every(n => titles.some(x => x.includes(n))), "다시 만든 설정집 칸 제목이 이상하다: " + titles.join(" / "));
  await fill(p, { cat: "등장인물", name: "교장", body: "말수가 적다." });
  const fx2 = await p.evaluate(() => { const E = EPS.find(e => e.notes); return E.beats.map((b, i) => [b.title, S(b.id).fix]); });
  const hit = fx2.filter(([, f]) => f && f.trim());
  ok(hit.length === 1 && hit[0][0].includes("세라") && hit[0][1].endsWith("### 교장\n\n말수가 적다."), "있는 분류 항목이 엉뚱한 칸에 붙었다: " + JSON.stringify(hit));
  // 지침이 달린 칸에는 붙이지 않는다(확정이 메모 달린 고침을 건너뛰므로 항목이 사라진다)
  await p.evaluate(() => { const E = EPS.find(e => e.notes); const b = E.beats.find(b => b.title.includes("사과")); S(b.id).memo = "더 짧게"; save(); render(); });
  await fill(p, { cat: "용어", name: "배", body: "그냥 배." });
  ok((await p.$eval("#toast", e => e.textContent)).includes("지침"), "지침 달린 칸에 붙일 때 까닭을 안 알린다");
  ok(await p.evaluate(() => !Object.values(STATE).some(s => (s.fix || "").includes("### 배"))), "지침 달린 칸에 항목이 붙었다");
  await p.evaluate(() => { const E = EPS.find(e => e.notes); const b = E.beats.find(b => b.title.includes("사과")); S(b.id).memo = ""; save(); render(); });
  await p.click('[data-a="ncancel"]').catch(() => {});
  await p.click("#send"); await sleep(400);
  fs.writeFileSync(path.join(T, "받은2.html"), await p.evaluate(() => window.__pub) || "");
  done = fails([path.join(TOOLS, "고침확정.py"), "받은2.html", "1화 예시.md"]);
  const md2 = fs.readFileSync(NOTES, "utf8");
  ok(done === "" && md2.indexOf("### 세라") < md2.indexOf("### 교장") && md2.indexOf("### 교장") < md2.indexOf("## 용어"), "둘째 확정 순서가 이상하다: " + done + "\n" + md2);
  ok(fs.readdirSync(path.join(T, "쓰레기통")).length > 0, "확정 전 한 벌이 쓰레기통에 없다");

  // 분류가 섞여 들어와도 머리는 하나 — 「등장인물 → 용어 → 등장인물」 은 세라를 하린 뒤(## 용어 앞)에 끼운다.
  // 본문의 「##x」 줄도 #### 로 낮추고, 「### 없는 ## 절」(항목 하나)은 분류 목록에 안 낸다.
  fs.writeFileSync(path.join(T, "따로.md"), tpl.trim() + "\n\n## 마법 학교\n키워드: 학교\n\n기숙사 셋.\n");
  gen("셋째.html", ["--notes", "따로.md"]);
  await openNotes(p, "셋째.html");
  await fill(p, { cat: "등장인물", name: "하린", body: "주인공." });
  await fill(p, { cat: "용어", name: "사과", body: "인장." });
  await p.click('[data-a="nadd"]');
  const opts = await p.$$eval("#ncats option", os => os.map(o => o.value));
  ok(opts.includes("등장인물") && opts.includes("용어") && !opts.includes("마법 학교"), "분류 목록이 이상하다: " + opts.join(" / "));
  ok((await p.$eval("#ncat", e => e.value)) === "용어", "분류 기본값이 마지막 분류가 아니다");
  await p.click('[data-a="ncancel"]');
  await fill(p, { cat: "등장인물", name: "세라", body: "##태그 줄\n룸메이트." });
  const f3 = await p.evaluate(() => { const E = EPS.find(e => e.notes); return E.beats.map(b => S(b.id).fix).filter(x => x.trim()).join("\n\n"); });
  ok((f3.match(/## 등장인물/g) || []).length === 1 && f3.indexOf("### 하린") < f3.indexOf("### 세라") && f3.indexOf("### 세라") < f3.indexOf("## 용어") && f3.indexOf("## 용어") < f3.indexOf("### 사과"), "분류가 둘로 갈라졌거나 순서가 이상하다:\n" + f3);
  ok(f3.includes("#### 태그 줄\n룸메이트."), "본문의 ##x 줄을 안 낮췄다:\n" + f3);
  // 문체 강도가 걸린 칸에도 안 붙인다
  await p.evaluate(() => { const E = EPS.find(e => e.notes); const b = E.beats[E.beats.length - 1]; S(b.id).styl = 2; save(); render(); });
  await fill(p, { cat: "용어", name: "배", body: "그냥 배." });
  ok(await p.evaluate(() => !Object.values(STATE).some(s => (s.fix || "").includes("### 배"))), "문체가 걸린 칸에 항목이 붙었다");
  await p.click('[data-a="ncancel"]').catch(() => {});
  // 본문에 「</script>」 가 있어도 다시 만든 교정지가 산다
  fs.writeFileSync(path.join(T, "스크립트.md"), tpl.trim() + "\n\n## 용어\n\n### 꼬리표\n\n<script>alert(1)</script> 는 글자다.\n");
  gen("넷째.html", ["--notes", "스크립트.md"]);
  await openNotes(p, "넷째.html");
  ok((await p.$eval("#doc", e => e.textContent)).includes("</script> 는 글자다"), "</script> 든 설정집으로 만든 교정지가 깨졌다");

  // 다른 언어 화면 — 단추 말만 바뀐다(파일에 쓰는 메타 「키워드」 「항상: 예」 는 한국어 그대로)
  const q = await b.newPage(); q.on("pageerror", e => errs.push(e.message));
  await q.evaluateOnNewDocument(() => { localStorage.clear(); window.claude = { use: async () => null }; for (const [k, v] of [["language", "en-US"], ["languages", ["en-US", "en"]]]) Object.defineProperty(Navigator.prototype, k, { get: () => v, configurable: true }); });
  await openNotes(q, "둘째.html");
  ok((await q.$eval('[data-a="nadd"]', e => e.textContent)).includes("Add entry"), "영어 화면에 항목 추가 단추가 영어가 아니다");
  await fill(q, { cat: "Terms", name: "Apple", kw: "apple", always: true, body: "A royal seal." });
  ok(await q.evaluate(() => Object.values(STATE).some(s => (s.fix || "").includes("### Apple\n키워드: apple · 항상: 예"))), "영어 화면에서 넣은 항목 메타가 한국어 규약이 아니다");

  ok(errs.length === 0, "페이지 오류: " + errs.join(" / "));
  await b.close();
  console.log(`\n${pass} 통과 · ${fail} 실패   (임시 폴더 ${T})`);
  process.exit(fail ? 1 : 0);
})();
