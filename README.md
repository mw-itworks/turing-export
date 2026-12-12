# turing-export

🇩🇪 [Deutsche Anleitung](README.de.md)

A [Claude Code](https://code.claude.com/docs) skill that turns the Turing College **AI Engineering** course pages into compact, easy-to-read **study guides (PDF + Markdown)** – one per part plus one for the sprint project, in the language of your choice.

For each part of a sprint it:

1. **reads** the course page – read-only, nothing is submitted;
2. **checks the external links** (articles, docs, papers) and works the useful content into the guide – links that are really worth your time are marked **WORTH READING**;
3. **writes a study guide** – shortened but understandable, with callout boxes (mandatory/optional exercises, project relevance, pitfalls), a glossary and a link list;
4. **renders a PDF** and keeps the Markdown source and the original course text next to it.

```
turing-exports/
├── Sprint 2/
│   ├── Sprint 2 - 01 - Turing College - Introduction to LangChain and Chains.pdf
│   ├── Sprint 2 - 02 - Turing College - Retrieval-Augmented Generation (RAG).pdf
│   ├── Sprint 2 - Project - Turing College - Building Applications with AI.pdf
│   ├── _markdown/  ← editable source of each PDF
│   ├── _sources/   ← original course text + link assessments
│   └── _stats/     ← time and usage of each run (JSON)
└── turing-export-stats.json  ← all runs at a glance
```

> **Personal use only.** The course content belongs to Turing College. Use the exports for your own studies and don't share them publicly.

**Quick start:** install (2 steps below) → start a new Claude Code session → type `/turing-export` → answer the two setup questions.

---

## 1. Prerequisites

| You need | Notes |
|---|---|
| [Claude Code](https://code.claude.com/docs) | CLI, desktop app or VS Code extension, with a Claude plan or API account |
| **Google Chrome, Microsoft Edge or Chromium** installed | always needed – the PDFs are printed with it invisibly in the background, even if you normally use another browser ([why](#why-chrome-or-edge-for-the-pdfs)) |
| A Turing College account | log in at intra.turingcollege.com in your browser |
| *Optional:* the [Claude in Chrome](https://claude.com/chrome) extension | lets Claude read the course pages by itself. Without it you save the pages yourself (about 30 seconds per page) – see [Usage](#4-usage) |

**Windows:** Edge is preinstalled – nothing to do. **macOS / Linux:** if you only use Safari or Firefox, install [Google Chrome](https://www.google.com/chrome/) (or Chromium) once; you never have to open it.

Python is needed as well, but **uv** (installed in step 2) takes care of that – including Python itself if it is missing.

## 2. Installation (2 steps)

**Step 1 – get the skill folder** into your personal skills folder and **name it `turing-export`**. The easiest way is `git clone` (needs [Git](https://git-scm.com/downloads)). Without Git, download the ZIP from GitHub and copy the folder – the one that directly contains `SKILL.md`.

Where is your skills folder?

| Your setup | Skills folder |
|---|---|
| Standard | `.claude/skills` in your home directory (`~/.claude/skills`, Windows: `C:\Users\<you>\.claude\skills`) |
| You moved Claude's folder elsewhere (environment variable `CLAUDE_CONFIG_DIR` is set) | `skills` inside that folder, e.g. `D:\AI\Claude\config\skills` |

The commands below pick the right folder automatically: they use `CLAUDE_CONFIG_DIR` if it is set, otherwise the standard folder.

### Easiest way: `git clone`

macOS / Linux (Terminal) or Git Bash:

```bash
SKILLS="${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills"
mkdir -p "$SKILLS"
git clone https://github.com/mw-itworks/turing-export.git "$SKILLS/turing-export"
```

Windows (PowerShell):

```powershell
$skills = if ($env:CLAUDE_CONFIG_DIR) { "$env:CLAUDE_CONFIG_DIR\skills" } else { "$HOME\.claude\skills" }
New-Item -ItemType Directory -Force $skills | Out-Null
git clone https://github.com/mw-itworks/turing-export.git "$skills\turing-export"
```

To update later, run `git pull` inside the `turing-export` folder. Then continue with step 2 below.

### Without Git: ZIP download

On the GitHub page click **Code → Download ZIP** and unzip it. The unzipped folder is called `turing-export-main`.

**Step 2 – install [uv](https://docs.astral.sh/uv/)**, a small tool that runs the Python scripts and installs what they need automatically.

### macOS / Linux (Terminal)

Run this in the folder that contains the unzipped skill folder (here called `turing-export-main` – the name GitHub gives it; adjust if yours differs). If you used `git clone`, skip "Step 1" in the commands and run only the uv line:

```bash
# Step 1: copy the skill
SKILLS="${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills"
mkdir -p "$SKILLS"
cp -r turing-export-main "$SKILLS/turing-export"
echo "Installed to: $SKILLS/turing-export"

# Step 2: install uv (skip if `uv --version` already works)
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### Windows (PowerShell)

```powershell
# Step 1: copy the skill
$skills = if ($env:CLAUDE_CONFIG_DIR) { "$env:CLAUDE_CONFIG_DIR\skills" } else { "$HOME\.claude\skills" }
New-Item -ItemType Directory -Force $skills | Out-Null
Copy-Item -Recurse turing-export-main "$skills\turing-export"
"Installed to: $skills\turing-export"

# Step 2: install uv (skip if `uv --version` already works)
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

> If you set `CLAUDE_CONFIG_DIR` only inside an app (not as a system/user environment variable), the terminal doesn't see it – then copy the folder by hand into `<your Claude folder>/skills/turing-export`.

### Check the installation

Open a **new** terminal window (so it finds uv) and run the renderer from the folder printed above (`Installed to: …`):

```bash
uv run "<installed folder>/scripts/render.py" --help
```

The first run downloads the Python packages and then prints the renderer's help text – then everything is in place.

Then **start a new Claude Code session** (or restart the CLI). Skills are loaded at session start; typing `/turing-export` should now suggest the skill.

<details>
<summary>Alternatives: without uv, only for one project</summary>

- **Without uv:** install Python 3.9+ and run `python3 -m pip install -r "<installed folder>/requirements.txt"` (Windows: `python -m pip …`). If pip refuses with *externally-managed-environment* (common on macOS with Homebrew and on recent Linux), use uv instead.
- **Only for one project:** put the folder into `.claude/skills/turing-export` inside that project folder instead. The skill is then available only when Claude Code is started in that project.

</details>

## 3. First run: your settings

The first time you run `/turing-export`, Claude asks two questions:

1. **Language** of the study guides – e.g. English or German (any other language works too).
2. **Output folder** – where the PDFs go. Easiest: `~/turing-exports` (a folder in your home directory) or any full path such as `D:/Study/Turing`. A relative path like `./turing-exports` is created inside the folder in which you start Claude Code, so it changes with that folder.

The answers are saved in `config.yaml` in the skill folder and used from then on. You can edit the file any time – all options:

```yaml
language: "English"            # language of the study guides
output_dir: "~/turing-exports" # where the exports go ("~" = home folder)
check_links: true              # evaluate external links (slower, but richer guides; uses some extra
                               # plan usage, on the small, inexpensive Haiku model)
code_variant: "Python"         # keep the Python or the TypeScript code examples
```

## 4. Usage

There are two ways to give Claude the course pages. Everything after that – link checks, study guide, PDF – is the same.

### Option A: with Claude in Chrome (automatic)

1. Chrome is open, you are logged in to Turing College, and the Claude in Chrome extension is signed in with **the same Claude account** as Claude Code.
2. Connect Claude Code to Chrome:
   - **CLI:** start with `claude --chrome`, or type `/chrome` in a running session (there you can also turn it on by default).
   - **VS Code:** type `/chrome` and turn on "Enabled by default".
   - **Desktop app:** uses the connected extension directly.
3. Type `/turing-export`. Claude opens the course in a new tab, finds the current sprint and works through its parts.

Requirements of the extension: a paid Claude plan (Pro, Max, Team or Enterprise) signed in via `/login` – it does not work with an API key, via Bedrock/Vertex, or in WSL. Details: [Claude Code with Chrome](https://code.claude.com/docs/en/chrome).

**What happens in your browser – please read:**

- Claude works in **your real Chrome with your own login**. It opens its own tabs, reads the course pages and runs a few small JavaScript snippets that only expand collapsed sections and collect text and links.
- It is **read-only on Turing College**: it never submits anything, answers quizzes or marks items as done. It never types passwords – on a login page or CAPTCHA it stops and asks you.
- Chrome may ask you to **allow Claude in Chrome on a site** (e.g. intra.turingcollege.com) – allow it.
- Keep Chrome open and **don't click around in Claude's tabs** while the export runs.

### Option B: from saved pages (no extension needed)

1. Open each part page of the sprint and the project page at intra.turingcollege.com. Collapsed code panels can stay closed – they are included in the saved file.
2. Save each page with **Ctrl+S** (macOS: **Cmd+S**) as **"Webpage, Complete"** (Chrome/Edge) or **"Web Page, complete"** (Firefox) into one folder, e.g. `~/turing-exports/inbox`.
   - Give every page **its own file name** (`part1.html`, `part2.html`, `project.html`, …) – browsers suggest the same name for every course page. Which sprint and part a page is, is read from the page itself.
   - Works with Chrome, Edge and Firefox. **Not with Safari** (it saves `.webarchive` files) – on a Mac use Chrome, Edge or Firefox for saving.
3. Type:

   ```
   /turing-export from ~/turing-exports/inbox
   ```

If Claude in Chrome is not available, the skill switches to this mode by itself and explains the steps. Limitation: external pages that only load with JavaScript can't be read in this mode – they are marked as a gap.

### Commands

| Command | What happens |
|---|---|
| `/turing-export` | All parts + the project of the current sprint. Existing PDFs are skipped. |
| `/turing-export part 3` | Only part 3 (`part 2,4` for several) |
| `/turing-export project` | Only the sprint project |
| `/turing-export redo part 1` | Re-creates part 1 even if its PDF exists |
| `/turing-export rebuild` | Re-writes guides and PDFs from the saved sources – no course reading, no link checks (e.g. after `in English` or a skill update) |
| `/turing-export sprint 1` | An earlier sprint instead of the current one; combinable, e.g. `sprint 1 part 3 redo` |
| `/turing-export in German` | This run in German – your saved setting stays unchanged |
| `/turing-export to ~/Desktop/notes` | This run into another folder |
| `/turing-export no-links` | Faster: lists the external links without evaluating them |
| `/turing-export typescript` | Keeps the TypeScript code examples instead of Python |
| `/turing-export https://intra.turingcollege.com/hardskills/...` | Starts from a specific course page (Option A) |
| `/turing-export from <folder>` | Uses saved pages (Option B) |

Options can be combined, e.g. `/turing-export part 2 in French no-links`.

#### Earlier sprints, `redo` and `rebuild`

- **`sprint <n>`** – Without it the skill exports the sprint that is currently active in Chrome. With `sprint 1` it uses the sprint tabs in the sidebar to open that sprint, even if you have moved on. All other options then refer to this sprint: `sprint 1 part 3` creates only part 3 of sprint 1, `sprint 1 project` only its project. The sidebar only shows the sprints of the current module; for older modules pass the URL of a course page instead.
- **`redo`** – Re-creates existing PDFs and does everything again: read the course page, check the links, write the guide, render. Useful when the course content has changed.
- **`rebuild`** – Re-creates guides and PDFs but does **not** read the course or check links; it uses the original texts and link assessments saved in `_sources/`. Much faster and cheaper, and it needs no Chrome. Useful after a language change (`rebuild in German`), a skill update, or if you do not like a guide. Parts without an original file are captured normally.

| Goal | Command |
|---|---|
| Part 3 of sprint 1 completely new, including course page and links | `/turing-export sprint 1 part 3 redo` |
| All of sprint 1 again in German, without reading the course | `/turing-export sprint 1 rebuild in German` |
| Only re-write the project of the current sprint | `/turing-export project rebuild` |

**Time:** a full sprint with 7 PDFs takes about 15 minutes (measured: 13 minutes for Sprint 1). Reading a page, checking its links and writing its guide run partly in parallel, so a PDF is finished about every 2 minutes.

**Usage limit:** an export counts against your Claude plan like any other work. Measured for Sprint 1 (6 parts + project, link checks on): just under **a third of a Pro plan's 5-hour window** (29 %). Max plans have correspondingly more room. If your window is already well used, export only some parts now and the rest later.

**Not sure? Start small:** run `/turing-export part 1` first and watch your plan's usage display.

**Lowering usage:** `part <n>` (only some parts), `no-links` (no link checks), `rebuild` (no course reading and no link checks – the cheapest way to re-create guides; measured for Sprint 1: about 5 minutes and under a fifth of a Pro plan's 5-hour window).

**Permission prompts:** Claude Code asks before it runs commands, writes files or fetches web pages (depending on your permission mode). Approve them for this skill – it only runs its own scripts in the skill folder, writes into your output folder and fetches the linked pages.

## 5. Good to know

- **Privacy:** the text of the course pages and of the checked external links is sent to Claude for summarising – just like pasting it into a chat.
- **Models:** Claude's main model only coordinates. Reading the course pages and writing the guides run on Sonnet, the link check on Haiku; a small script fetches the linked pages and strips menus, footers and cookie banners first, so the models only read clean text.
- **Videos** are listed but not summarised (no transcript); they are marked as a gap in the guide.
- **Statistics:** every run saves its time and usage per part and step (reading the page, checking links, writing the guide, rendering) to `Sprint <n>/_stats/run-<date>_<time>.json`; `turing-export-stats.json` in the output folder collects all runs. The usage numbers are read from Claude Code's own session logs and cover everything, including the main session.
- **Editing a guide:** change the Markdown file in `_markdown/` and ask Claude: *"re-render the PDF for Sprint 2 part 3"*.
- **Course changes:** the skill relies on the current layout of the Turing College pages. If Turing changes it, reading may fail – please report it.

### Why Chrome or Edge for the PDFs?

The renderer prints the study guide to PDF with a browser running invisibly in the background (`--headless --print-to-pdf`). Only Chromium-based browsers (Chrome, Edge, Chromium) offer this as a simple command. Firefox and Safari don't – they could only be used via extra automation tools (geckodriver/Selenium, safaridriver), which would make the installation much more complicated. Which browser you use for reading or saving the course pages doesn't matter.

## 6. Troubleshooting

| Problem | Solution |
|---|---|
| `/turing-export` is not suggested | The folder must be called exactly `turing-export`, contain `SKILL.md` directly (not in a subfolder) and sit in the skills folder Claude Code actually uses (check `CLAUDE_CONFIG_DIR`, see step 1). Start a new session. |
| `uv: command not found` | Open a new terminal window after installing uv, or restart your computer. |
| "Missing Python packages" | Install uv (step 2) or run the pip command from the alternatives. |
| "No Chrome, Edge or Chromium found" | Install Google Chrome (macOS/Linux) – Windows always has Edge. If the browser is installed in an unusual place, set the environment variable `TURING_EXPORT_BROWSER` to its path. |
| Report says "code reconstructed" for a part | The extension's filter blocked reading some code blocks (it reacts to things like API key placeholders). Claude restored the indentation from the page text, which can be wrong for nested code. For exact code, save that course page with Ctrl+S / Cmd+S ("Webpage, Complete") and run `/turing-export sprint <n> part <m> redo from <folder>`. |
| "Browser extension is not connected" | Type `/chrome` → reconnect. Check that the extension is signed in to the same Claude account as Claude Code (`/status` shows the organization). Or use Option B. |
| A saved page is "not recognised" | Save it again as "Webpage, Complete" from Chrome, Edge or Firefox while logged in, with the sidebar visible. |
| Wrong language or folder | Edit `config.yaml` in the skill folder, or delete it to get the setup questions again. |

## 7. Updating and uninstalling

- **Update:** replace the files in your installed `turing-export` folder (see [step 1](#2-installation-2-steps)) with the new version, but **keep your `config.yaml`**. Start a new session.
- **Uninstall:** delete the installed `turing-export` folder. Your exports stay where they are.

## Files

| File | Purpose |
|---|---|
| `SKILL.md` | Instructions Claude follows when you run `/turing-export` |
| `scripts/render.py` | Markdown → PDF renderer (all settings as command-line flags, see `--help`) |
| `scripts/style.css` | Layout of the PDFs |
| `scripts/extract.js` | Small read-only snippets Claude runs in Chrome to read the course pages |
| `scripts/html2md.py` | Reads saved course pages (Option B) |
| `scripts/fetch_links.py` | Fetches the linked pages of a part in parallel as clean text for the link check |
| `scripts/stats.py` | Records time and usage of each run |
| `config.example.yaml` | Template for your personal `config.yaml` |
| `requirements.txt` | Python packages (`markdown`, `pygments`, `trafilatura`, `pypdf`) – only needed without uv |
| `.gitignore` | Allowlist: Git tracks only the files above – your `config.yaml`, exports and saved course pages can't be committed by accident |
| `LICENSE` | MIT license |
| `README.md` / `README.de.md` | This guide in English / German |
