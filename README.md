![Agent Board showing sessions, usage and limits, with demo data](docs/board.png)

> Made-up demo data (`agent-board --demo`). Your real sessions, projects and pull requests show up the same way.

# Jazi's Agent Board 🦎

[![CI](https://github.com/jazithedev/agent-board/actions/workflows/ci.yml/badge.svg)](https://github.com/jazithedev/agent-board/actions/workflows/ci.yml)
[![license: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

A keyboard-driven terminal board for your **Claude Code background sessions**. It does what `claude agents`
does, and adds what you end up wanting once you run many sessions: which **project** each one belongs to,
**tags** (picked by hand or guessed from the prompt), **pull requests** that need you, your **usage and
rate limits**, a **model picker**, and Claude Code-style prompt handling (pasted-text chips, drafts that
survive while you look at other sessions).

Pure Python standard library: nothing to `pip install`, no accounts, no network calls of its own.

## Install

```sh
curl -fsSL https://raw.githubusercontent.com/jazithedev/agent-board/HEAD/install.sh | sh
```

That is all. It needs `python3` (3.10 or newer) and `git` or `curl`; no `sudo`, nothing system-wide, no PyPI
packages. It puts the code in `~/.local/share/agent-board`, adds an `agent-board` command to `~/.local/bin`,
and finishes by checking your setup so you know straight away if something is missing.

## Start

```sh
agent-board
```

That's the whole thing. Handy variations:

| Command | What it does |
|---|---|
| `agent-board` | open the board with your real sessions |
| `agent-board --demo` | explore it with made-up data; touches nothing |
| `agent-board --doctor` | check that Claude Code, `gh`/`glab`, a clipboard tool, etc. are set up, and say how to fix what is not |
| `agent-board --update` | update to the latest version |
| `agent-board --help` | all options |

To update both before every start, turn on *Startup › Update on start* in settings (`ctrl+s`): the board runs `claude update`, then `agent-board --update`, and restarts itself when it got a new version. Each step gives up after 2 minutes; a failed update is printed and the board opens anyway.

Press **`?`** inside the board: it lists exactly the shortcuts that work in the view you are looking at, in sections (moving around, the selected session, the prompt, tabs and settings), side by side in two columns when the window is short.

Re-run the install command any time to update, or `curl -fsSL https://raw.githubusercontent.com/jazithedev/agent-board/HEAD/install.sh | sh -s -- --uninstall` to remove it
(your tags and settings in `~/.config/agent-board` are kept).

<details>
<summary>Other ways to install</summary>

**pipx / pip** (needs pip 23 or newer; Ubuntu 22.04's bundled pip is too old, use the installer above there):

```sh
pipx install git+https://github.com/jazithedev/agent-board
# or:  python3 -m pip install --user git+https://github.com/jazithedev/agent-board
```

**Straight from a clone**, with no install step at all:

```sh
git clone https://github.com/jazithedev/agent-board && cd agent-board
./agent_board.py
```

</details>

## Requirements

- **Claude Code** with background sessions (`claude agents --json` must work: `agent-board --doctor` checks it).
- **Python 3.10+** with the standard `curses` module (included with Python on Linux and macOS).
- A terminal with 256 colours and UTF-8. Mouse support is optional; it works in most terminals.
- Optional: `gh` and/or `glab` for the pull-request views, `xclip` / `wl-clipboard` for the clipboard (see below).

Developed and tested on Linux (X11). CI runs the tests on Python 3.10 to 3.13. macOS should work but is untested.

## What you get

**Sessions**, grouped as *Awaiting input*, *Ready to merge*, *Ready for pull request*, *Working*, *Idle* and *Completed*. A session whose process has finished
its turn is shown as **Idle**, even when Claude Code's own state still says "working".

- **Ready for pull request**: the session finished its turn and left commits of yours without a pull request, or an open pull request that your own review skill has not checked. It sees the commits on the newest branch the session had in a worktree.
- **Ready to merge**: every open pull request of the session is a draft your review skill checked, or one its reviewers approved, and none has conflicts, failing checks or requested changes. A review counts for all branches the session had by then, also when you commit fixes after it; a branch started later needs its own. The skill is `/code-review:code-review`; list others under *Pull requests › Own review skills* in settings (`ctrl+s`), separated by commas. Both categories follow the pull requests as last loaded (`ctrl+l` loads them now; after a restart, those of the last run show until the first load is in), and only for the projects chosen there. A session that asked you something is listed here too and keeps its ◆.
- **Projects**: every session shows its project (worktrees fold into their repository); `ctrl+b` groups the list by project instead of by status, and the board remembers your choice.
- **Tags**: the board tags a session with what it *worked on*, not with everything it mentions. **Tickets** (`Ticket: ABC-123` for Jira, `Ticket: #804` for a GitLab work item or GitHub issue) come from the first prompt, the title and the branches its worktrees had, also those created later (`764-premium` → `#764`); a bare `#804` counts on GitLab only. **Pull requests** (`PR #42`, on GitLab `MR !42`) come from the session's own turn reports and the first prompt. `Code Review`, `ADR: BE-0012` (an Architecture Decision Record: a zero-padded key such as `BE-0012` or `ADR-0020`) and `DR: RM#1` (a Decision Record: `DR #1`, `RM DR#1`, `DR: LRT#2`) come from the first prompt and the title. Links to other repositories are left out, and only the first paragraph of the prompt counts, because what follows is often pasted. A row shows two of each kind, then `+3` for the rest; `ctrl+f` finds a session by any of its numbers, the ones behind the `+` too, and shows the one you searched for. `ctrl+g` lists them all, and `enter` there hides one the board got wrong. A session merging a PR for you (`m` in My PRs) also shows `Merging: #42` first. In the same picker you create, rename and delete tags of your own, and new sessions get suggested tags from your first prompt (editable rules).
- **Rename, pin, stop, delete** a session, all from the keyboard.
- **Later**: `ctrl+d` parks a session you will come back to. It moves to a *Later* section at the bottom of the list (in either grouping), dimmed apart from its status icon, and the Sessions tab numbers leave it out. It stays there when it needs you; `ctrl+d` again brings it back. A session is pinned or in Later, never both: `ctrl+t` on a parked session brings it back pinned.
- **Start a session** by typing in the prompt at the bottom: choose its **project** (`ctrl+p`) and its **model** (`ctrl+e`). The project list holds every directory you have used Claude Code in, not only those with sessions; `ctrl+t` in it pins a project (any `/path` you type can be pinned too). Typing `@` in the prompt lists the same projects like `/` lists commands: `tab` completes `@name` and the session starts in that project. A mention that opens the prompt only picks the project and is not sent; inside a sentence ("add this skill to my @web-app") the name stays in the text.
- **Slash commands**: type `/` for the list of commands and skills, as in `claude agents`. It filters as you type, `↑` `↓` choose, and `tab` or `enter` completes. Your own skills and commands, those of your installed plugins (including skills a plugin keeps in category folders) and the project's are read from disk; Claude Code's built-in commands are a snapshot (2.1.296), and anything else you can still type by hand.
- **Open a session** with Enter, → or a double-click. Coming back to the board is instant: no flash of your normal terminal.
- **Prompt like Claude Code**: long pastes collapse into `[Pasted text #1 +97 lines]` chips (the full text is what gets sent), `ctrl+j` adds a new line, a long prompt grows upward into as many rows as it needs (up to half the screen, then it scrolls with the caret), and a half-written prompt survives while you open other sessions. The caret moves with `←` `→`, a click, `ctrl+←` / `ctrl+→` (by word) and `home` / `end` (start / end of the caret row; again for the next / previous row), `↑` / `↓` between its rows; `delete`, `ctrl+w` and `alt+backspace` edit around it.
- **Mouse**: a click selects a session, a double-click opens it; dragging highlights text live and copies it.

**Pull requests** (optional). Two more tabs in the title row, **Review queue** and **My PRs**, for the projects that have sessions on the board, or the projects you tick under *Pull requests › Projects* in settings (`ctrl+s`): any folder you have used Claude Code in, with or without sessions. `alt+←` / `alt+→` move between tabs, and a click on a tab opens it. Numbers in brackets follow each tab name, with no words, in a fixed order: **Sessions** (awaiting input · ready to merge · ready for pull request · working · idle · completed), **Review queue** (to review), **My PRs** (conflicts and failing CI added together · changes requested and unresolved threads added together · approved) and **Mentions** (waiting on you). Red is broken (a conflict, failing CI), yellow waits on you, green is good (approved, completed; bright green is ready to merge), red-orange is ready for a pull request, orange is working and gray is idle. A number of zero is not shown, so go by the colour (and the order) to tell which is which; the brackets are left out when nothing is left or nothing is loaded yet. `?` lists the order too. The line under the tabs says when the PRs were loaded:

```
 🦎 Jazi's Agent Board    Sessions (1·3·4)  Review queue (3)  My PRs (2·1·1)  Mentions (4)
 demo data  · loaded 4m ago ───

  ● billing-api  2   github · acme/billing-api
▌ [ ]  #482  Refactor checkout totals  re-requested                                   @maria    2d  ⟳
  [ ]  #231  Bump stripe-php to 15.2                                                      @dave    1d

  ● web-app  1   github · acme/web-app
  [ ]  #479  Add CSV export to the citations report  teammate-approved                     @tom    5d

  ● mobile-app  0   gitlab · acme/mobile-app
     nothing waiting on you ✓

  USAGE  this machine · from local transcripts ──────────────────────────────────────────────────────
             turns  output  sessions    Models · 30d output
  Today        412     96k         3    fable-5          ███████░░░  71%
  7 days      3.1k    812k         9    opus-4-6         ██░░░░░░░░  22%
  30 days      12k    2.4M        31    sonnet-4-5       █░░░░░░░░░   8%
  All time     18k    5.1M        52
  14 days  ▂▅▂▁▁▅▇▄▂▁▃█▆▆
  cache reads 900M tokens, 30 days

  LIMITS  as of 3m ago ──────────────────────────────────────────────────────────────────────────────
  5-hour   ████████░░░░░░░░░░░░  38%  resets in 2h 13m  (Sat 23:11)
  Weekly   ██████████████░░░░░░  71%  resets in 3d 4h  (Wed 01:57)
  Disk     █████████████░░░░░░░  67%  30G free of 95G  ·  Claude data 1.3G  ·  worktrees 3.0G
────────────────────────────────────────────────────────────────────────────────────────────────────────
   space marks a PR for review, r starts a review session
 space mark · ctrl+a all · r review · enter open · o browser · ctrl+l refresh · ctrl+s settings · ct…
```

- **Review queue**: what is waiting for your review. `space` marks PRs, `r` starts **one review session per project** for the marked ones, named after its PRs (`Code Review: #123, #232`). `a` approves the highlighted PR on GitHub (`gh`) or GitLab (`glab`) after one confirming key (`a` or `enter`); once approved it leaves the queue. A PR with `[Collective]` in its title (the PR that gathers a stack whose PRs were reviewed one by one) is approved automatically each time the queue loads, if it does not have your approval yet; one try per PR, so a failure is reported once and not retried. A GitHub PR you approved before that asks for your approval again (new commits dismissed it, or the author re-requested you) gets a background review session of its own (`Re-review: #123`): your review command on that PR, told to look only at what changed since your approval and to approve it if nothing is crucial or dangerous, and otherwise to leave its findings. One session per PR and head commit, remembered across restarts. When such a session has finished and GitHub shows your approval on the PR's current commit, the board deletes the session; one that did not approve stays so you can read why. Turn it off with *Auto re-review* in settings (`ctrl+s`). PRs opened more than 30 days ago are hidden (the footer says how many); change the age, or show every PR, in settings (`ctrl+s`). `ctrl+b` groups the queue by ticket instead of by project: the key before the colon at the start of the title (`BI-1234: Fix totals`), PRs without one last under *No ticket*. Each row then names its project, and the board remembers your choice.
- **My pull requests**: yours, sorted by what needs you: conflicts, changes requested, failing checks, unresolved threads, or *approved*; a PR that needs you but is already approved shows an `approved` chip. A ⟳ on a row links the sessions working on it: those that worked on the PR, and those tagged with its ticket (from the branch or title), so one session on a ticket marks every PR it opened. Your drafts sit in a *Draft* section at the very bottom. Stacked PRs stay nested. `ctrl+g` tags a PR with any tag of yours, as in the session list (`Ready for QA` is in the default list, or type a new one); the tags show on its row and `ctrl+f` finds them. `f` on a PR with conflicts starts a background session (`Fix Conflicts: #123`) in its project that merges the base branch into the PR branch (in a new worktree), resolves the conflicts, runs the tests that cover them and pushes; never a force push, and it asks you when a conflict is ambiguous. A ⟳ marks the PR while it works. You rarely need `f`: each time My PRs loads, a PR with conflicts gets that session by itself (drafts are left alone; `f` still works on them), one per PR and head commit (remembered across restarts), unless a session is already working on the PR. When such a session (or one `f` started) has finished and the PR shows a new head commit without conflicts, the board deletes the session; one that did not get there stays so you can read why. Turn it off with *Auto fix conflicts* in settings (`ctrl+s`). `m` merges a PR: pick `s` squash, `m` merge commit or `r` rebase on the confirm line, and its remote branch is deleted. A PR that is up to date with green checks is merged right away; one behind its base, or with checks still running, gets a background session (`Merge: #123`) that merges the base into the branch (normal push), waits for every pipeline to pass and then merges it, stopping to tell you if anything fails. Once merged, that session cleans up: the PR's worktrees, its local branch and its remote branch go, and `git fetch --prune` / `git worktree prune` drop the stale entries; a worktree with uncommitted changes or a branch with commits outside the PR is kept and reported. Drafts, conflicts and failing checks are refused with the reason.
- The title row shows the counts in every view; the line under it says when the PRs were loaded and shows any load error. Refresh is every 15 minutes by default; change it (or set it to manual) in settings (`ctrl+s`), or press `ctrl+l`.
- GitHub uses `gh`; GitLab uses `glab`. Lookups are **read-only**; only `a` (approve) and the sessions you start change anything.

**Mentions** (optional). A fourth tab lists the Jira and Confluence threads that wait on you: someone asked you there after your last word. That is a comment that @mentions you (or an issue description that does), a reply under your own Confluence comment, or a Confluence decision record that names you as its *Approver* and is not decided yet. A thread where you never wrote counts from the first mention. The tab name shows how many wait on you: `Mentions (4)`.

```
  Waiting on you  3
▌ J  WEB-5149  Report management: cancel endpoint   asked                                       @Anna    2h
              │ you · 4h
              │   1. The insights service cannot cancel a running task, so I would not build this.
              │ Anna · 2h
              │   Agreed on the state map. @Jazi do I understand you correctly that we don't need Cancel
              │ 5 comments · Blocked · o opens it in the browser
  C  ADR-0010: where a refusal becomes an HTTP response   replied to you                       @Roman    3d
    “Should we have details at all? You will only ever have one exception there.”

  Asked to approve  1
  C  DR #13: delete a post's photo when the post goes?   approver · IN REVIEW                  @Roman    4h

  Answered by you  1   3 days after your reply they go
  J  WEB-4962  Rank tracker API returns null search volume   you replied                         @Tom    1d
```

- `enter` shows the last comments under the row, `o` opens the thread in the browser.
- `r` starts a background session (`Reply: WEB-5149`) that reads the thread and whatever it points to and **drafts** your reply; it never posts anything. It starts in the folder you set for the Jira project under *Replies › Folders* in settings (`BI=/srv/www/tools, FP=/srv/www/web`), else in your home folder. The prompt is a setting too. A ⟳ marks the thread while a session is on it, and `→` opens that session.
- Your reply on Jira or Confluence moves the thread to *Answered by you*, where it stays 3 days. `d` marks a thread done (you answered on Slack or in person) and `z` snoozes it for a day; both last until someone asks you there again. The marks are kept in `meta.json`.
- The first load looks back 7 days (*Mentions › First load* in settings: 7, 14, 30 or 60). After that, each load asks only for what changed since the previous one, so a board that was closed for a week catches up on the whole week. Loads run every 15 minutes (*Mentions › Refresh*) and on `ctrl+l` in the tab.

**Usage, limits and disk** (optional). The bottom of the screen can show your recent usage (turns, tokens, models, projects, from your local transcripts), your **5-hour and weekly rate limits** (account-wide) with a countdown to each reset, and a **Disk** row: how full the disk is, how much is free, and how much Claude Code's own data and your sessions' git worktrees take. The bar turns yellow below 15% free and red below 5%. If your projects live on another disk, each disk gets its own row.

## Pull requests: setup

1. Log in once: `gh auth login` and/or `glab auth login`.
2. **GitHub** takes two requests per refresh (`gh api graphql`, kept apart so neither runs past GitHub's 10 s limit; an HTTP 502 is retried once): first your open PRs, with their review decision, merge state, checks and stacks, and the open PRs that request your review, by name or through one of your teams (`review-requested:@me`). GitHub drops a team's request as soon as any member reviews, so the second request reads the review-request history of your projects' open PRs (plus `gh api user/teams` for your teams): a PR asked of you or your team stays in the queue after a teammate approves it, until you review it yourself. Turn that off with *Team reviews* in settings (`ctrl+s`). New commits that dismiss your approval leave no review request either, so it also reads the open PRs you reviewed: one whose approval from you was dismissed comes back to the queue, to be approved again.
3. **Review queue chips**: `re-requested` (asked again after you reviewed), `teammate-changes-requested` and `teammate-approved` (someone other than you and the author reviewed; bots such as Copilot do not count).
4. **Review sessions** run `/code-review:code-review <urls>` by default (from the same marketplace: `/plugin install code-review@jazis-ai-marketplace`). Change the command, and the prompt used for GitLab merge requests, in `ctrl+s` if you use something else, for example the built-in `/code-review`.

## Mentions: setup

1. Create an API token at <https://id.atlassian.com/manage-profile/security/api-tokens>.
2. In the board, `ctrl+s`: under *Mentions*, set *Atlassian site* (`acme`, `acme.atlassian.net` or any link to it), *E-mail* and *API token*. The token is never drawn on screen.
3. They are saved to `~/.config/agent-board/atlassian.json`, readable only by you, not to `meta.json`.

Each load is a few read-only REST calls with that token: one Jira search (`comment ~ "<your account id>" OR description ~ …`), then the comments of each issue it finds; four Confluence searches (comments that mention you, your own comments, new comments on pages you commented on, pages that mention you), then the comments of each page they touch. What was loaded is kept in `~/.cache/agent-board/mentions.json`; deleting it only makes the next load a first load again.

## Account limits: setup

Claude Code only exposes your rate limits inside a running session, so a tiny companion mod copies the latest reading to a file the board reads. Install it from inside Claude Code:

```
/plugin install agent-board-limits --marketplace jazithedev/agent-board
```

or let the installer do it: `curl -fsSL https://raw.githubusercontent.com/jazithedev/agent-board/HEAD/install.sh | sh -s -- --with-limits-mod`.

The block shows "no reading yet" until a session that loads the mod finishes a turn, and the reading is as fresh as your last turn (its age is shown).
The mod only writes `~/.cache/agent-board/limits.json`.

## Clipboard

Copying (a mouse drag, `ctrl+x` / `ctrl+y` on the prompt) and `ctrl+v` need a clipboard tool. Without one, copying only works if your terminal supports OSC 52, and many do not (GNOME Terminal, Xfce Terminal).

```sh
sudo apt install xclip          # X11
sudo apt install wl-clipboard   # Wayland
```

`ctrl+shift+v` (your terminal's own paste) always works. `agent-board --doctor` tells you which case you are in.

## Keys

`?` shows the full list for the current view. The essentials, in the session views:

| Key | Does |
|---|---|
| `alt+←` `alt+→` · click a tab | switch between the Sessions, Review queue, My PRs and Mentions tabs |
| `ctrl+b` | group the sessions by status or by project; in the Review queue, by project or by ticket |
| `↑` `↓` · click · double-click | select a session (after typing, they carry on from the session you left) · select it · open it |
| `home` `end` | jump to the first / last session (in the prompt they move the caret to the start / end of its row, then of the next / previous one) |
| `enter` `→` | open the selected session |
| type, then `enter` | start a new background session; it is selected, so `→` opens it |
| `/` | list slash commands and skills: `↑` `↓` choose, `tab` or `enter` completes |
| `ctrl+n` | dictate into the prompt: press to record, press again to stop ([setup](#dictation)) |
| `ctrl+p` · `ctrl+e` | choose the project · the model for new sessions |
| `ctrl+r` · `ctrl+g` · `ctrl+t` | rename (in the session's own row, the old name selected so typing replaces it) · tags · pin |
| `ctrl+d` | move the session to *Later* at the bottom of the list, or back |
| `ctrl+x` | stop (working or idle) or delete (finished): asks first, `x` or `ctrl+x` again confirms |
| `ctrl+f` | find |
| `ctrl+l` · `ctrl+s` | refresh pull requests · settings |
| `ctrl+c` | clear the typed prompt (never quits) |
| `esc` | leave the list, clear the prompt, then quit |

## Dictation

`ctrl+n` records from your microphone, and a second `ctrl+n` stops and turns the speech into text at the caret. Read it, edit it, press `enter`. With the default command the words show at the caret while you speak, in the colour of typed text, about a second behind you, and turn into prompt text when you stop. (`ctrl+v` stays paste.) While it records, the footer draws a live level meter (`● recording ▁▂▅▇▅▃▁`) read from the recording itself, so a flat line tells you the wrong or a muted microphone is in use. It needs a recorder that writes 16 kHz, 16-bit WAV, as the default does. It works on the Sessions tab and nothing is sent anywhere by the board itself: two commands do the work, and both are settings (`ctrl+s`), so you can swap either:

- **Dictation › Recorder**: writes a WAV file. Default: `arecord -q -f S16_LE -r 16000 -c 1 {audio}` (`sudo apt install alsa-utils`).
- **Dictation › Command**: reads that file and prints the text on stdout. Default: the bundled `dictate.py`, which runs [faster-whisper](https://github.com/SYSTRAN/faster-whisper) locally (`pip install faster-whisper`; the first run downloads the model). Choose the model with `AGENT_BOARD_WHISPER_MODEL` (`tiny`, `base` by default, `small`, …). A command of your own has no live text.
- **Dictation › Language**: the language you speak, for example `pl`. Default: English (or `AGENT_BOARD_WHISPER_LANGUAGE` when set); `auto` lets Whisper guess, which short recordings often get wrong.

`{audio}` stands for the recording's path; a command without it gets the path as its last argument. Any speech-to-text client fits, for example `whisper-cli -m ~/models/ggml-base.en.bin -nt -f {audio}` for whisper.cpp. The recording lives in a temporary folder and is deleted when the text is ready.

Before it opens the microphone, `ctrl+n` checks that both commands are installed (and, for the default command, faster-whisper). If one is missing, nothing is recorded: the footer names what to install, for example `✗ speech to text needs faster-whisper (pip install faster-whisper): install it first, then press ctrl+n`.

## What it reads and writes

It is a viewer plus a remote control, and it is careful about both:

- **Reads**: `claude agents --json --all`, each job's `~/.claude/jobs/<id>/state.json`, your transcripts in `~/.claude/projects/` (usage numbers, branches and which skills ran), and the remote and branches of your projects from `git`.
- **Writes**: only its own files: `~/.config/agent-board/meta.json` (renames, tags, pins, settings), `~/.config/agent-board/atlassian.json` (the Atlassian login, mode 600), `~/.cache/agent-board/mentions.json` (loaded threads), `~/.cache/agent-board/pullrequests.json` (the pull requests last loaded) and, by the optional mod, `~/.cache/agent-board/limits.json`. It never edits Claude Code's files.
- **Runs** `claude attach`, `stop`, `rm`, `logs` and `--bg` when you ask, always after a confirmation for `stop`/`rm`.
- Pull-request lookups are read-only `gh` / `glab` calls, and Mentions are read-only calls to your Atlassian site. Nothing is sent anywhere else, and the board never writes to Jira or Confluence.

## Configuration

Everything lives in the board (`ctrl+s`, `ctrl+g`, `ctrl+e`). For scripts and tests there are environment variables:

| Variable | Default |
|---|---|
| `AGENT_BOARD_CLAUDE` | `claude`: the Claude Code command |
| `AGENT_BOARD_META` | `~/.config/agent-board/meta.json` |
| `AGENT_BOARD_LIMITS` | `~/.cache/agent-board/limits.json` |
| `AGENT_BOARD_ATLASSIAN` | `~/.config/agent-board/atlassian.json` |
| `AGENT_BOARD_MENTIONS_CACHE` | `~/.cache/agent-board/mentions.json` |
| `AGENT_BOARD_PRS_CACHE` | `~/.cache/agent-board/pullrequests.json` |
| `AGENT_BOARD_JOBS_DIR` | `~/.claude/jobs` |
| `AGENT_BOARD_PROJECTS_DIR` | `~/.claude/projects` |

## Troubleshooting

Run **`agent-board --doctor`** first: it checks Python, your terminal, Claude Code, `gh` / `glab`, the clipboard and the limits mod, and says how to fix each.

- **Empty board**: you have no background sessions yet. Type a task in the prompt, or run `claude --bg "…"`.
- **`agent-board: command not found`** right after installing: add `~/.local/bin` to your `PATH` (the installer prints the exact line) and open a new terminal.
- **Odd symbols or colours**: use a UTF-8 locale and a 256-colour terminal (`TERM=xterm-256color`).
- **Inside tmux**: enable mouse passthrough and OSC 52 (`set -g set-clipboard on`) if you want drag-to-copy without a clipboard tool.
- **`ctrl+s` seems to freeze the terminal**: that is terminal flow control; the board turns it off while it runs.

## Good to know

- This is an **unofficial** companion tool, not affiliated with or endorsed by Anthropic. It relies on parts of Claude Code that are not a documented, stable API (`claude agents --json`, the jobs folder), so a future Claude Code release can break it. Developed against 2.1.295 and 2.1.296. Please open an issue if it does.
- Opening a session runs `claude attach` behind a pseudo-terminal of the board's own, which is what makes returning instant. Pressing ← inside a session, or Ctrl+Z, returns you to the board; the session keeps running.

## Development

```sh
git clone https://github.com/jazithedev/agent-board && cd agent-board
python3 -m unittest discover        # ~370 tests, about 20 seconds
python3 -m pip install ruff && ruff check .
./agent_board.py --dump --demo --view review   # print a screen as plain text
```

| File | |
|---|---|
| `agent_board.py` | the board: data, state, rendering, input handling |
| `pullrequests.py` | pull-request and merge-request fetching (GitHub via `gh`, GitLab via `glab`) |
| `dictate.py` | the default speech-to-text command for dictation (faster-whisper) |
| `mods/agent-board-limits/` | the companion Claude Code mod |
| `install.sh` | the installer |
| `test_*.py` | unit tests; several drive real pseudo-terminals |
| `.github/` | the pipelines below, Dependabot and the pull-request template |

### Pipelines

Every pull request, and every push to the default branch, runs these on GitHub:

| Check | What it guarantees |
|---|---|
| **Lint** | `ruff`: no unused or undefined names, no obvious bug patterns |
| **Tests** | the whole suite on Python 3.10, 3.11, 3.12 and 3.13; it also scans every published file for e-mail addresses and home-directory paths |
| **Installer** | `install.sh` passes `shellcheck`, installs into an empty home, updates, runs and uninstalls cleanly |
| **Packaging** | the wheel builds, `twine check` passes, and the installed `agent-board` command runs |
| **Manifests** | the plugin and marketplace files agree with each other and with the files they name |
| **Secret scan** | `gitleaks` over the whole history |
| **Workflow files** | `actionlint` checks the pipelines themselves |
| **CodeQL** | GitHub's security analysis, also weekly |

One summary check, **CI passed**, is green only when all of them are, so it is the one to require before merging. Dependabot keeps the actions up to date.

## License

[MIT](LICENSE) © Krzysztof Trzos (Jazi) · [jazi.pl](https://jazi.pl)
