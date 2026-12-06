// 지침고치기.test.js — 교정지 문체 창 「지침 고치기」 한 바퀴를 진짜 크롬에서 돌린다(관리자용).
//   교정지 만들기 → 창에서 타입 3 · 포인트 고치기 → 저장 → 보내기(발행 흉내로 새 판 받기)
//   → 지침반영.py 로 문서에 쓰기 → 다시 만든 교정지에 새 지침이 실렸나 · 고침심기가 「_지침」 을 남기나.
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
const T = fs.mkdtempSync(path.join(os.tmpdir(), "지침고치기-"));
fs.cpSync(path.join(ROOT, "작업시 필독"), path.join(T, "작업시 필독"), { recursive: true });
fs.copyFileSync(path.join(ROOT, "시험/재료/시험 원고.md"), path.join(T, "1화 예시.md"));
const TOOLS = path.join(T, "작업시 필독/도구");
const py = (args) => execFileSync("python3", args, { cwd: T, encoding: "utf8", stdio: ["ignore", "pipe", "pipe"] });
py([path.join(TOOLS, "통합교정지생성.py"), "1화 예시.md", "--title", "시험", "--out", "교정지.html"]);

let pass = 0, fail = 0;
const ok = (c, msg) => { if (c) pass++; else { fail++; console.log("✗", msg); } };
const NEW3 = "3 · 짠맛 더하기. 바다 냄새와 소리를 한 줄씩 넣는다. 분량 ±10%.";
const PTS_ADD = "19. 시험으로 더한 포인트.";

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

  // 창 열기 → 지침 고치기 → 타입 3 → 고치기 → 타입 1 로 옮겼다가 저장
  await p.click("#styl");
  await p.click("#gopen");
  ok(await p.$eval("#gedit", e => !e.hidden), "지침 고치기 칸이 안 열린다");
  await p.evaluate(() => [...document.querySelectorAll("#lvrow button")][2].click());
  ok((await p.$eval("#gtn", e => e.textContent)) === "3", "타입 3 으로 안 옮겨진다");
  await p.$eval("#gtype", (e, v) => { e.value = v; }, NEW3);
  await p.$eval("#gpts", (e, v) => { e.value = e.value + "\n" + v; }, PTS_ADD);
  await p.evaluate(() => [...document.querySelectorAll("#lvrow button")][0].click());   // 다른 타입으로 갔다 와도 남아야
  await p.click("#gsave");
  const st = await p.evaluate(() => STATE["_지침"]);
  ok(st && st.types && st.types["3"] === NEW3, "타입 3 고침이 STATE 에 없다: " + JSON.stringify(st));
  ok(st && Object.keys(st.types).length === 1, "고치지 않은 타입까지 들어갔다: " + JSON.stringify(st && st.types));
  ok(st && typeof st.points === "string" && st.points.includes(PTS_ADD), "포인트 고침이 STATE 에 없다");
  ok((await p.evaluate(() => [...document.querySelectorAll("#lvrow button")][2].textContent)) === "3 짠맛 더하기", "타입 단추 이름이 안 바뀐다");
  ok((await p.$eval("#srules", e => e.textContent)).includes(PTS_ADD), "창의 포인트가 안 바뀐다");
  ok(!(await p.$eval("#gmark", e => e.hidden)), "「지침 고침」 표시가 안 뜬다");
  const rep = await p.evaluate(() => report());
  ok(rep.includes("[문체 지침 고침]") && rep.includes(NEW3) && rep.includes(PTS_ADD), "보고서에 고친 지침이 없다");
  ok(await p.evaluate(() => dirty()), "고친 지침만 있어도 보낼 거리로 쳐야 한다");
  ok((await p.evaluate(() => defCmd())) === "지침", "표시 없이 지침만 고쳤으면 기본 명령은 「지침」");

  // 비트에 문체 3 을 걸면 요청 머리에 고친 정의가 실린다
  await p.evaluate(() => { S(EPS[0].beats[0].id).styl = 3; });
  ok((await p.evaluate(() => report())).includes("   " + NEW3), "문체 3 요청에 고친 정의가 안 실린다");
  await p.evaluate(() => { S(EPS[0].beats[0].id).styl = 0; });

  // 표시 지우기를 해도 고친 지침은 남는다
  await p.evaluate(() => { const u = document.getElementById("upd"); if (u) { u.click(); } });

  // 보내기 → 발행된 새 판
  await p.click("#send"); await new Promise(r => setTimeout(r, 400));
  const pub = await p.evaluate(() => window.__pub);
  ok(!!pub && pub.includes("_지침"), "보낸 판에 「_지침」 이 없다");
  ok(errs.length === 0, "페이지 오류: " + errs.join(" / "));
  await b.close();
  if (!pub) { console.log(`\n${pass} 통과 · ${fail + 1} 실패`); process.exit(1); }
  fs.writeFileSync(path.join(T, "받은.html"), pub);

  // 고침심기(갈아 끼우기)도 「_지침」 은 남긴다
  fs.writeFileSync(path.join(T, "고침.json"), JSON.stringify({ "e1-b01": ["바뀐 첫 문단."] }));
  fs.copyFileSync(path.join(T, "받은.html"), path.join(T, "심은.html"));
  py([path.join(TOOLS, "고침심기.py"), "심은.html", "고침.json"]);
  ok(fs.readFileSync(path.join(T, "심은.html"), "utf8").includes('"_지침"'), "고침심기가 「_지침」 을 지웠다");

  // 지침반영 → 문서
  const out = py([path.join(TOOLS, "지침반영.py"), "받은.html"]);
  const tmd = fs.readFileSync(path.join(T, "작업시 필독/문체 타입.md"), "utf8");
  const smd = fs.readFileSync(path.join(T, "작업시 필독/문체 예시포함.md"), "utf8");
  ok(tmd.includes("## 3\n\n" + NEW3), "문체 타입.md 에 타입 3 이 안 들어갔다");
  ok(smd.includes(PTS_ADD), "문체 예시포함.md 에 포인트가 안 들어갔다");
  ok(fs.readdirSync(path.join(T, "쓰레기통")).some(f => f.includes("bak-지침전")), "쓰레기통 백업이 없다");
  ok(/타입 3: 고침/.test(out), "지침반영 출력이 이상하다: " + out);

  // 다시 만든 교정지에 새 지침이 실린다(고친 지침 없이도)
  py([path.join(TOOLS, "통합교정지생성.py"), "1화 예시.md", "--title", "시험", "--out", "새.html"]);
  const nh = fs.readFileSync(path.join(T, "새.html"), "utf8");
  ok(nh.includes(NEW3) && nh.includes(PTS_ADD), "다시 만든 교정지에 새 지침이 없다");

  // 「번호 · 이름」 이 빠진 타입 문서는 생성기가 거절한다
  fs.writeFileSync(path.join(T, "작업시 필독/문체 타입.md"), "# 문체 타입\n\n## 1\n\n하나\n\n## 3\n\n셋\n");
  let refused = false;
  try { py([path.join(TOOLS, "통합교정지생성.py"), "1화 예시.md", "--out", "x.html"]); } catch (e) { refused = true; }
  ok(refused, "번호가 건너뛴 타입 문서를 받아들였다");

  console.log(`\n${pass} 통과 · ${fail} 실패   (임시 폴더 ${T})`);
  process.exit(fail ? 1 : 0);
})();
