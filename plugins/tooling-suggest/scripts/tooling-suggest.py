#!/usr/bin/env python3
"""SessionStart: detect the stacks in this repo and suggest the matching agent tooling.

Silent when everything that fits is already enabled (user, project or local scope),
when a plugin is deliberately set to false in the project, or when it is listed in
<root>/.claude/tooling-suggest-ignore. Never runs in $HOME or /. Opt-out: TOOLING_SUGGEST=0.

Rules live in ../rules.json. Personal extras: ~/.claude/tooling-suggest.json with the
same shape ("rules" are appended, "marketplaces" merged).
Never fails a session start: any error exits 0 silently.
"""
import json
import os
import shutil
import subprocess
import sys

HOME = os.path.expanduser("~")
SKIP_DIRS = {"node_modules", "deps", "_build", "target", "vendor", "dist", "build"}
MAX_DEPTH = 3
PLUGIN_ROOT = os.environ.get("CLAUDE_PLUGIN_ROOT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read_json(path, default):
    try:
        with open(path) as fh:
            return json.load(fh)
    except Exception:
        return default


def load_rules():
    base = read_json(os.path.join(PLUGIN_ROOT, "rules.json"), {"rules": [], "marketplaces": {}})
    extra = read_json(os.path.join(HOME, ".claude", "tooling-suggest.json"), {})
    rules = list(base.get("rules", [])) + list(extra.get("rules", []))
    markets = dict(base.get("marketplaces", {}))
    markets.update(extra.get("marketplaces", {}))
    return rules, markets


def project_root(cwd):
    try:
        r = subprocess.run(["git", "-C", cwd, "rev-parse", "--show-toplevel"],
                           capture_output=True, text=True, timeout=3)
        if r.returncode == 0 and r.stdout.strip():
            return r.stdout.strip()
    except Exception:
        pass
    return cwd


def scan(root):
    """{file name: [paths]} for files up to MAX_DEPTH below root, skipping vendored/build dirs."""
    found = {}
    base = root.rstrip("/").count("/")
    for dirpath, dirnames, filenames in os.walk(root):
        depth = dirpath.rstrip("/").count("/") - base
        if depth >= MAX_DEPTH:
            dirnames[:] = []
        else:
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")]
        for f in filenames:
            found.setdefault(f, []).append(os.path.join(dirpath, f))
    return found


def enabled(path):
    return read_json(path, {}).get("enabledPlugins", {}) or {}


def file_contains(paths, needle):
    for p in paths:
        try:
            with open(p, errors="ignore") as fh:
                if needle in fh.read():
                    return True
        except Exception:
            pass
    return False


def main():
    if os.environ.get("TOOLING_SUGGEST") == "0":
        return
    try:
        data = json.load(sys.stdin)
    except Exception:
        data = {}
    cwd = data.get("cwd") or os.getcwd()
    root = project_root(cwd)
    if os.path.realpath(root) in (os.path.realpath(HOME), "/"):
        return

    rules, markets = load_rules()
    user = enabled(os.path.join(HOME, ".claude", "settings.json"))
    proj = {}
    for f in ("settings.json", "settings.local.json"):
        proj.update(enabled(os.path.join(root, ".claude", f)))
    known = set(read_json(os.path.join(HOME, ".claude", "plugins", "known_marketplaces.json"), {}).keys())
    ignore = set()
    try:
        with open(os.path.join(root, ".claude", "tooling-suggest-ignore")) as fh:
            ignore = {l.strip() for l in fh if l.strip() and not l.lstrip().startswith("#")}
    except Exception:
        pass

    files = scan(root)
    lines, need_markets = [], []
    for rule in rules:
        hits = [p for m in rule.get("markers", []) for p in files.get(m, [])]
        if not hits:
            continue
        cond = rule.get("contains")
        if cond and not file_contains(files.get(cond[0], []), cond[1]):
            continue
        scope = rule.get("scope", "project")
        cmds = []
        for pid in rule.get("plugins", []):
            if pid in ignore or proj.get(pid) is False:
                continue  # deliberately off
            if proj.get(pid) is True or user.get(pid) is True:
                continue
            market = pid.split("@", 1)[1] if "@" in pid else ""
            if market and market not in known and market in markets and market not in need_markets:
                need_markets.append(market)
            cmds.append(f"claude plugin install {pid} --scope {scope}")
        for b, hint in rule.get("bins", {}).items():
            if b not in ignore and not shutil.which(b):
                cmds.append(f"{hint}   # {b} not on PATH")
        if cmds:
            lines.append(f"{rule['name']}:")
            lines += [f"  {c}" for c in cmds]

    if not lines:
        return
    if need_markets:
        lines = ["Marketplaces:"] + [f"  claude plugin marketplace add {markets[m]}" for m in need_markets] + lines
    body = "\n".join(lines)
    msg = (f"tooling-suggest: agent tooling for this repo is not active yet ({root}):\n{body}\n"
           "Not wanted? Put the plugin id or binary name in .claude/tooling-suggest-ignore.")
    ctx = ("tooling-suggest: stacks detected in this repo have agent tooling that is not enabled yet. "
           "Mention it once and offer to run these commands, only with the user's consent "
           "(project scope writes the repo's .claude/settings.json):\n" + body)
    print(json.dumps({"systemMessage": msg,
                      "hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": ctx}}))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
