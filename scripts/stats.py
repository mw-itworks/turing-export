# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""turing-export run statistics: time and token usage per part and phase, saved as JSON.

The real usage is read from Claude Code's own session transcripts (one .jsonl file per session and one
per subagent, in <config dir>/projects/). Every API call there carries its exact token usage, so the
numbers here are what the run really consumed - not the context sizes shown in agent notices.

Commands
  start   Create the run file and print its path.
            stats.py start --sprint-dir "<output_dir>/Sprint 2" --sprint 2 --args "part 2,3 redo"
  time    Run a command, time it and record it (the PDF rendering); passes its output through.
            stats.py time <run.json> --part 3 --phase render -- uv run --quiet render.py build ...
  finish  Read the usage from the transcripts, compute the totals, finish the run file and add or
          update its summary in the all-time file. Can be run again later (keeps the time window).
            stats.py finish <run.json> --all-time "<output_dir>/turing-export-stats.json"

Subagents are assigned to part and phase by their description, which must look like
"Capture Sprint 2 Part 3", "Links Sprint 2 Part 3 (B)", "Guide Sprint 2 Project" (phase word first).
Agents of the session started during the run that do not match are listed under "other_agents".
--part takes a number (3 -> "03") or the word "project".
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

NOTE = ("Usage is read from Claude Code's session transcripts: input = new input tokens, cache_write / "
        "cache_read = input written to / read from the prompt cache, output = generated tokens, calls = API "
        "calls. Cache reads are by far the largest number but count much less against plan limits than "
        "new input or output. 'main' = the orchestrating session itself. Agents run in parallel, so the "
        "sum of the phase seconds is larger than the wall time.")
PHASES = {"capture": "capture", "link": "links", "guide": "guide", "shorten": "guide"}
FIELDS = ("input", "cache_write", "cache_read", "output", "calls")


def now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def ts(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)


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


def projects_dir() -> Path:
    base = os.environ.get("CLAUDE_CONFIG_DIR") or str(Path.home() / ".claude")
    return Path(base) / "projects"


# ---------------------------------------------------------------- transcripts

def read_usage(path: Path, start: datetime | None = None, end: datetime | None = None) -> dict:
    """Sum the usage of all API calls in one transcript (optionally only inside a time window)."""
    u = {k: 0 for k in FIELDS}
    models: set = set()
    seen: set = set()
    first = last = None
    for line in path.open(encoding="utf-8", errors="replace"):
        try:
            r = json.loads(line)
        except ValueError:
            continue
        stamp = r.get("timestamp")
        if not stamp:
            continue
        t = ts(stamp)
        if (start and t < start) or (end and t > end):
            continue
        first = first or t
        last = t
        m = r.get("message") or {}
        usage = m.get("usage")
        if r.get("type") != "assistant" or not usage or m.get("id") in seen:
            continue
        seen.add(m.get("id"))
        if m.get("model"):
            models.add(m["model"])
        u["input"] += usage.get("input_tokens", 0)
        u["cache_write"] += usage.get("cache_creation_input_tokens", 0)
        u["cache_read"] += usage.get("cache_read_input_tokens", 0)
        u["output"] += usage.get("output_tokens", 0)
        u["calls"] += 1
    u["model"] = ", ".join(sorted(models)) or None
    u["seconds"] = round((last - first).total_seconds(), 1) if first and last else 0
    u["first"] = first
    return u


def find_session(data: dict) -> Path | None:
    """The main session transcript: by the session id saved at start, else the file that mentions the run."""
    pdir = projects_dir()
    if not pdir.is_dir():
        return None
    sid = data.get("session_id")
    if sid:
        hits = list(pdir.glob(f"*/{sid}.jsonl"))
        if hits:
            return hits[0]
    started = ts(data["started"]).timestamp()
    for f in sorted(pdir.glob("*/*.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True):
        if f.stat().st_mtime < started:
            break
        if data["run_id"] in f.read_text(encoding="utf-8", errors="replace"):
            return f
    return None


def classify(description: str) -> tuple[str, str] | None:
    d = description.strip().lower()
    phase = next((v for k, v in PHASES.items() if d.startswith(k)), None)
    m = re.search(r"\bpart\s*(\d+)", d)
    part = f"{int(m.group(1)):02d}" if m else ("project" if "project" in d else None)
    return (part, phase) if phase and part else None


def collect_usage(data: dict) -> str | None:
    session = find_session(data)
    if not session:
        return None
    start, end = ts(data["started"]), ts(data["finished"])
    main = read_usage(session, start, end)
    main.pop("first")
    data["main"] = main
    data["other_agents"] = []
    for part in data["parts"].values():  # recompute from scratch, keep the timed phases (render)
        for name in [n for n, ph in part["phases"].items() if "seconds" in ph and "exit_code" not in ph]:
            del part["phases"][name]
    for f in sorted((session.parent / session.stem / "subagents").glob("agent-*.jsonl")):
        u = read_usage(f)
        if not u["first"] or not (start <= u["first"] <= end):
            continue
        u.pop("first")
        meta_file = f.with_name(f.stem + ".meta.json")
        desc = load(meta_file).get("description", "") if meta_file.exists() else ""
        key = classify(desc)
        if not key:
            data["other_agents"].append({"description": desc, **u})
            continue
        e = phase_entry(data, *key)
        for k in FIELDS:
            e[k] = e.get(k, 0) + u[k]
        e["seconds"] = round(e.get("seconds", 0) + u["seconds"], 1)
        e["agents"] = e.get("agents", 0) + 1
        e["model"] = u["model"]
    return session.as_posix()


# ---------------------------------------------------------------- totals

def zero() -> dict:
    return {k: 0 for k in FIELDS}


def totals(data: dict) -> dict:
    by_phase: dict = {}
    by_model: dict = {}
    usage = zero()
    secs = 0.0
    for p in data["parts"].values():
        pt = zero()
        p_secs = 0.0
        for name, ph in p["phases"].items():
            p_secs += ph.get("seconds", 0)
            t = by_phase.setdefault(name, {**zero(), "seconds": 0.0, "count": 0})
            t["seconds"] = round(t["seconds"] + ph.get("seconds", 0), 1)
            t["count"] += 1
            for k in FIELDS:
                pt[k] += ph.get(k, 0)
                t[k] += ph.get(k, 0)
            if ph.get("model"):
                mm = by_model.setdefault(ph["model"], zero())
                for k in FIELDS:
                    mm[k] += ph.get(k, 0)
        p["total"] = {**pt, "seconds_sum_of_phases": round(p_secs, 1)}
        for k in FIELDS:
            usage[k] += pt[k]
        secs += p_secs
    extra = [("main", data.get("main"))] + [("other", o) for o in data.get("other_agents", [])]
    for label, u in extra:
        if not u:
            continue
        mm = by_model.setdefault(f"{u.get('model')} ({label})", zero())
        for k in FIELDS:
            mm[k] += u.get(k, 0)
            usage[k] += u.get(k, 0)
    n = len(data["parts"]) or 1
    for t in by_phase.values():
        c = max(t["count"], 1)
        t["avg_seconds"] = round(t["seconds"] / c, 1)
        t["avg_output"] = round(t["output"] / c)
    return {"parts": len(data["parts"]), "usage_incl_main": usage,
            "seconds_sum_of_phases": round(secs, 1),
            "avg_seconds_per_part": round(secs / n, 1),
            "by_phase": by_phase, "by_model": by_model}


# ---------------------------------------------------------------- commands

def cmd_start(a: argparse.Namespace) -> None:
    d = Path(a.sprint_dir) / "_stats"
    d.mkdir(parents=True, exist_ok=True)
    run_id = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    path = d / f"run-{run_id}.json"
    save(path, {"run_id": run_id, "skill_version": skill_version(), "sprint": a.sprint,
                "arguments": a.args, "session_id": os.environ.get("CLAUDE_CODE_SESSION_ID"),
                "started": now(), "finished": None, "parts": {}, "note": NOTE})
    print(path.as_posix())


def cmd_time(a: argparse.Namespace) -> None:
    if not a.command:
        sys.exit("time: no command given (put it after --)")
    t0 = time.monotonic()
    proc = subprocess.run(a.command, capture_output=True, text=True)
    secs = round(time.monotonic() - t0, 1)
    sys.stdout.write(proc.stdout)
    sys.stderr.write(proc.stderr)
    path = Path(a.run)
    data = load(path)
    e = phase_entry(data, part_key(a.part), a.phase)
    e.update({"seconds": round(e.get("seconds", 0) + secs, 1), "exit_code": proc.returncode})
    m = re.search(r"\((\d+) pages?\)", proc.stdout)
    if m:
        data["parts"][part_key(a.part)]["pages"] = int(m.group(1))
    save(path, data)
    sys.exit(proc.returncode)


def cmd_finish(a: argparse.Namespace) -> None:
    path = Path(a.run)
    data = load(path)
    data["finished"] = data.get("finished") or now()
    data["wall_seconds"] = round((ts(data["finished"]) - ts(data["started"])).total_seconds())
    data["note"] = NOTE
    data["transcript"] = collect_usage(data)
    data["totals"] = totals(data)
    save(path, data)
    if a.all_time:
        at = Path(a.all_time)
        hist = load(at) if at.exists() else {"runs": []}
        hist["note"] = NOTE
        hist["runs"] = [r for r in hist["runs"] if r.get("run_id") != data["run_id"]]
        hist["runs"].append({"run_id": data["run_id"], "sprint": data["sprint"], "arguments": data["arguments"],
                             "skill_version": data["skill_version"], "started": data["started"],
                             "wall_seconds": data["wall_seconds"], "totals": data["totals"],
                             "run_file": path.as_posix()})
        hist["runs"].sort(key=lambda r: r["started"])
        save(at, hist)
    t = data["totals"]
    w = data["wall_seconds"]
    if data["transcript"]:
        u = t["usage_incl_main"]
        usage = (f"output {u['output']:,} tokens, new input {u['input'] + u['cache_write']:,}, "
                 f"cache reads {u['cache_read']:,}")
    else:
        usage = "usage not available (no Claude Code transcript found)"
    print(f"{t['parts']} parts in {w // 60} min {w % 60} s; {usage} -> {path.as_posix()}")


def main() -> None:
    ap = argparse.ArgumentParser(description="turing-export run statistics")
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("start")
    s.add_argument("--sprint-dir", required=True)
    s.add_argument("--sprint", type=int, required=True)
    s.add_argument("--args", default="")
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
    {"start": cmd_start, "time": cmd_time, "finish": cmd_finish}[a.cmd](a)


if __name__ == "__main__":
    main()
