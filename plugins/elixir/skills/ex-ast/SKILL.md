---
name: ex-ast
description: ex_ast — structural AST search, replace, and diff for Elixir source. Use when searching code by syntactic pattern, doing AST-aware find/replace or rewrites, diffing trees, or building code intelligence (index, symbols, comments). Mature. Covers the pattern language, Query DSL, Patcher/Rewriter/Diff API, the ~p sigil, and the CLI.
allowed-tools: Read, Bash, Grep, Glob
---

<!-- Auto-synced from ~/.claude/includes/ex-ast.md — do not edit manually -->

## ExAST — AST-Pattern Search, Replace, and Diff for Elixir

Structural code search, rewrite, and diff using plain Elixir syntax as patterns — no regex, no custom DSL. The backbone of `reach` smell checks, `ex_dna` clone indexing, and descripex's codemods.

**Min version: `{:ex_ast, "~> 0.16", only: [:dev, :test], runtime: false}`.** Requires `sourceror ~> 1.7` (transitive dep). Ships `jason ~> 1.4` for `--json` CLI output. Requires Elixir 1.18+.

**Three mix tasks:** `mix ex_ast.search`, `mix ex_ast.replace`, `mix ex_ast.diff` — operate on files and globs; `.exs` files are included in all scans (directory, glob, and explicit-path forms).

**Three API layers:** `ExAST` (file-level), `ExAST.Patcher` (source-string / AST / zipper), `ExAST.Rewriter` (plan-then-apply).

**Pattern language is valid Elixir** — no quoting or escaping beyond what Elixir itself needs. `~p"..."` sigil parses patterns at compile time for zero-overhead hot paths.

**Caveat:** Alias/import expansion is syntax-aware, not full macro-expanded. Bare imports (without `only:`) match conservatively by default — they no longer expand every local call of the imported name. Pass `expand_imports: true` (0.12.10+) or `--expand-imports` on the CLI to restore expansive bare-import matching (useful when you want `import Foo` to match all local calls). `import Foo, only: [bar: 1, bar: 2]` resolves all listed arities. Struct/map patterns match partially; replacement formatting uses `Macro.to_string/1` — run `mix format` or pass `format: true` after rewrites.

**Does NOT cover:** type analysis (→ Dialyzer), runtime call graphs (→ Reach), clone detection scoring (→ ExDNA).

**Portfolio fit:** `harness` and `descripex` already pull `ex_ast` as a dev dep; `reach` builds its `~p` smell-check DSL on top of it. Codemods in any of these repos (API migrations, deprecation sweeps) are safer via `ExAST.replace` than regex-over-source.

---

### Pattern Language

Patterns are valid Elixir strings. Variable names bind captures; `_` / `_name` are wildcards; `...` is ellipsis (zero or more nodes); `^name` pins to a literal variable name.

| Syntax | Meaning | Example |
|--------|---------|---------|
| `expr`, `result`, `x` | Capture — binds matched node | `{:ok, result}` |
| `_` or `_name` | Wildcard — matches anything, no capture | `Enum.map(_, _)` |
| `...` | Ellipsis — zero or more args / items / body stmts | `IO.inspect(...)` |
| `^name` | Pin — matches a literal variable named `name` | `{:reply, ^state, ^state}` |
| `name` / `fun` / `function` | Captures the function name in `def`/call heads | `def name(_, _) do ... end` |
| `_(...)` | Wildcard callee — any local call (0.13.0+) | `_(changeset)` |
| `_._(...)` | Wildcard callee — any remote call (0.13.0+) | `_._(user)` |
| `Mod._(...)` | Any function on a specific module (0.13.0+) | `Repo._(...)` |
| `_.fun(...)` | Specific function on any module (0.13.0+) | `_.section(...)` |
| `def name/N do ... end` | Def matched by arity (0.13.0+) | `def name/2 do ... end` |
| Everything else | Literal match | `{:error, :not_found}` |

**Repeated variable names require the same value** at every position:
```elixir
# Matches "{x, x}" but NOT "{x, y}"
ExAST.Patcher.find_all(source, "{a, a}")
```

**Pipes are normalized** — write either form, matches both:
```elixir
# Matches both direct and piped forms
ExAST.Patcher.find_all(source, "Enum.map(_, _)")
# Matches: Enum.map(users, f)  AND  users |> Enum.map(f)
```

**`Kernel.f(args)` and `f(args)` match each other (0.14.0+)** — unqualified calls and their `Kernel`-qualified form are equivalent in both directions:
```elixir
ExAST.Patcher.find_all(source, "Kernel.length(_)")
# also matches: length(list)
```

**String, heredoc, and quoted-atom patterns match by value (0.14.0+)** — escape sequences in the pattern string are matched by their decoded value:
```elixir
ExAST.Patcher.find_all(source, ~s|Logger.info("starting\n")|)
# matches the same string literal in source; \n in pattern = newline character
```

**Special `__MODULE__` / `__ENV__` / `__STACKTRACE__` / `__DIR__` / `__CALLER__` are always literal (0.14.0+)** — they match only themselves, never act as wildcards or captures.

**Structs and maps match partially** — only listed keys must be present:
```elixir
ExAST.Patcher.find_all(source, "%User{role: role}")
#=> matches %User{name: "Alice", age: 30, role: :admin}
#   captures: %{role: :admin}
```

**Rest patterns in maps and structs (0.13.0+)** — `...` inside `%{}` / `%Struct{}` explicitly captures the remaining key-value pairs:
```elixir
ExAST.Patcher.find_all(source, "%User{name: name, ...}")
#=> matches any %User{} that has a name field; rest keys are captured
ExAST.Patcher.find_all(source, "%{key: val, ...}")
#=> partial map match with explicit rest capture
```

**Ellipsis in lists and tuples (0.13.0+)** — leading, trailing, and middle positions:
```elixir
ExAST.Patcher.find_all(source, "[..., last]")       # ends with last
ExAST.Patcher.find_all(source, "[first, ...]")      # starts with first
ExAST.Patcher.find_all(source, "[head, ..., tail]") # middle ellipsis
ExAST.Patcher.find_all(source, "{x, ...}")          # tuple with leading x
```

**Multi-node patterns** match contiguous statements (separated by `;`):
```elixir
ExAST.Patcher.find_all(source, "a = Repo.get!(_, _); Repo.delete(a)")
```

**Alias/import expansion** — canonical remote-call patterns match aliased/imported call sites:
```elixir
# Matches `Form.for_update(...)` when `alias AshPhoenix.Form` is in scope
ExAST.Patcher.find_all(source, "AshPhoenix.Form.for_update(_, _)")

# Matches `from(...)` when `import Ecto.Query` is present (conservative by default)
ExAST.Patcher.find_all(source, "Ecto.Query.from(_, _)")

# Opt-in expansive matching — also matches every local `from(...)` call (0.12.10+)
ExAST.Patcher.find_all(source, "Ecto.Query.from(_, _)", expand_imports: true)

# Multi-arity only: imports resolve all listed arities
# `import Foo, only: [bar: 1, bar: 2]` — both bar/1 and bar/2 local calls matched
ExAST.Patcher.find_all(source, "Foo.bar(_, _)")
```

**Module attribute names** are capturable:
```elixir
ExAST.Patcher.find_all(source, "@name Application.get_env(_, _)")
#=> captures: %{name: :env}  for `@env Application.get_env(:app, :key)`
# Use @_ to wildcard the attribute name
```

**Wildcard callee patterns (0.13.0+):**
```elixir
ExAST.Patcher.find_all(source, "_(changeset)")    # any local call with one arg
ExAST.Patcher.find_all(source, "_._(user)")       # any remote call with one arg
ExAST.Patcher.find_all(source, "Repo._(user)")    # any Repo.*/1 call
ExAST.Patcher.find_all(source, "_.section(_)")    # any Module.section/1 call
```

**Name/arity definition patterns (0.13.0+):**
```elixir
ExAST.Patcher.find_all(source, "def name/2 do ... end")   # any 2-arity def
ExAST.Patcher.find_all(source, "defp _/_ do ... end")     # any private def
ExAST.Patcher.find_all(source, "def name/_ do ... end")   # any arity def named 'name'
```

**What you can match:**
```elixir
"IO.inspect(...)"                          # Any arity
"fun(changeset)"                           # Local call, captures name
"Repo.fun(changeset)"                      # Remote call, captures name
"Repo._(changeset)"                        # Any Repo call with one arg (0.13.0+)
"_(changeset)"                             # Any local call with one arg (0.13.0+)
"def name(_, _) do ... end"               # Def, captures function name
"def name/2 do ... end"                   # Def matched by arity (0.13.0+)
"case _ do _ -> _ end"                    # Control flow
"fn _ -> _ end"                           # Anonymous fn
"{:error, e} -> raise e"                  # Standalone clause
"use GenServer"                            # Directive
"@env Application.get_env(_, _)"          # Module attribute
"%{name: name}"                            # Map with partial keys
"%{name: name, ...}"                       # Map with explicit rest (0.13.0+)
"[first, ..., last]"                       # List with middle ellipsis (0.13.0+)
```

#### Pattern Recipes

```elixir
"Enum.take(_, -_)"                         # Negative literal arg (potential bug)
"{a, a}"                                   # Same value in two positions
"@_ Application.get_env(_, _)"            # Any compile-time config read
"Enum.filter(_, _) |> Enum.map(_)"        # Pipe chain (matches direct form too)
"Logger.info(\"starting\")"               # String literal in call
"def _ do ... end"                         # Any function definition
"def _/_ do ... end"                       # Any function definition, any arity (0.13.0+)
"Repo._(_, _)"                             # Any 2-arg Repo call (0.13.0+)
"[..., {:error, _}]"                       # List ending with an error tuple (0.13.0+)
```

---

### Core API — `ExAST.Patcher` (source / AST / zipper)

`ExAST.Patcher` is the lowest-level entry point. Accepts source strings, `Sourceror.Zipper`, or raw AST.

```elixir
# Find all matches — returns list of match maps
ExAST.Patcher.find_all(source, "IO.inspect(_)")
ExAST.Patcher.find_all(source, "IO.inspect(_)", inside: "test _ do _ end")
ExAST.Patcher.find_all(ast, quote(do: IO.inspect(_)))  # quoted pattern also accepted

# Limit matches (0.16.0+)
ExAST.Patcher.find_all(source, "IO.inspect(_)", limit: 1)   # stop after first match

# Match map fields:
#   :node     — matched AST node
#   :range    — Sourceror.Range.t() | nil; access as match.range.start[:line]
#   :captures — %{variable_name => AST_node}
#   :source   — matched source text (nil for AST/zipper input)

# find_all/3 keeps walking past each match — nested pipe stages are all reported.
# E.g. both `b()` and `c()` are found in `a |> b() |> c()` when both match.

# Replace all occurrences — returns patched source string
ExAST.Patcher.replace_all(source, "dbg(expr)", "expr")
# With zipper/Sourceror AST input: returns Sourceror AST (0.14.1+)
# Limit replacements (0.16.0+)
ExAST.Patcher.replace_all(source, "dbg(expr)", "expr", limit: 1)

# Run many patterns in one scan — efficient for analyzers
ExAST.Patcher.find_many(source,
  get_env: "@_ Application.get_env(_, _)",   # tagged :get_env
  dbg_call: "dbg(expr)"                       # tagged :dbg_call
)
# Returns matches with :pattern field added to each match map.
# Single-step selectors with single-node patterns are batched in one traversal (0.12.1 perf).
```

**Options for `find_all/3`:** `:inside` (ancestor filter), `:not_inside` (exclusion), `:expand_imports` (boolean, default false — set true to enable expansive bare-import matching, 0.12.10+), `:limit` (stop after N matches, 0.16.0+).

**Options for `replace_all/4`:** same as `find_all/3` plus `:limit` (replace only first N, 0.16.0+).

---

### File-Level API — `ExAST`

Operates on file paths and globs. Wraps `Patcher` with parallel file scanning. Includes `.exs` files in all scan forms.

```elixir
# Search — returns list of match maps with :file field added
ExAST.search("lib/**/*.ex", "IO.inspect(_)")
ExAST.search("lib/", "Repo.get!(_, _)", inside: "defp _ do _ end")
ExAST.search("lib/", query)                # also accepts ExAST.Query selectors

# Options: :limit (stop after N), :allow_broad (allow _ catch-all), :concurrency,
#          :inside, :not_inside, :expand_imports (0.12.10+)

# Multi-pattern search — one pass over files
ExAST.search_many("lib/", get_env: "@_ Application.get_env(_, _)", dbg: "dbg(_)")

# Replace — returns [{file, count}] for modified files
ExAST.replace("lib/**/*.ex", "dbg(expr)", "expr")
ExAST.replace("lib/", "IO.inspect(expr, _)", "Logger.debug(inspect(expr))",
  dry_run: true,      # preview without writing
  format: true,       # run formatter on modified files
  not_inside: "test _ do _ end"
)

# Replacement ellipsis preserves matched content (0.15.0+)
# Pattern `...` in the replacement re-emits what `...` captured from the pattern:
ExAST.replace("lib/", "Logger.debug(msg, ...)", "Logger.warning(msg, ...)")
# "..." in the replacement keeps the original extra args / metadata keywords

# Diff — structural diff between two source strings or files
result = ExAST.diff(old_source, new_source)
result = ExAST.diff_files("lib/old.ex", "lib/new.ex")
result = ExAST.diff(old_source, new_source, include_moves: false)

result.edits  #=> [%ExAST.Diff.Edit{op: :update, kind: :function, summary: "...", ...}]
ExAST.apply_diff(result)  #=> patched source string
```

---

### Rewrite Plans — `ExAST.Rewriter`

Plan-then-apply: preview changes, detect conflicts, then write.

```elixir
# Build a plan (no files written)
plan = ExAST.rewrite_plan(source, "dbg(expr)", "expr")
# %ExAST.Rewriter.Plan{replacements: [...], conflicts: [...]}

# Inspect before committing
plan.replacements
#=> [%ExAST.Rewriter.Replacement{range:, original:, replacement:, captures:}]
plan.conflicts  #=> overlapping ranges, if any

# Apply plan to produce patched source string
ExAST.Rewriter.apply(source, plan)
ExAST.Rewriter.apply(source, plan, on_conflict: :skip)   # :raise | :skip | :keep
```

---

### Query DSL — `ExAST.Query`

Add relationship filters on top of pattern matches.

```elixir
import ExAST.Query

# Find functions that have a Repo.transaction but no debug output
query =
  from("def _ do ... end")
  |> where(contains("Repo.transaction(_)"))
  |> where(not contains("IO.inspect(...)"))

ExAST.search("lib/", query)

# Alternative patterns — match either shape
from(["def _ do ... end", "defp _ do ... end"])

# Capture guards — filter on captured values with ^pin
query =
  from("def handle(event, _) do ... end")
  |> where(^event == :click or ^event == :keydown)

# Structural type check on a capture
query =
  from("Enum.filter(expr, _)")
  |> where(match?({{:., _, [{:__aliases__, _, [:Enum]}, :map]}, _, _}, ^expr))

# Any Elixir expression works inside where — match?/2, is_atom/1, comparisons
```

#### Relationship Predicates

| Predicate | Meaning |
|-----------|---------|
| `contains(pat)` | Has a descendant matching pat |
| `has_child(pat)` | Has a direct child matching pat |
| `inside(pat)` | Is inside an ancestor matching pat |
| `parent(pat)` | Has a direct parent matching pat |
| `follows(pat)` | Previous sibling matches pat |
| `precedes(pat)` | Following sibling matches pat |
| `immediately_follows(pat)` | Immediately after a sibling matching pat |
| `immediately_precedes(pat)` | Immediately before a sibling matching pat |
| `first()` | First sibling in parent |
| `last()` | Last sibling in parent |
| `nth(n)` | nth sibling (1-based) |
| `any([...])` | Any predicate in list matches |
| `all([...])` | All predicates in list match |
| `piped()` | Node is a pipe expression `\|>` (use `not piped()` for direct-call-only) |
| `comment_before(text)` | Comment immediately before contains text |
| `comment_after(text)` | Comment immediately after contains text |
| `comment_inside(text)` | Comment inside range contains text |
| `comment_inline(text)` | Inline comment on start line contains text |

Combine with `not`, `and`, `or`. Navigation: `find/2` (descendants), `find_child/2` (direct children).

---

### Diff

Syntax-aware structural comparison — understands Elixir structure; moves are detected, rename/reorder reported separately. Same-body function renames are treated as `:update` rather than delete+insert.

```elixir
result = ExAST.diff_files("lib/old.ex", "lib/new.ex")
result.edits
# [%ExAST.Diff.Edit{op: :update, kind: :function, summary: "updated def first/0", ...}]
```

| `kind` | What changed |
|--------|-------------|
| `:function` | Body or guard |
| `:call` / `:remote_call` | Call site |
| `:map` / `:struct` | Literal shape |
| `:keyword` | Keyword list |
| `:assignment` | Assignment |
| `:module` | Module-level |

Operations: `:insert`, `:delete`, `:update`, `:move`.

Limitations: macros not expanded; moves only detected within the same module body.

---

### Compile-Time Patterns — `~p` Sigil

```elixir
import ExAST.Sigil

# Parses at compile time — no runtime parsing overhead
ExAST.Patcher.find_all(source, ~p"IO.inspect(expr, ...)")
```

Use `~p` in hot paths (Reach smell checks iterate across project files). Reach's own `~p`-backed DSL (`use Reach.Smell.PatternCheck`, `smell ~p[...]`) is built on this.

---

### Code Intelligence APIs

Advisory metadata for external indexes — use to find candidates, then verify with `find_all/3`.

```elixir
# Index plan — what terms to query in an external index
import ExAST.Query

plan =
  from("def _ do ... end")
  |> where(contains("Repo.transaction(_)"))
  |> ExAST.Index.plan()

plan.required_terms   #=> MapSet.new(["call.remote:Repo.transaction/1", ...])
plan.negative_terms   #=> MapSet.new([...])
plan.requires_source? #=> bool — whether source text is needed (not AST alone)
plan.requires_comments? #=> bool — whether comment metadata is needed

# Symbol extraction
ExAST.Symbols.definitions(source)
#=> [%ExAST.Symbol.Definition{kind: :def, qualified_name: "Example.run/1", ...}]

ExAST.Symbols.references(source)
#=> [%ExAST.Symbol.Reference{kind: :remote_call, qualified_name: "Repo.transaction/1", mfa: {Repo, :transaction, 1}}]

ExAST.Symbols.qualified_name({Enum, :map, 2})   #=> "Enum.map/2"
ExAST.Symbols.matches?(ref, "Enum.map/2")        #=> true
ExAST.Symbols.matches?(ref, {Enum, :map, 2})     #=> true

# Terms (lower-level stable index strings)
ExAST.Index.Terms.from_source("Repo.transaction(fn -> :ok end)")
ExAST.Index.Terms.from_ast(ast)
ExAST.Index.Terms.from_pattern("def run(arg) do ... end")

# Comment extraction
ExAST.Comments.extract(source)
#=> [%ExAST.Comment{text: "# TODO", line: 12, column: 3}]
ExAST.Comments.associated(source, range, :before)
# :before | :after | :inside | :inline | :comment (aggregate)
```

---

### CLI Reference

```bash
# Search
mix ex_ast.search 'IO.inspect(_)' lib/
mix ex_ast.search 'Repo.get!(_, _)' lib/ --inside 'defp _ do _ end'
mix ex_ast.search 'IO.inspect(_)' lib/ --not-inside 'test _ do _ end'
mix ex_ast.search 'def _ do ... end' lib/ --count
mix ex_ast.search 'def _ do ... end' lib/ --limit 20
mix ex_ast.search 'def _ do ... end' lib/ --count-by-file   # count per file (0.13.0+)
mix ex_ast.search 'def _ do ... end' --comment-inside '/TODO|FIXME/' lib/
mix ex_ast.search 'IO.inspect(_)' lib/ --format json

# Print named captures only (0.14.0+)
mix ex_ast.search 'def name(_, _) do ... end' lib/ --print name

# Context lines around each match (0.14.0+)
mix ex_ast.search 'IO.inspect(_)' lib/ -C 2    # 2 lines before and after
mix ex_ast.search 'IO.inspect(_)' lib/ -A 3    # 3 lines after
mix ex_ast.search 'IO.inspect(_)' lib/ -B 1    # 1 line before

# Multi-pattern search in one traversal (0.13.0+): -e / --pattern is repeatable
mix ex_ast.search -e 'IO.inspect(_)' -e 'dbg(_)' lib/
mix ex_ast.search --pattern 'IO.inspect(_)' --pattern 'dbg(_)' lib/ --format json

# Expand bare imports when matching (0.12.10+)
mix ex_ast.search 'Ecto.Query.from(_, _)' lib/ --expand-imports

# Replace
mix ex_ast.replace 'dbg(expr)' 'expr' lib/
mix ex_ast.replace 'use Mix.Config' 'import Config' config/ --dry-run
mix ex_ast.replace 'IO.inspect(expr)' 'expr' lib/ --not-inside 'test _ do _ end'
mix ex_ast.replace 'dbg(expr)' 'expr' lib/ --format-output    # runs mix format on changed files
mix ex_ast.replace 'dbg(expr)' 'expr' lib/ --dry-run --json

# Replacement ellipsis re-emits matched content (0.15.0+)
mix ex_ast.replace 'Logger.debug(msg, ...)' 'Logger.warning(msg, ...)' lib/

# Diff
mix ex_ast.diff lib/old.ex lib/new.ex
mix ex_ast.diff lib/old.ex lib/new.ex --summary
mix ex_ast.diff lib/old.ex lib/new.ex --json
mix ex_ast.diff lib/old.ex lib/new.ex --no-moves
```

All `search` relationship flags (`--inside`, `--not-inside`, `--contains`, `--not-contains`, `--parent`, `--follows`, etc.) are also available on `replace`. Comment value flags accept `/.../` regex syntax.

---

### Common Issues

| Problem | Cause | Fix |
|---------|-------|-----|
| Pattern finds nothing despite visible match | Pipes not normalized in your head — pattern needs direct form | Write direct-call form; ex_ast normalizes pipes automatically |
| Replacement output is unformatted | `Macro.to_string/1` doesn't preserve style | Pass `format: true` to `replace/4` or run `mix format` after |
| "broad search" error on `from("_")` | Catch-all pattern refused project-wide | Pass `:limit` or `allow_broad: true` |
| Repeated variable doesn't constrain | Typo — variable names must be identical | Use the exact same atom key at both positions |
| Alias match fails | Alias not in scope at pattern parse time | ExAST IS alias-aware — verify the alias is explicit in the file (not just in the test source) |
| Bare import matches too many calls | `expand_imports: true` re-enables old expansive behavior | Default is conservative; opt in explicitly with `expand_imports: true` or `--expand-imports` |
| Bare import matches too FEW calls | Old behavior (pre-0.12.5) before conservative change, or you need `expand_imports: true` | Pass `expand_imports: true` for full bare-import expansion |
| Multi-arity import only matches one arity | Old behavior (pre-0.12.5) for `import Foo, only: [bar: 1, bar: 2]` | Update to `~> 0.16`; all listed arities resolve |
| Nested pipe stages not all reported | Old behavior (pre-0.12.2): `find_all/3` stopped walking after first match | Update to `~> 0.16`; walking continues past each match |
| `__MODULE__` in pattern matches unexpected nodes | Pre-0.14.0: special vars acted as wildcards | Update to `~> 0.16`; `__MODULE__` / `__ENV__` / `__DIR__` etc. match only themselves |
| `Kernel.length(_)` doesn't match `length(_)` | Pre-0.14.0: Kernel-qualified and unqualified forms not unified | Update to `~> 0.16`; they match bidirectionally |
| String escape in pattern doesn't match source | Pre-0.14.0: pattern matched literally rather than by decoded value | Update to `~> 0.16`; `\n` in a pattern string matches a newline in source |
| Dynamic import option crashes matching | Pre-0.13.2: `import Mod, unquote(opts)` raised | Update to `~> 0.16`; dynamic import options are ignored, not crashed |
| Want to replace only the first match | No per-call limit before 0.16.0 | Pass `limit: 1` to `Patcher.replace_all/4` or `Patcher.find_all/3` (0.16.0+) |
| Ellipsis in replacement emits nothing | Pre-0.15.0: `...` in replacement was ignored | Update to `~> 0.16`; replacement `...` re-emits what the pattern `...` captured |
| Multi-node pattern misses | Statements are not contiguous | Semi-colon syntax only matches adjacent statements in the same block |
| `~p` sigil compile error | Pattern string not a literal | `~p` only works with compile-time string literals |
| `.exs` files not searched | Pre-0.12.2 behavior | Update to `~> 0.16`; `.exs` files included in all scan forms |
| External index returns wrong candidates for pipe patterns | Pre-0.12.8 index term extraction missed pipe-equivalent arities | Update to `~> 0.16`; piped-call candidate retrieval is correct |

---

### DO NOT

1. Invent function names — every name above was verified from source/docs. Modules are `ExAST`, `ExAST.Patcher`, `ExAST.Rewriter`, `ExAST.Query`, `ExAST.Selector`, `ExAST.Index`, `ExAST.Symbols`, `ExAST.Comments`, `ExAST.Sigil`.
2. Rely on index terms as match results — `ExAST.Index.plan/1` output is advisory; always verify candidates with `find_all/3`.
3. Skip `mix format` (or `format: true`) after `replace` — `Macro.to_string/1` drops custom formatting.
4. Use `replace` without `--dry-run` first on unfamiliar patterns — always preview.
5. Pass `allow_broad: true` in production tooling — broad searches over entire project trees are slow; use `contains` predicates to narrow.
6. Expect macro-expanded matches — ExAST works on the source AST; `use GenServer` generated callbacks are invisible (use Reach's BEAM frontend for those).
7. Use `__MODULE__` / `__ENV__` / `__DIR__` / `__CALLER__` / `__STACKTRACE__` as wildcards — since 0.14.0 they only match themselves.

---

### Dependencies

```elixir
# mix.exs — dev/test only
{:ex_ast, "~> 0.16", only: [:dev, :test], runtime: false}
# Transitive: sourceror ~> 1.7, jason ~> 1.4
# Requires Elixir 1.18+
```

Required by Reach (`ex_ast ~> 0.12.0` in Reach's own dep spec — update if consuming 0.14+ features). No runtime component — safe as `:runtime: false` in all use cases.
