---
name: oxc
description: "OXC Elixir bindings for parsing, transforming, bundling, and minifying JavaScript/TypeScript via Rust NIFs. ALWAYS use this skill when working with JS/TS source analysis, ESTree AST navigation, class hierarchy extraction, code generation from AST, TypeScript-to-JavaScript transformation, or any static analysis of JavaScript/TypeScript files. Covers parse, transform, bundle, minify, imports, walk/postwalk/collect traversal, patch_string, and the recursive value-extraction pattern. Use this even if you think you know OXC — it contains runtime-verified corrections to common misconceptions."
allowed-tools: Read, Bash, Grep, Glob
---

<!-- Auto-synced from ~/.claude/includes/oxc.md — do not edit manually -->

## OXC: Parse, Transform, and Bundle JS/TS on the BEAM

Rust NIF bindings for the [OXC](https://oxc.rs) toolchain. Parses, transforms, minifies, and bundles JS/TS on the BEAM — no Node.js.

**Min version: `{:oxc, "~> 0.19"}` (accurate through 0.19.0).** The atom-keyed AST contract: `:type`/`:kind` values are snake_case atoms (`:import_declaration`, not `"ImportDeclaration"`); error tuples are `{:error, [OXC.Diagnostic.t()]}` where each diagnostic is a `Code.diagnostic`-compatible map with `file`, `severity`, `message`, 1-based `position`, `span`, and optional `rule`/`labels`/`fixes`/`suggestions` fields; bang functions raise `OXC.Error` (message format: `file:line:column: message`). Source-taking APIs accept `iodata()` across parse / transform / minify / collect_imports / lint / format / patch_string / virtual bundle inputs. Surface includes `OXC.codegen/1,!`, `OXC.bind/2`/`splice/3` (placeholder templating), `OXC.transform_many/2` (parallel via rayon), `OXC.isolated_declarations/3,!` (emit `.d.ts` without type checker, new in 0.19.0), `OXC.Format` (oxfmt as a separate Rust NIF — Prettier-compatible, ~30× faster, ships `:sort_imports` and `:sort_tailwindcss` plugins), `OXC.Lint` (oxlint's 650+ rules, custom Elixir rules via `OXC.Lint.Rule`, and `tsgolint`-backed type-aware mode with `:env`/`:globals` support; `:plugins` and `:env` take **string names** as of 0.18.0), `OXC.Diagnostic` (new in 0.18.0 — all errors and findings use `Code.diagnostic`-compatible maps; `OXC.Lint.TypeAware.Diagnostic` removed), `OXC.Lint.type_aware_rules/1` (new in 0.18.1), the full Rolldown (1.1+) bundle option surface (`:external`, `:exports`, `:preserve_entry_signatures`, `:conditions`, `:main_fields`, `:modules`, `:module_types`, `:cwd`), and `OXC.Bundle` (composable pipeline for multi-entry builds returning all chunks and assets via `OXC.Bundle.Result`). `OXC.bundle/2` accepts either a filesystem entry path (string) or a virtual `[{filename, source}]` project (single-entry convenience). `OXC.select/3` extracts lightweight parser events (8 selector atoms — `:import_sources`, `:asset_urls`, `:workers`, `:glob_imports`, `:require_calls`, and more) without allocating a full AST. `parse/3` with `:native` returns an opaque `OXC.NativeProgram.t()` for pipelines that only need `parse → splice → codegen` without intermediate Elixir-side AST inspection (added 0.17.7). The low-level `OXC.Native` NIF surface is public (rarely needed — use the `OXC` wrapper).

**Does NOT cover:** runtime JS execution (→ QuickBEAM), installing npm packages (→ `mix npm.install`), frontend build + HMR (→ Volt).

### Parsing

```elixir
# Parse JS or TS to ESTree AST (maps with atom keys AND atom :type/:kind values)
# File extension determines language: .ts, .tsx, .js, .jsx
{:ok, ast} = OXC.parse(source, "file.ts")
ast.type  # => :program

{:error, [%{message: msg} | _]} = OXC.parse(bad_source, "file.ts")

# Raising variant — raises OXC.Error
ast = OXC.parse!(source, "file.ts")

# Fast syntax validation (no AST allocation)
true = OXC.valid?(source, "file.ts")
```

AST uses **atom keys** AND **atom values** for `:type`/`:kind` (`:import_declaration`, `:variable_declaration`, …).

### Parse → Native (0.17.7+)

Pass `:native` as the third argument to skip ESTree serialization — returns an opaque `OXC.NativeProgram.t()` that can be piped directly into `splice/3` and `codegen/1`. Use this when you need **only** the `parse → splice → codegen` pipeline and never inspect the AST in Elixir, since it avoids the serialization overhead.

```elixir
# No intermediate AST maps — stays in Rust across the pipeline
{:ok, native} = OXC.parse(source, "file.ts", :native)
# or the bang variant
native = OXC.parse!(source, "file.ts", :native)

# splice/3 and codegen/1 accept native programs directly
{:ok, js} =
  OXC.parse!(template, "t.js", :native)
  |> OXC.splice(:body, ["const x = 1;", "return x;"])
  |> OXC.codegen()
```

**When NOT to use:** if you need to pattern-match on AST nodes or call `walk/2`, `postwalk/2`, `collect/2`, or `bind/2` — those require Elixir-side maps; use `parse/2` instead.

### Transform (TS → JS)

```elixir
# Strip type annotations AND interfaces, transform JSX
{:ok, js} = OXC.transform(source, "file.ts")
# "const x: number = 1; interface Foo { bar: string }" → "const x = 1;\n"

# Options
{:ok, js} = OXC.transform(source, "file.tsx",
  jsx: :automatic,           # :automatic | :classic
  jsx_factory: "h",          # custom JSX factory (classic mode)
  jsx_fragment: "Fragment",  # custom fragment
  import_source: "preact",   # JSX import source (automatic mode)
  target: "es2020",          # target ES version
  sourcemap: true            # generate source map
)
```

### Isolated Declarations — `.d.ts` Without a Type Checker (0.19.0+)

`OXC.isolated_declarations/3` emits TypeScript type declarations (`.d.ts`) from a source file in a single pass — no `tsc` or type-checker invocation. Implements the TypeScript `--isolatedDeclarations` semantics: exported declarations that lack explicit types cause TS9007-family errors rather than being silently inferred.

```elixir
source = """
export const answer: number = 42;
export function greet(name: string): string { return `Hello, ${name}`; }
"""

{:ok, dts} = OXC.isolated_declarations(source, "lib.ts")
# => "export declare const answer: number;\nexport declare function greet(name: string): string;\n"

# Options
{:ok, dts} = OXC.isolated_declarations(source, "lib.ts",
  strip_internal: true,  # omit declarations with @internal JSDoc tag
  sourcemap: true        # returns %{code: dts, sourcemap: ...} instead of string
)

# Bang variant — raises OXC.Error on parse/declaration errors
dts = OXC.isolated_declarations!(source, "lib.ts")
```

**Options:**

| Option | Default | Description |
|---|---|---|
| `:strip_internal` | `false` | Omit declarations tagged `@internal` in JSDoc |
| `:sourcemap` | `false` | Return `%{code: dts, sourcemap: map}` instead of a plain string |

**Key constraint:** exported values whose types must be inferred (no explicit annotation) fail with TS9007-family errors. Annotate all public API before calling this.

### Codegen

`OXC.codegen/1` emits JavaScript source from an ESTree AST or a native program (`OXC.NativeProgram.t()`). Handles precedence, indentation, semicolon insertion. **Roundtripping TS through codegen emits JS** — TypeScript type annotations, interfaces, and `as`/satisfies expressions are stripped.

```elixir
{:ok, ast} = OXC.parse("const x: number = 40 + 2;", "f.ts")
{:ok, "const x = 40 + 2;\n"} = OXC.codegen(ast)   # TS type annotation gone

js = OXC.codegen!(ast)                             # bang variant
```

Works on hand-built ASTs too — manually construct a `:program` with `.body` and codegen will emit it, as long as each node has its required ESTree fields.

### Bind & Splice — Placeholder Templating

AST-level string templating. `$placeholder` identifiers in the source are replaced with Elixir values, structurally (not by string substitution), so you can't build syntactically invalid output.

```elixir
{:ok, ast} = OXC.parse("const x = $v;", "t.js")

# Bindings is a keyword list, NOT a map
OXC.bind(ast, v: {:literal, 42})    |> OXC.codegen!()  # => "const x = 42;\n"
OXC.bind(ast, v: "userId")          |> OXC.codegen!()  # => "const x = userId;\n"   (identifier rename)
OXC.bind(ast, v: {:expr, "40 + 2"}) |> OXC.codegen!()  # => "const x = 40 + 2;\n"   (parsed sub-AST)
OXC.bind(ast, v: other_ast_node)    |> OXC.codegen!()  # raw AST node (must have :type)
```

Binding value forms:
- **string** — replaced as identifier name (rename)
- **`{:literal, v}`** — replaced with a literal node. Maps/lists recursively become JS object/array literals.
- **`{:expr, "code"}`** — parsed as a JS expression, inserted as a sub-AST
- **raw AST node** (map with `:type`) — spliced directly

`splice/3` replaces `$name` *statements*, shorthand object *properties*, or array *elements* with one or more nodes (strings auto-parse as JS):

```elixir
{:ok, ast} = OXC.parse("function f() { $body }", "t.js")
OXC.splice(ast, :body, ["const x = 1;", "return x;"]) |> OXC.codegen!()
# => "function f() {\n\tconst x = 1;\n\treturn x;\n}\n"
```

`bind` = substitute at expression positions. `splice` = substitute at statement/list positions.

### Minify

```elixir
{:ok, minified} = OXC.minify(source, "file.js")                     # DCE, constant folding, whitespace
{:ok, minified} = OXC.minify(source, "file.js", mangle: false)      # keep original names
minified = OXC.minify!(source, "file.js")                           # bang — raises OXC.Error
```

### Format

`OXC.Format` wraps oxfmt (the OXC formatter, separate Rust NIF `oxc_fmt_nif`). Prettier-compatible output, ~30× faster.

```elixir
{:ok, "const x = 1 + 2;\nfunction foo(a, b) {\n  return a + b;\n}\n"} =
  OXC.Format.run("const   x=1 +2 ; function  foo(   a,b) {return a+b ;}", "t.js")

formatted = OXC.Format.run!(source, "t.ts")   # bang variant — raises OXC.Error
```

**Prettier-ish options:** `:print_width` (default 80), `:tab_width` (2), `:use_tabs` (false), `:semi` (true), `:single_quote` (false), `:jsx_single_quote` (false), `:trailing_comma` (`:all`), `:bracket_spacing` (true), `:bracket_same_line` (false), `:arrow_parens` (`:always`), `:end_of_line` (`:lf`), `:quote_props` (`:as_needed`), `:single_attribute_per_line` (false), `:object_wrap` (`:preserve` | `:collapse`), `:experimental_operator_position` (`:start` | `:end`), `:experimental_ternaries` (false), `:embedded_language_formatting` (`:auto` | `:off`).

**`:sort_imports`** — `true` for defaults, or a map of sub-options. Groups, orders, and dedupes import declarations:

```elixir
OXC.Format.run!(source, "t.ts",
  sort_imports: %{
    ignore_case: true,        # case-insensitive sorting (default)
    sort_side_effects: false, # leave `import "x"` alone (default)
    order: :asc,              # :asc | :desc
    newlines_between: true,   # blank lines between groups
    partition_by_newline: false,
    partition_by_comment: false,
    internal_pattern: ["~/", "@/"]  # prefixes treated as internal imports
  })
```

**`:sort_tailwindcss`** — `true` for defaults, or a map. Sorts class names to Tailwind's recommended order:

```elixir
OXC.Format.run!(source, "App.tsx",
  sort_tailwindcss: %{
    config: "tailwind.config.js",  # v3 config path
    stylesheet: "app.css",         # v4 stylesheet path
    functions: ["clsx", "cn"],     # function names containing classes
    attributes: ["className"],     # extra attrs to sort
    preserve_whitespace: false,
    preserve_duplicates: false
  })
```

`oxc_fmt_nif` ships precompiled for aarch64/x86_64 glibc + darwin — **no musl builds**, so on Alpine you'll compile from source (Rust toolchain required).

### Transform Many

Parallel transform via a Rust (rayon) thread pool — significantly faster than `Task.async_stream` for many files since work is distributed across OS threads without BEAM scheduling overhead.

```elixir
# Footgun: {source, filename} — OPPOSITE order from OXC.bundle/2 ({filename, source})
results = OXC.transform_many([
  {"const a: number = 1;", "a.ts"},
  {"const b: string = 'x';", "b.ts"}
])
# => [ok: "const a = 1;\n", ok: "const b = \"x\";\n"]

# Shared opts apply to all files
OXC.transform_many(inputs, jsx: :automatic, target: "es2020")
```

Each result is `{:ok, code}`, `{:ok, %{code:, sourcemap:}}` (with `sourcemap: true`), or `{:error, errors}`. Preserves input order.

### Bundle

```elixir
js = OXC.bundle!("priv/js/app.ts", cwd: File.cwd!())   # bang — raises OXC.Error

# Virtual project — list of {filename, source} tuples; :entry REQUIRED
{:ok, js} = OXC.bundle(
  [
    {"event.ts", event_source},
    {"target.ts", target_source}  # can import from './event'
  ],
  entry: "target.ts"
)

# Filesystem entry — first arg is a real path (string), resolves packages
# from :cwd (or the file's directory). :entry is NOT used in this mode.
{:ok, js} = OXC.bundle("priv/js/app.ts", cwd: File.cwd!())

# Full options
{:ok, js} = OXC.bundle(input,
  entry: "main.ts",          # virtual-project entry filename (omit for filesystem path input)
  cwd: File.cwd!(),          # project dir — resolves packages for filesystem entries
  format: :iife,             # :iife (default) | :esm | :cjs
  minify: true,
  treeshake: true,           # remove unused exports
  preamble: "const { ref } = Vue;",  # code injected at top of IIFE body
  external: ["react", "scheduler"],  # preserve as `import` in output (bare ESM
                                     # specifiers auto-detect; this is for cases auto-detect misses)
  exports: :auto,            # :auto | :default | :named | :none
  preserve_entry_signatures: :strict,  # :strict | :allow_extension | :exports_only | false
  conditions: ["browser", "import", "default"],  # package export conditions for the resolver
  main_fields: ["browser", "module", "main"],    # package.json fields for resolution
  modules: ["node_modules"],                     # module directories
  module_types: %{".css" => :empty, ".ttf" => :dataurl},  # per-extension loader
  banner: "/* v1.0 */",
  footer: "/* end */",
  define: %{"process.env.NODE_ENV" => ~s("production")},
  sourcemap: true,           # returns %{code: ..., sourcemap: ...} instead of string
  drop_console: true,
  jsx: :automatic,
  target: "es2020"
)
```

**`:module_types` loaders:** `:js`, `:jsx`, `:ts`, `:tsx`, `:json`, `:text`, `:base64`, `:dataurl`, `:binary`, `:empty`, `:css`, `:asset`. Use `:empty` to stub out CSS/font imports that the bundler doesn't need to process.

**Filesystem vs virtual:** virtual projects (`[{filename, source}]`) are best for tests, generated sources, and the esbuild-style "load this exact string" use case. Filesystem entries (`"path/to/entry.ts"`) resolve packages through `node_modules` via `:cwd` — closes the gap the README pattern in this repo previously fills with `npx esbuild`.

### OXC.Bundle — Composable Multi-Entry Pipeline

`OXC.Bundle` wraps Rolldown's full multi-entry build — returns **all chunks and assets** as `OXC.Bundle.Result` instead of a single string. Use `OXC.bundle/2` for single-entry convenience; use `OXC.Bundle` when you need multiple entry points, output-directory writes, or want to inspect individual output chunks.

```elixir
# Multi-entry build
{:ok, %OXC.Bundle.Result{outputs: outputs, warnings: warns}} =
  OXC.Bundle.new()
  |> OXC.Bundle.entry("src/index.js")
  |> OXC.Bundle.entry("src/admin.js")
  |> OXC.Bundle.cwd(File.cwd!())
  |> OXC.Bundle.outdir("dist")
  |> OXC.Bundle.format(:esm)
  |> OXC.Bundle.minify(true)
  |> OXC.Bundle.treeshake(true)
  |> OXC.Bundle.run()

# Each output is %OXC.Bundle.Output{} with fields:
#   :code, :file_name, :path, :name, :type, :source,
#   :sourcemap, :exports, :imports, :dynamic_imports,
#   :module_ids  ← list of source module IDs that contributed to this chunk
Enum.each(outputs, fn out -> File.write!(out.path, out.code) end)

# Use :module_ids to map emitted chunks back to their source modules:
chunk_map = Map.new(outputs, fn out -> {out.file_name, out.module_ids} end)
```

**Builder functions:** `new/1`, `entry/2`, `entries/2`, `file/2`, `files/2`, `cwd/2`, `outdir/2`, `format/2`, `minify/2`, `treeshake/2`, `output/2`, `resolve/2`, `transform/2`. All return the updated `OXC.Bundle.t()` struct for piping; `run/1` executes and returns `{:ok, Result.t()} | {:error, [map()]}`.

### Select (Compact Parser Events)

`OXC.select/3` extracts lightweight metadata from source in a single pass — no full AST allocation. Faster than `parse` + walk when you only need import/export shapes or asset references. **Supersedes the former `collect_imports/2` and `imports/2` functions** (not in the public API since at least 0.17.2).

```elixir
# Selector is an atom; returns {:ok, list} | {:error, errors}
{:ok, refs} = OXC.select(source, "file.ts", :import_sources)
# => [%{specifier: "vue", type: :static, kind: :import, start: 20, end: 25}]
```

Available selectors:

| Selector | Returns |
|---|---|
| `:import_sources` | import/export specifiers with `:type`, `:kind`, byte `:start`/`:end` |
| `:import_specifiers` | just the specifier strings |
| `:asset_urls` | `new URL(...)` references with byte positions |
| `:workers` | Web Worker constructor call sites |
| `:glob_imports` | `import.meta.glob(...)` patterns |
| `:import_meta_env` | `import.meta.env.*` accesses |
| `:dynamic_import_templates` | template-literal dynamic imports |
| `:require_calls` | CommonJS `require()` calls |

### Rewrite Specifiers

```elixir
# Callback MUST return {:rewrite, new} | :keep — bare string raises CaseClauseError.
{:ok, rewritten} = OXC.rewrite_specifiers(source, "file.ts", fn
  "vue" -> {:rewrite, "/@vendor/vue.js"}
  _ -> :keep
end)
rewritten = OXC.rewrite_specifiers!(source, "file.ts", fn  # bang — raises OXC.Error
  "vue" -> {:rewrite, "/@vendor/vue.js"}
  _ -> :keep
end)
```

Cleaner than parse → walk → patch for simple rewrites.

### Patch String

```elixir
patched = OXC.patch_string(source, [
  %{start: 10, end: 20, change: "replacement"},
  %{start: 30, end: 35, change: ""}            # deletion
])
```

Use `.start`/`.end` from AST nodes — byte offsets. Patches can be in any order (sorted internally). For specifier rewrites, prefer `rewrite_specifiers/3`.

### AST Navigation

Pattern-match on atoms:

```elixir
{:ok, ast} = OXC.parse(source, "file.ts")

# ast.body is a list of top-level statements
# `export default class` → top is :export_default_declaration with .declaration
export = Enum.find(ast.body, &(&1.type == :export_default_declaration))
class = export.declaration
# Plain class (no export default) → :class_declaration directly:
class = Enum.find(ast.body, &(&1.type == :class_declaration))

class.id.name           # nil if anonymous
class.superClass.name   # nil if no extends
class.body.body         # class members

methods = Enum.filter(class.body.body, &(&1.type == :method_definition))
# method.key.name, method.value.async, .params, .body.body
# FunctionExpression (method.value) keys: :async, :id, :params, :body, :generator,
# :declare, :typeParameters, :expression, :returnType
```

#### Key ESTree Node Types

Atom names follow PascalCase → snake_case (`"FooBar"` in the ESTree spec is `:foo_bar` here).

| Atom | Key Fields |
|------|------------|
| `:program` | `.body` |
| `:export_default_declaration` | `.declaration` |
| `:export_named_declaration` | `.declaration`, `.specifiers`, `.source` |
| `:class_declaration` | `.id.name`, `.superClass`, `.body.body` |
| `:method_definition` | `.key.name`, `.value` (function_expression) |
| `:function_expression` | `.async`, `.params`, `.body.body`, `.returnType` |
| `:function_declaration` | `.id.name`, `.params`, `.body.body` |
| `:arrow_function_expression` | `.async`, `.params`, `.body` |
| `:object_expression` | `.properties` |
| `:array_expression` | `.elements` |
| `:literal` | `.value` (string/number/boolean/null) |
| `:identifier` | `.name` |
| `:call_expression` | `.callee`, `.arguments` |
| `:unary_expression` | `.operator`, `.argument` |
| `:member_expression` | `.object`, `.property` |
| `:return_statement` | `.argument` |
| `:import_declaration` | `.source.value`, `.specifiers` |
| `:variable_declaration` | `.declarations`, `.kind` (`:var`/`:let`/`:const`) |

Unknown atom for a type? Run `OXC.parse(source, "file.ts")` and inspect `ast.body |> hd() |> Map.get(:type)` — runtime is authoritative.

#### Type Annotations (TypeScript)

Nested under `.typeAnnotation.typeAnnotation`:

```elixir
# function(x: string)
type_name = get_in(param, [:typeAnnotation, :typeAnnotation, :typeName, :name])
```

### Traversal

```elixir
# walk — side-effects only, returns :ok
:ok = OXC.walk(ast, fn
  %{type: :call_expression, callee: c} -> IO.inspect(c)
  _ -> :ok
end)

# postwalk — depth-first post-order (children before parents)
transformed = OXC.postwalk(ast, fn
  %{type: :identifier, name: "old"} = node -> %{node | name: "new"}
  node -> node
end)

# postwalk with accumulator
{_ast, patches} = OXC.postwalk(ast, [], fn
  %{type: :import_declaration, source: %{value: "vue"} = src} = node, acc ->
    {node, [%{start: src.start, end: src.end, change: "'/@vendor/vue.js'"} | acc]}
  node, acc -> {node, acc}
end)
# For this specific rewrite, prefer OXC.rewrite_specifiers/3.

# collect — {:keep, value} collects, :skip ignores
method_names = OXC.collect(ast, fn
  %{type: :method_definition, key: %{name: name}} -> {:keep, name}
  _ -> :skip
end)
```

### Lint

`OXC.Lint` wraps oxlint (650+ rules, Rust-speed) and lets you add Elixir-side custom rules that walk the same atom-keyed AST `OXC.parse/2` returns. All findings are `OXC.Diagnostic.t()` / `Code.diagnostic`-compatible maps (0.18.0+).

```elixir
# Built-ins only — severity options are :allow | :warn | :deny
# plugins and env take STRING names (not atoms) as of 0.18.0
{:ok, diags} = OXC.Lint.run(source, "app.tsx",
  plugins: ["react", "typescript"],
  rules: %{"no-debugger" => :deny, "no-console" => :warn}
)

# Bang variant — raises OXC.Error on parse failure, returns diags list directly
diags = OXC.Lint.run!(source, "app.tsx", rules: %{"no-debugger" => :deny})

# Diagnostic shape — Code.diagnostic compatible (OXC.Diagnostic), added 0.18.0:
# %{file: String.t(), severity: :error | :warning, message: String.t(),
#   position: {line, col},      # 1-based
#   span: ...,                  # byte offsets
#   rule: "eslint(no-debugger)" | nil,  # namespaced rule name
#   labels: [...] | nil,
#   fixes: [...] | nil,         # present when fix: true
#   suggestions: [...] | nil}

# Custom Elixir rules — module implements OXC.Lint.Rule (meta/0 + run/2)
# Custom rule findings use AST start/end offsets (not span: {s,e}) as of 0.18.0
{:ok, diags} = OXC.Lint.run(source, "app.ts",
  custom_rules: [{MyApp.NoConsoleLog, :warn}]
)
```

**Options:**

| Option | Description | Added |
|--------|-------------|-------|
| `:rules` | `%{rule_name => :allow\|:warn\|:deny}` | — |
| `:plugins` | List of plugin name **strings**, e.g. `["react", "jsx-a11y"]` (0.18.0: was atoms) | — |
| `:fix` | Compute suggested fixes (default: `false`) | — |
| `:globals` | `%{name => :readonly\|:writable\|:off}` — declare global variable access | 0.17.5 |
| `:env` | `["browser", "node", ...]` — enable oxlint environments (0.18.0: strings, was atoms/map) | 0.17.6 |
| `:custom_rules` | `[{module, severity}]` — Elixir rules implementing `OXC.Lint.Rule` | — |
| `:settings` | Map passed to custom rule context | — |
| `:type_aware` | `true` — TypeScript type-aware rules via tsgolint (`run/2` only) | — |
| `:tsgolint` | Path to tsgolint executable | — |

Plugin name strings: `"react"`, `"typescript"`, `"unicorn"`, `"import"`, `"jsdoc"`, `"jest"`, `"vitest"`, `"jsx-a11y"`, `"nextjs"`, `"react-perf"`, `"promise"`, `"node"`, `"vue"`, `"oxc"`. Default is oxlint's correctness set (no plugin flag needed for rules like `no-debugger`). Unknown plugin names raise an error (0.18.0+).

**`OXC.Lint.type_aware_rules/1`** (0.18.1) — returns the list of type-aware rules that will be forwarded to `tsgolint`, given the active rule and plugin configuration. Use to group files by their active type-aware rules before dispatching parallel lint runs.

**Type-aware linting (`type_aware: true`)** — runs through `tsgolint` headless mode for rules that need TypeScript type information. Accepts a file list plus the project's tsconfig and emits normalized diagnostics with fixes and suggestions in the same shape as parse-only output.

```elixir
{:ok, diags} = OXC.Lint.run(file_list, "tsconfig.json",
  type_aware: true,
  type_check: true,           # run tsgolint's type-check phase (diags reported as :error)
  source_overrides: %{"src/x.ts" => override_source},
  rules: %{"no-floating-promises" => :deny}
)
```

Nonzero `tsgolint` exits — including panics from unsupported input files — surface as `{:error, ...}` with stderr captured. Empty or malformed `tsgolint` output is reported as an error rather than silently treated as a clean run.

Category filters (e.g. `rules: %{"correctness" => :deny}`) correctly select type-aware rules from enabled plugins (fixed 0.18.1). Rule application order: `all` settings first, then categories, then individual rules — individual rules always win (fixed 0.18.1).

### Recipes

**Recursive AST value extraction** (object_expression/array_expression/literal → Elixir):

```elixir
extract = fn
  %{type: :literal, value: v}, _r -> v
  %{type: :object_expression, properties: props}, r ->
    Map.new(props, fn p ->
      key = Map.get(p.key, :name) || to_string(Map.get(p.key, :value, "?"))
      {key, r.(p.value, r)}
    end)
  %{type: :array_expression, elements: els}, r -> Enum.map(els, &r.(&1, r))
  %{type: :identifier, name: "undefined"}, _r -> :undefined
  %{type: :identifier, name: n}, _r -> {:ref, n}
  %{type: :unary_expression, operator: "-", argument: %{value: v}}, _r -> -v
  %{type: :call_expression} = node, _r ->
    callee = get_in(node, [:callee, :property, :name]) || "unknown"
    {:call, callee, Enum.map(node.arguments, &Map.get(&1, :value, "?"))}
  %{type: t}, _r -> {:ast, t}
  nil, _r -> nil
end

value = extract.(config_node, extract)   # Y-combinator: anon fns can't self-recurse
```

**Find method in class:**
```elixir
export = Enum.find(ast.body, &(&1.type == :export_default_declaration))
methods = Enum.filter(export.declaration.body.body, &(&1.type == :method_definition))
target = Enum.find(methods, &(&1.key.name == "describe"))
```

**Find property in ObjectExpression** (keys can be identifier `.name` or literal `.value`):
```elixir
Enum.find(object_node.properties, fn p ->
  (Map.get(p.key, :name) || Map.get(p.key, :value)) == "id"
end)
```

**Generate `.d.ts` for a library module (0.19.0+):**
```elixir
# Emit declarations for all files — annotate exported values first or you'll get TS9007 errors
dts_files =
  Path.wildcard("lib/**/*.ts")
  |> Enum.map(fn path ->
    source = File.read!(path)
    {:ok, dts} = OXC.isolated_declarations(source, path)
    dts_path = String.replace(path, ~r/\.ts$/, ".d.ts")
    {dts_path, dts}
  end)
```

### Error Handling

```elixir
case OXC.parse(source, "file.ts") do
  {:ok, ast} -> process(ast)
  {:error, errors} ->
    for %{message: msg} <- errors, do: Logger.warning("OXC: #{msg}")
end

try do
  OXC.parse!(source, "file.ts")
rescue
  e in OXC.Error -> Logger.error(Exception.message(e))
  # OXC.Error message format (0.18.0+): "file:line:column: message"
end
```

### Dependencies

Requires `json_codec >= 0.3` (added 0.18.0). Add to `mix.exs` if not already present: `{:json_codec, "~> 0.3"}`.

### Common Pitfalls

| Problem | Cause | Fix |
|---|---|---|
| `KeyError` on node | Optional fields missing | Match `.type` first, use `Map.get/3` for optionals |
| `.superClass` is nil | No `extends` | Check `is_nil(class.superClass)` |
| Property key access fails | Keys can be identifier or literal | `p.key.name \|\| p.key.value` |
| Wrong file extension | Extension picks parser | `.ts`, `.tsx`, `.js`, `.jsx` |
| Y-combinator forgotten | Anon fns can't self-recurse | Pass `fn` as arg |
| `bundle/2` empty | Missing `:entry` (virtual project) | `:entry` is required when input is `[{filename, source}]`; omit it when input is a filesystem path string |
| `transform_many`/`bundle` arg order reversed | `transform_many` is `{source, filename}`; `bundle` is `{filename, source}` | Remember: bundle files are virtual project *files* (filename first); transform inputs are *sources* being labeled |
| `OXC.bind` `FunctionClauseError` | Passed a map `%{v: ...}` | Bindings must be a keyword list `[v: ...]` |
| TS types vanish after `codegen` roundtrip | `codegen` emits JS, not TS | Expected — codegen is not an identity function on TS |
| `parse/3` native program not accepted by `walk`/`collect` | Native program is opaque | Use `parse/2` when you need Elixir-side AST inspection |
| `OXC.Lint.run` crashes on plugin atom | `:react` atom no longer accepted (0.18.0) | Pass string names: `plugins: ["react", "jsx-a11y"]` |
| Category filter misses type-aware rules | Bug fixed in 0.18.1 | Update to `~> 0.18.1` |
| `isolated_declarations` TS9007 errors | Exported value lacks explicit type annotation | Add explicit return type / type annotation to all exported declarations |

### DO NOT

1. Don't use string keys — always atom-keyed maps (`node.type`, not `node["type"]`).
2. Don't parse just to validate — use `OXC.valid?/2`.
3. Don't parse just for import specifiers — use `OXC.select/3` with `:import_sources` or `:import_specifiers` (no full AST allocation).
4. Don't hand-roll import rewrites — `OXC.rewrite_specifiers/3` is a single pass.
5. Don't use OXC to run JS — static analysis only. Use QuickBEAM for runtime.
6. Don't use `OXC.bundle/2` for multi-entry builds — use `OXC.Bundle` pipeline to get all chunks and assets.
7. Don't use `parse/3` with `:native` when you need `walk`, `postwalk`, `collect`, or `bind` — those require Elixir maps; `:native` is for splice-only pipelines.
8. Don't use atom plugin names (`[:react, :typescript]`) — pass strings (`["react", "typescript"]`) as of 0.18.0.
9. Don't call `isolated_declarations` on unannotated code expecting inference — it only uses the source file, not the type checker; unannotated exports are TS9007 errors.

### Performance

| Operation | ~Time |
|---|---|
| Parse 14.5k-line TS | 43ms |
| Transform TS→JS | 10ms |
| Minify | 5ms |
| `valid?` | 20ms |
| `select` (import sources) | 15ms |

Rust NIF, CPU-bound. For batch transform, prefer `OXC.transform_many/2` (rayon thread pool) over `Task.async_stream` — distributes across OS threads without BEAM scheduling overhead. Use `parse/3` with `:native` for high-throughput splice/codegen pipelines that don't need to inspect AST nodes in Elixir.

Used in Volt for JS/TS bundling and in the `elixir-volt` toolkit for asset pipeline tasks.
