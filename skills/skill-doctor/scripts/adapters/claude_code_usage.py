#!/usr/bin/env python3
"""Skill usage in Claude Code (check C10).

Usage: claude_code_usage.py [--sessions 50] [--claude-home ~/.claude]
                            [--config ~/.claude.json] [--json]

Reads only `skillUsage` and `pluginUsage` from the config file (which also holds
secrets) and counts Skill tool calls and slash-command invocations in the most
recent transcripts. Prints counts only; transcript text is never echoed.
"""

import argparse
import glob
import json
import os
import re
import sys
from datetime import datetime, timezone

CMD_RE = re.compile(r"<command-name>/?([^<\s]+)</command-name>")
SAFE_NAME_RE = re.compile(r"^[A-Za-z0-9_.:@-]{1,128}$")


def _iso(ms_or_str):
    if ms_or_str is None:
        return None
    if isinstance(ms_or_str, (int, float)):
        return datetime.fromtimestamp(ms_or_str / 1000, tz=timezone.utc).isoformat(timespec="seconds")
    return str(ms_or_str)


def _bare(name):
    return name.split(":")[-1]


def load_counters(config_path):
    try:
        with open(config_path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return {}, {}
    skills = data.get("skillUsage") or {}
    plugins = data.get("pluginUsage") or {}
    return (skills if isinstance(skills, dict) else {}), (plugins if isinstance(plugins, dict) else {})


def scan_transcripts(claude_home, sessions):
    files = glob.glob(os.path.join(claude_home, "projects", "*", "*.jsonl"))
    files.sort(key=lambda p: os.path.getmtime(p), reverse=True)
    files = files[:sessions]
    hits, last = {}, {}
    first_ts = last_ts = None

    def hit(name, ts):
        if not SAFE_NAME_RE.match(name):
            return  # untrusted text; never report odd names
        hits[name] = hits.get(name, 0) + 1
        if ts and (name not in last or ts > last[name]):
            last[name] = ts

    for path in files:
        try:
            fh = open(path, "r", encoding="utf-8", errors="replace")
        except OSError:
            continue
        with fh:
            for raw in fh:
                if '"Skill"' not in raw and "command-name" not in raw:
                    if '"timestamp"' not in raw:
                        continue
                try:
                    obj = json.loads(raw)
                except ValueError:
                    continue
                ts = obj.get("timestamp")
                if isinstance(ts, str):
                    first_ts = ts if first_ts is None or ts < first_ts else first_ts
                    last_ts = ts if last_ts is None or ts > last_ts else last_ts
                msg = obj.get("message") or {}
                content = msg.get("content") if isinstance(msg, dict) else None
                if obj.get("type") == "assistant" and isinstance(content, list):
                    for block in content:
                        if isinstance(block, dict) and block.get("type") == "tool_use" and block.get("name") == "Skill":
                            sk = (block.get("input") or {}).get("skill")
                            if isinstance(sk, str):
                                hit(sk, ts)
                elif obj.get("type") == "user":
                    text = content if isinstance(content, str) else json.dumps(content) if content else ""
                    for m in CMD_RE.finditer(text):
                        hit(m.group(1), ts)
    return {"sessions": len(files), "from": first_ts, "to": last_ts}, hits, last


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--sessions", type=int, default=50)
    ap.add_argument("--claude-home", default=os.path.expanduser("~/.claude"))
    ap.add_argument("--config", default=os.path.expanduser("~/.claude.json"))
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    skill_ctr, plugin_ctr = load_counters(args.config)
    window, hits, last = scan_transcripts(args.claude_home, args.sessions)

    # merge qualified (dir:name) and bare names
    merged = {}
    for name, v in skill_ctr.items():
        if not SAFE_NAME_RE.match(name) or not isinstance(v, dict):
            continue
        key = _bare(name)
        row = merged.setdefault(key, {"name": key, "uses_total": 0, "uses_in_window": 0, "last_used": None})
        row["uses_total"] += int(v.get("usageCount") or 0)
        lu = _iso(v.get("lastUsedAt"))
        if lu and (row["last_used"] is None or lu > row["last_used"]):
            row["last_used"] = lu
    for name, n in hits.items():
        key = _bare(name)
        row = merged.setdefault(key, {"name": key, "uses_total": 0, "uses_in_window": 0, "last_used": None})
        row["uses_in_window"] += n
        if last.get(name) and (row["last_used"] is None or last[name] > row["last_used"]):
            row["last_used"] = last[name]

    plugins = []
    for name, v in plugin_ctr.items():
        if not SAFE_NAME_RE.match(name) or not isinstance(v, dict):
            continue
        count = int(v.get("usageCount") or 0)
        plugins.append({"name": name, "uses_total": count,
                        # lastUsedAt is seeded on install/enable: only trust it with real usage
                        "last_used": _iso(v.get("lastUsedAt")) if count > 0 else None})

    payload = {"window": window,
               "skills": sorted(merged.values(), key=lambda r: (-r["uses_total"], r["name"])),
               "plugins": sorted(plugins, key=lambda r: (-r["uses_total"], r["name"]))}

    def text(p):
        w = p["window"]
        print("window: %d sessions, %s .. %s" % (w["sessions"], w["from"], w["to"]))
        print("%-40s %8s %8s  %s" % ("skill", "total", "window", "last used"))
        for r in p["skills"]:
            print("%-40s %8d %8d  %s" % (r["name"][:40], r["uses_total"], r["uses_in_window"], r["last_used"] or "-"))

    if args.json:
        json.dump(payload, sys.stdout, indent=2)
        sys.stdout.write("\n")
    else:
        text(payload)
    return 0


if __name__ == "__main__":
    sys.exit(main())
