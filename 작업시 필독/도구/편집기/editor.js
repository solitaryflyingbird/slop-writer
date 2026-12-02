/* ============================================================
   비트 편집기 — 동작부
   ------------------------------------------------------------
   화별 편집기 HTML이 아래 두 개를 먼저 정의한 뒤 이 파일을 불러온다.

     window.EP    = { num: 4, title: "검은 교복", key: "ep4" }
     window.BEATS = [ { id, title, v: { web:[...], lano:[...], hard:[...] } }, ... ]

   비트(beat)란 — 교체·수정·삭제의 단위.
   문단 단위로 맞추면 문체마다 문단 수가 달라 대응이 안 되므로,
   집필 시점에 "같은 내용을 다루는 문단 묶음"을 하나의 비트로 묶어 둔다.
   한 비트가 웹소설에선 5문단, 하드보일드에선 2문단이어도 통째로 교체되므로 문제없다.

   ※ 이 파일은 JS다. 미리보기 패널은 스크립트를 차단하므로
     편집기는 반드시 브라우저에서 열어야 한다.
   ============================================================ */

const NAMES = { web:'웹소설', lano:'라노베', hard:'하드보일드' };
const KEY = (window.EP?.key || 'ep') + '-editor-v1';   // localStorage 키

/* 상태: { 비트id: { style, del, text } }
     style — 선택된 문체 ('web' | 'lano' | 'hard')
     del   — 삭제 표시 여부 (내보내기에서 빠짐)
     text  — 직접 수정한 문단 배열. null이면 원본(style) 사용 */
let st = load();
let openId = null;                                      // 팝오버가 열린 비트

function load(){
  try{ const raw = localStorage.getItem(KEY); if(raw) return JSON.parse(raw); }
  catch(e){}                                            // 사생활 보호 모드 등에서 실패 가능
  return {};
}
function save(){ try{ localStorage.setItem(KEY, JSON.stringify(st)); }catch(e){} }

/* 비트 상태를 꺼낸다. 없으면 기본값(웹소설·미삭제·미수정)으로 만들어 준다. */
function S(id){ return st[id] || (st[id] = { style:'web', del:false, text:null }); }

/* 현재 화면에 보여야 할 문단 배열 — 직접 수정본이 있으면 그것, 없으면 선택된 문체 */
function paras(id){
  const s = S(id);
  if(s.text !== null && s.text !== undefined) return s.text;
  return BEATS.find(b => b.id === id).v[s.style];
}

function esc(s){ return s.replace(/[&<>]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;'}[c])); }

/* 문단 배열 → HTML. '***'는 장면 구분선으로 따로 그린다. */
function toHtml(arr, cls){
  return arr.map(p => p === '***'
    ? '<p class="' + (cls || 'br') + '">***</p>'
    : '<p>' + esc(p) + '</p>').join('');
}

/* ---------- 렌더 ---------- */

function render(){
  const doc = document.getElementById('doc');
  doc.innerHTML = '';
  BEATS.forEach(b => {
    const s = S(b.id);
    const el = document.createElement('div');
    el.className = 'beat'
      + (s.del ? ' deleted' : '')
      + (s.text != null ? ' edited' : '');
    el.id = 'beat-' + b.id;
    const label = s.text != null ? '직접 수정' : NAMES[s.style];
    el.innerHTML =
      '<span class="tag">' + b.title + ' · ' + label + '</span>' +
      '<div class="body">' + toHtml(paras(b.id)) + '</div>';

    // 본문 클릭 → 팝오버. 단, 편집 중일 땐 무시(커서 이동을 방해하지 않도록)
    el.querySelector('.body').addEventListener('click', ev => {
      if(el.querySelector('.body').isContentEditable) return;
      ev.stopPropagation();
      openBeat(b.id);
    });
    doc.appendChild(el);
  });
  updateStat();
  save();
}

/* ---------- 팝오버: 다른 문체 미리보기 + 교체 ---------- */

function openBeat(id){
  closePop();
  if(openId === id){ openId = null; return; }           // 같은 비트를 다시 누르면 닫기
  openId = id;

  const beat = BEATS.find(b => b.id === id);
  const s = S(id);
  const host = document.getElementById('beat-' + id);
  host.classList.add('sel');

  let h = '<div class="poptop"><span class="t">' + beat.title + '</span>'
    + '<button onclick="editBeat(\'' + id + '\')">직접 수정</button>'
    + '<button onclick="toggleDel(\'' + id + '\')">' + (s.del ? '삭제 취소' : '삭제') + '</button>'
    + (s.text != null ? '<button onclick="revert(\'' + id + '\')">수정 취소</button>' : '')
    + '<button onclick="openBeat(\'' + id + '\')">닫기</button></div>';

  ['web','lano','hard'].forEach(k => {
    const on = (s.text == null && s.style === k);       // 지금 쓰이는 문체 표시
    h += '<div class="opt' + (on ? ' on' : '') + '" onclick="pick(\'' + id + '\',\'' + k + '\')">'
      + '<div class="k ' + k + '">' + NAMES[k] + (on ? ' <span class="cur">· 현재</span>' : '') + '</div>'
      + toHtml(beat.v[k], 'br')
      + '</div>';
  });

  const pop = document.createElement('div');
  pop.className = 'pop';
  pop.innerHTML = h;
  host.after(pop);
  pop.scrollIntoView({ block:'nearest', behavior:'smooth' });
}

function closePop(){
  document.querySelectorAll('.pop').forEach(p => p.remove());
  document.querySelectorAll('.beat').forEach(b => b.classList.remove('sel'));
}

/* 문체 교체 — 직접 수정본이 있었다면 버려진다 */
function pick(id, k){ const s = S(id); s.style = k; s.text = null; openId = null; render(); }
function toggleDel(id){ S(id).del = !S(id).del; openId = null; render(); }
function revert(id){ S(id).text = null; openId = null; render(); }

/* ---------- 직접 수정 ---------- */

function editBeat(id){
  closePop();
  openId = null;
  const body = document.getElementById('beat-' + id).querySelector('.body');
  body.contentEditable = 'true';
  body.focus();

  // 포커스가 빠지면 저장. 원본과 같아졌으면 수정 표시를 지운다.
  const done = () => {
    body.contentEditable = 'false';
    const ps = [...body.querySelectorAll('p')].map(p => p.textContent.trim()).filter(Boolean);
    const base = BEATS.find(b => b.id === id).v[S(id).style];
    S(id).text = (JSON.stringify(ps) === JSON.stringify(base)) ? null : ps;
    body.removeEventListener('blur', done);
    render();
  };
  body.addEventListener('blur', done);
}

/* ---------- 일괄 조작 ---------- */

function setAll(k){
  BEATS.forEach(b => { const s = S(b.id); s.style = k; s.text = null; });
  openId = null; render();
}
function resetAll(){
  if(!confirm('모든 수정·삭제·문체 선택을 처음 상태로 되돌립니다.')) return;
  st = {}; openId = null; render();
}

/* ---------- 내보내기 ---------- */

/* 삭제되지 않은 비트를 순서대로 이어 붙인다.
   문단 사이는 빈 줄 하나 — 문체 지침의 "문장 사이 한 줄 공백". */
function build(){
  const lines = [];
  BEATS.forEach(b => { if(S(b.id).del) return; paras(b.id).forEach(p => lines.push(p)); });
  while(lines.length && lines[lines.length-1] === '***') lines.pop();   // 끝에 남은 구분선 제거
  return lines.join('\n\n');
}

function updateStat(){
  const chars = build().replace(/\n/g, '').length;      // 줄바꿈 뺀 글자 수
  const mix = {};                                        // 문체 구성 집계
  BEATS.forEach(b => {
    if(S(b.id).del) return;
    const s = S(b.id);
    const k = s.text != null ? '수정' : NAMES[s.style];
    mix[k] = (mix[k] || 0) + 1;
  });
  const dels = BEATS.filter(b => S(b.id).del).length;
  document.getElementById('stat').textContent =
    chars.toLocaleString() + '자 · '
    + Object.entries(mix).map(([k,v]) => k + ' ' + v).join(', ')
    + (dels ? ' · 삭제 ' + dels : '');
}

function exportMd(){
  const ep = window.EP || {};
  document.getElementById('out').value =
    '# ' + ep.num + '화 — ' + ep.title + '\n\n'
    + '> 본문 확정본\n\n---\n\n'
    + build() + '\n\n---\n\n**' + ep.num + '화 끝**\n';
  document.getElementById('copied').textContent = '';
  document.getElementById('dlg').showModal();
}

/* file:// 에서는 클립보드 API가 막히는 경우가 있어 execCommand를 먼저 쓰고,
   둘 다 실패하면 전체 선택 상태로 두어 사용자가 직접 복사하게 한다. */
function copyOut(){
  const ta = document.getElementById('out');
  ta.select(); ta.setSelectionRange(0, 999999);
  let ok = false;
  try{ ok = document.execCommand('copy'); }catch(e){}
  if(navigator.clipboard) navigator.clipboard.writeText(ta.value).then(()=>{}, ()=>{});
  document.getElementById('copied').textContent =
    ok ? '복사했습니다.' : '전체 선택했습니다. Cmd+C를 누르세요.';
}

/* ---------- 바깥 클릭으로 팝오버 닫기 ---------- */
document.addEventListener('click', e => {
  if(e.target.closest('.beat') || e.target.closest('.pop') || e.target.closest('.bar')) return;
  closePop();
  openId = null;
});

render();
