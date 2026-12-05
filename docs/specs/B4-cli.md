# B4. CLI: sim, convert and ingest

**Item:** [roadmap.md#b4](../roadmap.md)  **Status:** draft

## Goal

`canopy sim` runs the Harbour Café simulator (B14) and loads its spans into the event log through `ingest()` (B3) with no files in between. `canopy convert` and `canopy ingest` do the same for file-based converters (B2, B13), either via a spans JSONL file or in one step (`--ingest`). The CLI moves to Typer, keeping `canopy verify` and the Phase 2–3 subcommand stubs in place.

## Context

- Roadmap item B4; together with B14 and B3, this is the Phase 1 exit.
- Depends on: [B3-ingest.md](B3-ingest.md) (`ingest`, `event_rows`, `IngestResult`, `IngestError`, `DEFAULT_BATCH_SIZE`, built) and [B14-simulator.md](B14-simulator.md) (`canopy.sim.run`, agreed); B2 (`coffeebench`) and B13 (`agent_town`) are stretch stubs.
- Existing files: `pipeline/canopy/cli.py` (currently `argparse`, with `verify` implemented), `pipeline/canopy/spans.py` (`Business`, `Span`), `pipeline/canopy/verify.py` (`verify`, `client_from_env`), `pipeline/pyproject.toml`, `README.md`.
- Sequencing: `cli.py` imports `canopy.sim`, `canopy.ingest`, `canopy.verify` and converter modules lazily inside each command. `canopy --help` stays fast, and `canopy ingest` and `canopy verify` work immediately on top of B3 even before B14 or B2 are built.
- Phase 2–3 commands ([B5-ontology-rules.md](B5-ontology-rules.md) `classify`, B6/B10 `link`, B7/B8 `flag`) will replace their placeholder commands on the same Typer `app`.

## Interface

### Dependency and entry point (`pipeline/pyproject.toml`)

- Add `"typer>=0.12"` to `[project.dependencies]`.
- Keep `[project.scripts]` as `canopy = "canopy.cli:main"`.

### Spans JSONL helpers (`pipeline/canopy/spans.py`)

Added beside `Span` and `Business` using only stdlib and Pydantic (so sources that import only `canopy.spans` pull in no extra dependencies):

```python
class SpansFileError(ValueError):
    """Malformed spans JSONL file; message names the file path and 1-based line."""

def write_spans(path: Path, business: Business, spans: Iterable[Span]) -> int:
    """Write Business on line 1 and one Span per line after; returns span count.
    Creates parent directories if needed, writes via a temporary file in path.parent,
    and atomically replaces path on success."""

def read_spans(path: Path) -> tuple[Business, list[Span]]:
    """Read a spans JSONL file; raises SpansFileError on empty or malformed input."""
```

File format (UTF-8 JSON Lines, `\n` endings):
- First non-blank line: `business.model_dump_json()`. Extra fields attached to `Business` (`ConfigDict(extra="allow")`) are preserved on round-trip and ignored by `ingest()`.
- Each subsequent non-blank line: `span.model_dump_json()`.
- Blank or whitespace-only lines are ignored when reading, while physical 1-based line numbers are preserved for error reporting.
- `write_spans` serialises Pydantic models as given without running `event_rows()` validation (so converter output can still be inspected even if ingest later rejects it).

### CLI (`pipeline/canopy/cli.py`)

```python
app = typer.Typer(
    name="canopy",
    help=__doc__,
    no_args_is_help=True,
)

class Source(str, Enum):
    coffeebench = "coffeebench"
    agent_town = "agent_town"

def main() -> None:
    app()
```

Subcommands registered on `app`:

| Command | Arguments and options | Purpose |
|---|---|---|
| `sim` | `[--dry-run] [--batch-size N]` | Run `canopy.sim.run()` and pass `(business, spans)` straight to `ingest()` in memory (no file in between) |
| `convert` | `<source> <run_dir> [-o/--output FILE] [--ingest] [--batch-size N]` | Run a converter on `<run_dir>`, writing JSONL (`-o`) and/or ingesting straight into the event log (`--ingest`) |
| `ingest` | `<spans_file> [--dry-run] [--batch-size N]` | Read `(business, spans)` from `<spans_file>` via `read_spans()` and pass them to `ingest()` |
| `verify` | `[--business ID] [--head HASH ...]` | Re-walk the hash chain in Python and check pinned and cited heads (migrated unchanged from B0) |
| `classify`, `link`, `flag` | *(placeholders)* | Registered so `canopy --help` lists all seven commands; exit `1` with a "not implemented yet" message |

Option details:
- `--batch-size`: integer, default `500` (`canopy.ingest.DEFAULT_BATCH_SIZE`), `min=1`. Forwarded to `ingest(..., batch_size=batch_size)`.
- `--dry-run` (on `sim` and `ingest`): boolean flag, default `False`. Runs `event_rows(business, spans)` locally without reading Supabase env vars or writing to the database.
- `convert`: `<source>` is a `Source` enum (`coffeebench` or `agent_town`); `<run_dir>` is an existing readable directory (`exists=True, file_okay=False, dir_okay=True, readable=True`); `-o/--output` is an optional destination file `Path` (`dir_okay=False`); `--ingest` is a boolean flag. At least one of `--output` or `--ingest` must be supplied.
- `ingest`: `<spans_file>` is an existing readable file (`exists=True, file_okay=True, dir_okay=False, readable=True`).
- `verify`: `--business` (`str | None = None`) and repeatable `--head` (`list[str] | None = None`, `metavar="HASH"`), matching B0's exact flags.
- Placeholders (`classify`, `link`, `flag`): configured with `context_settings={"allow_extra_args": True, "ignore_unknown_options": True}` so passing future flags (e.g. `canopy classify harbour`) still reports "not implemented yet" rather than an argument-parsing error.

### Converter contract (B2, B13)

Each converter module mapped in `CONVERTERS` (`canopy.converters.coffeebench`, `canopy.converters.agent_town`) exports:

```python
def convert(run_dir: Path) -> tuple[Business, Iterator[Span]]: ...
```

This matches `canopy.sim.run()` so `canopy convert` receives the `Business` (with its agents and parties) alongside the spans.

### Database and environment

- `cli.py` never writes to Supabase directly; every write goes through `canopy.ingest.ingest()` (which uses `client_from_env(require_service_key=True)`), and `verify` reads through `canopy.verify.verify()`.
- Environment variables (`SUPABASE_URL`, `SUPABASE_SERVICE_KEY`, or `SUPABASE_ANON_KEY` for `verify`) are read from `os.environ`, matching `verify.py`. `README.md` documents `uv run --env-file ../.env canopy ...` alongside `export`.

## Behaviour

### `write_spans(path, business, spans)` and `read_spans(path)`

1. `write_spans`:
   - Create `path.parent` if it does not exist (`mkdir(parents=True, exist_ok=True)`).
   - Open a temporary file in `path.parent` (UTF-8, `\n` newlines).
   - Write `business.model_dump_json() + "\n"`, then iterate `spans` once and write `span.model_dump_json() + "\n"` for each, counting spans.
   - Close and atomically move into place with `os.replace(tmp_path, path)`.
   - On any exception mid-write (for example, a converter raising while iterating), unlink the temporary file and re-raise; `path` is left untouched.
   - Return the number of spans written.
2. `read_spans`:
   - Open `path` as UTF-8 (`FileNotFoundError` / `IsADirectoryError` propagate normally for direct Python callers; the CLI checks the path upfront via Typer).
   - Scan physical lines with 1-based line numbers (`enumerate(f, start=1)`), skipping lines where `line.strip() == ""`.
   - If no non-blank line exists, raise `SpansFileError(f"{path}: empty spans file")`.
   - Validate the first non-blank line with `Business.model_validate_json(line)`. On `ValidationError`, raise `SpansFileError(f"{path}:{lineno}: invalid business: ...")`.
   - Validate every remaining non-blank line with `Span.model_validate_json(line)`. On `ValidationError`, raise `SpansFileError(f"{path}:{lineno}: invalid span: ...")`.
   - Return `(business, spans)`. A file containing only a valid `Business` line returns `(business, [])`.

### `canopy sim`

1. Lazily import `canopy.sim`. If `ModuleNotFoundError` is raised with `e.name == "canopy.sim"`, print `canopy sim: not implemented yet (B14)` to stderr and exit `1`. (Do not mask missing transitive imports inside `canopy.sim`.)
2. Call `business, spans = canopy.sim.run()`. Never write an intermediate file.
3. If `--dry-run`: call `rows = event_rows(business, spans)`, print `<business.id>: <len(rows)> spans valid (dry run, nothing written)` to stdout, and exit `0`.
4. Otherwise: call `result = ingest(business, spans, batch_size=batch_size)`, print `<business.id>: <sent> sent, <inserted> inserted, <skipped> skipped, <late> late` to stdout, and exit `0`.

### `canopy ingest`

1. Read `business, spans = read_spans(spans_file)`.
2. If `--dry-run`: call `rows = event_rows(business, spans)`, print `<business.id>: <len(rows)> spans valid (dry run, nothing written)` to stdout, and exit `0`.
3. Otherwise: call `result = ingest(business, spans, batch_size=batch_size)`, print `<business.id>: <sent> sent, <inserted> inserted, <skipped> skipped, <late> late` to stdout, and exit `0`.

### `canopy convert`

1. Require `output is not None or do_ingest`; if neither is set, raise `typer.BadParameter("pass --output/-o, --ingest, or both")` (exit `2`).
2. Lazily import the module for `source` from `CONVERTERS` and call `business, spans_iter = mod.convert(run_dir)`. If `NotImplementedError` is raised, print `canopy convert <source.value>: not implemented yet (<detail>)` to stderr and exit `1`.
3. Branch on `--output` and `--ingest`:
   - **Both `--output` and `--ingest`:** materialise `spans = list(spans_iter)` once, write via `write_spans(output, business, spans)`, print `<source.value>: wrote <n> spans for <business.id> to <output>`, then call `ingest(business, spans, batch_size=batch_size)` and print `<business.id>: <sent> sent, <inserted> inserted, <skipped> skipped, <late> late`. Writing first ensures the JSONL file stays available for inspection if `ingest()` raises `IngestError`.
   - **Only `--output`:** stream `spans_iter` straight to `write_spans(output, business, spans_iter)` and print `<source.value>: wrote <n> spans for <business.id> to <output>`.
   - **Only `--ingest`:** pass `spans_iter` straight to `ingest(business, spans_iter, batch_size=batch_size)` with no file written, and print `<business.id>: <sent> sent, <inserted> inserted, <skipped> skipped, <late> late`.

### `canopy verify`

Identical behaviour to B0: lazily import `canopy.verify.verify`, call `verify(business, head or ())`, print one summary line per business, any problem lines, and `"ok"` or `"<n> problem(s)"`, returning exit `0` when `report.ok` and `1` otherwise. Missing-env `RuntimeError` from `client_from_env()` is printed to stderr with exit `1`, matching the other commands.

### Errors and exit codes

Expected operational failures are printed to stderr via `typer.echo(..., err=True)` without a Python traceback:

| Condition | Stderr / stdout | Exit code |
|---|---|---|
| Success (`sim`, `convert`, `ingest`, or `verify` ok) | Summary line(s) on stdout | `0` |
| `verify` finds chain or head problems | Report on stdout (same as B0) | `1` |
| `IngestError` (validation failure before any DB write) | `str(err)` on stderr (every problem in `.problems`) | `1` |
| `SpansFileError` (empty or malformed JSONL) | `str(err)` on stderr (`<path>:<line>: ...`) | `1` |
| `RuntimeError` from `client_from_env()` (missing env vars) | `str(err)` on stderr | `1` |
| `NotImplementedError` (stub converter) or missing `canopy.sim` | Clean "not implemented yet" message on stderr | `1` |
| Placeholder command (`classify`, `link`, `flag`) | `canopy <name>: not implemented yet (...)` on stderr | `1` |
| CLI usage error (bad flag/source, missing path, `--batch-size < 1`, `convert` without `-o` or `--ingest`) | Typer usage error on stderr | `2` |

Unexpected exceptions (network errors, PostgREST errors, bugs in a converter or simulator) are not caught and surface with their traceback.

### Edge cases

- **Re-running `canopy sim` or `canopy ingest`:** second run prints `<id>: <n> sent, 0 inserted, <n> skipped, 0 late` and exits `0`.
- **Zero-span JSONL file (valid `Business` header only):** `read_spans` returns `(business, [])`; `canopy ingest` upserts the business, agents and parties and prints `<id>: 0 sent, 0 inserted, 0 skipped, 0 late` (matching B3).
- **Naive timestamps in JSONL:** Pydantic keeps naive ISO-8601 strings naive on `Span.start_time`; `event_rows()` rejects them with `IngestError` rather than silently assuming UTC.
- **Bare `canopy` with no arguments:** `no_args_is_help=True` prints help (all seven commands).

## Decisions

| Question | Decision | Why |
|---|---|---|
| CLI framework | Typer (`typer>=0.12`) | Type-safe flags, clean `--help`, built-in `Path`/enum/`min=1` validation, and `typer.testing.CliRunner` for offline tests |
| `canopy ingest` signature | `canopy ingest <spans_file>` (drops `<business>` from the early roadmap draft) | Line 1 of the JSONL file carries the `Business` object (`id`, `name`, `agents`, `parties`); a separate `<business>` arg is redundant |
| Whether `convert` and `ingest` run as one command | Yes: `canopy convert <source> <run_dir> --ingest` (with `-o` optional, at least one required) | Avoids an extra top-level command while letting converters stream straight to `ingest()` in memory or write a reusable JSONL file |
| Spans file format | UTF-8 JSONL: line 1 `Business`, lines 2…N `Span` | Matches B3's note, streams line by line, round-trips Pydantic models (including `Business` extra fields) without wrapper boilerplate |
| Where `read_spans` / `write_spans` live | `pipeline/canopy/spans.py` | Keeps `cli.py` thin and makes the format reusable in tests and scripts without pulling in Typer or adding dependencies to `canopy.spans` |
| Atomic write in `write_spans` | Temp file in `path.parent` + `os.replace` | A converter failing mid-run never leaves a truncated `spans.jsonl` behind |
| Converter return type | `convert(run_dir: Path) -> tuple[Business, Iterator[Span]]` | Aligns B2 and B13 with `canopy.sim.run()` and B3's `ingest(business, spans)` |
| Lazy imports in `cli.py` | Import `sim`, `ingest`, `verify` and converters inside command handlers | Keeps `--help` instant and lets `canopy ingest` / `canopy verify` work before B14 or B2 exist |
| `--dry-run` on `sim` and `ingest` | Runs `event_rows(business, spans)` offline | Lets a contributor validate simulator or converter output against B3's rules with no database or env vars |
| `.env` loading | Keep reading `os.environ` only; document `uv run --env-file ../.env canopy ...` in `README.md` | Consistent with `verify.py`, avoids adding `python-dotenv`, and avoids silently pulling a local `.env` into tests |

Constraints this puts on other specs:
- **B2 (`coffeebench.py`) and B13 (`agent_town.py`):** export `convert(run_dir: Path) -> tuple[Business, Iterator[Span]]` (updated in [roadmap.md](../roadmap.md)).
- **B5, B6, B7, B8, B10:** replace the placeholder `@app.command()` handlers for `classify`, `link` and `flag` in `pipeline/canopy/cli.py`.
- **B14 (`canopy.sim`):** unchanged — exports `run() -> tuple[Business, list[Span]]` and never imports `ingest` or `cli`.

## Test plan

`pipeline/tests/test_smoke.py`:
- Update `test_cli_lists_commands` to invoke `cli.app` via `typer.testing.CliRunner` with `["--help"]` and assert all seven command names appear in output.

`pipeline/tests/test_cli.py` (offline, `CliRunner` with monkeypatched `sim.run`, fake converter, and stubbed `ingest`/`verify`):
- **JSONL helpers (`write_spans` / `read_spans`):**
  - Round-trip of `Business` (including extra fields such as `channels`) and multiple `Span`s preserves all fields and timezone-aware `start_time`.
  - Zero-span file (valid `Business` line only) round-trips to `(business, [])`.
  - Blank lines are skipped while preserving accurate 1-based physical line numbers on errors.
  - Error cases: empty/whitespace-only file, invalid JSON on line 1, `Span` JSON on line 1 (invalid `Business`), invalid `Span` on line 3 — each raises `SpansFileError` naming path and line number.
  - Mid-iteration failure in `write_spans` cleans up the temp file and leaves any existing target file intact.
- **`canopy sim`:**
  - Happy path invokes `canopy.sim.run()` then `ingest(business, spans, batch_size=500)` with no file created, prints summary counts, exits `0`.
  - `--batch-size 50` forwards `batch_size=50`; `--batch-size 0` exits `2`.
  - `--dry-run` validates via `event_rows()` without calling `ingest()` or needing env vars, prints valid count, exits `0`; invalid spans exit `1` with every problem on stderr.
  - `IngestError`, missing-env `RuntimeError`, and missing `canopy.sim` (`ModuleNotFoundError(name="canopy.sim")`) each print a clean stderr message and exit `1`.
- **`canopy ingest`:**
  - Happy path reads a temp JSONL file and calls `ingest()`, prints summary counts, exits `0`.
  - `--dry-run` validates offline without calling `ingest()`; `--batch-size` forwarded.
  - Malformed JSONL exits `1` naming file and line, and never calls `ingest()`.
  - Missing file path exits `2`.
- **`canopy convert`:**
  - `-o spans.jsonl` writes a valid JSONL file readable by `read_spans()`, prints write summary, exits `0`.
  - `--ingest` passes `(business, spans)` straight to `ingest()` with no file written, exits `0`.
  - `-o spans.jsonl --ingest` handles a one-shot generator: writes the file and ingests the same spans.
  - Neither `-o` nor `--ingest` exits `2`; unknown `<source>` exits `2`; missing `<run_dir>` exits `2`.
  - Stub converter raising `NotImplementedError` prints a clean message to stderr and exits `1`.
- **`canopy verify`:**
  - Forwards `--business` and repeatable `--head` to `canopy.verify.verify()`; prints summary lines; exits `0` when `report.ok` and `1` when `report.problems` is non-empty; missing-env `RuntimeError` exits `1` cleanly.
- **Placeholders:** `classify`, `link`, `flag` (with and without extra args) exit `1` and mention "not implemented yet".

`pipeline/tests/test_cli_db.py` (marked `db`, skipped without `SUPABASE_URL` and `SUPABASE_SERVICE_KEY`):
- `canopy ingest` on a temp JSONL file with a fresh `test-cli-<random>` business id inserts all spans; a second run prints `0 inserted`; `canopy verify --business <id>` exits `0`.
- Once B14 is built: `canopy sim` loads `harbour-sim`, `canopy verify --business harbour-sim` exits `0`, and a second `canopy sim` reports `0 inserted`.

Manual check (Phase 1 exit, once B14 is built):
- Run `uv run --env-file ../.env canopy sim`, then `uv run --env-file ../.env canopy verify --business harbour-sim`, then `uv run --env-file ../.env canopy sim` again (0 inserted), and confirm `harbour-sim` events appear in `v_trace` and the app.

## Out of scope

- Implementing the Harbour Café simulator (B14) or the CoffeeBench / Agent Town converters (B1, B2, B13).
- Implementing `classify` (B5), `link` (B6, B10), `flag` (B7, B8), the tamper demo (B11) and the end-to-end demo script (B12).
- Reading spans from stdin (`-`), writing to stdout, or streaming from a live OTel collector.
- Auto-loading `.env` inside Python (`python-dotenv`).
