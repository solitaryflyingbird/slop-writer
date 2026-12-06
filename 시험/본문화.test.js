// 본문화.test.js — 교정지 「본문화」(빈 화에 새로 쓰기) 한 바퀴를 진짜 크롬에서 돌린다(관리자용).
//   새화.py 로 빈 화 → 교정지 → 본문이 있는 화에서는 안 열림 → 빈 화의 본문화 창(줄거리 · 글자수 · 비트 수)
//   → 보고서 · 알림 · 해제 → 보내기(발행 흉내) → 확정은 막힘 → 고침심기도 요청을 몰래 못 지움
//   → 본문화쓰기.py(빈 화만 · 비트 수 맞춰야) → 다시 만든 교정지에 비트가 선다.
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
const T = fs.mkdtempSync(path.join(os.tmpdir(), "본문화-"));
fs.cpSync(path.join(ROOT, "작업시 필독"), path.join(T, "작업시 필독"), { recursive: true });
fs.copyFileSync(path.join(ROOT, "시험/재료/시험 원고.md"), path.join(T, "1화 예시.md"));
const TOOLS = path.join(T, "작업시 필독/도구");
const py = (args) => execFileSync("python3", args, { cwd: T, encoding: "utf8", stdio: ["ignore", "pipe", "pipe"] });
const fails = (args) => { try { py(args); return ""; } catch (e) { return String(e.stderr || e.message); } };
const BLANK = "2화 빈 화.md";
let pass = 0, fail = 0;
const ok = (c, msg) => { if (c) pass++; else { fail++; console.log("✗", msg); } };
const MEMO = "주인공이 마왕군 인사팀에 입사한다.\n첫 면담 상대는 용사 파티의 스파이.";

// 새화.py — 머리말 구분선까지 맞춘 빈 원고. 같은 번호는 두 번 못 만든다
py([path.join(TOOLS, "새화.py"), "2", "빈 화"]);
ok(fs.existsSync(path.join(T, BLANK)), "새화.py 가 빈 원고를 안 만들었다");
ok(fails([path.join(TOOLS, "새화.py"), "2", "또"]).includes("이미"), "같은 번호 새 화를 또 만들었다");
py([path.join(TOOLS, "통합교정지생성.py"), "1화 예시.md", BLANK, "--title", "시험", "--out", "교정지.html"]);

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
  await p.setViewport({ width: 420, height: 900 });
  await p.goto("file://" + path.join(T, "교정지.html")); await new Promise(r => setTimeout(r, 600));
  const ids = await p.evaluate(() => EPS[0].beats.map(b => b.id));
  ok(ids.length >= 2, "시험 원고 비트가 둘보다 적다");
  ok(await p.evaluate(() => EPS[1].beats.length === 0), "빈 화에 비트가 있다");
  const SID = await p.evaluate(() => sumId(EPS[1]));

  // 본문이 있는 화에서는 본문화 창이 안 열린다 — 이미 쓴 글을 고치는 기능이 아니다
  await p.click("#bon");
  ok(!(await p.$eval("#bdlg", e => e.open)), "본문이 있는 화에서 본문화 창이 열렸다");
  ok((await p.$eval("#toast", e => e.textContent).catch(() => "")).includes("빈 화"), "본문이 있는 화에서 까닭을 안 알린다");

  // 빈 화 — 「아직 본문이 없다」 화면에 본문화 단추
  await p.evaluate(() => { cur = EPS[1].key; render(); });
  ok(await p.$('[data-a="bon"]'), "빈 화 화면에 본문화 단추가 없다");
  await p.click('[data-a="bon"]');
  ok(await p.$eval("#bdlg", e => e.open), "빈 화에서 본문화 창이 안 열린다");
  ok(await p.$("#bk") && await p.$("#bn"), "비트 수 · 글자수 칸이 없다");
  ok(await p.$eval("#bx", e => e.hidden), "건 것이 없는데 해제 단추가 보인다");
  // 줄거리 없이는 안 걸린다
  await p.click("#ball");
  ok(!(await p.evaluate(id => STATE[id] && STATE[id].bon, SID)), "줄거리 없이 본문화가 걸렸다");
  await p.$eval("#bmemo", (e, v) => { e.value = v; }, MEMO);
  await p.$eval("#bn", e => { e.value = "3000"; });
  await p.$eval("#bk", e => { e.value = "8"; });
  await p.click("#ball");
  let st = await p.evaluate(() => STATE);
  ok(st[SID] && st[SID].bon && st[SID].bon.memo === MEMO && st[SID].bon.n === 3000 && st[SID].bon.k === 8, "빈 화에 bon 이 안 붙었다: " + JSON.stringify(st[SID]));
  ok(ids.every(id => !(st[id] && st[id].bon)), "다른 화 비트에 bon 이 붙었다");
  ok((await p.$eval("#doc", e => e.textContent)).includes("비트 8개"), "빈 화 화면에 건 본문화가 안 보인다");
  let rep = await p.evaluate(() => report());
  ok(rep.includes("※ [본문화]") && rep.includes("■ 본문화 — 빈 화에 새로 쓰기") && rep.includes(BLANK), "보고서에 본문화 묶음 · 원고 이름이 없다:\n" + rep);
  ok(rep.includes("비트 수: 8개") && rep.includes("약 3,000자") && rep.includes("첫 면담 상대는"), "보고서의 비트 수 · 글자수 · 줄거리가 이상하다:\n" + rep);
  ok(!rep.includes("■ 요약"), "본문화만 걸었는데 요약 묶음이 실렸다");
  ok(rep.includes("본문화쓰기.py") && rep.includes("§8.1"), "보고서 머리에 쓰는 순서 안내가 없다");
  ok((await p.evaluate(() => pingText("수정"))).includes("본문화 1"), "콘솔 알림에 본문화 수가 없다");
  ok((await p.evaluate(() => defCmd())) === "수정", "본문화가 살아 있는데 기본 명령이 수정이 아니다");

  // 다시 열면 채워져 있고, 해제할 수 있다
  await p.click('[data-a="bon"]');
  ok((await p.$eval("#bmemo", e => e.value)) === MEMO && (await p.$eval("#bk", e => e.value)) === "8", "창을 다시 열면 걸어 둔 값이 안 채워진다");
  ok(!(await p.$eval("#bx", e => e.hidden)), "건 뒤에 해제 단추가 안 보인다");
  await p.click("#bx");
  ok(!(await p.evaluate(id => STATE[id] && STATE[id].bon, SID)), "본문화 해제가 안 된다");
  await p.click('[data-a="bon"]');
  await p.$eval("#bmemo", (e, v) => { e.value = v; }, MEMO);
  await p.$eval("#bn", e => { e.value = ""; });
  await p.$eval("#bk", e => { e.value = "3"; });
  await p.click("#ball");

  // 읽기 화면에서는 단추가 숨는다
  await p.evaluate(() => document.querySelector('#mode [data-m="read"]').click());
  ok(await p.$eval("#bon", e => getComputedStyle(e).display === "none"), "읽기 화면에 본문화 단추가 보인다");
  ok(!(await p.$('[data-a="bon"]')), "읽기 화면 빈 화에 본문화 단추가 보인다");
  await p.evaluate(() => document.querySelector('#mode [data-m="edit"]').click());

  // 보내기 → 발행된 새 판
  await p.click("#send"); await new Promise(r => setTimeout(r, 400));
  const pub = await p.evaluate(() => window.__pub);
  ok(!!pub && pub.includes('"bon"'), "보낸 판에 bon 이 없다");
  ok(errs.length === 0, "페이지 오류: " + errs.join(" / "));
  await b.close();
  if (!pub) { console.log(`\n${pass} 통과 · ${fail + 1} 실패`); process.exit(1); }
  fs.writeFileSync(path.join(T, "받은.html"), pub);

  // bon 이 살아 있으면 확정은 죽는다(원고는 그대로)
  const md0 = fs.readFileSync(path.join(T, "1화 예시.md"), "utf8");
  const refused = fails([path.join(TOOLS, "고침확정.py"), "받은.html", "1화 예시.md"]);
  ok(refused.includes("본문화") && refused.includes("본문화쓰기"), "bon 이 남았는데 확정이 안 막혔다: " + refused);
  ok(fs.readFileSync(path.join(T, "1화 예시.md"), "utf8") === md0, "막힌 확정이 원고를 건드렸다");

  // 다른 화 고침을 갈아 끼우며 빈 화 본문화 요청을 몰래 지우지 못한다 — 나눠 할 때는 --keep
  fs.writeFileSync(path.join(T, "빠짐.txt"), "@@" + ids[0] + "\n딴 비트만.\n");
  const lost = fails([path.join(TOOLS, "고침심기.py"), "받은.html", "빠짐.txt"]);
  ok(lost.includes("--keep") && lost.includes(SID), "본문화 요청을 지우는 심기가 안 막혔다: " + lost);

  // 본문화쓰기 — 본문이 있는 화는 거절, 비트 수가 틀려도 거절, 맞으면 쓰고 쓰레기통에 한 벌
  fs.writeFileSync(path.join(T, "본문.txt"), "첫 비트 문단.\n\n\"대사.\"\n\n+***+\n\n둘째 비트.\n\n+***+\n\n셋째 비트.\n");
  ok(fails([path.join(TOOLS, "본문화쓰기.py"), "1화 예시.md", "본문.txt"]).includes("이미 본문"), "본문이 있는 화에 본문화쓰기가 썼다");
  ok(fs.readFileSync(path.join(T, "1화 예시.md"), "utf8") === md0, "거절된 본문화쓰기가 원고를 건드렸다");
  ok(fails([path.join(TOOLS, "본문화쓰기.py"), BLANK, "본문.txt", "--beats", "8"]).includes("8개"), "비트 수가 틀린데 썼다");
  py([path.join(TOOLS, "본문화쓰기.py"), BLANK, "본문.txt", "--beats", "3"]);
  const nmd = fs.readFileSync(path.join(T, BLANK), "utf8");
  ok(nmd.startsWith("# 2화 — 빈 화") && nmd.includes("\n\n---\n\n첫 비트 문단.") && (nmd.match(/\+\*\*\*\+/g) || []).length === 2, "본문화쓰기 결과 모양이 이상하다:\n" + nmd);
  ok(fs.readdirSync(path.join(T, "쓰레기통")).some(f => f.includes("본문화전")), "쓰기 전 한 벌이 쓰레기통에 없다");
  ok(fails([path.join(TOOLS, "본문화쓰기.py"), BLANK, "본문.txt"]).includes("이미 본문"), "한 번 쓴 화에 또 썼다");
  const g = py([path.join(TOOLS, "통합교정지생성.py"), "1화 예시.md", BLANK, "--title", "시험", "--out", "새.html"]);
  ok(/2화.*비트\s+3/.test(g), "다시 만든 교정지에 본문화한 비트 3개가 안 선다:\n" + g);

  // 고침심기 일반 — 새로 만든 판(표시 없음)에 1화 고침을 심고 확정한다
  // 긴 글은 @@비트id 글 파일로 심는다 — 따옴표 · 빈 줄이 그대로 문단이 된다
  const txt = ids.slice(1).map((id, i) => "@@" + id + "\n\"고친\" 문단 " + (i + 1) + ".\n\n둘째 문단.\n").join("");
  fs.writeFileSync(path.join(T, "고침.txt"), txt);
  fs.writeFileSync(path.join(T, "겹침.txt"), "@@" + ids[1] + "\n하나\n@@" + ids[1] + "\n둘\n");
  ok(fails([path.join(TOOLS, "고침심기.py"), "새.html", "겹침.txt"]).includes("두 번"), "같은 비트가 두 번 나오는 글 파일을 받아들였다");
  // id 뒤에 딴 말이 붙은 머리 줄은 앞 비트 글로 섞이지 않고 멈춘다
  fs.writeFileSync(path.join(T, "머리.txt"), "@@" + ids[1] + "\nA.\n@@" + ids[2] + " (전투)\nC.\n");
  ok(fails([path.join(TOOLS, "고침심기.py"), "새.html", "머리.txt"]).includes("머리 줄"), "딴 말 붙은 머리 줄을 받아들였다");
  // 두 번에 나눠 심을 때 --keep 을 빼먹으면 앞서 심은 고침을 지우지 않고 멈춘다
  const sp = path.join(T, "나눔.html"); fs.copyFileSync(path.join(T, "새.html"), sp);
  fs.writeFileSync(path.join(T, "나눔1.txt"), ids.slice(1).map(id => "@@" + id + "\n앞 판.\n").join(""));
  py([path.join(TOOLS, "고침심기.py"), sp, "나눔1.txt"]);
  fs.writeFileSync(path.join(T, "나눔2.txt"), "@@" + ids[0] + "\n뒤 판.\n");
  const two = fails([path.join(TOOLS, "고침심기.py"), sp, "나눔2.txt"]);
  ok(two.includes("앞서 심은") && two.includes("--keep"), "둘째 심기가 앞 고침을 몰래 지웠다: " + two);
  // 메모장이 붙이는 BOM 도 받는다
  fs.writeFileSync(path.join(T, "고침.txt"), "\ufeff" + txt);
  py([path.join(TOOLS, "고침심기.py"), "새.html", "고침.txt"]);
  let done = "";
  try { done = py([path.join(TOOLS, "고침확정.py"), "새.html", "1화 예시.md"]); } catch (e) { done = "실패: " + (e.stderr || e.message); }
  ok(!done.startsWith("실패") && fs.readFileSync(path.join(T, "1화 예시.md"), "utf8").includes('"고친" 문단 1.\n\n둘째 문단.'), "고침을 심은 뒤 확정이 안 된다: " + done);

  console.log(`\n${pass} 통과 · ${fail} 실패   (임시 폴더 ${T})`);
  process.exit(fail ? 1 : 0);
})();
