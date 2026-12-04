---
name: quackdb
description: quackdb — DuckDB DBConnection client and Ecto adapter for Elixir. Use when querying DuckDB from Elixir, running OLAP/analytics queries, doing native appends, writing Explorer dataframes, spatial/geo queries, or query profiling. Covers the DBConnection client, Ecto adapter plus analytics DSL, native append, and profiling.
allowed-tools: Read, Bash, Grep, Glob
---

<!-- Auto-synced from ~/.claude/includes/quackdb.md — do not edit manually -->

## QuackDB — DuckDB DBConnection + Ecto adapter for Elixir

OTP-supervised DuckDB via the Quack protocol: DBConnection client, Ecto adapter, native append APIs, Explorer dataframe writes, Geo/WKB spatial, query profiling, and DDL helpers (sequences, CHECK constraints).

**Min version: `{:quackdb, "~> 0.7"}`.** Requires DuckDB 2.0 with the `quack` extension (Quack protocol v3; DuckDB 1.5.x is incompatible and will not serve this version). Managed binary auto-downloads on Linux/macOS; Windows support is incomplete.

**Stability.** Protocol handling, the Ecto adapter and result shapes are stable and validated against real DuckDB in CI. Ecto coverage remains analytics-first.

**Optional integrations activate when packages are present:** `{:ecto_sql, "~> 3.13"}`, `{:explorer, "~> 0.11"}`, `{:geo, "~> 4.1"}`.

**Hex-published at v0.7.0.** Use `{:quackdb, "~> 0.7"}` — do NOT pin to 0.5.x or 0.3.x (mirror-site README snapshots are stale).

**Caveat:** Unsupported vector/logical types raise at runtime. Ecto coverage is analytics-first; edge cases in OLTP-style operations are not guaranteed. QuackDB does not stage local files to remote servers.

**Does NOT cover:** PostgreSQL (use Ecto + postgrex), Ecto changesets or validations (Ecto side, unchanged), streaming from remote to local file storage, or Windows-managed binaries.

**Portfolio fit:** PARKED — no tick/candle OLAP pipeline exists yet (`market_maker` denormalizes aggregates into Postgres). Revisit if backtesting or time-series OLAP lands; QuackDB's `quantile_cont`, `series/1`, and Parquet/S3 scan are exactly the right tools for that surface.

---

### Supervised Setup (Managed Binary)

`QuackDB.Server.child_specs/1` generates both server and client child specs, auto-downloads the DuckDB 2.0 binary with checksum verification, and injects a shared random token — nothing to wire manually.

Use `:rest_for_one` as the supervisor strategy when the server and client are siblings: the client restarts automatically when the server restarts.

Stop a supervised server with `Supervisor.terminate_child/2`, not `GenServer.stop/1`. Stopping the server does not checkpoint — checkpoint explicitly before copying a database file.

`boot_sql_source` option controls how startup SQL is delivered: `:init_file` (written to a temporary file, default since v0.5.15 — tokens are hidden from `ps` output) or `:cmd` (embedded in process arguments).

As of v0.5.14, `INSTALL quack` runs idempotently before `LOAD quack` — the extension installs itself on first boot even when using a stock DuckDB binary.

As of v0.5.21, Mint is bumped to 1.10+, addressing CVE-2026-82728 and CVE-2026-82729 (HTTP/1 denial-of-service vulnerabilities). Daemon startup now reports exits promptly; database-lock conflicts are classified as `{:error, %QuackDB.Error{reason: :database_locked}}`.

As of v0.5.21, `child_specs/1` accepts `client: {Module, options}` for pairing a local server with an Ecto Repo or custom client (the client must accept `:uri` and `:token` options):

```elixir
# application.ex — pair with Ecto Repo; use :rest_for_one so client restarts with server
children =
  QuackDB.Server.child_specs(
    server: [
      name: MyApp.DuckDB,
      duckdb: :managed,
      endpoint: "quack:localhost:9494",
      database: "/data/analytics.duckdb",
      boot_sql: ["LOAD spatial;"]
    ],
    client: {MyApp.Repo, pool_size: 2}   # v0.5.21+: tuple form for Ecto Repos
  )

# Or with a plain QuackDB pool:
children =
  QuackDB.Server.child_specs(
    server: [name: MyApp.DuckDB, duckdb: :managed, endpoint: "quack:localhost:9494"],
    client: [name: MyApp.QuackDB, pool_size: System.schedulers_online()]
  )

Supervisor.start_link(children, strategy: :rest_for_one)
```

Server options of note: `:duckdb_options` (keyword args for DuckDB), `:settings` (per-session), `:global_settings` (global DuckDB params), `:attach_as` (attach a secondary DB as atom/string), `:recovery_mode` (`:no_wal_writes` or path), `:boot_sql` (startup SQL list), `:boot_sql_source` (`:init_file` or `:cmd`), `:wait` / `:wait_timeout` / `:poll_interval` (startup synchronization).

Remote-only (no managed server):
```elixir
{:ok, conn} = QuackDB.start_link(
  uri: "http://[::1]:9494",
  token: "super_secret",
  receive_timeout: 30_000
)
```

Connection options: `:heartbeat_timeout` (default 60 s — each connection sends a heartbeat every third of the lease over a separate HTTP connection), `:client_id`, `:acknowledge_results`, `:fetch_retries` (default 1), `:copy_binaries` (default false), `:connect_timeout`, `:receive_timeout`, `:shutdown_timeout`, `:mint_options`.

---

### Querying

```elixir
# Parameterized query — positional ?
{:ok, result} = QuackDB.query(conn, "SELECT ? AS name, ? AS n", ["duck", 42])
result.rows      # [["duck", 42]]
result.columns   # ["name", "n"]
result.num_rows  # 1
result.command   # :select

# Bang variant raises on error
result = QuackDB.query!(conn, "SELECT current_date")

# Row maps
QuackDB.maps(conn, "SELECT 1 AS x, 2 AS y")
# {:ok, [%{"x" => 1, "y" => 2}]}

# Column-oriented — returns QuackDB.Columns (preserves order + metadata)
{:ok, %QuackDB.Columns{} = cols} = QuackDB.columnar(conn, "SELECT ...")

# Column-oriented — returns plain maps keyed by column name
{:ok, col_maps} = QuackDB.columns(conn, "SELECT ...")

# Streaming — lazy, backpressure-safe
QuackDB.stream(conn, "SELECT * FROM huge_table", [])
|> Stream.each(&process/1)
|> Stream.run()

# Column batches returning QuackDB.Columns structs (with metadata)
QuackDB.columnar_batches(conn, "SELECT ...", [])
|> Enum.each(&process_batch/1)

# Column batches returning plain maps (no metadata)
QuackDB.column_batches(conn, "SELECT ...", [])
|> Enum.each(&process_batch/1)
```

Query option: `:inline_rows` — requests row data be inlined in the initial response rather than fetched separately.

Result struct fields: `columns`, `rows`, `num_rows`, `command`, `connection_id`, `messages`, `metadata`. Results implement `Table.Reader` for Livebook.

---

### Prepared Statements

```elixir
# Prepare once, execute many
{:ok, stmt} = QuackDB.prepare(conn, "SELECT * FROM events WHERE category = ?")

# Prepare and execute in one call
{:ok, result} = QuackDB.prepare_execute(conn, "SELECT ? AS n", [42])

# Health check
:ok = QuackDB.ping(conn)

# Cancel an in-flight query
QuackDB.cancel(conn, [], query_uuid: uuid)
```

---

### Native Append (fast bulk inserts)

Bypasses SQL INSERT generation — use for bulk loads.

```elixir
# Row-oriented (list of keyword lists or maps)
QuackDB.insert_rows!(conn, "events", [
  [id: 1, name: "duck", tags: ["bird", "wetland"]],
  [id: 2, name: "goose", tags: ["bird", "loud"]]
])

# With upsert and RETURNING (v0.7.0)
QuackDB.insert_rows!(conn, "events",
  [[id: 1, name: "duck"]],
  on_conflict: :nothing,
  returning: [:id]
)
# on_conflict: :raise (default) | :nothing | {:nothing, [:id]}

# Column-oriented (parallel lists, same length required)
QuackDB.insert_columns!(conn, "measurements", [
  id: [1, 2, 3],
  temperature: [12.5, 13.0, 12.8]
])

# Streaming enumerable — batched internally
QuackDB.insert_stream(conn, "events", my_stream)

# Table.Reader compatible (e.g. CSV.decode!/2 result)
QuackDB.insert_table(conn, "staging", tabular_value)
```

`insert_rows` options: `:columns` (explicit type specs), `:schema`, `:batch_size` (max 2048 rows per request), `:on_conflict`, `:returning`.

**Column type specs (v0.7.0):** in addition to the standard DuckDB types, `:variant` and `:json` are now accepted. Plain maps infer `STRUCT`; use `{:map, key_type, value_type}` to encode maps as DuckDB `MAP` instead.

Pass `:columns` with explicit type specs for empty/nil-only columns where DuckDB can't infer the type. Mixed value types in a single column fail with `{:error, %QuackDB.Error{reason: :mixed_append_types}}` — normalize the column before appending.

Native append does **not** evaluate column defaults. Use `QuackDB.Sequence.next_values/4` to pre-allocate primary keys before bulk appends (see Sequences below).

---

### List Helpers (v0.5.17+)

`QuackDB.List` and `QuackDB.Ecto.List` provide helpers for working with DuckDB's native list type.

```elixir
# Pure list builders
QuackDB.List.append(list, element)   # appends element to a DuckDB list value
QuackDB.List.prepend(list, element)  # prepends element to a DuckDB list value

# Ecto query expressions (import QuackDB.Ecto.List)
import QuackDB.Ecto.List

from t in "tags",
  select: %{
    extended: append(t.values, "new_tag"),
    prefixed: prepend(t.values, "first_tag")
  }
```

---

### Sequences (v0.5.21+)

`QuackDB.DDL` generates `CREATE/DROP SEQUENCE` SQL; `QuackDB.Sequence` allocates values.

```elixir
alias QuackDB.{DDL, Sequence}

# Create a sequence
QuackDB.query!(conn, DDL.create_sequence(:task_keys, start: 1, increment: 1))
# With schema qualification:
QuackDB.query!(conn, DDL.create_sequence({"analytics", "event_ids"}, if_not_exists: true))

# Drop a sequence
QuackDB.query!(conn, DDL.drop_sequence(:task_keys, if_exists: true))

# Pre-allocate IDs for a bulk insert
ids = Sequence.next_values(conn, :task_keys, 100)   # [1, 2, ..., 100]

rows = Enum.zip_with(ids, my_data, fn id, row -> [id: id] ++ row end)
QuackDB.insert_rows!(conn, "tasks", rows)

# Inspect which sequence backs a column default
{:ok, seq_name} = Sequence.for_column(conn, "tasks", "id")
```

`create_sequence/2` options: `:start` (integer), `:increment` (nonzero integer), `:if_not_exists` (boolean).
`drop_sequence/2` options: `:if_exists` (boolean).

---

### Explorer Dataframe Writes

Activated when `{:explorer, "~> 0.11"}` is in deps. Module is `QuackDB.Explorer`.

```elixir
alias Explorer.DataFrame

frame = DataFrame.new(id: [1, 2], name: ["duck", "goose"])
QuackDB.Explorer.insert_dataframe!(conn, "events", frame)   # columnar, efficient
```

`QuackDB.Explorer.dataframe/4` given an Ecto query **and a Repo** plans the query through Ecto so every parameter is sent; with a bare connection the hand-rolled parameter walk can still miss a parameter inside an aggregate `FILTER` — pass the Repo.

---

### Ecto Adapter

```elixir
# config/config.exs
config :my_app, MyApp.AnalyticsRepo,
  adapter: Ecto.Adapters.QuackDB,
  uri: "http://localhost:9494",
  token: "secret"

defmodule MyApp.AnalyticsRepo do
  use Ecto.Repo, otp_app: :my_app, adapter: Ecto.Adapters.QuackDB
end
```

Supported Ecto operations: raw `Repo.query/3`, schema selects, `Repo.get!/2`, joins, filters, grouping, windows, CTEs, `Repo.insert/2`, `Repo.insert_all/3`, `RETURNING`, `ON CONFLICT DO NOTHING`, common `DO UPDATE` upserts. Migrations: create/drop/alter tables, columns, references, indexes, PKs, check constraints, renames.

As of v0.5.16, `{:array, :map}` columns (`JSON[]` in DuckDB) are supported with full round-trip dump/load through both the SQL and native append paths.

As of v0.5.19, adding a `null: false` column via `alter table` migrations no longer fails: the adapter splits DuckDB's unsupported inline `NOT NULL` constraint into a separate `ADD COLUMN` followed by `ALTER COLUMN ... SET NOT NULL`. As of v0.5.26 that split is refused inside the DDL transaction with an explicit `:ecto_feature_not_supported` error — migrations adding NOT NULL columns must set `@disable_ddl_transaction true`.

As of v0.5.20, Ecto `:integer` expressions and parameters are cast to DuckDB `BIGINT` (64-bit) rather than `INTEGER` (32-bit). This aligns with Ecto's 64-bit integer standard and prevents overflow when removing timestamped migration versions.

As of v0.5.22, decimal precision and scale are honored in migrations (invalid options are rejected rather than silently dropped), `nil` Ecto map values serialize as SQL `NULL` instead of JSON `null`, and nested map arrays and parameterized enum types round-trip correctly through native appends.

As of v0.5.23, Ecto type-loading callbacks are preserved for custom UUID types such as UUIDv7, including nullable fields and arrays.

As of v0.5.26, `:binary_id`, `Ecto.UUID` and custom `:uuid` types always dump as tagged `UUID '...'` literals in `insert_all`, pins and `update_all`.

As of v0.5.26, infinite/NaN `FLOAT` and `DOUBLE` values decode as `:infinity`, `:neg_infinity` and `:nan` (Explorer's atoms) instead of failing the whole result with `:truncated_float64`; the atoms are accepted back as SQL parameters and in native appends. Ecto `:float` schema fields still reject them (like Postgrex) — use a custom type.

#### Exact Decimals: `QuackDB.Ecto.Decimal` (v0.5.25+)

Bare `:decimal` casts use DuckDB's `DECIMAL(18,3)` default and **silently round** (e.g. `9.5001`). For exact comparisons use the parameterized type, which emits the given precision/scale in SQL casts:

```elixir
alias QuackDB.Ecto.Decimal, as: DuckDecimal

decimal = Ecto.ParameterizedType.init(DuckDecimal, precision: 18, scale: 4)
estimate = dynamic([t], type(t.fields[^field], ^decimal))
from t in "tasks", where: ^dynamic([t], ^estimate > ^minimum)
```

`precision` in 1..38, `scale` in 0..precision; DuckDB enforces rounding/overflow.

#### Case-Insensitive Text Containment (v0.5.25+)

`contains(event.name, ^search, case_sensitive: false)` lowercases both operands in DuckDB and treats `%`, `_` and backslashes literally. The option must be a literal keyword list. `contains/2` is unchanged; under `use QuackDB.Ecto`, `contains_text/2` disambiguates from spatial `contains/2`.

#### DDL: CHECK Constraints (v0.5.24+)

`QuackDB.DDL.check/1` builds inline CHECK expressions for `create_table/3`. Supports comparisons, logical operators, `is_nil/1`, bare column refs, `^` pinning, and `field/1` for dynamic column names. Arithmetic and arbitrary function calls are rejected.

```elixir
import QuackDB.DDL, only: [create_table: 3, check: 1]

maximum = 100

create_table(:events, [score: :integer, status: :string],
  check(score >= 0 and score < ^maximum),
  check(not is_nil(status))
)
```

Import helpers:
```elixir
import QuackDB.Ecto           # pulls in all sub-modules below
```

Or selectively:
```elixir
import QuackDB.Ecto.Analytics   # quantile_cont, median, fsum, mode, ...
import QuackDB.Ecto.Series      # series/1 for date/timestamp generation
import QuackDB.Ecto.WindowFrames
import QuackDB.Ecto.Spatial     # ST_* wrappers (requires :geo)
import QuackDB.Ecto.FTS         # full-text search helpers
import QuackDB.Ecto.List        # append/2, prepend/2 (v0.5.17+)
```

#### Analytical Queries

```elixir
# Aggregate functions not in Ecto stdlib
from event in "events",
  group_by: event.category,
  select: %{
    category: event.category,
    p95: quantile_cont(event.duration_ms, 0.95),  # QuackDB.Ecto.Analytics
    median_dur: median(event.duration_ms),
    events: count()
  }

# Window function
from t in "trades",
  select: %{
    id: t.id,
    rolling_vol: over(stddev(t.price), partition_by: t.symbol,
                      order_by: t.ts, rows: {-20, 0})
  }
```

#### Date/Timestamp Series (gap-fill pattern)

```elixir
from day in series(Date.range(~D[2024-01-01], ~D[2024-01-31])),
  left_join: event in "events",
  on: event.occurred_on == day.value,
  group_by: day.value,
  select: %{day: day.value, events: count(event.id)}
```

#### Remote Source Scanning (no upload)

```elixir
alias QuackDB.Source

# Parquet from S3
source = Source.parquet("s3://bucket/events/*.parquet", hive_partitioning: true)

from event in source,
  where: event.category == "click",
  group_by: event.category,
  select: %{events: count()}

# Other formats
Source.csv("s3://bucket/data.csv", header: true)
Source.json("/data/events.json")
Source.xlsx("/data/report.xlsx")
Source.delta("s3://bucket/delta-table")
Source.iceberg("s3://bucket/iceberg-table")
Source.sample(source, percent: 10)     # USING SAMPLE subquery
```

---

### Spatial / Geo Queries

Requires `{:geo, "~> 4.1"}` and `LOAD spatial;` in `:boot_sql` (or `Repo.query!(repo, "LOAD spatial")`).

```elixir
import QuackDB.Ecto.Spatial

point = %Geo.Point{coordinates: {13.405, 52.52}, srid: nil}

from place in "places",
  where: intersects(place.geom, ^point) and distance(place.geom, ^point) < 1_000,
  select: %{id: place.id, name: place.name, wkt: as_text(place.geom)}
```

Spatial functions: `intersects/2`, `contains/2`, `distance/2`, `point/2`, `envelope/4`, `geom_from_wkb/1`, `geom_from_text/1`, `as_wkb/1`, `as_hex_wkb/1`, `as_text/1`, `as_geojson/1`.

---

### Query Profiling

```elixir
profile = QuackDB.Profile.analyze!(conn, "SELECT ...", [])
# Returns QuackDB.Profile struct with execution metrics (latency, CPU time, cardinality, memory)

QuackDB.Profile.slowest(profile, 5)     # top-5 operators by operator_timing
QuackDB.Profile.flatten(profile)        # operator rows list for tooling
QuackDB.Profile.report(profile)         # compact human text

QuackDB.Profile.explain!(conn, "SELECT ...")  # plan only, no execution
```

`Profile` structs export recursive JSON Schema and preserve string keys in open-ended maps (v0.5.23+).

---

### Storage / Observability

```elixir
QuackDB.Storage.database_size!(conn)          # DB file size info
QuackDB.Storage.compression!(conn, "events")  # compression metrics by column
QuackDB.Storage.info!(conn, "events")         # storage segment details
QuackDB.Storage.checkpoint!(conn)             # flush WAL
QuackDB.Storage.force_checkpoint!(conn)       # wait for lock + flush
```

Telemetry events emitted: `[:quackdb, :query, :start | :stop]`, `[:quackdb, :append, :start | :stop]`, `[:quackdb, :fetch, :start | :stop]`.

---

### Error Handling

| Scenario | Return | Notes |
|----------|--------|-------|
| SQL error | `{:error, %QuackDB.Error{}}` | Recoverable — inspect message |
| Transaction conflict | `{:error, %QuackDB.Error{reason: :transaction_conflict}}` | Retriable as of v0.5.16 |
| Database locked on startup | `{:error, %QuackDB.Error{reason: :database_locked}}` | Another process holds the lock (v0.5.21+) |
| Mixed types in append column | `{:error, %QuackDB.Error{reason: :mixed_append_types}}` | Normalize before appending |
| Unsupported type | raises at encode/decode | Fatal per query; avoid the type |
| Connection timeout | `{:error, exception}` | Check `:receive_timeout` option |
| Managed binary download fail | startup crash | Check DuckDB version / checksum |
| Spatial query, extension not loaded | DuckDB error | Add `LOAD spatial` to `:boot_sql` |
| Unsupported constraint op | `{:error, reason}` with message | Actionable error since v0.5.22 |

### Common Issues

| Problem | Cause | Fix |
|---------|-------|-----|
| `quack extension not found` / protocol error | DuckDB 1.5.x installed; v0.7.0 requires Quack protocol v3 | Upgrade DuckDB to 2.0+ or use `duckdb: :managed` |
| Type encode error on nil column | DuckDB can't infer type from nil list | Pass `:columns` type specs in `insert_columns/4` |
| `{:error, :mixed_append_types}` | Mixed value types in one column during append | Normalize the column to a single type before `insert_rows` |
| Spatial functions undefined | `spatial` extension not loaded | Add `"LOAD spatial;"` to `:boot_sql` |
| Windows managed binary fails | Windows not yet supported | Provide DuckDB binary path explicitly |
| Ecto migration errors | Adapter is analytics-first | Stick to supported DDL; avoid OLTP edge cases |
| `Table.Reader` not available | Explorer not in deps | `{:explorer, "~> 0.11"}` for Livebook integration |
| Token visible in `ps` output | Older server version | Upgrade to v0.5.15+ or set `boot_sql_source: :init_file` |
| JSON map array (`{:array, :map}`) dumps incorrectly | Bug in pre-0.5.16 versions | Upgrade to v0.5.16+ |
| `ALTER TABLE ... ADD COLUMN ... NOT NULL` fails | DuckDB doesn't support inline constraint | Upgrade to v0.5.19+ (adapter splits into `ADD COLUMN` + `SET NOT NULL`) |
| Integer overflow removing timestamped migration versions | `:integer` mapped to 32-bit DuckDB `INTEGER` pre-0.5.20 | Upgrade to v0.5.20+ (`:integer` now casts to `BIGINT`) |
| UUID nullable/array fields round-trip incorrectly | Pre-0.5.22 UUID handling bug | Upgrade to v0.5.22+ |
| Custom UUID types (UUIDv7) lose load callbacks | Pre-0.5.23 type-loading gap | Upgrade to v0.5.23+ |
| Decimal migration silently drops precision/scale | Pre-0.5.22 | Upgrade to v0.5.22+ (invalid options now rejected) |
| `nil` map field stored as JSON `null` instead of SQL `NULL` | Pre-0.5.22 | Upgrade to v0.5.22+ |
| Database-lock startup crash with no useful error | Pre-0.5.21: lock conflicts not classified | Upgrade to v0.5.21+ (`:database_locked` reason) |
| `:ecto_feature_not_supported` adding a `null: false` column | NOT NULL split refused inside the DDL transaction | `@disable_ddl_transaction true` in that migration |
| `Could not convert string to INT128` on UUID insert/pin | Pre-0.5.26: UTF-8-valid UUID bytes sent as text | Upgrade to v0.5.26+ |
| `:truncated_float64` on a query result | Pre-0.5.26: inf/NaN floats undecodable | Upgrade to v0.5.26+ (decodes to `:infinity` / `:neg_infinity` / `:nan`) |
| Decimal comparison silently rounds | Bare `:decimal` casts to `DECIMAL(18,3)` | `QuackDB.Ecto.Decimal` with explicit precision/scale (v0.5.25+) |
| Bulk append overwrites sequence-defaulted PKs | Native append skips column defaults | Pre-allocate with `Sequence.next_values/4` (v0.5.21+) |
| `GenServer.stop/1` on a supervised server leaves client orphaned | Wrong stop call | Use `Supervisor.terminate_child/2` instead |
| Plain map columns stored as STRUCT when MAP expected | Maps infer STRUCT by default | Pass `{:map, key_type, value_type}` in `:columns` spec |

---

### DO NOT

1. Use QuackDB as a drop-in production Postgres replacement — Ecto coverage is analytics-first, not OLTP.
2. Pin to `"~> 0.5"` or `"~> 0.3"` — 0.7.0 is current and requires DuckDB 2.0 (breaking protocol change).
3. Call `LOAD spatial` inside queries at runtime without connection pooling awareness — load it in `:boot_sql`.
4. Expect Windows managed-binary support — provide the DuckDB path explicitly on Windows.
5. Use `insert_rows!` for very wide schemas with nil-only columns without `:columns` type specs — DuckDB cannot infer the type.
6. Treat `QuackDB.Profile.slowest/2` output as wall-clock — operator timings are engine-internal metrics.
7. Rely on native append to evaluate column defaults (including sequence-defaulted PKs) — pre-allocate with `Sequence.next_values/4`.
8. Stop a supervised server with `GenServer.stop/1` — use `Supervisor.terminate_child/2`; stopping does not checkpoint.
9. Expect `os_pid/1` to return the DuckDB process PID — it returns the MuonTrap wrapper's PID.

---

### Dependencies

```elixir
# mix.exs
{:quackdb, "~> 0.7"},
# Optional — enable when packages are present:
{:ecto_sql, "~> 3.13"},    # Ecto adapter + migrations
{:explorer, "~> 0.11"},    # QuackDB.Explorer.insert_dataframe!/3
{:geo, "~> 4.1"}           # Geo struct encoding + QuackDB.Ecto.Spatial
```

DuckDB binary: `duckdb: :managed` downloads and verifies the official DuckDB 2.0 binary automatically (Linux/macOS). For custom installs set `duckdb: "/path/to/duckdb"`.

Mint 1.10+ is required (security: CVE-2026-82728, CVE-2026-82729).
