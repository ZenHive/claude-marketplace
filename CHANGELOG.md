# Changelog

All notable changes to the `zenhive` Claude Code marketplace are documented here.
Format loosely follows [Keep a Changelog](https://keepachangelog.com/); versions
track `.claude-plugin/marketplace.json` `metadata.version`.

## [Unreleased]

## [0.2.21] — 2026-12-29

### Changed

- **`elixir` 0.4.11 → 0.4.12** — `agent-economy` and `elixir-setup` skills resynced for descripex 1.1 (`~> 1.1` pin, string short names, `sanitize_names` / `on_collision` in `MCP.tools/2`); `elixir-setup` and `phoenix-setup` setup templates updated, including the Credo linter suite; `phoenix-setup` is now synced from its include.
- **`workflow` 0.2.2 → 0.2.3** — `rmap` and `task-writing` treat a task's `model` as optional and align agent routing with the current roster; `git-worktrees` paths updated.
- **`tools` 0.2.5 → 0.2.6** — `himalaya` skill names the Epistles MCP as the default for interactive email and lists what still requires `himalaya`.
- **`dep-audit` 0.1.1 → 0.1.2** — reads security advisories from `mix hex.audit` (Hex ≥ 2.5), names the affected packages, and leaves the watermark alone when a run did not confirm that advisories were checked.

## [0.2.20] — 2026-12-19

### Changed

- **`elixir` 0.4.10 → 0.4.11** — updated `lynx` skill (`plugins/elixir/skills/lynx/SKILL.md`) to scope `:lynx` to a dedicated `only: :lynx` Mix env (with `preferred_envs` + `test_load_filters`/`test_ignore_filters` split) instead of `only: :test`, preventing Lynx's `lake build` compile hook from breaking Elixir-only `:test`/`precommit` runs; added negative-mutation coverage check for `server_law` choice domains.

## [0.2.19] — 2026-12-19

### Changed

- **`elixir` 0.4.9 → 0.4.10** — `phoenix-replay` skill rewritten for phoenix_replay 0.6.2 (the 0.2-era API is gone since the 0.3 rewrite); it now points to the setup and debugging skills the package ships and covers `PhoenixReplay.Trace`, tail sampling, collectors and redaction.
- `dep-audit` README gains the `/plugin install` line.

## [0.2.18] — 2026-12-19

### Changed

- **`elixir` 0.4.8 → 0.4.9** — `ex-dna` skill resynced to ex_dna 1.6.0 (`--cache`, `cache_path`, `on_error`, `parse_timeout` as the only parse budget). Inactive Bash hooks now exit successfully with empty stdout instead of emitting `suppressOutput`, which Codex rejects for PreToolUse.

## [0.2.17] — 2026-12-19

### Changed

- **`elixir` 0.4.7 → 0.4.8** — expanded `lynx` skill (`plugins/elixir/skills/lynx/SKILL.md`) with runtime-verified concurrent & `server_law` patterns from the `mpp` pilot: ETS/clock boundary extraction, untimed-timer `reaches:` DFS trap + untrusted `prelude/1` schedule witnesses, `Lynx.Collector` grant/refusal validation + negative controls, `mix test.lynx` safe defaults, and Lynx 0.4 kernel reduction boundaries (`partial_fixpoint` / `Lean.Order.fix`, `mapEnumeration`, `MemoHint` memory) vs. labeled `trust: :native`.

## [0.2.16] — 2026-12-19

### Added

- **`elixir` 0.4.6 → 0.4.7** — new native `lynx` skill (`plugins/elixir/skills/lynx/SKILL.md`) covering Lean 4 / Lynx 0.4 setup (`mise exec lean@4.36.0`, `ExUnit.start(exclude: [:laws])`), mandatory host-wide OOM/thread guardrails (`flock`, `MemoryMax=12G`, `MemorySwapMax=0`, `LYNX_JOBS=2 LEAN_NUM_THREADS=2`, finite `maxHeartbeats`), `Decimal 3.2.0` and `FiniteFloat` boundaries, and runtime-verified proof patterns.

## [0.2.15] — 2026-12-15

### Changed

- **`workflow` 0.2.1 → 0.2.2** — rmap skill resynced from its include: `rmap delegate` names the owning spec file for each rule in `spec_changes`.
- **`scripts/sync-skills-from-includes.sh`** also syncs Codex: every existing `~/.codex/skills/core-<stem>/SKILL.md` gets its body from the matching include (frontmatter preserved, no Codex skill is created). `CLAUDE.md` and `AGENTS.md` describe it.

## [0.2.14] — 2026-12-09

### Changed

- **`tools` 0.2.4 → 0.2.5** — himalaya skill resynced from its include: installed CLI is v3.0.0 (local build until `extra` ships it); search adds relative dates and `--sort newest-first`, the v2 `after … order by` form silently returns nothing, wide `date:` ranges on large Stalwart inboxes hit `requestTooLarge`; `mailbox list` counts are `null` on every backend (use `jmap mailbox query`).

## [0.2.13] — 2026-12-09

### Changed

- **`AGENTS.md`** regenerated from the current includes: the verification policy's scheduled-runs row and its blast-radius and running-systems rules; critical rules now ask before anything goes to GitHub (with a yes/no recommendation on a cross-harness review), state the dev-server rule for every stack, and require approval only for dropping the core of a task.

## [0.2.12] — 2026-12-06

### Changed

- **`tooling-suggest` 0.1.2 → 0.1.3**: `modern-web-guidance@googlechrome` is suggested in project scope, like the other stack plugins. In user scope its always-on skill (which runs `npx modern-web-guidance@latest`) would load in every session, not only in web repos.

## [0.2.11] — 2026-12-06

### Added

- **`tooling-suggest` 0.1.1 → 0.1.2**: a "Web frontend" rule. A `package.json` or `index.html` within three levels suggests `modern-web-guidance@googlechrome` (Google Chrome's modern web best-practices skill, marketplace `GoogleChrome/modern-web-guidance`) in user scope, since its skill only triggers on HTML/CSS/client-JS work.

## [0.2.10] — 2026-12-05

### Changed

- **`elixir` 0.4.5 → 0.4.6** — skills resynced from includes:
  - `ex-ast` to ex_ast 0.16 (Elixir 1.18+).
  - `quackdb` to quackdb 0.7: needs DuckDB 2.0 (Quack protocol v3), DuckDB 1.5.x no longer works.
- **`elixir-volt` 0.1.4 → 0.1.5** — skills resynced from includes:
  - `oxc` to oxc 0.19: `OXC.Diagnostic` (`Code.diagnostic`-compatible errors and findings, 0.18), lint `:plugins`/`:env` take strings (0.18), `OXC.Lint.type_aware_rules/1` (0.18.1), `OXC.isolated_declarations/3` for `.d.ts` output (0.19).
  - `quickbeam` to quickbeam 0.11.3, accepts oxc 0.17 to 0.19.

## [0.2.9] — 2026-12-03

Dedup against phxagents (`elixir-phoenix@oliver-kriska`) plus Linux fixes.

### Changed

- **`elixir` 0.4.4 → 0.4.5**
  - `post-edit-check.sh` no longer rewrites the edited file with `mix format`. phxagents' `format-elixir.sh` already checks formatting on every edit, and `pre-commit-unified.sh` checks it before a commit. Rewriting the file in a PostToolUse hook also raced the next Edit ("file modified since read"). Where phxagents does not report it (plugin not enabled, Cursor adapter, or session started outside the Mix project such as a monorepo root), the hook runs a read-only `mix format --check-formatted`. Compile and the matching test stay; phxagents has no compile-on-edit.
  - `prefer-test-json.sh` / `prefer-dialyzer-json.sh` rewrite only when `ex_unit_json` / `dialyzer_json` is a dep in `mix.exs`, and not when the command changes directory first (`cd …`, `mix -C`), since the dep check looks at the hook's cwd. Before, every bare `mix test` / `mix dialyzer` was rewritten, which broke phxagents' `/phx:verify` and its agents in repos without those deps ("task could not be found").
  - `has_mix_dependency` ignores commented-out deps.
  - `pre-commit-unified.sh`: `sha256sum`, with `shasum -a 256` as fallback.
- **`dep-audit` 0.1.0 → 0.1.1**: the 7-day watermark works on Linux. `date -j -f` is BSD-only, so on Linux the last-check date parsed as 0 and the audit ran at every session start. GNU `date -d` is now the fallback.
- **`harness` 0.2.16 → 0.2.17**, **`elixir`**, **`dep-audit`**: `${CLAUDE_PLUGIN_ROOT}` is quoted in `hooks.json` (paths with spaces; `claude plugin validate --strict` passes).
- **`tooling-suggest` 0.1.0 → 0.1.1**: Tauri v2 is detected by the top-level `identifier` (required in v2, nested in v1) instead of the optional `app` section.
- `scripts/migrate-repos-deltahedge-to-zenhive.sh`: portable `sed -i.bak` instead of BSD `sed -i ''` (copy with `cp -p`, edit, rename: keeps the file mode, no `.bak` collisions); a failed edit is reported, not counted as applied, and makes the script exit nonzero.

### Kept on purpose (checked against phxagents)

- `block-destructive-bash.sh`: no overlap with phxagents' `block-dangerous-ops.sh` (that one covers `ecto.reset/drop`, force-push, BEAM pattern kills, `MIX_ENV=prod`; ours covers `mix phx.server`, `deps.clean`, `mix clean`, `deps.unlock --all`, `rm -rf _build|deps`).
- `harness` `check-target-behind-origin.sh`: fetches and compares against the branch's own upstream, including on `main`, where the harness lander pushes. phxagents' `check-branch-freshness.sh` skips `main`, does not fetch, and compares feature branches with `origin/main`.
- `pre-commit-unified.sh`: phxagents has no commit gate.
- `dep-audit`: complements phxagents' `deps-audit-gate.sh` (Hex only, at `mix deps.get`); ours checks Hex, Cargo and npm at session start.
- Elixir skills: all cover ZenHive's own Hex packages or portfolio conventions (`@spec` on `defp`, ex_ast/ex_dna, setup), none duplicates a phxagents skill.

## [0.2.8] — 2026-12-03

### Added

- **`tooling-suggest` 0.1.0**: new plugin with one SessionStart hook. It detects a repo's stacks and prints install commands for missing agent plugins and language-server binaries, and stays silent once they are enabled, set to false in any scope or listed in `.claude/tooling-suggest-ignore`. It honors `CLAUDE_CONFIG_DIR`, and its scan is bounded. Rules are in `plugins/tooling-suggest/rules.json`, regression tests in `plugins/tooling-suggest/tests/`.

## [0.2.7] — 2026-11-30

### Changed

- **`tools` 0.2.3 → 0.2.4** — himalaya: JMAP `message send` reports `saved: false` despite the server's Sent copy; verify via Sent search + `jmap submission query`, never add `--save`.

## [0.2.6] — 2026-11-27

### Changed

- **`tools` 0.2.2 → 0.2.3** — himalaya: JMAP on all Stalwart accounts.

## [0.2.5] — 2026-11-27

### Changed

- **`tools` 0.2.1 → 0.2.2** — himalaya: v3.0.0 + JMAP backend notes
  (deltahedge stalwart), JMAP `--save` duplicate-Sent rule.

## [0.2.4] — 2026-11-19

### Fixed

- **`elixir` 0.4.3 → 0.4.4** — `pre-commit-unified` no longer spins until
  the 120 s hook timeout on `git -C <relative-path> commit`:
  `find_mix_project_root_from_dir` resolves its argument to an absolute
  path before walking upward, and `extract_git_dir` resolves a relative
  `-C` path against the hook cwd.

## [0.2.3] — 2026-10-03

### Changed

- **`elixir` 0.4.2 → 0.4.3** — quackdb skill resynced to 0.5.26:
  `QuackDB.Ecto.Decimal` for exact decimals, `contains/3` with
  `case_sensitive: false`, inf/NaN float decoding, tagged UUID dumps,
  NOT NULL column adds require `@disable_ddl_transaction true`.

## [0.2.2] — 2026-10-02

### Changed

- **`elixir` 0.4.1 → 0.4.2** — development-philosophy cut to what a current
  model doesn't carry (spec-on-defp mandate, TODO prefix, precedent/library
  rules, validator tracing); generic Elixir tables removed. elixir-setup gains
  a usage_rules section and `usage_rules.sync --check` in `precommit`.
- `AGENTS.md` regenerated (critical-rules audit: fact/preference kept,
  outdated behavior corrections removed, emphasis replaced by reasons).
- **`harness` 0.2.15 → 0.2.16** — harness-workflow is now skill-on-demand: repos
  `@`-import the ~2.5 KB `harness-guardrails.md` instead of the 55 KB
  include; `when-to-use` tells the model to invoke the skill before
  dispatch/recovery/landing.

## [0.2.1] — 2026-09-29

### Changed

- **`workflow` 0.2.0 → 0.2.1** — rmap skill: `specs` command, `spec_changes`,
  `context_refs`, `checks`; roadmap-planning: D = landing risk, unlocks
  tiebreak, waves open-only; task-writing: gate question 7 (stack decided on
  the merits).
- **`elixir` 0.4.0 → 0.4.1** — ex-slop skill tracks ex_slop 0.4.5 (narrowed
  false positives); elixir-setup only after Elixir was chosen on the merits.
- **`harness` 0.2.14 → 0.2.15** — resynced driver + workflow skills from the
  harness repo.
- **`tools` 0.2.0 → 0.2.1** — himalaya skill resynced from its include.
- `AGENTS.md` regenerated (critical-rules § Stack is chosen per idea).

## [0.2.0] — 2026-09-22

### Changed

- **`harness` 0.2.13 → 0.2.14** — synced driver + workflow skills from the
  harness repo: run insights (advisory witness), repository maintenance,
  integrated post-merge QA, graceful shutdown recovery, explicit audit
  selection.

### Removed — marketplace 0.2.0: retire what a current model does not need

Audit premise: the marketplace was built for every model generation; with
Claude 5-class models and phxagents.dev enabled globally, most of it was
either unused (per-repo `enabledPlugins` survey: seven plugins enabled in
zero repos, `elixir-workflows` enabled in ten with zero generated commands),
superseded, or a trigger-word nudge for knowledge the model carries.
Fifteen plugins → six. Deleted outright:

- **`review`** — `code-review` duplicated the first-party `/code-review`
  skill and `phx:review`; `audit-review` was the 796-line manual version of
  harness's `audit_review-*` MCP tools.
- **`delegation`** — its own `agent-dispatch` skill declared Codex Cloud
  suspended; `harness-workflow` states harness subsumes the dispatch+review
  loop. Includes stay in `~/.claude/includes/` for the record.
- **`code-quality`** (CQ-1..4) — one LLM call per edit to re-check rules that
  `critical-rules.md` already carries ambiently.
- **`dev-discipline`** (DD-1..8) — judgment encoded as regex (pause-and-pick,
  demand-hedge phrases, sibling-class fuzzy match) plus a hardcoded model pin.
  DD-1's `# human:` format check belongs in `rmap validate` if wanted.
- **`git-commit`** — stock commit workflow with a "Shall I proceed?" gate that
  contradicts commit-by-default.
- **`portfolio`** — enabled nowhere, untouched since June; include remains.
- **`elixir-workflows`** — workflow-generator never produced a command in any
  repo that enabled it.
- **`marketplace-hygiene`** — self-referential; MH-1/MH-2 now run as this
  repo's own `.claude/settings.json` hooks from `scripts/hooks/`. It was not
  even enabled here while `CLAUDE.md` relied on it.
- **`tasks`** — folded into `workflow` (`rmap`, `task-writing`,
  `roadmap-planning`, `task-driver`). Invoke as `workflow:<skill>`.
- **`workflow`**: `workflow-philosophy` and `dev-lifecycle` skills + the
  `/workflow:dev-lifecycle` command — they described the five-phase plugin
  chain this release removes. Includes remain for repos that `@`-import them.
- **`elixir` 0.3.4 → 0.4.0**:
  - Hooks removed (all tagged `[model-limitation]` in the old README, or
    duplicated by phxagents): `recommend-docs-lookup` (ran `mix deps` on every
    prompt), `recommend-docs-on-read` (every Read), `suggest-test-failed` +
    `reset-test-tracker`, `suggest-test-include`, `warn-shell-eval-elixir`,
    `warn-missing-tool-flags`, `warn-doctest-io-and-untagged-todos`,
    `ash-codegen-check` (+ its Cursor adapter), `check-branch-behind-origin`
    (phxagents' `check-branch-freshness.sh` and harness's stale-base guard
    already fetch at SessionStart), `phx-new-check` (blocked a missing
    `--live` flag; per the current `mix phx.new` docs LiveView is the default
    and `--no-live` is the opt-out, so the flag it demanded no longer exists).
  - `post-edit-check.sh` cut to format + compile + matching test. Per-edit
    credo/sobelow/doctor were project-wide gates on every edit, which
    `verification-policy.md` forbids; the defstruct / hidden-failure / mix.exs
    heuristics were nudges.
  - `pre-commit-unified.sh` cut to format-check + compile + `deps.unlock
    --check-unused`. credo/doctor/sobelow/mix_audit/ash.codegen ran
    project-wide on every commit and belong to the reviewer, CI and post-merge
    QA. Timeout 180s → 120s.
  - Skills removed as phxagents territory: `hex-docs-search`, `usage-rules`
    (→ `phx:hexdocs-fetcher`), `tidewave-guide` (→ `phx:tidewave-integration`),
    `integration-testing` (policy lives in `critical-rules.md`, patterns in
    `phx:testing`). `scripts/_deprecated/` (9 scripts) deleted.
- `HOOK-RULES.md` keeps CQ-*/DD-* under **Retired** so old deny messages stay
  resolvable; MH-* are now repo-local rules.
- Include cross-references to `review:*` updated (`worktree-workflow.md`,
  `task-prioritization.md`, `task-driver`).

### Kept on purpose

- **`dep-audit`** — deterministic, silent when clean, and the only hook that
  covers cargo-audit and npm-audit; rollout to the onchain repos is Task 10.
- **`elixir`'s four mechanic hooks** — format/compile/matching test after an
  edit, the three-check commit gate, the destructive-command block, and the
  test.json / dialyzer.json rewrites: they run a tool, they don't remind.
- Every skill for a ZenHive-owned package (elixir-vibe family, ex_unit_json,
  dialyzer_json, zen_websocket, api_toolkit, descripex, nexus, the Volt set,
  himalaya, gloomberb, rmap, harness) — not in any model's training data.

### Fixed

- **Dated-prompt-pattern audit** (`/claude-api prompt-audit` over `~/.claude/includes` +
  every skill). Twelve findings applied:
  - **Dangling inverted rule** — eight references to `critical-rules.md`
    § "NEVER COMMIT WITHOUT EXPLICIT REQUEST", a section that was deleted and replaced
    by "Git Commit / Push / PR-Create — Allowed by Default". `workflow-philosophy`
    asserted the retired policy as current. `delegation:delegation-rules` (0.1.3),
    `workflow:git-worktrees` + `workflow:workflow-philosophy` (0.1.3).
  - **`elixir-workflows:workflow-generator` (0.1.2)** — the skill instructed a Read
    against `plugins/elixir-meta/…`, a path that does not exist (7 sites across
    `SKILL.md` and `references/command-generation.md`), and the command invoked
    `workflow-generator@deltahedge`, a retired marketplace id. Generated-command names
    reconciled to the `elixir-*` set the templates actually emit.
  - **`workflow:dev-lifecycle` (0.1.3)** — named the pre-rename `cloud-delegation` and
    `task-driver` plugins (now `delegation` / `tasks`), body and frontmatter.
  - **`elixir:code-style` (0.3.2)** — twelve unenforced numeric caps (functions per
    module, lines per function, call depth, pattern-match depth across three
    self-assessed tiers) replaced with prose plus the gate that is actually enforced;
    `Credo score: 8.0` was a fossil of legacy `mix credo` output.
  - **`tasks:task-writing` (0.1.9)** — migration-relative framing ("Inverse of the
    pre-2026-08-13 rule…") restated as the current rule.
  - **`delegation:sprite-claude-code` (0.1.3)** — 1115-char description that enumerated
    the skill's table of contents, riding in every request, cut to intent categories.

### Added

- **Per-hook enable/disable (`elixir` 0.3.4)** — a hook can now be switched off
  individually instead of only plugin-wide via `enabledPlugins`. `hook_enabled`
  in `plugins/_shared/lib.sh` resolves, first match wins: `ZENHIVE_HOOKS_ENABLED`
  → `ZENHIVE_HOOKS_DISABLED` (comma/space-separated hook ids, `*` = all) →
  `<repo>/.claude/zenhive-hooks.json` → `~/.claude/zenhive-hooks.json` → on.
  Config files are a flat `hook id -> bool` map where `"*"` sets the default.
  Wired into `pre-commit-unified`; any other hook adopts it with one line.
- **`tools:gloomberb`** — Gloomberb CLI reference (headless JSON/NDJSON market
  data from Yahoo, Gloom Cloud, FRED, CNN), synced ← `gloomberb.md`. Carries the
  verified sharp edges: the level-vs-return correlation trap, unit-free econ
  calendar strings, options OI-vs-quotes reliability, and the IBKR order-command
  guardrail.
- **`workflow:onchain-verification`** — layered verification guidance for deployable Solidity, EVM bytecode, financial/authorization invariants, independent stateful fuzzing, mutation adequacy, Lean models, Kontrol/KEVM, exact-artifact binding, and deliberate negative controls.
- **`tools`** (new plugin) — personal/utility CLI-usage reference skills.
  Skill: `himalaya` (synced ← himalaya.md), registering the existing
  `~/.claude/includes/himalaya.md` include as a self-invocable skill.
- **README** — recommends [phxagents.dev](https://phxagents.dev)
  (`oliver-kriska/claude-elixir-phoenix`, MIT) as an optional companion
  marketplace for Phoenix repos, with the boundary stated: zenhive is
  orchestration/workflow, phxagents is Phoenix domain knowledge. Not
  forked, vendored, or bundled — install separately per repo.

### Changed

- **`elixir` 0.3.2 → 0.3.3** — upstream include drift drained into three skills:
  `pi-elixir` pinned to v0.8.5 (version-manager Mix home/archive isolation, umbrella
  handshake fix, local helper calls located in broad-import modules), `quackdb` to
  v0.5.24 (`client: {Module, opts}` child spec form, `QuackDB.DDL` sequences and
  CHECK constraints, decimal/UUID/UUIDv7 round-trip fixes, Mint 1.10+ CVE bump),
  `reach` to v2.8.4.

- **`tasks` 0.1.9 → 0.1.10** — `rmap` skill sync: per-project/per-phase
  archive-collapse changelog links (`changelog_path`, `[phases.N] changelog`,
  `false` to drop the link) and the `--landing-ref` open-landing pointer on
  `in_progress` tasks (`🔗` row segment, `awaiting landing` bucket in
  `rmap stale` / `rmap doctor`).
- **`tools` 0.1.1 → 0.2.0** — registers `gloomberb` as an include-synced skill;
  plugin and marketplace descriptions updated.
- **`workflow` 0.1.1 → 0.1.2** — registers `onchain-verification` as an include-synced skill and exposes its trigger in the marketplace metadata.
- **`elixir` 0.2.8 → 0.3.0** — removed the `elixir-ci-harness` skill (retired
  upstream) and dropped it from the plugin description, skill registry, and
  README.
- **`harness` 0.2.10 → 0.2.11** — `harness-workflow` / `harness-driver` skill
  syncs: Herdr adjudication, origin-watching over `dispatch-await`, cursor
  pinned to `cursor-grok-4.6-high`.
- **`elixir-volt` 0.1.3 → 0.1.4** — `quickbeam` skill documents 0.11.0
  (`QuickBEAM.VM`, program pinning, Windows targets).
- **`tasks` 0.1.7 → 0.1.8** — `task-writing` skill sync (filing-rule flip).
- **`code-quality` 0.1.0 → 0.1.1**, **`dev-discipline` 0.3.0 → 0.3.1**,
  **`marketplace-hygiene` 0.1.1 → 0.1.2** — every hard-deny and soft-warn rule
  is now named and numbered (`CQ-*`, `DD-*`, `MH-*`) in `HOOK-RULES.md`, and
  each hook message cites its ID.
- **`review` 0.1.1 → 0.1.2** — `audit-review` fetches GitHub advisories and
  Dependabot alerts in Step 4.5; stale bare `staged-review` references fixed
  after the `staged-review` → `review` rename.
- **`delegation` 0.1.1 → 0.1.2** — `cloud-agent-environments` skill resync after
  the CI-harness removal; stale marketplace/`staged-review` references swept.
- **`elixir-workflows` 0.1.0 → 0.1.1**, **`git-commit` 0.1.0 → 0.1.1** — stale
  `@deltahedge` marketplace references renamed to `@zenhive` in the READMEs.
- **`scripts/sync-agents-md.sh`** — new `check_publish_exposure` guard refuses to
  let a Hex-publishing repo ship `AGENTS.md` as ex_doc documentation or inside
  the package tarball (`--check` fails, write/dry-run warn). Observed live on
  zen_websocket across six releases and in every `dialyzer_json` tarball.
- **`elixir` 0.2.7 → 0.2.8**, **`elixir-volt` 0.1.2 → 0.1.3**, **`harness`
  0.2.8 → 0.2.9**, **`tasks` 0.1.6 → 0.1.7**, **`tools` 0.1.0 → 0.1.1** —
  skill-include sync. Upstream version bumps: `ex_ast` 0.12.9 → 0.13.1
  (`_(...)` wildcard callee, `expand_imports:`, Elixir 1.18 support restored
  after 0.13.0 dropped it), `oxc` through 0.17.8 (`parse/3` `:native` returning
  an opaque `NativeProgram`, `:env`/`:globals` for type-aware lint,
  `collect_imports`/`imports` documented as superseded by `select/3`),
  `quickbeam` 0.10.18 → 0.10.20 (WASM bulk-memory ops, `:wasm_stack_size` /
  `:wasm_heap_size`, `Intl.Segmenter`, NFC-normalize crash fix), `npm_ex`
  0.7.4/0.7.5 → 0.7.6 (Windows filesystem-root traversal, nested-dep conflict
  resolution, nested lockfile subtree persistence). Content updates across
  `exograph`, `pi-elixir`, `safe-rpc`, `reach`, `quackdb`, `ex-slop`,
  `vibe-kit`, `harness-workflow`, `rmap`, `task-writing`, and `himalaya`.
- **`harness` 0.2.7 → 0.2.8** — aligns the driver and dogfooding contracts
  with portfolio-wide inline routing while preserving the reviewer's intentional
  fix-and-approve role for dispatched work.
- **`harness` 0.2.6 → 0.2.7** — routes bounded local work inline by default
  and reserves the full implement→review→land cycle for tasks with a positive
  safety, evidence, or parallelism reason.
- **`dev-discipline` 0.2.0 → 0.3.0** — added a fourth `roadmap/tasks.toml`
  integrity guard: `tasks-toml-block-stale-model.sh` (PreToolUse
  Edit/Write/MultiEdit) **blocks** any edit introducing `model = "gpt-5-codex"`
  into a `tasks.toml`. That model id is absent from the codex catalog and is
  operator-blocked (subscription Codex accounts can't run it); because a
  per-task `model` pin overrides `agent_model.codex`, a stale pin silently
  breaks dispatch (codex → "unavailable", claude adapter →
  "invalid_model_for_adapter"). The deny message points to the valid
  `gpt-5.5`. Distributes to every repo that enables the plugin.
- **`elixir` 0.2.5 → 0.2.6** — rescued the `nexus-template` skill from the
  retired `phoenix` plugin (org/template-specific artifact not covered by
  phxagents.dev).
- **`elixir` 0.2.6 → 0.2.7**, **`elixir-volt` 0.1.1 → 0.1.2**, **`harness`
  0.2.5 → 0.2.6**, **`tasks` 0.1.5 → 0.1.6** — skill-include sync: upstream
  version bumps (`ex-ast`, `npm-security-audit`, `oxc`) plus content updates
  (`integration-testing` reality-first workflow, `harness-workflow` reviewer-
  owned external-evidence judgment, `rmap`/`task-writing`/`roadmap-planning`
  verified-by/verification-ref provenance fields) and the stale `--verified`
  example fix.

### Removed

- **`elixir:gatehouse` skill** — the upstream `gatehouse.md` include is retired,
  so the skill is dropped from the plugin, from `skill-include-map.sh`, and from
  the `elixir-vibe` roster description.
- **`phoenix` plugin** — retired. phxagents.dev covers Phoenix/LiveView setup
  (phx.gen.auth, Sobelow, LiveDebugger, formatter) far deeper than
  `phoenix-setup` did; that skill is dropped. `nexus-template` (a Nexus admin
  dashboard template phxagents does not cover) survives as `elixir:nexus-template`.

## [0.1.0] — 2026-06-08

Initial `zenhive` marketplace. Supersedes the older `deltahedge` marketplace
(`ZenHive/claude-marketplace-elixir`), rebranded to the org name and
restructured so orchestration and per-language concerns are distinct plugins
rather than one Elixir-centric bundle.

### Added — plugins (14)

- **`harness`** — orchestration surface for the harness OTP engine (implement →
  review → land loop). Skills: `harness-driver`, `harness-workflow`. SessionStart
  stale-base guard hook.
- **`workflow`** — language-agnostic dev workflow: `git-worktrees`,
  `dev-lifecycle` (+ command), `workflow-philosophy`, `upstream-pr-workflow`.
- **`tasks`** — rmap roadmap substrate + D/B/U scoring: `rmap`, `task-driver`,
  `task-writing`, `roadmap-planning`.
- **`review`** — staged review chain: `code-review`, `audit-review` (+ commands +
  SessionStart unaudited-tail hook).
- **`delegation`** — Linear-as-queue + cloud-agent delegation: `linear-queue`,
  `agent-dispatch`, `agent-pr-review`, `flow-review`, `delegation-rules`,
  `cloud-agent-environments`, `sprite-claude-code`.
- **`portfolio`** — power-law portfolio decision framework: `portfolio-strategy`.
- **`git-commit`** — AI-assisted commit workflow (`/git-commit:commit`).
- **`code-quality`** — LLM pre-commit gate (TODO / stub / silent-workaround
  blocker hook).
- **`dev-discipline`** — pause-and-pick PreToolUse ceremony reminders.
- **`marketplace-hygiene`** — blocks edits to auto-synced SKILL.md files +
  validates marketplace/plugin/hooks JSON on every edit.
- **`elixir`** — Elixir/OTP per-edit check hooks + core skills (16).
- **`elixir-volt`** — JS-on-BEAM stack (Volt/Phoenix client toolchain + npm
  hygiene), skills only.
- **`phoenix`** — Phoenix setup/template skills.
- **`elixir-workflows`** — workflow-generator plugin + command.

### Changed — vs `deltahedge`

- Renamed for consistency: `task-driver`→`tasks`, `staged-review`→`review`,
  `cloud-delegation`→`delegation`, `portfolio-strategy`→`portfolio`;
  `dev-lifecycle` folded into the new `workflow` plugin.
- Split concerns out of the old 26-skill `elixir` grab-bag into `workflow`,
  `tasks` (`roadmap-planning`), and the new `elixir-volt`.
- Every plugin id changes `x@deltahedge` → `x@zenhive`; adopting is a one-time
  `enabledPlugins` cutover (see README).

### Removed

- The `delegation` plugin's PostToolUse `agents-md-sync.sh` auto-sync hook. The
  AGENTS.md generator survives as a **manual** tool at
  `scripts/sync-agents-md.sh` — run it from inside a target repo. Re-wrap it in
  a hook if portfolio-wide auto-sync is wanted again.
