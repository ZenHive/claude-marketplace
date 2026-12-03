#!/usr/bin/env python3
"""SessionStart: detect the stacks in this repo and list missing agent tooling.

Silent when everything that fits is already enabled, when a plugin is set to false in
any settings scope (user, project, local), when a plugin id or binary is listed in
<root>/.claude/tooling-suggest-ignore, in $HOME or /, or with TOOLING_SUGGEST=0.

Rules live in ../rules.json. Personal extras: <config dir>/tooling-suggest.json with the
same shape ("rules" are appended, "marketplaces" merged). The config dir is
$CLAUDE_CONFIG_DIR, else ~/.claude.
Never fails a session start: any error exits 0 silently.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import time

SKIP_DIRS = {"node_modules", "deps", "_build", "target", "vendor", "dist", "build"}
MAX_DEPTH = 3
MAX_DIRS = 4000       # hard cap on directories visited
TIME_BUDGET = 3.0     # seconds for the whole scan
READ_LIMIT = 256 * 1024
PLUGIN_ROOT = os.environ.get("CLAUDE_PLUGIN_ROOT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def home():
    return os.path.expanduser("~")


def config_dir():
    return os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(home(), ".claude")


def read_json(path, default):
    try:
        with open(path) as fh:
            return json.load(fh)
    except Exception:
        return default


def load_rules():
    base = read_json(os.path.join(PLUGIN_ROOT, "rules.json"), {"rules": [], "marketplaces": {}})
    extra = read_json(os.path.join(config_dir(), "tooling-suggest.json"), {})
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


def scan(root, wanted, deadline):
    """{marker name: [paths]} for marker files up to MAX_DEPTH below root, bounded in dirs and time."""
    found = {}
    base = root.rstrip("/").count("/")
    visited = 0
    for dirpath, dirnames, filenames in os.walk(root):
        visited += 1
        if visited > MAX_DIRS or time.monotonic() > deadline:
            break
        depth = dirpath.rstrip("/").count("/") - base
        if depth >= MAX_DEPTH:
            dirnames[:] = []
        else:
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")]
        for f in filenames:
            if f in wanted:
                found.setdefault(f, []).append(os.path.join(dirpath, f))
    return found


def effective_plugins(root):
    """enabledPlugins merged by precedence: user < project < local."""
    merged = {}
    for path in (os.path.join(config_dir(), "settings.json"),
                 os.path.join(root, ".claude", "settings.json"),
                 os.path.join(root, ".claude", "settings.local.json")):
        merged.update(read_json(path, {}).get("enabledPlugins", {}) or {})
    return merged


def head(path):
    try:
        with open(path, errors="ignore") as fh:
            return fh.read(READ_LIMIT)
    except Exception:
        return ""


def matches(rule, paths, deadline):
    """Extra conditions on the marker files; one file must satisfy all of them.

    regex: multiline regex. json_key: top-level key of a JSON file.
    contains: [file name, substring] (legacy form, kept for personal rules).
    Each file is read once, at most READ_LIMIT bytes. Past the deadline nothing matches.
    """
    rx = re.compile(rule["regex"], re.MULTILINE) if rule.get("regex") else None
    key = rule.get("json_key")
    legacy = rule.get("contains")
    if not (rx or key or legacy):
        return True
    for p in paths:
        if time.monotonic() > deadline:
            return False
        if legacy and os.path.basename(p) != legacy[0]:
            continue
        text = head(p)
        if legacy and legacy[1] not in text:
            continue
        if rx and not rx.search(text):
            continue
        if key:
            try:
                doc = json.loads(text)
            except Exception:
                continue
            if not isinstance(doc, dict) or key not in doc:
                continue
        return True
    return False


def build_report(cwd):
    root = project_root(cwd)
    if os.path.realpath(root) in (os.path.realpath(home()), "/"):
        return None

    rules, markets = load_rules()
    plugins = effective_plugins(root)
    known = set(read_json(os.path.join(config_dir(), "plugins", "known_marketplaces.json"), {}).keys())
    ignore = set()
    try:
        with open(os.path.join(root, ".claude", "tooling-suggest-ignore")) as fh:
            ignore = {l.strip() for l in fh if l.strip() and not l.lstrip().startswith("#")}
    except Exception:
        pass

    wanted = {m for r in rules for m in r.get("markers", [])}
    deadline = time.monotonic() + TIME_BUDGET
    files = scan(root, wanted, deadline)
    lines, need_markets = [], []
    for rule in rules:
        hits = [p for m in rule.get("markers", []) for p in files.get(m, [])]
        if not hits or not matches(rule, hits, deadline):
            continue
        scope = rule.get("scope", "project")
        cmds = []
        for pid in rule.get("plugins", []):
            if pid in ignore or pid in plugins:
                continue  # enabled (true) or deliberately off (false), in any scope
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
        return None
    if need_markets:
        lines = ["Marketplaces:"] + [f"  claude plugin marketplace add {markets[m]}" for m in need_markets] + lines
    return root, "\n".join(lines)


def main():
    if os.environ.get("TOOLING_SUGGEST") == "0":
        return
    try:
        data = json.load(sys.stdin)
    except Exception:
        data = {}
    report = build_report(data.get("cwd") or os.getcwd())
    if not report:
        return
    root, body = report
    msg = (f"tooling-suggest: agent tooling for this repo is not active yet ({root}):\n{body}\n"
           "Not wanted? Put the plugin id or binary name in .claude/tooling-suggest-ignore.")
    ctx = ("tooling-suggest (shown to the user at session start): missing agent tooling for "
           f"the stacks detected in {root}:\n{body}")
    print(json.dumps({"systemMessage": msg,
                      "hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": ctx}}))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
