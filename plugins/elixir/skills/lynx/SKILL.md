---
name: lynx
description: Lynx (josevalim/lynx) — Lean 4 formal verification for Elixir/Erlang pure logic and OTP GenServer state machines (`Lynx.Case`, `law`, `server_law`). Use when writing, debugging, or reviewing Lynx proofs, configuring Lean/Lake toolchains, handling Decimal/Float/Enumerable boundaries, or preventing Lean OOMs. Contains runtime-verified guardrails and proof patterns for Lynx 0.4 + Lean 4.36.0.
allowed-tools: Read, Bash, Grep, Glob
---

# Lynx — Lean 4 Formal Verification for Elixir/OTP

Write properties (`requires:` / `ensures:`) in Elixir/Erlang with `Lynx.Case`; Lynx translates your code (whole-program, including dependencies) to Lean 4 and verifies `~LEAN` proofs in Lean's kernel without `sorry` or untrusted axioms.

## Setup & Toolchain

- **Dependency (`mix.exs`):** `{:lynx, "~> 0.4", only: :lynx}` (requires Elixir 1.18+). **Never use `only: :test`:** Lynx 0.4's `compile` alias (`deps/lynx/mix.exs:21`) unconditionally invokes `lake build`, breaking clean `mix test` / `mix precommit` on machines or CI runners without Lean/`lake` before ExUnit exclusions apply. `mix deps.get` still locks `:lynx` across all envs.
- **Toolchain file (`lean-toolchain` at repo root):** match Lynx's bundled version (`leanprover/lean4:v4.36.0` for Lynx 0.4). On Linux `aarch64`, Lean 4.36.0 + Lake run via `mise exec lean@4.36.0 -- ...`.
- **Isolate `*_lynx_test.exs` in `MIX_ENV=lynx` (`mix.exs`):**
  - Set `preferred_envs: ["test.lynx": :lynx]` in `cli/0`, and have `test_lynx/1` default `LYNX_JOBS=2`, `LEAN_NUM_THREADS=2`, `--max-cases 1`, guard `Mix.env() == :lynx`, and set `System.put_env("MIX_ENV", "lynx")` when unset (`Mix.Tasks.Test` otherwise rejects non-`:test` envs).
  - Split both `test_load_filters` **and** `test_ignore_filters` by `Mix.env()` (`Mix.Tasks.Test` checks `test_load_filters` *before* `test_ignore_filters`): under `:lynx`, load only `*_lynx_test.exs` and ignore `~r{^test/support/}` + other `*_test.exs` (keeps `elixirc_paths(:lynx)` at `["lib"]` so `:test`-only deps are not pulled in and `--warnings-as-errors` stays clean); outside `:lynx`, exclude `*_lynx_test.exs` from `test_load_filters` and ignore `~r{_lynx_test\.exs$}` in `test_ignore_filters`.
  - Keep `ExUnit.configure(exclude: [:laws])` (or `:lynx`) in `test/test_helper.exs` as defense in depth so `MIX_ENV=lynx mix test` never runs Lean proofs unless opted in (`mix test.lynx` / `--only lynx`).

- **ExUnit timeout:** Default 60s kills non-trivial proofs (e.g. `Decimal`). Set `@moduletag timeout: 600_000` (or `900_000`) on heavy law modules.
- **Formatting:** Unless `:lynx` is listed in `import_deps` in `.formatter.exs`, `mix format` adds parens to `law(...)` and `cutoff(...)`. Always verify `mix format --check-formatted`.

## Mandatory OOM, Thread & Lock Guardrails

**Runtime-verified incident rule:** By default, Lynx launches `LYNX_JOBS × LEAN_NUM_THREADS` across every CPU core with no memory limit (`deps/lynx/lib/lynx/case.ex:40-48`). Parallel Lean/Lynx runs across workers or unbounded heartbeats (`maxHeartbeats: 0`) will OOM a 46 GiB machine.

1. **NEVER set `maxHeartbeats: 0`.** Always use a finite budget per group, e.g.:
   ```elixir
   laws "risk limit checks", options: [maxHeartbeats: 2_000_000, "linter.unusedSimpArgs": false] do
   ```
2. **Always serialize host-wide and cap memory, swap, and threads:**
   ```bash
   flock /tmp/lynx-lean.lock systemd-run --user --scope --quiet \
     -p MemoryMax=12G -p MemorySwapMax=0 -- \
     env LYNX_JOBS=2 LEAN_NUM_THREADS=2 mise exec lean@4.36.0 -- \
     mix test --only laws
   ```
   `-p MemorySwapMax=0` prevents swap thrashing before the cgroup limit kills a runaway proof.
3. **Never run multiple Lean/Lynx commands in parallel** (neither inside one worker nor across worktrees on the same host).

## Where Lynx Fits vs. Verified Boundaries

| Target | Fit | Notes |
|---|---|---|
| Pure safety/policy/accounting logic | Best | `HaltPolicy`, `ExecutionPolicy`, `RiskLimits`, `DeltaCalc` — zero `lib/` edits needed |
| Pure wire codecs / parsers | High | Totality, roundtrip, idempotence (avoid NIF crypto calls or cut them off) |
| OTP `GenServer` state machines | High (if decoupled) | `server_law` / `unbounded_server_law` require I/O (File, DB, Config, Registry, Clock, Venue) injected as pure callbacks/effects |
| External I/O (Ecto, sockets, ports, NIFs) | Not supported | Lynx translates BEAM code only; external effects stay in integration/ExUnit tests |

### Float Limitation (Lynx 0.4 — Verified in `deps/lynx/Lean`)

Floats are modeled bit-accurately as IEEE binary64 (`deps/lynx/Lean/Lynx/Term/FiniteFloat.lean:13-16`), **but `FiniteFloat.add` (`FiniteFloat.lean:101`) and `FiniteFloat.sub` (`FiniteFloat.lean:125`) are `@[no_expose]`** with no public rounding/finiteness lemmas (`Modules/Erlang/erlang/Guards.lean:237-264`; `abs/1` flips `negative := false` at `Guards.lean:748-751`).

- Unconditional or polymorphic laws (e.g. `replace?(quote, nil, threshold) == true`, `orders/2` structure) hold for arbitrary terms including floats.
- General algebraic float inequalities (e.g. `abs(a - b) > threshold`) cannot be proved in Lean in Lynx 0.4. Scope threshold proofs explicitly to integers (or `Decimal`), name the laws accurately, and document the boundary in `@moduledoc`.

### `Decimal 3.2.0` Pattern (Runtime-Verified)

- `Decimal` reads its context (default precision 34) from the **Process Dictionary** → laws calling `Decimal` lift to Lynx's `sequential` embedding; `Decimal.negate/1` goes through the dispatcher (call depth `>= 1`).
- Whole-program translation pulls unreachable `Decimal` branches: add `cutoff` declarations for unreachable helpers (e.g. `Decimal.parse/2`, `Decimal.pow10/1`) and `termination_suffix &Decimal.compare/2` with `partial_fixpoint`.
- **Prefer fractional `%Decimal{sign, coef, exp}` structs** (passing directly through `Decimal.new(%Decimal{})`) over integer-only proofs: same-exponent fractional structs (`-6000 <= exp <= 6000`, `|coef| < 10^18`) prove real fractional `negate`/`abs`/`compare` in ~70s uncached without `Decimal.parse/2` string loops or `pow10/1` alignment blowup.
- Explicitly document in `@moduledoc` what stays outside the Lean proof (e.g. `Decimal.parse/2` string parsing, mixed-exponent alignment, non-default Process Dictionary contexts).

### Concurrent & `server_law` Patterns (Lynx 0.4 — Runtime-Verified)

- **ETS & Clock boundaries (`ets.lean:17,46`):** Lynx 0.4 models `:set`, `:bag`, and `:duplicate_bag` ETS tables by reference (not `:named_table`) and does not model `:erlang.monotonic_time/1`. Extract a thin `@doc false` core function accepting the ETS table ref and a clock callback (keeping the public wrapper unchanged) rather than mocking the protocol.
- **Untimed timers & `reaches:` DFS trap (`Reduction.lean:120-149`):** `receive ... after n` (`n > 0`) may expire at any step. In Lynx 0.4, `Lynx.Concurrent.Kernel.witness` runs an unmemoized DFS in successor order, diving into `.timeout` branches and exhausting even 20M-visit budgets on small wait/wake protocols. Workaround: supply an untrusted `prelude/1` schedule that prefers non-`.timeout` steps to `Lynx.reachable_of_schedule` + `by lynx_concurrent_kernel` — Lean's kernel still verifies the trace (`Config.reaches`). Pair untimed `ensures:` laws (which must accept the exact timeout error) with a `reaches:` law proving the non-timeout path actually succeeds.
- **Independent `Lynx.Collector` ledger & negative controls:** For `server_law`, track an independent `Lynx.Collector` history that validates **both** grants and refusals (otherwise a server rejecting every request passes vacuously) and assert invariants against constant expectations (e.g. scaled limit equals initial limit, not mutable `state.limit`). Verify every law with temporary negative controls (forced refusal, mutated invariant, broken timeout) before accepting it.
- **Kernel reduction boundaries vs. `trust: :native`:** Lean's kernel cannot reduce three patterns in Lynx 0.4:
  1. `termination_suffix(..., ~LEAN"partial_fixpoint")` — elaborates via `noncomputable Lean.Order.fix` (e.g. `Integer.pow/2` → `Kernel.integer_pow/3`);
  2. Map enumeration (`Enum.filter`, `Map.new`, `:maps.fold`) — `Lynx.Term.mapEnumeration` is `opaque` to the kernel (`Lean/Lynx/Runner/Elab.lean:626-682`);
  3. Multi-caller concurrent state spaces whose `MemoHint` (`checkGuidedTerm`) + kernel reduction exceed host memory even at small depths, whereas compiled `trust: :native` (`checkMemo`) fits in `< 1 GiB`.
  Default to pure kernel proofs. Use `trust: :native` **only** with explicit operator opt-in, clear `@moduledoc` labeling explaining the exact boundary, and negative controls.

## Runtime-Verified Proof Pitfalls & Recipes

1. **Never chain `cases` across many `Lynx.Term` variables:** `cases a <;> cases b <;> cases c <;> cases d <;> cases e` creates ~10^5 subgoals and silently times out. Case-split one variable at a time:
   ```lean
   cases a <;> simp at requires
   rename_i a
   cases b <;> simp at requires
   rename_i b
   ```
2. **Pass `Canonical` hypotheses when calling an earlier law:** Every generated law theorem has an extra `canonical_<var> : Lynx.Term.Canonical var` hypothesis per parameter. Calling a prior law `«base_law/n»` in the same `laws` block requires supplying `‹_›` for each canonical argument.
3. **Share lemmas via `postlude/1` or a central reference law:** `Lynx.Case.prelude/1` and `postlude/1` (`lib/lynx/case.ex:1696-1772`) load shared `.lean` directories before/after translated modules (postludes can import translated modules and share lemmas across laws/groups). For inline-only tests without a postlude, put shared heavy proof work in one central equivalence/reference law in the `laws` block and derive readable domain laws from `«central_law/n»`.
4. **`>=` in `requires:` needs `Ordering.isGE_iff_ne_lt`:** Elixir `>=/2` translates to `(compare a b).isGE`. Without `Ordering.isGE_iff_ne_lt` in `simp`, `omega` fails with a misleading counterexample.
5. **Map key order is source-order sensitive:** Lynx models maps as association lists in source order (`%Decimal{sign: ..., coef: ..., exp: ...}` vs. `Decimal.new(int)` can emit different field orders). Match the exact generated key order in lemma statements.
6. **`if` inside Elixir helpers:** Translated `match` expressions do not reduce automatically under `simp`; prove a small equation lemma per helper using `by_cases`.
7. **`Enum.map` / `Enum.reduce` protocol cycles:** Using `Enum` in `ensures:` in Ecto/Phoenix dependency graphs can fail translation with cyclic module calls (`DBConnection.PrepareStream`). Use `cutoff_impls Enumerable, except: [List]` or small pattern-matching helper functions.
8. **Suppress noisy `unusedSimpArgs` warnings only when needed:** Pass `"linter.unusedSimpArgs": false` in `laws ..., options: [...]` if large multi-branch `simp` calls emit noisy warnings after proofs pass.
9. **Fast iteration & silent-timeout detection:**
   - Generate Lean + `.olean` files once with `LYNX_DEBUG=olean` (writes to `tmp/<TestModule>/<group>/`).
   - Iterate directly with `lean -j 2` under `flock` + `MemoryMax=8G` (`LEAN_PATH=$D:$PWD/deps/lynx/Lean/.lake/build/lib/lean`).
   - Keep scratch `.lean` files outside `tmp/` — every `mix test` recreates `tmp/<TestModule>/` and deletes custom files inside it.
   - Always delete `tmp/` before committing (Lynx also leaves `tmp/` behind after failed proofs).
   - `timeout ... lean ... | head` can exit silently on timeout: append `#print axioms <theorem>` in scratch runs to confirm completion and verify only standard axioms (`propext`, `Classical.choice`, `Quot.sound`).

## Review & Acceptance Checklist

- Zero `sorry`, zero `skip`, zero untrusted axioms, finite `maxHeartbeats` (never `0`). Zero `trust: :native` by default; if a Lynx 0.4 kernel boundary requires `trust: :native`, get explicit operator approval, label it clearly in `@moduledoc` and on each law, and verify with negative controls.
- `requires:` is non-vacuous (satisfiable by real domain inputs) and domain restrictions (e.g. same-exponent decimals, integer bounds) are stated honestly in `@moduledoc` and law names.
- Final verification run uncached (`LYNX_CACHE=0`) at least once on changed law groups under `flock` + `MemoryMax=12G` + `MemorySwapMax=0` + `LYNX_JOBS=2 LEAN_NUM_THREADS=2`.
- `:lynx` is absent from `Mix.Project.deps_paths()` in `:test`/`:dev`, and `MIX_ENV=test mix compile` + `mix test` pass without `lake` on `PATH` (verifying ordinary test/precommit runs stay Elixir-only).
- Client choice domains in `server_law` actually exercise every state-mutating branch (e.g., rescaling with non-empty open state), confirmed with a temporary negative mutation.
