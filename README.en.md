[한국어](README.md) · **English** · [日本語](README.ja.md) · [简体中文](README.zh.md)

# Slop Writer

<p align="center"><img src="안내/en/만화/01.jpg" width="720" alt="1. What goes wrong in a long web chat"></p>

<p align="center"><img src="안내/en/만화/02.jpg" width="720" alt="2. For an agent, your folder is its memory"></p>

<p align="center"><img src="안내/en/만화/03.jpg" width="720" alt="3. Agents aren't just for coders"></p>

<p align="center"><img src="안내/en/만화/04.jpg" width="720" alt="4. Fix it in words and everything gets rewritten"></p>

<p align="center"><img src="안내/en/만화/05.jpg" width="720" alt="5. Beats — an episode cut into scene-sized chunks"></p>

<p align="center"><img src="안내/en/만화/06.jpg" width="720" alt="6. Two ways to edit a beat"></p>

<p align="center"><img src="안내/en/만화/07.jpg" width="720" alt="7. How it works"></p>

<p align="center"><img src="안내/en/만화/08.jpg" width="720" alt="8. Getting started"></p>

<p align="center"><img src="안내/en/만화/09.jpg" width="720" alt="9. Write"></p>

<p align="center"><img src="안내/en/만화/10.jpg" width="720" alt="10. It comes back written in beats"></p>

<p align="center"><img src="안내/en/만화/11.jpg" width="720" alt="11. Style edits and red marks"></p>

<p align="center"><img src="안내/en/만화/12.jpg" width="720" alt="12. Accept and publish"></p>

<p align="center"><img src="안내/en/만화/13.jpg" width="720" alt="13. Same loop every episode"></p>


> **A proof sheet for writing and revising fiction with Claude Code.**
> Instead of asking a chat to "fix that part", you split the draft into beats (scene-sized chunks), leave a note on each beat, and only what you accept goes into the draft. It is not a standalone program — it runs inside Claude Code.
>
> **Language note:** the proof sheet and the published edition show their buttons in your browser's language (Korean, English, Japanese or Simplified Chinese — a picker at the top switches it). The style guides, the bundled docs and what the page sends to Claude stay **Korean**; Claude answers in the language you write in. Button names are given below as English (Korean).

<p align="center"><img src="안내/en/compare.png" width="820" alt="Fixing it in chat returns the whole draft rewritten; on a proof sheet you leave a note per beat, changes show in red, and only accepted edits go into the draft"></p>

## How it works

<p align="center"><img src="안내/en/overview.png" width="820" alt="Claude Code reads the draft in your folder, builds a proof sheet and posts it; you open it on a PC or phone, leave notes per beat and send; Claude Code edits and reposts, and writes the draft only when you accept"></p>

1. **The draft is a set of .md files in your folder.** Claude Code works in that folder.
2. Claude Code cuts the draft into **beats**, builds a proof sheet and posts it as a claude.ai artifact (a web page). Open it in a PC or phone browser.
3. Mark beats on the sheet and press Send to Claude (클로드에게 보내기) — **the running Claude Code session is notified**, edits, and reposts to the same address. Changes show in red.
4. **The draft .md only changes when you Accept (확정).** Edits you don't like are simply discarded.

### What you can put on a beat

| Mark | Meaning |
|---|---|
| **Note (지침)** | Say in words how to change it |
| **Edited text (고친 본문)** | Replace the beat with text you wrote |
| **Delete (삭제)** | Drop the whole beat |
| **Style n (문체 n)** | Rewrite in one of the six directions below |
| **Write (본문화)** | Write a **blank episode** from scratch: plot and notes, a rough target length and the number of beats. Not for revising existing text |

<p align="center"><img src="안내/en/styles.png" width="820" alt="Six style directions: trim, show, flesh out, rewrite, expand, de-AI"></p>

### Hand it over in pieces

The draft is never handed to the AI in one piece. It is cut into beats small enough to judge, and each beat is handled on its own.

- **A beat is the unit you assign and the unit you choose.** If one beat is off, redo just that beat; the rest stays.
- **Context goes in, edits stay inside the beat.** Claude reads the whole draft, the setting and the style guide as reference, but only changes the beats you marked.
- **A person accepts.** Edits only show in red on the sheet; the draft (.md) changes only on Accept. Don't like it — Roll back (롤백).

### Why Claude Code

<p align="center"><img src="안내/en/why.png" width="820" alt="① Redefined words (beat = scene chunk, Apple = an in-story name) are read and edited by your meaning all session, without slipping back to the usual one. ② Artifacts: you send from a PC or phone, the proof sheet page notifies Claude Code, and Claude Code reposts to the same address — no server, no port, no shared Wi-Fi"></p>

- **Keeps redefined words straight.** Say "Apple" is a proper noun in your story — it reads it as that name, not as the fruit or the company. The same goes for this tool's "beat" (a scene chunk, not a music beat), Accept and style types. Other AIs can do this too, but at picking up a newly defined concept fast and not confusing it with the usual meaning, Claude is currently the best.
- **Artifacts.** The proof sheet is a claude.ai artifact, so it opens in a PC or phone browser with no server, and pressing Send to Claude notifies the running Claude Code session directly. Claude reposts to the same address. No server, no port, no shared Wi-Fi.

## Requirements

| | |
|---|---|
| Claude Code + a claude.ai account | Posts and receives the proof sheet as an artifact |
| Python 3 | Standard library only. Pillow only if you add illustrations |
| Node.js | Self-checks that the generated page works |

## Start in 3 minutes

Open Claude Code in an empty folder and paste this repository's address.

```bash
mkdir my-novel && cd my-novel
claude
```

> Start a new novel with https://github.com/solitaryflyingbird/slop-writer. Title: "…".

Claude clones the repository into that folder, creates a blank episode 1 and posts the proof sheet. You can also clone it yourself.

```bash
git clone https://github.com/solitaryflyingbird/slop-writer.git my-novel
cd my-novel
claude          # "Start a new novel. Title: …"
```

1. When the sheet opens, press **Write (본문화)** at the top. Fill in plot and notes, target length and number of beats, then Attach to this episode (이 화에 걸기) → Send to Claude.
2. Claude writes episode 1 in that many beats and reposts the sheet.
3. Now leave notes on beats and send (the command box is normally **Revise (수정)**); the edited text comes back into each beat's edit box. When you like it, set the command box to **Accept (확정)** and send — it goes into the draft .md.

<p align="center"><img src="안내/en/cycle.png" width="640" alt="Each episode loops through write, revise, accept, publish"></p>

The next episode works the same way — say "make episode 2" and a blank episode 2 appears on the sheet, ready for Write.

## The five commands

Whatever you type in the **command box** next to Send goes to Claude with your marks (empty means Revise; Accept if there is edited text). If no notification shows up, you can also just say the word to Claude.

<p align="center"><img src="안내/en/confirm.png" width="760" alt="On Accept, the edits on the sheet go into the draft .md and a clean new proof sheet is posted"></p>

| Word | What it does | Draft .md |
|---|---|---|
| **Revise (수정)** | Edits as marked and puts the result in the sheet's edit boxes | untouched |
| **Accept (확정)** | Writes the edits you kept into the draft and posts a clean sheet | changed |
| **Roll back (롤백)** | Throws away pending edits and returns to the last accepted version | untouched |
| **Guide (지침)** | Saves style-guide changes made on the sheet into the docs and reposts | untouched |
| **Publish (발행)** | Builds a read-only edition of accepted episodes 1–n at a separate link | untouched |

Usually: get edits with Revise → delete the ones you don't want on the sheet → send again with Accept. The draft never changes before Accept, and every Accept keeps a backup copy in `쓰레기통/` (trash).

## Publish — the version others read

Press **Publish (발행)** at the top of the sheet and choose how many episodes to include. Claude builds a **read-only edition** (cover · episode list · reader) from the accepted draft and posts it at a link separate from the proof sheet. Republishing keeps the same link.

- Only the accepted draft goes in; edits not yet accepted are left out.
- Branches (`3화a`), drafts-ahead and appendices are left out, as are headers and beat dividers.
- Title, pen name, tags and blurb on the cover come from `발행 정보.md` at the top of the folder. If it is missing on first publish, Claude asks and creates it.
- **Published episodes are hidden on the proof sheet** (a checkbox in the publish dialog, on by default), so the sheet only shows work in progress.
- **To revise a published episode**, press "Hidden n (숨김 n)" at the end of the sheet's tabs to bring it back. Accept the changes and the edition updates at the same link.

## Writing the draft

Put files named `N화 제목.md` (episode N, title) at the top of the folder.

```
# 1화 — 시작

> header: notes · revision log (not shown on the sheet)

---

First paragraph.

Next paragraph.

+***+

First paragraph of the next beat.
```

- After the header, leave a blank line and put `---`. The body goes below it.
- A line with `+***+` divides beats. Without it, the whole episode is one beat.
- Use only one header divider `---` (with two or more, sheet generation stops).
- If the last paragraph looks like `**1화 끝**` (`**…끝**`, "end"), it is left off the sheet.
- Branches of the same episode get a letter after the number: `3화a` · `3화b`.
- An illustration is a single line `![caption](이미지/file.png)`.

## Tools

Claude runs these for you. Commands always run from the top of the folder; all tools live in `작업시 필독/도구/`.

| Command | What it does |
|---|---|
| `한바퀴.py [received html] *화*.md --title '…' --out 교정지.html` | Accept → spelling → text → viewer → proof sheet in one go. Usually the only one you need |
| `통합교정지생성.py *화*.md --title '…' --out 교정지.html` | Builds the proof sheet only |
| `새화.py N "title"` | Creates a blank episode N |
| `본문화쓰기.py "N화 제목.md" text.txt --beats K` | Puts written text into a **blank** episode (refuses if it has text) |
| `맞춤법.py [--fix] *화*.md` | Checks and fixes Korean spacing and common spelling |
| `대조본생성.py before.md after.md` | A side-by-side comparison you can flip between |
| `뷰어생성.py` | A reading view, `전체보기.html` |
| `발행본생성.py [--upto N]` | The read-only edition, `발행본/발행본.html` |

Arguments and caveats are in [`작업시 필독/도구/README.md`](작업시%20필독/도구/README.md); how the sheet works end to end is in [`작업시 필독/소설 교정 아티팩트 — 작성 양식.md`](작업시%20필독/소설%20교정%20아티팩트%20—%20작성%20양식.md) (Korean).

## Style · setting

- `작업시 필독/문체 예시포함.md`: three styles and the "next style improvement points". Only these points appear in the sheet's Style (문체 수정) dialog. Use `--style <file>` for another document.
- `작업시 필독/문체 타입.md`: definitions of style types 1–6. Putting "Style n" on a beat sends this definition with the request.
- **Editing the style prompts** — use **Edit guide (지침 고치기)** in the sheet's Style dialog to change the points and each type's definition.
  - Saved changes apply on that sheet right away (from the next style request).
  - Press Send and Claude writes them into both documents; the next sheet carries them too.
  - You can also edit the documents directly or ask Claude in words.
- `작업시 필독/문체 6 티 빼기.md`: the guide for style 6.
- Keep long planning documents such as the plot in `작업시 필독/`. Characters, places and terms go in the **setting notes** below.

## Setting notes

Characters, places and terms live in one file, `작업시 필독/설정집.md`. A blank template is created along with a new episode (`새화.py`), and the proof sheet always ends with a **Setting notes (설정집) tab**.

- **Adding an entry** — at the bottom of the Setting notes tab, press **+ Add entry**. Fill in category, name, keywords (aliases · forms of address), "Always include" and the text, then Add entry. It is added in red after the last entry of that category; send with Accept and it goes into the file.
- **Editing** — tap a box, edit it like a beat and accept.
- **How it is used** — Claude reads the entries whose keywords appear near the beats being edited, plus the "Always include" ones. Write down "Apple" as an in-story proper noun and it is read in that sense, not as the fruit.
- To use another file as the setting notes pass `--notes <file>`; `--notes -` turns the tab off.

## Folder

```
slop-writer/
  1화 제목.md …        draft (top of this folder)
  안내/                 README images
  작업시 필독/
    소설 교정 아티팩트 — 작성 양식.md   how the sheet works · round-trip rules (reference)
    문체 예시포함.md · 문체 6 티 빼기.md  style guides
    설정집.md          characters · places · terms (Setting notes tab)
    도구/              sheet generation · accept · spelling, etc.
  시험/                maintainer tests
```

`교정지.html` · `전체보기.html` · `본문/` · `발행본/` are generated by the tools — don't edit them by hand (they are not committed either).

## Tests (maintainers)

Each time a sheet or edition is generated, the generator runs the page itself (including clicking every button and number) and stops with "don't publish" if anything breaks. If a published page hits an error, a red bar appears at the bottom — pass that text to Claude.

`python3 시험/같은지.py` compares results with the old writing tool and prints "skipped" if the old tool isn't there. `node 시험/누르기.test.js` clicks through the whole sheet in real Chrome (needs puppeteer-core). `node 시험/발행본.test.js` builds and reads an edition. `node 시험/설정집.test.js` adds a setting entry and accepts it. `node 시험/본문화.test.js` runs one round of Write on a blank episode. What each checks: [`시험/리팩토링 기록.md`](시험/리팩토링%20기록.md) (Korean).

## License

MIT. See [`LICENSE`](LICENSE).
