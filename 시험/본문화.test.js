// 본문화.test.js — 교정지 「본문화」 한 바퀴를 진짜 크롬에서 돌린다(관리자용).
//   교정지 만들기 → 비트 하나 고르기 → 본문화 창(선택한 비트만 · 이 화 전체, 지침 · 목표 글자수)
//   → 딱지 · 보고서 · 알림 · 해제 · 문체와 안 겹침 → 보내기(발행 흉내) → 확정은 막힘
//   → 본문화를 빼먹은 심기는 막힘 → 고침심기가 bon 을 지움 → 확정 통과.
// 필요한 것: puppeteer-core 와 크롬. 없으면 건너뛴다.
const path = require("path"), fs = require("fs"), os = require("os"), { execFileSync } = require("child_process");
let puppeteer;
try { puppeteer = require(fs.existsSync(path.join(os.homedir(), "node_modules/puppeteer-core")) ? path.join(os.homedir(), "node_modules/puppeteer-core") : "puppeteer-core"); }
catch (e) { console.log("건너뜀: puppeteer-core 가 없어요."); process.exit(0); }
const CHROME = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/usr/bin/google-chrome", "/usr/bin/chromium"].find(fs.existsSync);
if (!CHROME) { console.log("건너뜀: 크롬이 없어요."); process.exit(0); }

const ROOT = path.resolve(__dirname, "..");
const T = fs.mkdtempSync(path.join(os.tmpdir(), "본문화-"));
fs.cpSync(path.join(ROOT, "작업시 필독"), path.join(T, "작업시 필독"), { recursive: true });
fs.copyFileSync(path.join(ROOT, "예시/1화 예시.md"), path.join(T, "1화 예시.md"));
const TOOLS = path.join(T, "작업시 필독/도구");
const py = (args) => execFileSync("python3", args, { cwd: T, encoding: "utf8", stdio: ["ignore", "pipe", "pipe"] });
py([path.join(TOOLS, "통합교정지생성.py"), "1화 예시.md", "--title", "시험", "--out", "교정지.html"]);

let pass = 0, fail = 0;
const ok = (c, msg) => { if (c) pass++; else { fail++; console.log("✗", msg); } };
const MEMO = "1인칭으로. 대사를 늘릴 것.";

(async () => {
  const b = await puppeteer.launch({ executablePath: CHROME, headless: "new" });
  const p = await b.newPage(); const errs = [];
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
  ok(ids.length >= 2, "예시 원고 비트가 둘보다 적다");

  // 고른 비트가 없으면 「선택한 비트만」 이 죽어 있다
  await p.click("#bon");
  ok(await p.$eval("#bdlg", e => e.open), "본문화 창이 안 열린다");
  ok(await p.$eval("#bone", e => e.disabled), "고른 비트가 없는데 「선택한 비트만」 이 살아 있다");
  await p.click("#bclose");

  // 둘째 비트만 골라 걸기 — 목표 글자수 없이
  await p.evaluate(id => { S(id).pick = true; save(); render(); }, ids[1]);
  await p.click("#bon");
  ok((await p.$eval("#bone", e => e.textContent)).includes("1"), "고른 수가 단추에 안 뜬다");
  await p.$eval("#bmemo", (e, v) => { e.value = v; }, MEMO);
  await p.click("#bone");
  let st = await p.evaluate(() => STATE);
  ok(st[ids[1]].bon && st[ids[1]].bon.memo === MEMO && !("n" in st[ids[1]].bon), "선택한 비트에 bon 이 안 붙었다: " + JSON.stringify(st[ids[1]]));
  ok(!(st[ids[0]] && st[ids[0]].bon), "고르지 않은 비트에 bon 이 붙었다");
  ok(!st[ids[1]].pick, "건 뒤에도 고름이 남았다");
  let rep = await p.evaluate(() => report());
  ok(rep.includes("※ [본문화]") && rep.includes("■ 본문화 — 02 (1개 비트)"), "보고서에 본문화 묶음이 없다:\n" + rep);
  ok(rep.includes("목표 글자수: 정하지 않음") && rep.includes("지침: " + MEMO), "보고서의 글자수 · 지침이 이상하다");
  ok(rep.includes("[본문화]") && /■ 02 .*\[본문화\]/.test(rep), "비트 줄에 [본문화] 딱지가 없다");
  ok(rep.includes("머리말") && rep.includes("§8.1"), "보고서 머리에 잘 쓰는 순서 안내가 없다");

  // 이 화 전체 — 지침 비우고 목표 3000. 한 화에 묶음 하나라 앞 것은 덮인다
  await p.click("#bon");
  ok((await p.$eval("#bmemo", e => e.value)) === MEMO, "창을 다시 열면 걸어 둔 지침이 안 채워진다");
  await p.$eval("#bmemo", e => { e.value = ""; });
  await p.$eval("#bn", e => { e.value = "3000"; });
  await p.click("#ball");
  st = await p.evaluate(() => STATE);
  ok(ids.every(id => st[id] && st[id].bon && st[id].bon.n === 3000 && st[id].bon.memo === ""), "이 화 전체에 bon 이 안 붙었다: " + JSON.stringify(st));
  rep = await p.evaluate(() => report());
  ok(rep.includes("약 3,000자") && rep.includes("문체 수정 지침(문체 포인트)대로"), "지침을 비우면 문체 지침이라고 적혀야 한다:\n" + rep);
  ok((await p.$$eval(".flag.styl", es => es.filter(e => e.textContent === "본문화").length)) === ids.length, "비트마다 본문화 딱지가 안 뜬다");
  ok((await p.evaluate(() => pingText("수정"))).includes("본문화 " + ids.length), "콘솔 알림에 본문화 수가 없다");

  // 패널에서 하나 해제
  await p.evaluate(id => { S(id).open = true; save(); render(); }, ids[0]);
  const bxInfo = await p.evaluate(() => { const x = document.querySelectorAll('[data-a="bonx"]'); return x.length; });
  ok(bxInfo === 1, "열린 비트에 본문화 해제 단추가 하나 있어야 한다: " + bxInfo);
  await p.evaluate(() => document.querySelector('[data-a="bonx"]').click());
  ok(!(await p.evaluate(id => STATE[id].bon, ids[0])), "본문화 해제가 안 된다");

  // 문체 번호와 본문화는 한 비트에 겹치지 않는다 — 나중에 건 것이 이긴다
  await p.evaluate(id => { S(id).pick = true; save(); render(); }, ids[1]);
  await p.evaluate(() => { document.getElementById("styl").click(); document.getElementById("sone").click(); });
  st = await p.evaluate(() => STATE);
  ok(st[ids[1]].styl && !st[ids[1]].bon, "문체를 걸어도 본문화가 남았다: " + JSON.stringify(st[ids[1]]));
  await p.evaluate(id => { S(id).pick = true; save(); render(); }, ids[1]);
  await p.click("#bon");
  ok((await p.$eval("#bone", e => e.textContent)).includes("1"), "문체 걸린 비트를 골랐는데 「선택한 비트만」 수가 안 맞는다");
  await p.$eval("#bn", e => { e.value = "3000"; });
  await p.click("#bone");
  st = await p.evaluate(() => STATE);
  ok(st[ids[1]].bon && !st[ids[1]].styl, "본문화를 걸어도 문체 번호가 남았다: " + JSON.stringify(st[ids[1]]));
  ok(ids.slice(2).every(id => !(st[id] && st[id].bon)), "선택한 비트만 걸었는데 앞 묶음이 남았다");

  // 삭제 표시 비트에는 「이 화 전체」 본문화가 안 걸린다
  await p.evaluate(id => { S(id).cut = true; save(); render(); }, ids[0]);
  await p.click("#bon"); await p.click("#ball");
  st = await p.evaluate(() => STATE);
  ok(!st[ids[0]].bon && ids.slice(1).every(id => st[id].bon), "삭제 비트에 본문화가 걸렸다: " + JSON.stringify(st[ids[0]]));
  await p.evaluate(id => { S(id).cut = false; save(); render(); }, ids[0]);
  // 문체 · 본문화가 살아 있으면 기본 명령은 「확정」 이 아니다
  await p.evaluate(id => { S(id).fix = "손 고침."; save(); render(); }, ids[0]);
  ok((await p.evaluate(() => defCmd())) === "수정", "본문화가 살아 있는데 기본 명령이 확정이다");
  await p.evaluate(id => { S(id).fix = ""; save(); render(); }, ids[0]);

  // 읽기 화면에서는 단추가 숨는다
  await p.evaluate(() => document.querySelector('#mode [data-m="read"]').click());
  ok(await p.$eval("#bon", e => getComputedStyle(e).display === "none"), "읽기 화면에 본문화 단추가 보인다");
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
  let refused = "";
  try { py([path.join(TOOLS, "고침확정.py"), "받은.html", "1화 예시.md"]); } catch (e) { refused = String(e.stderr || e.message); }
  ok(refused.includes("본문화"), "bon 이 남았는데 확정이 안 막혔다: " + refused);
  ok(fs.readFileSync(path.join(T, "1화 예시.md"), "utf8") === md0, "막힌 확정이 원고를 건드렸다");

  // 고침심기가 bon 을 지운다 → 그다음 확정은 통과
  // 긴 글은 @@비트id 글 파일로 심는다 — 따옴표 · 빈 줄이 그대로 문단이 된다
  const txt = ids.slice(1).map((id, i) => "@@" + id + "\n\"본문화한\" 문단 " + (i + 1) + ".\n\n둘째 문단.\n").join("");
  fs.writeFileSync(path.join(T, "고침.txt"), txt);
  let dup = "";
  fs.writeFileSync(path.join(T, "겹침.txt"), "@@" + ids[1] + "\n하나\n@@" + ids[1] + "\n둘\n");
  try { py([path.join(TOOLS, "고침심기.py"), "받은.html", "겹침.txt"]); } catch (e) { dup = String(e.stderr || e.message); }
  ok(dup.includes("두 번"), "같은 비트가 두 번 나오는 글 파일을 받아들였다: " + dup);
  // 본문화 걸린 비트를 빼고 갈아 끼우면 요청이 몰래 지워진다 — 막는다. 나눠 심을 때는 --keep
  fs.writeFileSync(path.join(T, "빠짐.txt"), "@@" + ids[0] + "\n딴 비트만.\n");
  let lost = "";
  try { py([path.join(TOOLS, "고침심기.py"), "받은.html", "빠짐.txt"]); } catch (e) { lost = String(e.stderr || e.message); }
  ok(lost.includes("--keep") && lost.includes(ids[1]), "본문화 걸린 비트를 빼고 심었는데 안 막혔다: " + lost);
  // id 뒤에 딴 말이 붙은 머리 줄은 앞 비트 글로 섞이지 않고 멈춘다
  fs.writeFileSync(path.join(T, "머리.txt"), "@@" + ids[1] + "\nA.\n@@" + ids[2] + " (전투)\nC.\n");
  let head = ""; try { py([path.join(TOOLS, "고침심기.py"), "받은.html", "머리.txt"]); } catch (e) { head = String(e.stderr || e.message); }
  ok(head.includes("머리 줄"), "딴 말 붙은 머리 줄을 받아들였다: " + head);
  // 두 번에 나눠 심을 때 --keep 을 빼먹으면 앞서 심은 고침을 지우지 않고 멈춘다
  const sp = path.join(T, "나눔.html"); fs.copyFileSync(path.join(T, "받은.html"), sp);
  fs.writeFileSync(path.join(T, "나눔1.txt"), ids.slice(1).map(id => "@@" + id + "\n앞 판.\n").join(""));
  py([path.join(TOOLS, "고침심기.py"), sp, "나눔1.txt"]);
  fs.writeFileSync(path.join(T, "나눔2.txt"), "@@" + ids[0] + "\n뒤 판.\n");
  let two = ""; try { py([path.join(TOOLS, "고침심기.py"), sp, "나눔2.txt"]); } catch (e) { two = String(e.stderr || e.message); }
  ok(two.includes("앞서 심은") && two.includes("--keep"), "둘째 심기가 앞 고침을 몰래 지웠다: " + two);
  // 메모장이 붙이는 BOM 도 받는다
  fs.writeFileSync(path.join(T, "고침.txt"), "\ufeff" + txt);
  py([path.join(TOOLS, "고침심기.py"), "받은.html", "고침.txt"]);
  const after = fs.readFileSync(path.join(T, "받은.html"), "utf8");
  const st2 = JSON.parse(py(["-c", "import sys,json; sys.path.insert(0, sys.argv[2]); from 원고 import dig; print(json.dumps(dig(open(sys.argv[1], encoding='utf-8').read(), '\\nlet STATE = ', '{')))", "받은.html", TOOLS]));
  ok(Object.values(st2).every(v => !v.bon), "고침심기 뒤에도 bon 이 남았다: " + JSON.stringify(st2));
  let done = "";
  try { done = py([path.join(TOOLS, "고침확정.py"), "받은.html", "1화 예시.md"]); } catch (e) { done = "실패: " + (e.stderr || e.message); }
  ok(!done.startsWith("실패") && fs.readFileSync(path.join(T, "1화 예시.md"), "utf8").includes('"본문화한" 문단 1.\n\n둘째 문단.'), "고침을 심은 뒤 확정이 안 된다: " + done);

  console.log(`\n${pass} 통과 · ${fail} 실패   (임시 폴더 ${T})`);
  process.exit(fail ? 1 : 0);
})();
