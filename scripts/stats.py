# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""turing-export run statistics: time and token usage per part and phase, saved as JSON.

Claude calls these commands during an export; this script only records what it is given and the
times it measures itself. It reads no config files and needs no extra packages.

Commands
  start   Create the run file and print its path.
            stats.py start --sprint-dir "<output_dir>/Sprint 2" --sprint 2 --args "part 2,3 redo"
  agent   Record a subagent's usage (from its completion notice: tokens, tool uses, duration).
            stats.py agent <run.json> --part 3 --phase capture --model sonnet \\
                --tokens 95890 --tool-uses 14 --duration-ms 87763
  time    Run a command, time it and record it (e.g. the PDF rendering); passes its output through.
            stats.py time <run.json> --part 3 --phase render -- uv run --quiet render.py build ...
  finish  Compute the totals, finish the run file and append a summary to the all-time file.
            stats.py finish <run.json> --all-time "<output_dir>/turing-export-stats.json"

--part takes a number (3 -> "03") or the word "project". Phases: capture, links, guide, render
(any other name is accepted, e.g. "capture-main" when Claude captured a page itself).
Token numbers are the subagents' totals as Claude Code reports them (they include cached input);
the orchestrating main session is not included.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

NOTE = ("Tokens = totals reported by Claude Code for each subagent (input incl. cache + output). "
        "The orchestrating main session is not included. Seconds of parallel phases overlap, "
        "so a part's wall time can be shorter than the sum of its phases.")


def now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def part_key(value: str) -> str:
    v = value.strip().lower()
    return "project" if v.startswith("proj") else f"{int(v):02d}"


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def save(path: Path, data: dict) -> None:
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)


def phase_entry(data: dict, part: str, phase: str) -> dict:
    p = data["parts"].setdefault(part, {"phases": {}})
    return p["phases"].setdefault(phase, {})


def skill_version() -> str | None:
    try:
        out = subprocess.run(["git", "-C", str(Path(__file__).resolve().parent), "rev-parse", "--short", "HEAD"],
                             capture_output=True, text=True, timeout=10)
        return out.stdout.strip() or None
    except Exception:
        return None


def cmd_start(a: argparse.Namespace) -> None:
    d = Path(a.sprint_dir) / "_stats"
    d.mkdir(parents=True, exist_ok=True)
    run_id = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    path = d / f"run-{run_id}.json"
    save(path, {"run_id": run_id, "skill_version": skill_version(), "sprint": a.sprint,
                "arguments": a.args, "started": now(), "finished": None, "parts": {}, "note": NOTE})
    print(path.as_posix())


def cmd_agent(a: argparse.Namespace) -> None:
    path = Path(a.run)
    data = load(path)
    e = phase_entry(data, part_key(a.part), a.phase)
    e.update({"model": a.model, "tokens": e.get("tokens", 0) + a.tokens,
              "tool_uses": e.get("tool_uses", 0) + (a.tool_uses or 0),
              "seconds": round(e.get("seconds", 0) + a.duration_ms / 1000, 1), "recorded": now()})
    save(path, data)
    print(f"recorded {part_key(a.part)}/{a.phase}: {a.tokens} tokens, {a.duration_ms / 1000:.0f} s")


def cmd_time(a: argparse.Namespace) -> None:
    cmd = a.command
    if not cmd:
        sys.exit("time: no command given (put it after --)")
    t0 = time.monotonic()
    proc = subprocess.run(cmd, capture_output=True, text=True)
    secs = round(time.monotonic() - t0, 1)
    sys.stdout.write(proc.stdout)
    sys.stderr.write(proc.stderr)
    path = Path(a.run)
    data = load(path)
    e = phase_entry(data, part_key(a.part), a.phase)
    e.update({"seconds": round(e.get("seconds", 0) + secs, 1), "exit_code": proc.returncode, "recorded": now()})
    m = re.search(r"\((\d+) pages?\)", proc.stdout)
    if m:
        data["parts"][part_key(a.part)]["pages"] = int(m.group(1))
    save(path, data)
    sys.exit(proc.returncode)


def totals(parts: dict) -> dict:
    by_phase: dict = {}
    by_model: dict = {}
    tokens = 0
    seconds = 0.0
    for p in parts.values():
        p_tokens = sum(ph.get("tokens", 0) for ph in p["phases"].values())
        p_secs = sum(ph.get("seconds", 0) for ph in p["phases"].values())
        p["total"] = {"tokens": p_tokens, "seconds_sum_of_phases": round(p_secs, 1)}
        tokens += p_tokens
        seconds += p_secs
        for name, ph in p["phases"].items():
            t = by_phase.setdefault(name, {"tokens": 0, "seconds": 0.0, "count": 0})
            t["tokens"] += ph.get("tokens", 0)
            t["seconds"] = round(t["seconds"] + ph.get("seconds", 0), 1)
            t["count"] += 1
            if ph.get("model"):
                mm = by_model.setdefault(ph["model"], {"tokens": 0})
                mm["tokens"] += ph.get("tokens", 0)
    n = len(parts) or 1
    for t in by_phase.values():
        t["avg_seconds"] = round(t["seconds"] / max(t["count"], 1), 1)
        t["avg_tokens"] = round(t["tokens"] / max(t["count"], 1))
    return {"parts": len(parts), "tokens": tokens, "seconds_sum_of_phases": round(seconds, 1),
            "avg_per_part": {"tokens": round(tokens / n), "seconds_sum_of_phases": round(seconds / n, 1)},
            "by_phase": by_phase, "by_model": by_model}


def cmd_finish(a: argparse.Namespace) -> None:
    path = Path(a.run)
    data = load(path)
    data["finished"] = now()
    started = datetime.fromisoformat(data["started"])
    data["wall_seconds"] = round((datetime.fromisoformat(data["finished"]) - started).total_seconds())
    data["totals"] = totals(data["parts"])
    save(path, data)
    if a.all_time:
        at = Path(a.all_time)
        hist = load(at) if at.exists() else {"note": NOTE, "runs": []}
        hist["runs"].append({"run_id": data["run_id"], "sprint": data["sprint"], "arguments": data["arguments"],
                             "skill_version": data["skill_version"], "started": data["started"],
                             "wall_seconds": data["wall_seconds"], "totals": data["totals"],
                             "run_file": path.as_posix()})
        save(at, hist)
    t = data["totals"]
    print(f"{t['parts']} parts, {t['tokens']} agent tokens, wall time {data['wall_seconds'] // 60} min "
          f"{data['wall_seconds'] % 60} s -> {path.as_posix()}")


def main() -> None:
    ap = argparse.ArgumentParser(description="turing-export run statistics")
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("start")
    s.add_argument("--sprint-dir", required=True)
    s.add_argument("--sprint", type=int, required=True)
    s.add_argument("--args", default="")
    g = sp.add_parser("agent")
    g.add_argument("run")
    g.add_argument("--part", required=True)
    g.add_argument("--phase", required=True)
    g.add_argument("--model", required=True)
    g.add_argument("--tokens", type=int, required=True)
    g.add_argument("--tool-uses", type=int)
    g.add_argument("--duration-ms", type=int, required=True)
    t = sp.add_parser("time")
    t.add_argument("run")
    t.add_argument("--part", required=True)
    t.add_argument("--phase", required=True)
    t.set_defaults(command=[])
    f = sp.add_parser("finish")
    f.add_argument("run")
    f.add_argument("--all-time")
    argv = sys.argv[1:]
    command: list[str] = []
    if "--" in argv:  # everything after "--" is the command to time
        i = argv.index("--")
        argv, command = argv[:i], argv[i + 1:]
    a = ap.parse_args(argv)
    if a.cmd == "time":
        a.command = command
    {"start": cmd_start, "agent": cmd_agent, "time": cmd_time, "finish": cmd_finish}[a.cmd](a)


if __name__ == "__main__":
    main()
