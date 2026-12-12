# /// script
# requires-python = ">=3.9"
# dependencies = ["markdown>=3.6", "pygments>=2.18"]
# ///
"""turing-export renderer: study-guide Markdown -> styled PDF (via headless Chrome/Edge/Chromium).

All settings are passed as command-line flags; this script reads no config files.

Commands
  name   Print the file name stem for a part or project PDF.
           render.py name --sprint 2 --part 3 --title "RAG: Basics" [--lang de]
           render.py name --sprint 2 --project --title "Building Applications with AI"

  build  Render a Markdown file to PDF.
           render.py build guide.md --out-dir "./turing-exports/Sprint 2" \\
               --sprint 2 --part 3 --title "Integrating RAG with LangChain" \\
               --effort "5 hours" --lang en

  length Print the effective length of a study-guide Markdown file (used for the length check):
         characters outside code blocks count 1:1, every line inside a ``` code block counts as
         55 characters, plus 150 per code block (frame and spacing) - code takes more PDF space per character.
           render.py length guide.md

Labels (subtitle, footer, ...) are built in for English (en) and German (de).
For any other language pass --lang <code> plus the --label-* flags with translated text.
"""
from __future__ import annotations

import argparse
import html
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

try:
    import markdown
    from pygments.formatters import HtmlFormatter
except ImportError:
    sys.exit("Missing Python packages. Install them with:  pip install -r requirements.txt  "
             "(or run this script with:  uv run render.py ...)")

HERE = Path(__file__).resolve().parent
CSS_FILE = HERE / "style.css"

LABELS = {
    "en": {
        "part": "Part", "project": "Project", "doc": "Study guide", "project_doc": "Project brief",
        "effort": "Estimated effort", "deadline": "Deadline", "footer": "Study notes",
    },
    "de": {
        "part": "Part", "project": "Projekt", "doc": "Deutsche Lernübersicht", "project_doc": "Projektaufgabe",
        "effort": "Geschätzter Kursaufwand", "deadline": "Deadline", "footer": "Lernunterlage",
    },
}


# ---------------------------------------------------------------- helpers
def labels_for(args: argparse.Namespace) -> dict[str, str]:
    base = dict(LABELS.get(args.lang.split("-")[0].lower(), LABELS["en"]))
    for key in base:
        override = getattr(args, f"label_{key}", None)
        if override:
            base[key] = override
    return base


def sanitize(title: str) -> str:
    """Make a title safe as a file name on Windows, macOS and Linux."""
    t = title.replace(":", " -").replace("/", "-").replace("\\", "-")
    t = re.sub(r'[<>"|?*\x00-\x1f]', "", t)
    return re.sub(r"\s+", " ", t).strip(" .")


def file_stem(sprint: int, part: int | None, title: str, project_word: str) -> str:
    nr = project_word if part is None else f"{part:02d}"
    return f"Sprint {sprint} - {nr} - Turing College - {sanitize(title)}"


CODE_LINE_CHARS = 55
CODE_BLOCK_CHARS = 150
FENCE = re.compile(r"^[ \t]*```")


def effective_length(text: str) -> tuple[int, int, int]:
    """(effective characters, code blocks, code lines) - prose 1:1, code by lines."""
    prose = blocks = code_lines = 0
    in_code = False
    for line in text.splitlines(keepends=True):
        if FENCE.match(line):
            if not in_code:
                blocks += 1
            in_code = not in_code
            continue
        if in_code:
            code_lines += 1
        else:
            prose += len(line)
    return prose + code_lines * CODE_LINE_CHARS + blocks * CODE_BLOCK_CHARS, blocks, code_lines


def strip_front_matter(text: str) -> str:
    """Ignore a leading '---' block if present (metadata now comes from flags)."""
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            return text[end + 4:].lstrip("\n")
    return text


def browser_candidates() -> list[str]:
    system = platform.system()
    if system == "Windows":
        roots = [os.environ.get(v, "") for v in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA")]
        rel = [r"Google\Chrome\Application\chrome.exe", r"Microsoft\Edge\Application\msedge.exe",
               r"Chromium\Application\chrome.exe"]
        return [str(Path(r) / p) for r in roots if r for p in rel]
    if system == "Darwin":
        return ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
                "/Applications/Chromium.app/Contents/MacOS/Chromium",
                str(Path.home() / "Applications/Google Chrome.app/Contents/MacOS/Google Chrome")]
    return []


def find_browser(explicit: str | None) -> str:
    for cand in (explicit, os.environ.get("TURING_EXPORT_BROWSER")):
        if cand:
            if Path(cand).exists() or shutil.which(cand):
                return shutil.which(cand) or cand
            sys.exit(f"Browser not found: {cand}")
    for cand in browser_candidates():
        if Path(cand).exists():
            return cand
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
                 "microsoft-edge", "msedge", "chrome"):
        found = shutil.which(name)
        if found:
            return found
    sys.exit("No Chrome, Edge or Chromium found. Install one or pass --browser <path> "
             "(or set TURING_EXPORT_BROWSER).")


def count_pages(pdf: Path) -> int:
    return len(re.findall(rb"/Type\s*/Page[^s]", pdf.read_bytes()))


# ---------------------------------------------------------------- build
def build(args: argparse.Namespace) -> tuple[Path, int]:
    md_path: Path = args.input
    if not md_path.is_file():
        sys.exit(f"Input file not found: {md_path}")
    lab = labels_for(args)
    is_project = args.project
    title = args.title or md_path.stem

    sub = [lab["project"] if is_project else f"{lab['part']} {args.part:02d}" if args.part is not None else "",
           lab["project_doc"] if is_project else lab["doc"]]
    if args.effort:
        sub.append(f"{lab['effort']}: {args.effort}")
    if args.deadline:
        sub.append(f"{lab['deadline']}: {args.deadline}")
    footer = f"AI Engineering | Sprint {args.sprint} | {lab['footer']}"

    body = strip_front_matter(md_path.read_text(encoding="utf-8"))
    content = markdown.Markdown(
        extensions=["extra", "admonition", "codehilite", "sane_lists"],
        extension_configs={"codehilite": {"guess_lang": False, "css_class": "hl"}},
    ).convert(body)
    css = CSS_FILE.read_text(encoding="utf-8").replace("{{FOOTER}}", footer.replace('"', "'"))
    css += "\n" + HtmlFormatter(style="friendly").get_style_defs(".hl")

    doc = f"""<!DOCTYPE html><html lang="{html.escape(args.lang)}"><head><meta charset="utf-8">
<title>{html.escape(title)}</title><style>{css}</style></head><body>
<header class="doc-head">
  <div class="kicker">TURING COLLEGE / AI ENGINEERING / SPRINT {args.sprint}</div>
  <h1 class="doc-title">{html.escape(title)}</h1>
  <div class="doc-sub">{' | '.join(html.escape(s) for s in sub if s)}</div>
</header>
<main>{content}</main></body></html>"""

    if args.output:
        pdf = args.output
    else:
        out_dir = args.out_dir or (md_path.parent.parent if md_path.parent.name in ("_markdown", "markdown") else md_path.parent)
        pdf = out_dir / f"{md_path.stem}.pdf"
    pdf.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        html_file = tmp / "doc.html"
        html_file.write_text(doc, encoding="utf-8")
        tmp_pdf = tmp / "doc.pdf"
        cmd = [find_browser(args.browser), "--headless=new", "--disable-gpu", "--no-sandbox",
               "--no-pdf-header-footer", f"--user-data-dir={tmp / 'profile'}",
               f"--print-to-pdf={tmp_pdf}", html_file.as_uri()]
        try:
            subprocess.run(cmd, check=True, capture_output=True, timeout=180)
        except subprocess.CalledProcessError as e:
            sys.exit(f"Browser failed (exit {e.returncode}): {e.stderr.decode(errors='ignore')[-500:]}")
        if not tmp_pdf.exists():
            sys.exit("The browser did not produce a PDF.")
        shutil.copyfile(tmp_pdf, pdf)
    return pdf, count_pages(pdf)


# ---------------------------------------------------------------- CLI
def add_common(p: argparse.ArgumentParser) -> None:
    p.add_argument("--sprint", type=int, required=True, help="Sprint number, e.g. 2")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--part", type=int, help="Part number, e.g. 3")
    g.add_argument("--project", action="store_true", help="The document is the sprint project")
    p.add_argument("--title", required=True, help="Original course heading of the part/project")
    p.add_argument("--lang", default="en", help="Language code of the document, e.g. en, de, fr (default: en)")
    p.add_argument("--label-project", help="Word for 'Project' (file name and subtitle)")


def main() -> None:
    ap = argparse.ArgumentParser(description="turing-export renderer (Markdown -> PDF)")
    sp = ap.add_subparsers(dest="cmd", required=True)

    n = sp.add_parser("name", help="Print the file name stem")
    add_common(n)

    ln = sp.add_parser("length", help="Print the effective length (prose 1:1, code by lines)")
    ln.add_argument("input", type=Path, help="Markdown file")

    b = sp.add_parser("build", help="Render Markdown to PDF")
    b.add_argument("input", type=Path, help="Markdown file to render")
    add_common(b)
    out = b.add_mutually_exclusive_group()
    out.add_argument("--output", type=Path, help="Exact PDF path")
    out.add_argument("--out-dir", type=Path, help="Folder for the PDF (name = Markdown file name)")
    b.add_argument("--effort", help="Estimated effort as shown in the course, e.g. '5 hours'")
    b.add_argument("--deadline", help="Project deadline, only if stated on the course page")
    b.add_argument("--browser", help="Path to Chrome/Edge/Chromium (else auto-detect / TURING_EXPORT_BROWSER)")
    for key, desc in [("part", "'Part'"), ("doc", "subtitle for parts"), ("project_doc", "subtitle for the project"),
                      ("effort", "'Estimated effort'"), ("deadline", "'Deadline'"), ("footer", "footer word")]:
        b.add_argument(f"--label-{key.replace('_', '-')}", dest=f"label_{key}", help=f"Translated {desc}")

    args = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    if args.cmd == "length":
        eff, blocks, lines = effective_length(args.input.read_text(encoding="utf-8"))
        print(f"{eff} effective characters ({blocks} code blocks, {lines} code lines)")
    elif args.cmd == "name":
        word = labels_for(args)["project"]
        print(file_stem(args.sprint, None if args.project else args.part, args.title, word))
    else:
        pdf, pages = build(args)
        print(f"{pdf}  ({pages} page{'' if pages == 1 else 's'})")


if __name__ == "__main__":
    main()
