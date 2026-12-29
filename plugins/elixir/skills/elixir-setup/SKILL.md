---
name: elixir-setup
description: Standard Elixir project setup and dev tooling. Invoke only AFTER Elixir was chosen on the merits (critical-rules § Stack is chosen per idea) — then ALWAYS invoke when running `mix new`, starting a new Elixir project, or adding dev dependencies. Configures Styler, Credo, Dialyxir, Doctor, Tidewave, ex_unit_json, dialyzer_json, .formatter.exs, and quality gates. For Phoenix projects, use this as base then add phoenix-setup.
allowed-tools: Read, Bash, Grep, Glob
---

<!-- Auto-synced from ~/.claude/includes/elixir-setup.md — do not edit manually -->

## Elixir Project Setup

Standard dependencies and tooling for Elixir projects (libraries, CLI tools, escripts).

### Recommended Dependencies

| Dep | Purpose | When |
|-----|---------|------|
| ex_unit_json | `mix test.json` — AI-friendly test output | Always |
| dialyzer_json | `mix dialyzer.json` — AI-friendly dialyzer output | Always |
| styler | Auto-formatter extending `mix format` | Always |
| credo | Static analysis | Always |
| dialyxir | Dialyzer wrapper | Always |
| ex_doc | HexDocs + `llms.txt` for AI | Always |
| doctor | Doc quality gates (@moduledoc, @doc, typespecs) | Always |
| tidewave | Dev tools + Claude Code MCP; **≥ 0.9.2** (CVE-2026-109823: DNS rebinding discloses host paths in 0.8.0–0.9.1) | Always |
| bandit | HTTP server for Tidewave | Non-Phoenix only |
| descripex | `api()` macro, JSON Schema, MCP tools, progressive disclosure | Any project with ≥3 public modules |
| api_toolkit | InboundLimiter, RateLimiter, Metrics, Cache, Provider DSL (see `api-toolkit.md`) | API services |
| ex_dna | AST-based duplication detector | Always |
| ex_ast | AST-based code search/replace | Always |
| ex_slop | Credo plugin — AI-generated-code antipatterns; rides `credo --strict` (see `ex-slop.md`) | Always |
| kogen_credo | Credo checks — vacuous/weak tests, stubs, discarded results; cherry-pick (see § "KogenCredo + Jump") | Always |
| jump_credo_checks | Credo checks — assertion-free tests, unsafe `binary_to_term`, LiveView; cherry-pick (see § "KogenCredo + Jump") | Always |
| reach | PDG/SDG — `reach.check --arch --smells` architecture + smell gate (see `reach.md`) | Always |
| usage_rules | Syncs dep-shipped `usage-rules.md` into versioned agent skills | When a dep the model knows poorly ships usage rules (ash*, oban, igniter, req_llm, own packages) |

### Version Pinning

Pinned versions below are starting points. Before adding a dep, check hex for current:
```bash
curl -s https://hex.pm/api/packages/<pkg> | jq -r .latest_stable_version
```
Hex `~>` operator (per `Version.match?/2`):
- `~> X.Y` allows everything up to (not including) the next major: `~> 2.0` = `>= 2.0.0 and < 3.0.0`; `~> 0.3` = `>= 0.3.0 and < 1.0.0`.
- `~> X.Y.Z` allows everything up to (not including) the next minor: `~> 2.0.0` = `>= 2.0.0 and < 2.1.0`; `~> 0.3.1` = `>= 0.3.1 and < 0.4.0`.

For 0.x packages, every minor bump can be breaking under hex semver — so prefer the three-segment form (`~> 0.3.1`) when you want to lock to a single 0.x minor and opt into bumps deliberately.

### mix.exs deps (libraries/non-Phoenix)

```elixir
defp deps do
  [
    {:ex_unit_json, "~> 0.6", only: [:dev, :test], runtime: false},
    {:dialyzer_json, "~> 0.2", only: [:dev, :test], runtime: false},
    {:styler, "~> 1.4", only: [:dev, :test], runtime: false},
    {:credo, "~> 1.7", only: [:dev, :test], runtime: false},
    {:dialyxir, "~> 1.4", only: [:dev, :test], runtime: false},
    {:ex_doc, "~> 0.40", only: :dev, runtime: false},
    {:doctor, "~> 0.23", only: [:dev, :test], runtime: false},
    {:tidewave, "~> 0.9.2", only: :dev},   # >= 0.9.2: CVE-2026-109823
    {:bandit, "~> 1.10", only: :dev},      # non-Phoenix only
    {:ex_dna, "~> 1.5", only: [:dev, :test], runtime: false},
    # reach 2.8.x still declares `ex_ast ~> 0.12.0` upstream. Override it rather than
    # pinning back to 0.12 — reach only uses APIs ex_ast 0.13 retains, verified against
    # `mix reach.check` (bourse, tapakly, zen_websocket; six more repos run the same pair).
    {:ex_ast, "~> 0.13.1", override: true, only: [:dev, :test], runtime: false},
    {:ex_slop, "~> 0.4", only: [:dev, :test], runtime: false},
    {:kogen_credo, "~> 0.2.0", only: [:dev, :test], runtime: false},   # needs credo >= 1.7.19
    {:jump_credo_checks, "~> 0.7.1", only: [:dev, :test], runtime: false},
    {:reach, "~> 2.8", only: [:dev, :test], runtime: false},
    {:descripex, "~> 1.0"},               # full dep — macros expand at compile time
    {:api_toolkit, "~> 0.1"}               # API services only
  ]
end
```

### Required: cli/0 for preferred_envs

Mix doesn't inherit `preferred_envs` from deps. Without this, `mix test.json`/`mix dialyzer.json` run in `:dev`:

```elixir
def cli do
  [preferred_envs: ["test.json": :test, "dialyzer.json": :dev]]
end
```

**Gotcha:** `preferred_envs` only fires for top-level Mix invocations. **Inside an alias step it's ignored** — the step inherits the parent alias's env (usually `:dev`). To run an alias step in `:test`, wrap with `cmd`: `"cmd MIX_ENV=test mix test.json ..."`. See § "Standard Aliases" below.

**Second gotcha — an exported `MIX_ENV` beats `preferred_envs` entirely.** `cli/0` only applies when `MIX_ENV` is *unset*. `MIX_ENV=dev mix precommit` (or a shell that exported it once) runs the whole gate in `:dev`; on a Phoenix app `ash.setup`/`ecto.setup` then targets the dev database and the failure surfaces as a **Postgres authentication error** — it reads like broken credentials, not a wrong env (observed on a dispatched run; only the reviewer traced it back). Say it before the first expensive step:

```elixir
@test_env_guard ~s(sh -c '[ -z "${MIX_ENV:-}" ] || [ "$MIX_ENV" = test ] || { echo "This gate runs in MIX_ENV=test via cli/0 preferred_envs, but an exported MIX_ENV=$MIX_ENV overrides that. Run: env -u MIX_ENV mix <task>" >&2; exit 1; }')
# first step of any alias declared `:test` in cli/0:
"cmd " <> @test_env_guard
```

Mix does not export `MIX_ENV` into `mix cmd` subprocesses, so the guard reads the ambient shell value, not Mix's resolved env. The `"cmd MIX_ENV=test mix test.json ..."` form in the aliases below is immune (it sets the env explicitly) — the guard matters for aliases that *rely* on `preferred_envs` (Phoenix `precommit: :test`, `ci: :test`).

### Formatter

Add `Styler` to `.formatter.exs` plugins: `plugins: [Styler]`.

**Styler sets your Elixir floor to 1.17.** It rewrites `DateTime.add/3` into `DateTime.shift/2` whenever the running Elixir is ≥ 1.17, so `mix format` writes 1.17-only calls regardless of what `elixir:` claims. Declare `elixir: "~> 1.17"` (or higher) — a lower floor is a build that only works by accident.

### usage_rules — Dep Context for Agents

Library authors ship `usage-rules.md` inside their Hex package; `usage_rules` builds them into skills versioned with `mix.lock`, so a dep bump updates the agent's guidance with it. Configure only packages the model knows poorly — not Phoenix/Ecto/stdlib. Working reference: `tapakly/mix.exs` (`usage_rules/0`).

```elixir
# deps
{:usage_rules, "~> 1.2", only: :dev, runtime: false}

# project/0
usage_rules: [
  skills: [
    location: ".claude/skills",
    build: [
      "ash-framework": [
        description: "Consult when creating or changing Ash resources, actions, policies, queries or code interfaces.",
        usage_rules: [:ash, ~r/^ash_/]
      ]
    ]
  ]
]
```

`mix usage_rules.sync` writes the skills; commit them. `usage_rules.sync --check` in `precommit` fails on drift after a dep bump. Repos also serving Codex: use `location: ".agents/skills"` and symlink into `.claude/skills` (tapakly pattern).

### Standard aliases — check scope comes from verification-policy.md

`~/.claude/includes/verification-policy.md` owns scheduling. This template keeps
full QA separate from the implementation/review command. Focused tests are chosen
for the changed behavior, not baked into a whole-suite dispatch alias.

| Alias | Contents | Role |
|---|---|---|
| `check.fast` / `check.dispatch` | Format check and compile with warnings as errors | Scoped code verification; add focused tests |
| `precommit` | Compatibility name for comprehensive checks below | Full QA, not an automatic commit/handoff trigger |
| `precommit.full` / `ci` | Full suite, coverage and project analyzers | Post-merge audit + QA |

```elixir
defp aliases do
  [
    "check.fast": ["format --check-formatted", "compile --warnings-as-errors"],
    "check.dispatch": ["check.fast"],
    precommit: [
      "check.fast",
      "credo --strict --ignore TagTODO,TagFIXME",
      "doctor --raise",
      "usage_rules.sync --check", # only when usage_rules is configured
      # preferred_envs is ignored for alias steps; 85 is this template's QA coverage floor.
      "cmd MIX_ENV=test mix test.json --quiet --cover --cover-threshold 85 --summary-only --exclude integration",
      "sobelow --skip --exit Low"
    ],
    "precommit.full": [
      "precommit",
      "ex_dna --max-clones 0",
      "dialyzer.json --quiet",
      "reach.check --arch --smells"
    ],
    ci: ["hex.audit", "precommit.full"]
  ]
end
```

Register `check.dispatch` as the scoped hint and `ci` as full QA where supported.
A registration does not prove that an automatic audit is configured or has run.
Relevant live/security verification remains required for the changed behavior.

**Flag rationale:**

- **`credo --strict --ignore TagTODO,TagFIXME`.** TODO/FIXME are tracked-debt visibility (`development-philosophy.md` § "TODO Comment Requirements"), not regressions. Standalone `mix credo` still surfaces them so an agent can SEE the debt; the gate doesn't fail on them so PRs aren't blocked by accumulated tags. ExSlop rides this step as a Credo plugin — no separate alias entry (see § "ExSlop" below).
- **`hex.audit`** (`ci` only, first step — Hex requires it before any task that may load the app). Reports retired packages **and** security advisories. A finding sets the exit code when Mix exits, so the later steps still run and `ci` ends red. Fix = bump. No fixed release and a per-id reachability argument → acknowledge that one id in `mix.exs` (`hex: [ignore_advisories: ["<id>"]]`), never a blanket ignore; `--check-unused-ignores` fails on entries that no longer match. Settled ids (cowlib/gun, assent): `elixir-security-adjudications.md` — cite, don't re-derive. tapakly gates through its own `.hex_audit_adjudications.json`. Not in `precommit`: a newly published advisory reds it without a code change.
- **`doctor --raise`.** Overrides `.doctor.exs` `raise: false` to gate CI without changing local behavior. Redundant if the repo already sets `raise: true`, but harmless. A `doctor` dep without a `doctor` alias step is a dead gate — the dep alone enforces nothing.
- **`test.json --cover --cover-threshold 85 --summary-only --exclude integration`.** 85% is the project default (cartouche's empirical floor; meaningful bump from 80%, leaves headroom under typical ~87% project coverage). Critical-path repos (signing, money, crypto, wire-format encoders) raise to `95`. `--exclude integration` because the credentials/network for live services are not present in a normal run; run the integration tag separately where they are. **The threshold must live in the alias, not only in `AGENTS.md` prose** — a coverage tier enforced by telling the agent about it is not enforced.
- **`ex_dna --max-clones 0`.** Zero-tolerance clone gate. Placed in `precommit.full` for the complete project comparison during audit + QA. Generated/vendor clones: configure ExDNA ignore paths, don't relax the threshold.
- **`sobelow --skip --exit Low`** (full QA; also use for a relevant security change). `--skip` makes sobelow honor inline `# sobelow_skip` annotations (without it they're ignored — see "Sobelow skip/config semantics" below). `--exit Low` fails on Low-confidence findings too: `Low` is the only threshold that catches `Traversal.FileModule` on an operator-supplied path, and every committed skip is Low or Medium, so nothing below Low exists to suppress. Phoenix / Plug / web-facing apps only — drop both steps on pure libraries.
- **`dialyzer.json --quiet`** (precommit.full). Agent-friendly JSON variant (agents prefer JSON over the human-readable default). For pipeline parsing: `dialyzer.json --quiet --output /tmp/dialyzer.json` then jq.
- **`reach.check --arch --smells`** (precommit.full only). Needs the full SDG — too slow for the inner loop or the dispatch gate. `--arch` validates against `.reach.exs`; `--smells` runs the cross-function smell surface (see `reach.md` for the Credo overlap). An empty `.reach.exs` (`[]`) is a valid no-policy — `--arch` passes vacuously until you populate layers/boundaries, so populate it as the architecture settles.

**Never put `format` (the rewriter) in a gate.** `format` mutates the tree; `format --check-formatted` checks it. A `ci` alias that runs `format` and then `format --check-formatted` can never fail on formatting — the check verifies what the previous step just wrote. Gates check; humans and hooks rewrite.

**Sobelow skip/config semantics** (run against 0.20.0 on 2026-12-29; flag behavior drifts across versions — re-check before relying):

- **`--skip` gates both suppression mechanisms.** Without it, inline `# sobelow_skip ["Check.Module"]` annotations and `.sobelow-skips` entries are ignored and every finding counts.
- **`.sobelow-skips` entries hash the line number.** A line shift above a skipped finding re-reds it. Annotations move with the function: prefer them for source findings, and use the file for findings with no function to annotate.
- **`--mark-skip-all`** merges, dedupes and sorts, but never prunes stale entries.
  - It writes only *displayed* findings, so `threshold` (flag or conf) limits what gets marked. Alone it also marks annotated findings; with `--skip` it leaves out what is already suppressed.
  - It needs a complete scan: an empty or partial scan writes nothing and exits 2. `--exit` still applies to that run, so `--exit Low` exits 1 for the findings it just marked.
  - Regenerate with `rm .sobelow-skips`, then `mix sobelow --skip --mark-skip-all --threshold low`. Review the diff, then confirm with the gate command `mix sobelow --skip --exit Low`.
- **`.sobelow-conf` auto-loads** (`--no-config` opts out); CLI flags win over it. Action keys such as `version:` are dropped with a notice. A path in `out:` aborts the scan: pass `--out` on the command line.
- **`--threshold` only filters the display; `--exit` counts every unsuppressed finding.** A conf with `threshold: "medium"` plus `--exit Low` can exit 1 with **no finding printed**. Red without output → rerun with `--threshold low`.
- **Exit codes:** 1 = finding at or above `--exit` (or an invalid option, e.g. an unknown name in `--ignore`/`--only`), 2 = empty or failed scan. A partial scan returns 2 only with `--strict` or `--mark-skip-all`.

**Upgrading to 0.20:** the default engine is new (`next`, offline), so the same flags can report more, fewer or differently graded findings. Compare old and new output per repo and triage the difference; never absorb it with `--mark-skip-all`. `--engine legacy` is the temporary fallback.

**Why four aliases, not one.** The commit hook enforces a fast inline gate (no tests, no dialyzer) so the inner loop stays cheap and deterministic. Each further tier adds exactly the checks its consumer can afford: the dispatch reviewer gets the clone + security gate without paying for a PLT; CI gets the graph and PLT invariants once per wave. Keeping them separate means the slow steps run where no inner-loop tax applies — never blocking every commit.

Why no `try/rescue` aggregator by default: an agent that wants "all failures in one pass" can override at the call site (`mix format --check-formatted; mix credo --strict --ignore TagTODO,TagFIXME; mix test.json ...` joined with `;` runs every step regardless of exit). The default alias stays fail-fast because the cheapest-fail-first ordering means the agent rarely needs the aggregate — fixing the first failure usually unblocks the rest.

### Tidewave (Non-Phoenix)

Three files must agree on PORT. Registry: `~/.claude/tidewave-ports.md`. MCP registration is **project-scope** only (`.mcp.json`) — never user-scope; local/user scope collides across projects.

1. `~/.claude/tidewave-ports.md` — registry row
2. `mix.exs` alias:
   ```elixir
   tidewave: ["run --no-halt -e 'Agent.start(fn -> Bandit.start_link(plug: Tidewave, port: PORT) end)'"]
   ```
3. `.mcp.json` (project root):
   ```json
   {"mcpServers":{"tidewave":{"type":"http","url":"http://localhost:PORT/tidewave/mcp"}}}
   ```

Run with `iex -S mix tidewave`. Restart Claude Code after creating/changing `.mcp.json`. Check scope with `claude mcp get tidewave`; remove user/local if present.

### Voyager — Runtime BEAM Inspector

Desktop app (Software Mansion; macOS/Linux, source-available, free up to 10 people), not a Hex dep: <https://voyager.swmansion.com>. Attaches to any node on **OTP 27+** with distribution enabled (name + cookie, or SSH for remote nodes) and shows supervision tree, processes, mailboxes, ETS and call traces. Its MCP server exposes the same data to agents read-only and rate-limited; tracing waits for the user's approval. Use Tidewave to evaluate code in the dev node, Voyager to inspect a running system. A cookie grants full control of the node, and process state can hold secrets: production only when the user authorized it.

### Tidewave Recompile Gotcha

Tidewave runs in the same BEAM as the IEx session. After editing source, the old bytecode stays loaded — call `recompile()` via `project_eval` (or `r(SomeModule)` for one module). For the full MCP tool list, see the `tidewave-guide` skill.

### Dialyzer PLT — `:apps_direct` to avoid OOM

Default `plt_add_deps: :app_tree` walks the full transitive dep tree. For libraries / non-Phoenix projects, tidewave + bandit (dev) drag in plug, finch, mint, gun, hpax, cowlib, thousand_island, websock, mime — none of which are in `lib/`'s call graph. PLT bloats to ~800 modules and on macOS routinely OOM-kills the build at the deps-dev step (verified: peak RSS ~8 GB before kill).

Per dialyxir docs, the canonical OOM mitigation is `plt_add_deps: :apps_direct` — load only **direct** runtime deps, no transitive recursion:

```elixir
defp dialyzer do
  [
    # OOM mitigation: skip transitive deps (default is :app_tree).
    # Tidewave/bandit's HTTP stack (plug, finch, mint, gun, cowlib, etc.)
    # is not in lib/ call graph and bloats PLT to ~800 modules.
    plt_add_deps: :apps_direct,
    plt_add_apps: [:mix],
    plt_local_path: "priv/plts",
    plt_core_path: "priv/plts",
    ignore_warnings: ".dialyzer_ignore.exs"
  ]
end
```

**Verified result** on a typical onchain-stack lib (onchain_evm): 794 → 236 modules in deps-dev PLT (~70% reduction), full PLT build in 18.6s vs OOM-killed at ~10min.

**PLT location: `priv/plts/` not `_build/dialyzer/`.** PLTs in `_build/` get nuked on `mix clean` / `rm -rf _build`. Every cleanup costs a 5-10min from-scratch rebuild. `priv/plts/` survives `_build` wipes. Add `/priv/plts/` to `.gitignore`. To migrate: `find _build/dialyzer priv/plts -name '*.plt' -delete 2>/dev/null` then `mix dialyzer --plt`.

**Trade-off ladder** (per dialyxir docs):

| Option | Aggressiveness | When |
|---|---|---|
| `plt_ignore_apps: [:foo]` | Least | A few specific deps cause warnings or PLT bloat |
| `plt_add_deps: :apps_direct` | **Moderate — recommended default** | Transitive HTTP/SDK trees cause memory issues |
| `plt_apps: [explicit list]` | Most | Surgical replace; you know exactly what to include |

`:apps_direct` plus `plt_add_apps:` for any specific extras (`:mix`, `:descripex`, etc.) covers the typical library case. For project-specific optional stacks the lib doesn't call (e.g. cartouche's `:google_api_cloud_kms, :goth, :tesla, :jose`), layer `plt_ignore_apps:` on top.

**Phoenix exception:** Phoenix apps use bandit/plug at runtime and depend on transitive deps (Ecto adapters, etc.). Default `:app_tree` is usually correct; only switch to `:apps_direct` if memory is a problem, and verify no real warnings get suppressed.

**Runtime-Req exception:** if your lib has `{:req, "~> X.Y"}` as a runtime dep (not just dev-via-tidewave), `:apps_direct` excludes Req's transitive HTTP stack (finch, mint). Usually fine — Req-call warnings get suppressed via `~r/Function Req\./` in `.dialyzer_ignore.exs`. If "function unknown" warnings about Finch/Mint surface, either add them via `plt_add_apps: [:finch, :mint, ...]` or extend the regex.

### ex_doc llms.txt

`mix docs` generates `doc/llms.txt` alongside HTML — Markdown optimized for LLMs. Published packages have it at `https://hexdocs.pm/<package>/llms.txt`. Use for loading library context.

### ExDNA — Duplication Detection

```bash
mix ex_dna                            # scan for duplicates (Type I — exact)
mix ex_dna --literal-mode abstract    # Type II — catch renamed variables
mix ex_dna --min-similarity 0.85      # Type III — near-miss (structural similarity)
mix ex_dna --min-mass 50              # only flag larger clones
mix ex_dna --max-clones 10            # CI budget — exit 1 only above threshold
mix ex_dna --format json              # machine-readable
mix ex_dna --format html              # self-contained browsable report
mix ex_dna --format sarif             # GitHub Code Scanning
mix ex_dna.explain 3                  # anti-unification breakdown of one clone
```

Config: `.ex_dna.exs` in project root. Suppress intentional dupes with `@no_clone true`. Credo integration: add `{ExDNA.Credo, []}` to `.credo.exs`. LSP server pushes diagnostics to Expert/ElixirLS.

### Credo — `UnsafeToAtom` on

`Credo.Check.Warning.UnsafeToAtom` ships **disabled**, and `mix credo.gen.config` writes it under `disabled:`. Move it to `enabled:` in `.credo.exs`: atoms are never garbage-collected, so `String.to_atom/1` on external input can exhaust the atom table. Fix findings with `String.to_existing_atom/1` or an explicit mapping.

```elixir
{Credo.Check.Warning.UnsafeToAtom, []}
```

### ExSlop — Credo Plugin for AI-Slop

Prepend to `.credo.exs`: `plugins: [{ExSlop, []}]`. Runs inside every `credo --strict` step — no alias entry of its own. Typical relaxations: `{ExSlop.Check.Readability.NarratorDoc, false}` on projects that keep narrative moduledocs by design. Full check list, categories, and `vibe_kit`'s auto-patcher: `ex-slop.md`.

### KogenCredo + Jump — Cherry-Picked Credo Checks

Check libraries, not plugins: nothing runs until listed. This set had 0 false positives in the `stalwart` pilot (466 files) and adds no extra transitive deps. Add to `checks: %{extra: [...]}`; if `.credo.exs` has an explicit `enabled:` list, add them there, because Credo then ignores `extra:`.

```elixir
{KogenCredo.Check.Warning.VacuousTest, []},
{KogenCredo.Check.Warning.WeakAssertion, []},          # default only_when_all_weak: true
{KogenCredo.Check.Warning.SkippedTest, []},
{KogenCredo.Check.Warning.SelfWrittenExpectation, []},
{KogenCredo.Check.Warning.StubBody, []},
{KogenCredo.Check.Warning.DiscardedResult, []},
# custom_assertion_functions: asserting helpers from ConnCase/DataCase; same-file helpers are detected
{Jump.CredoChecks.TestHasNoAssertions, [custom_assertion_functions: [:verify_response]]},
{Jump.CredoChecks.ConditionalAssertion, []},
{Jump.CredoChecks.AvoidFunctionLevelElse, []},
{Jump.CredoChecks.SafeBinaryToTerm, []}
```

**Do NOT enable:**

- `Jump.CredoChecks.VacuousTest` — false positives on local helpers and config tests.
- `Jump.CredoChecks.WeakAssertion` — flags every `is_binary` / `!= nil`, even next to strong assertions.
- `Jump.CredoChecks.AvoidModifyingStructBeforeChangeset` — matches by name; false positives on local `change/*` helpers.
- `KogenCredo.Check.Warning.FailOpenWith` — ~80% false positives on fail-closed auth and predicates.
- `KogenCredo.Check.Warning.BroadRescue` — overlaps with `ExSlop.Check.Warning.BlanketRescue`.

LiveView additions and Soundcheck: `phoenix-setup.md` § "Soundcheck & LiveView Credo Checks".

### Reach — Architecture Gate

`.reach.exs` at project root drives `reach.check --arch` (layers, forbidden deps/calls, boundaries, effects). Start with `[]` and populate as the architecture settles — an empty policy passes vacuously. Gate lives in `precommit.full` only (needs the full SDG). Full CLI (`reach.map` / `reach.inspect` / `reach.trace` / `reach.otp`), the smell catalogue, and the `.reach.exs` key reference: `reach.md`.

### ExAST — AST Search & Replace

```bash
mix ex_ast.search 'IO.inspect(_)'           # find debug leftovers
mix ex_ast.search 'IO.inspect(...)'         # ellipsis — any arity
mix ex_ast.replace 'dbg(expr)' 'expr'       # remove dbg, keep expression
mix ex_ast.replace --dry-run old new        # preview
mix ex_ast.diff lib/old.ex lib/new.ex       # syntax-aware diff
```

Patterns: `_` = wildcard, named vars (`expr`) capture and carry to replacement. `...` = zero-or-more (args, list items, block body). Structs/maps match partially. `_` in function-name position of `def`/`defp` patterns matches the function name even when arguments are present (e.g. `defp _(_), do: _` matches `defp helper(x), do: x + 1`). The `piped()` selector predicate distinguishes form inside the `~p`/`where` DSL — `where(piped())` matches only `|>` calls, `where(not piped())` matches only direct calls. `ExAST.search_many/3` and `ExAST.Patcher.find_many/3` run multiple named patterns in a single traversal, returning matches tagged with `:pattern`. See `development-commands.md` for the full surface (pipe awareness, `--inside`/`--not-inside`, multi-node, `~p` sigil, quoted patterns, AST/zipper input).

### Quality Gates

- Dialyzer: 0 warnings (mandatory)
- Credo: 0 issues in `--strict`
- Doctor: all public modules documented
- Tests: 85%+ coverage (95% for critical business logic) — gated in the alias, not in prose
- ExDNA: 0 clones (`--max-clones 0`)
- Reach: `reach.check --arch --smells` clean against `.reach.exs`
