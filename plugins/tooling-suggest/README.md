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
| harness | `mix.exs` containing `:harness` | `harness@zenhive` (project) |
| Tauri v2 | `tauri.conf.json` | `tauri-mcp-cli@tauri-mcp-skills`, `tauri-v2-skills@tauri-v2-skills` (project); binary `tauri-mcp` |
| Rust / Go / TS-JS / Python | `Cargo.toml` / `go.mod` / `tsconfig.json`, `package.json` / `pyproject.toml`, `requirements.txt`, `setup.py` | the matching official LSP plugin (user scope, it only fires per file type); the language-server binary |

A plugin counts as present when `enabledPlugins` has it set to `true` in `~/.claude/settings.json`, `<repo>/.claude/settings.json` or `<repo>/.claude/settings.local.json`. If a plugin's marketplace is not registered yet, the output starts with the `claude plugin marketplace add` command for it.

The output goes to the user (`systemMessage`) and to Claude (`additionalContext`). Claude is told to offer the commands once and to run them only with the user's consent.

## Staying quiet

- A plugin set to `false` in the repo's settings counts as a deliberate choice and is never suggested.
- A plugin id or binary name listed in `<repo>/.claude/tooling-suggest-ignore` (one per line, `#` for comments) is not suggested.
- Nothing runs in `$HOME` or `/`.
- `TOOLING_SUGGEST=0` in the environment switches it off.
- Any error exits silently. A session start is never blocked.

## Personal rules

`~/.claude/tooling-suggest.json` uses the same shape as `rules.json`. Its `rules` are appended and its `marketplaces` are merged in.

Requires `python3` and `git`.
