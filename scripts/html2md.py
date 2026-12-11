"""turing-export fallback: saved Turing College pages (HTML) -> original-text Markdown.

Use this when Claude in Chrome is not available. Save each part page in the browser with
Ctrl+S / Cmd+S as "Webpage, Complete" (or "HTML only") and run:

  python html2md.py <file-or-folder> [...] --out-dir "<output_dir>/Sprint {sprint}/_sources" \\
      [--code-variant python|typescript] [--sprint N]

For every page it writes Part-<mm>_original.md (or Project_original.md) and prints one JSON
line with the metadata (sprint, part, title, effort, url, output, links) for the next steps.
Python standard library only.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
SKIP = {"script", "style", "svg", "button", "noscript", "template", "iframe", "select", "textarea"}
INLINE = {"a", "span", "strong", "b", "em", "i", "code", "sup", "sub", "small", "mark", "u", "s", "br", "img",
          "label", "abbr", "kbd", "del", "ins", "time"}
LANGS = {"python", "typescript", "javascript"}


# ---------------------------------------------------------------- tiny DOM
class Node:
    __slots__ = ("tag", "attrs", "children", "parent")

    def __init__(self, tag: str, attrs: dict, parent: "Node | None"):
        self.tag, self.attrs, self.children, self.parent = tag, attrs, [], parent

    def cls(self) -> str:
        return self.attrs.get("class") or ""

    def text(self) -> str:
        return "".join(c if isinstance(c, str) else c.text() for c in self.children)

    def find(self, pred) -> "Node | None":
        for c in self.children:
            if isinstance(c, Node):
                if pred(c):
                    return c
                hit = c.find(pred)
                if hit:
                    return hit
        return None

    def find_all(self, pred, out=None) -> list:
        out = [] if out is None else out
        for c in self.children:
            if isinstance(c, Node):
                if pred(c):
                    out.append(c)
                c.find_all(pred, out)
        return out


class DomBuilder(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("#root", {}, None)
        self.cur = self.root
        self.saved_from = ""

    def handle_starttag(self, tag, attrs):
        node = Node(tag, {k: (v or "") for k, v in attrs}, self.cur)
        self.cur.children.append(node)
        if tag not in VOID:
            self.cur = node

    def handle_startendtag(self, tag, attrs):
        self.cur.children.append(Node(tag, {k: (v or "") for k, v in attrs}, self.cur))

    def handle_endtag(self, tag):
        n = self.cur
        while n is not None and n.tag != tag:
            n = n.parent
        if n is not None and n.parent is not None:
            self.cur = n.parent

    def handle_data(self, data):
        self.cur.children.append(data)

    def handle_comment(self, data):
        m = re.search(r"saved from url=\(\d+\)(\S+)", data)
        if m and not self.saved_from:
            self.saved_from = m.group(1)


# ---------------------------------------------------------------- Markdown rendering
def ws(s: str) -> str:
    return re.sub(r"\s+", " ", s.replace("\xa0", " "))


class Renderer:
    def __init__(self, variant: str):
        self.keep = {"python"} if variant == "python" else {"typescript", "javascript"}
        self.links: dict[str, str] = {}
        self.omitted: set[str] = set()

    # inline ----------------------------------------------------
    def inline(self, n) -> str:
        if isinstance(n, str):
            return ws(n)
        t = n.tag
        if t in SKIP:
            return ""
        if t == "br":
            return "  \n"
        if t == "img":
            alt = ws(n.attrs.get("alt", "")).strip()
            return f"[Image: {alt}]" if alt else "[Image]"
        if t == "code":
            code = n.text().replace("\xa0", " ")
            return f"`{code}`" if code.strip() else ""
        inner = "".join(self.inline(c) for c in n.children)
        if t == "a":
            href = n.attrs.get("href", "")
            label = inner.strip() or href
            if href.startswith("http") and "turingcollege.com" not in href:
                self.links.setdefault(href, label)
                return f"[{label}]({href})"
            return inner
        if t in ("strong", "b") and inner.strip():
            return f"**{inner.strip()}** " if inner.endswith(" ") else f"**{inner.strip()}**"
        if t in ("em", "i") and inner.strip():
            return f"*{inner.strip()}*"
        return inner

    def para(self, nodes) -> str:
        s = "".join(self.inline(c) for c in nodes)
        s = re.sub(r"[ \t]+", " ", s)
        s = re.sub(r"(\[Image[^\]]*\])\s*Preview\b", r"\1", s)  # drop the image viewer's "Preview" label
        return "\n".join(line.strip() for line in s.split("\n")).strip()

    # blocks ----------------------------------------------------
    def blocks(self, n: Node, skip_summary: bool = False) -> list[str]:
        out, run = [], []

        def flush():
            p = self.para(run)
            if p:
                out.append(p)
            run.clear()

        for c in n.children:
            if isinstance(c, str) or (c.tag in INLINE):
                run.append(c)
                continue
            if skip_summary and c.tag == "summary":
                continue
            flush()
            out.extend(self.block(c))
        flush()
        return out

    def block(self, n: Node) -> list[str]:
        t = n.tag
        if t in SKIP or "heading-tooltip" in n.cls():
            return []
        if re.fullmatch(r"h[1-6]", t):
            txt = self.para(n.children)
            return [f"{'#' * int(t[1])} {txt}"] if txt else []
        if t == "p":
            txt = self.para(n.children)
            return [txt] if txt else []
        if t == "pre":
            code_el = n.find(lambda x: x.tag == "code")
            m = re.search(r"language-(\w+)", (code_el.cls() if code_el else "") + " " + n.cls())
            lang = {"ts": "typescript", "js": "javascript", "py": "python"}.get(m.group(1), m.group(1)) if m else ""
            code = n.text().replace("\xa0", " ").strip("\n")
            return [f"```{lang}\n{code}\n```"]
        if t in ("ul", "ol"):
            items, i = [], 0
            for li in n.children:
                if not isinstance(li, Node) or li.tag != "li":
                    continue
                i += 1
                prefix = f"{i}. " if t == "ol" else "- "
                body = "\n\n".join(self.blocks(li)) or ""
                lines = body.split("\n")
                pad = " " * len(prefix)
                items.append(prefix + lines[0] + "".join("\n" + (pad + l if l else "") for l in lines[1:]))
            return ["\n".join(items)] if items else []
        if t == "table":
            rows = [r for r in n.find_all(lambda x: x.tag == "tr")]
            grid = [[self.para(c.children).replace("|", "\\|").replace("\n", " ")
                     for c in r.children if isinstance(c, Node) and c.tag in ("td", "th")] for r in rows]
            grid = [g for g in grid if g]
            if not grid:
                return []
            w = max(len(g) for g in grid)
            grid = [g + [""] * (w - len(g)) for g in grid]
            lines = ["| " + " | ".join(grid[0]) + " |", "|" + "---|" * w]
            lines += ["| " + " | ".join(g) + " |" for g in grid[1:]]
            return ["\n".join(lines)]
        if t == "blockquote":
            inner = "\n\n".join(self.blocks(n))
            return ["\n".join("> " + l if l else ">" for l in inner.split("\n"))]
        if t == "details":
            summ = n.find(lambda x: x.tag == "summary")
            label = ws(summ.text()).strip() if summ else ""
            if label.lower() in LANGS:
                if label.lower() not in self.keep:
                    self.omitted.add(label)
                    return []
                return [f"**{label}:**"] + self.blocks(n, skip_summary=True)
            return ([f"**{label}**"] if label else []) + self.blocks(n, skip_summary=True)
        if t == "hr":
            return ["---"]
        if t == "img":
            return [self.inline(n)]
        return self.blocks(n)


# ---------------------------------------------------------------- page metadata
def sidebar_parts(root: Node) -> list[dict]:
    """Course roadmap entries in order: {'name', 'href', 'part' (int|None), 'project' (bool), 'sprint'}."""
    entries, sprint = [], 1
    for a in root.find_all(lambda x: x.tag == "a"):
        comp = a.find(lambda x: x.attrs.get("data-testid") == "module-viewer-part--component")
        if not comp:
            continue
        name_el = a.find(lambda x: x.attrs.get("data-testid") == "module-viewer-part-name--text")
        kind_el = a.find(lambda x: x.attrs.get("data-testid") == "module-viewer-part-part--text")
        kind = ws(kind_el.text()).strip() if kind_el else ""
        m = re.search(r"Part\s*(\d+)", kind)
        entry = {"name": ws(name_el.text()).strip() if name_el else "", "href": a.attrs.get("href", ""),
                 "part": int(m.group(1)) if m else None, "project": kind.lower().startswith("project"),
                 "sprint": sprint}
        entries.append(entry)
        if entry["project"]:
            sprint += 1
    return entries


def active_sprint(root: Node) -> int | None:
    """Sprint number of the selected sprint tab (role=tab, aria-selected=true) in the course navigation."""
    for tab in root.find_all(lambda x: x.attrs.get("role") == "tab" and x.attrs.get("aria-selected") == "true"):
        if tab.find(lambda x: x.attrs.get("data-testid") == "sprint-navigation-tab--component"):
            m = re.search(r"Sprint\s*(\d+)", ws(tab.text()))
            if m:
                return int(m.group(1))
    return None


def convert(path: Path, variant: str, out_tpl: str, sprint_override: int | None) -> dict:
    builder = DomBuilder()
    builder.feed(path.read_text(encoding="utf-8", errors="replace"))
    root = builder.root

    content = root.find(lambda x: x.tag == "div" and "markdown" in x.cls().split())
    if content is None:
        raise SystemExit(f"{path.name}: no course content found – is this a saved Turing College part page?")

    # title + sprint name: the two text divs right before the content ("Sprint: ..." and the part heading)
    sprint_name, title = "", ""
    for d in root.find_all(lambda x: x.tag == "div" and not any(isinstance(c, Node) for c in x.children)):
        txt = ws(d.text()).strip()
        if txt.startswith("Sprint:") and not sprint_name:
            sprint_name = txt[7:].strip()
            sib = [c for c in d.parent.children if isinstance(c, Node)]
            idx = sib.index(d)
            if idx + 1 < len(sib):
                title = ws(sib[idx + 1].text()).strip()
            break

    url = builder.saved_from
    entries = sidebar_parts(root)
    match = next((e for e in entries if url and e["href"].rstrip("/") == url.rstrip("/")), None) \
        or next((e for e in entries if title and e["name"] == title), None)
    title = title or (match["name"] if match else path.stem)
    is_project = bool(match and match["project"])
    part = match["part"] if match else None
    # the sidebar may list only some sprints, so counting projects is a fallback only
    sprint = sprint_override or active_sprint(root) or (match["sprint"] if match else None)
    url = url or (match["href"] if match else "")

    r = Renderer(variant)
    body = "\n\n".join(r.blocks(content))
    body = re.sub(r"(\[Image[^\]]*\])\n\nPreview(?=\n|$)", r"\1", body)  # image viewer label on its own line
    plain = body.replace("*", "")
    m = re.search(r"Estimated time to complete:\s*(.+?)\.?\s*$", plain, re.M)
    effort = m.group(1).strip() if m else ""

    head = [f"# {title}", "",
            f"Source: {url or path.name}  ",
            f"Sprint {sprint or '?'}{': ' + sprint_name if sprint_name else ''} | "
            f"{'Project' if is_project else f'Part {part}' if part else 'Part ?'}"
            f"{' | Estimated time: ' + effort if effort else ''}  ",
            f"Converted from a saved page with html2md.py. Code variant kept: {variant}."
            + (f" Omitted variants: {', '.join(sorted(r.omitted))}." if r.omitted else ""), ""]
    links = ["", "## External links on this page", ""] + [f"- {t} | {u}" for u, t in r.links.items()]
    md = "\n".join(head) + "\n" + body + "\n" + "\n".join(links) + "\n"

    out_dir = Path(out_tpl.replace("{sprint}", str(sprint or "unknown")))
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / ("Project_original.md" if is_project else f"Part-{part:02d}_original.md" if part
                     else f"{path.stem}_original.md")
    out.write_text(md, encoding="utf-8")
    return {"file": str(path), "sprint": sprint, "sprint_name": sprint_name, "part": part, "project": is_project,
            "title": title, "effort": effort, "url": url, "output": str(out), "links": len(r.links),
            "code_blocks": body.count("```") // 2}


def main() -> None:
    ap = argparse.ArgumentParser(description="Saved Turing College pages (HTML) -> original-text Markdown")
    ap.add_argument("inputs", nargs="+", type=Path, help="Saved .html files or folders containing them")
    ap.add_argument("--out-dir", required=True,
                    help="Output folder; '{sprint}' is replaced by the sprint number, e.g. 'exports/Sprint {sprint}/_sources'")
    ap.add_argument("--code-variant", choices=["python", "typescript"], default="python")
    ap.add_argument("--sprint", type=int, help="Force the sprint number (else read from the page)")
    args = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    files: list[Path] = []
    for p in args.inputs:
        files += sorted(x for x in p.iterdir() if x.suffix.lower() in (".html", ".htm")) if p.is_dir() else [p]
    if not files:
        sys.exit("No .html files found.")
    for f in files:
        print(json.dumps(convert(f, args.code_variant, args.out_dir, args.sprint), ensure_ascii=False))


if __name__ == "__main__":
    main()
