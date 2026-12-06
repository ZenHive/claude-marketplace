# tooling-suggest

SessionStart hook that detects the stacks in a repo and, if the matching agent tooling is missing, prints the exact commands to install it. When nothing is missing it prints nothing.

## Install

Enable it in user scope, since it only reads the repo and is meant to run everywhere:

```
/plugin install tooling-suggest --marketplace ZenHive/claude-marketplace
```

## What it checks

From the git root, up to three directory levels deep, skipping `node_modules`, `deps`, `_build`, `target`, `vendor`, `dist`, `build` and dot-directories. Rules live in `rules.json`:

| Stack | Marker | Suggests (scope) |
|---|---|---|
| Elixir | `mix.exs` | `elixir-phoenix@oliver-kriska`, `elixir@zenhive`, `dep-audit@zenhive`, `elixir-lsp@elixir-agent-tools` (project); binary `expert` |
| harness | `mix.exs` with a `{:harness, …}` dep (commented-out lines don't count) | `harness@zenhive` (project) |
| Tauri v2 | `tauri.conf.json` with a top-level `app` key (v1 configs use `tauri`) | `tauri-mcp-cli@tauri-mcp-skills`, `tauri-v2-skills@tauri-v2-skills` (project); binary `tauri-mcp` |
| Web frontend | `package.json` or `index.html` (a Phoenix `assets/package.json` counts) | `modern-web-guidance@googlechrome` (user; its skill only triggers on HTML/CSS/client-JS work) |
| Rust / Go / TS-JS / Python | `Cargo.toml` / `go.mod` / `tsconfig.json`, `package.json` / `pyproject.toml`, `requirements.txt`, `setup.py` | the matching official LSP plugin (user scope, it only fires per file type); the language-server binary |

A plugin is handled when it appears in `enabledPlugins` in any scope: user (`$CLAUDE_CONFIG_DIR/settings.json`, default `~/.claude`), project (`<repo>/.claude/settings.json`) or local (`<repo>/.claude/settings.local.json`). Local overrides project, and project overrides user. `true` means it is installed and `false` means it was switched off on purpose. Either way it is not suggested again. If a plugin's marketplace is not registered yet, the output starts with the `claude plugin marketplace add` command for it.

The output goes to the user (`systemMessage`). Claude receives the same list as plain facts (`additionalContext`) with no instruction attached.

The scan is bounded to 4,000 directories and 3 seconds, and only the first 256 KiB of a marker file is read.

## Staying quiet

- A plugin set to `false` in any scope counts as a deliberate choice and is never suggested.
- A plugin id or binary name listed in `<repo>/.claude/tooling-suggest-ignore` (one per line, `#` for comments) is not suggested.
- Nothing runs in `$HOME` or `/`.
- `TOOLING_SUGGEST=0` in the environment switches it off.
- Any error exits silently. A session start is never blocked.

## Personal rules

`$CLAUDE_CONFIG_DIR/tooling-suggest.json` (default `~/.claude/tooling-suggest.json`) uses the same shape as `rules.json`. Its `rules` are appended and its `marketplaces` are merged in. A rule can narrow its markers with `regex` (multiline), `json_key` (a top-level key in a JSON file) or the legacy `contains: [file, substring]`. One marker file has to meet every condition the rule sets.

Requires `python3` (3.7 or later) and `git`. Tests: `python3 -I plugins/tooling-suggest/tests/test_tooling_suggest.py`.
