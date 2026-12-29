---
name: phoenix-setup
description: ZenHive setup defaults for a Phoenix app, on top of elixir-setup. Use when running `mix phx.new` or `mix phx.gen.auth`, wiring Tidewave into endpoint.ex (allowed_origins, /.well-known 404 plug, port registry), adding Sobelow or LiveDebugger, or isolating test/dev databases and ports per git worktree.
allowed-tools: Read, Bash, Grep, Glob
---

<!-- Auto-synced from ~/.claude/includes/phoenix-setup.md — do not edit manually -->

## Phoenix Project Setup

### 🚨 ALWAYS `--live` for Authentication

```bash
mix phx.gen.auth Accounts User users --live    # ✅
mix phx.gen.auth Accounts User users           # ❌ missing LiveView scoping
```

Without `--live`, `config/config.exs` scope configuration is incomplete. Subsequent `mix phx.gen.live` won't scope to current user — generated code won't filter by `user_id`, creating a **major security vulnerability** where users can see/edit each other's data. Forgetting requires complete redo of auth + re-cherry-picking subsequent work.

With `--live`: context functions auto-accept `%Scope{}`, queries auto-filter by `user_id`, security by default.

### Phoenix-Specific Deps

For base Elixir tooling (Styler, Credo, Dialyxir, Doctor, Tidewave), see `elixir-setup.md`. Add:

```elixir
{:sobelow, "~> 0.20", only: [:dev, :test], runtime: false},     # security: SQL/XSS/CSRF
{:soundcheck, "~> 0.6.1", only: [:dev, :test], runtime: false}, # LiveView contracts (Credo plugin)
{:live_debugger, "~> 0.7", only: :dev}                          # UI at localhost:4007
```

Phoenix projects do NOT need `{:bandit, ...}` — Phoenix already has an HTTP server. Sobelow flags, skips and the 0.20 engine change: `elixir-setup.md` § "Sobelow skip/config semantics".

### Soundcheck & LiveView Credo Checks

Soundcheck checks LiveView callbacks, HEEx and JS hooks against each other. 21 checks are on by default, plus SC0000, which reports modules it cannot analyse; no extra transitive deps. Needs Elixir 1.18+ and LiveView 1.1+. Base Credo set: `elixir-setup.md` § "KogenCredo + Jump".

**`compile` must run before `credo --strict`:** the semantic checks read debug info from compiled BEAM files. The `precommit` alias already does this through `check.fast`.

```elixir
plugins: [{ExSlop, []}, {Soundcheck, []}],
checks: %{
  extra: [
    {Soundcheck.Check.Warning.UnhandledInfoMessage, []},      # SC0107
    {Soundcheck.Check.Warning.PossiblyUnsetAssign, []},       # SC0201
    {Soundcheck.Check.Refactor.BareAssignsInTemplate, []},    # SC0301
    {Soundcheck.Check.Design.UnusedEventHandler, []},         # SC0102
    {Soundcheck.Check.Warning.UnhandledHookEvent, []},        # SC0103
    # SC0402: list intentionally public routes
    {Soundcheck.Check.Warning.LiveRouteWithoutAuthHook, [public_paths: ["/", "/users/log-in"]]},
    {Jump.CredoChecks.AssertElementSelectorCanNeverFail, []},
    {Jump.CredoChecks.UnusedLiveViewAssign, []}
  ]
}
```

- **Explicit `enabled:` list in `.credo.exs`:** Credo then drops the plugin defaults and ignores `extra:`. Use `extra:`, or list every wanted check under `enabled:`.
- **`UnusedLiveViewAssign`** sees one module only: an assign read by an `attach_hook` in another module needs a targeted `# credo:disable-for-next-line`.
- **Skip SC0901** (`ClickOnNonInteractiveElement`): false positives on `aria-hidden` backdrops.
- **Defer SC0803** (`FormWithoutRecovery`) on legacy apps until their forms are audited.

### Tidewave for Phoenix

Add to `lib/my_app_web/endpoint.ex` **ABOVE** the `if code_reloading?` block:

```elixir
if Code.ensure_loaded?(Tidewave) do
  plug :tidewave_well_known_404
  plug Tidewave, allowed_origins: ["http://localhost:PORT", "http://127.0.0.1:PORT"]

  defp tidewave_well_known_404(%Plug.Conn{path_info: [".well-known" | _]} = conn, _opts) do
    conn |> Plug.Conn.send_resp(404, "") |> Plug.Conn.halt()
  end

  defp tidewave_well_known_404(conn, _opts), do: conn
end

if code_reloading? do
  ...
end
```

`PORT` is the project's row in `~/.agents/tidewave-ports.md` (never 4000) and the dev HTTP port in `config/dev.exs`. That file owns these defaults and the MCP config per harness.

- **Both origins:** with the server bound to `127.0.0.1` and `Endpoint.url()` reporting `localhost`, a plain `plug Tidewave` rejects browser WebSockets.
- **The 404 plug comes first:** Antigravity's MCP client probes `/.well-known/oauth-protected-resource`; without 404 + `halt()` the connection can be reset.
- **Open `http://localhost:PORT`, never `127.0.0.1:PORT`:** the two are cross-site, so `SameSite=Lax` cookies drop inside Tidewave's iframe and LiveView reloads forever.

### Per-Worktree DB and Port Isolation

Parallel worktrees must not share a sandbox DB or an endpoint port. The primary checkout keeps the plain names; every other checkout derives its own from its path. In `config/test.exs`:

```elixir
checkout_root = Path.expand("../", __DIR__)
primary_checkout? = checkout_root == Path.expand("/src/<Owner>/my_app")

test_database_base =
  if primary_checkout? do
    "my_app_test"
  else
    hash = :sha256 |> :crypto.hash(checkout_root) |> Base.encode16(case: :lower)
    "my_app_test_#{binary_part(hash, 0, 12)}"
  end

config :my_app, MyApp.Repo,
  database: "#{test_database_base}#{System.get_env("MIX_TEST_PARTITION")}"

# port 0: the OS picks a free port. server: true because server_info/1 needs a
# running listener (phx.new generates `server: false` for tests).
config :my_app, MyAppWeb.Endpoint,
  http: [ip: {127, 0, 0, 1}, port: if(primary_checkout?, do: 4002, else: 0)],
  server: true
```

- Keep the logic inline: config is evaluated before `lib/` compiles, so it cannot call an app module.
- Browser tests read the bound port back with `MyAppWeb.Endpoint.server_info(:http)` in `test_helper.exs`.
- Use the same derivation for `my_app_dev` in `config/dev.exs`, so a worktree migration never touches the primary dev DB.
- Removing a worktree leaves its databases behind: drop them (`MIX_ENV=test mix ecto.drop`) first.

References: `tapakly/config/{dev,test}.exs` (dev + test DB, env override), `starconiq/config/test.exs` (DB + port 0).

### LiveDebugger

Add to `lib/my_app_web/components/layouts/root.html.heex`:

```heex
<head>
  <%= Application.get_env(:live_debugger, :live_debugger_tags) %>
  ...
</head>
```

Default port 4007; pin it to the Tidewave port + 100 (`config :live_debugger, port: 41xx` in `config/dev.exs`, registry in `~/.agents/tidewave-ports.md`) so parallel dev servers do not collide. Docs: https://hexdocs.pm/live_debugger/welcome.html

**0.6+/0.7+ knobs** (in `config/dev.exs` under `:live_debugger`):
- `:auto_port` — picks any free port and can squat a registered Tidewave port; pin instead
- `:ignore_startup_errors` — don't crash on init failure
- Settings defaults via config (was UI-only)
- "Open in editor" buttons, user-event sending API

**⚠️ `web` command limitation:** separate browser session — LiveViews hit via `web http://localhost:PORT` won't appear in LiveDebugger's Active LiveViews list. Open LiveDebugger in the same browser as the app, or use `browser_eval` for same-session inspection.
