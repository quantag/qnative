# QNative for DuckDB

The extension `qnative` adds quantum functions to DuckDB's SQL. They are the same functions as in the
[Excel add-in](../excel/README.md) and the [PostgreSQL extension](../postgres/README.md), with the same names,
arguments and defaults, because all are adapters of one core (`bindings/core`). libqarm is linked into the
extension's file, so DuckDB needs nothing else.

```sql
LOAD 'qnative.duckdb_extension';                         -- DuckDB started with -unsigned

FROM qcounts('h 0; cx 0 1', shots := 1000);              -- a circuit measured: outcome, count
SELECT qaoa_agg(i, j, w) FROM cost;                      -- the bits that make a cost smallest (QAOA), from rows
SELECT qvqe('ZZ 1; XI 0.5', 'ry 0 p0; ry 1 p1');         -- {energy, parameters}
SELECT qnative();                                        -- what is loaded
```

The functions, the settings and what differs from PostgreSQL are on the documentation's page
[DuckDB extension](https://docs.qnative.site/runtimes/duckdb.html) (`docs/site/runtimes/duckdb.md`).

## How it is made

- **The C extension API.** `qnative_duckdb.c` uses DuckDB's C extension API, in its stable part of DuckDB 1.2
  (`duckdb_capi/`, DuckDB's own headers, MIT license). An extension built so is loaded by every later DuckDB, on
  one platform, so a release has five files and not one for each version of DuckDB. Nothing of DuckDB is needed to
  build. The Python package of DuckDB 1.2 on Linux calls its platform `linux_amd64_gcc4` and refuses a
  `linux_amd64` file, which is why the packages say DuckDB 1.3.
- **The footer.** A DuckDB extension is a shared library with 512 bytes after it: the platform, the API's
  version, the extension's version, room for a signature. `packaging/build_duckdb.py` appends it.
- **Not signed.** DuckDB loads only extensions signed by DuckDB (its core and community catalogs) unless it is
  started with `-unsigned`. The community catalog takes extensions whose source is public, and builds them
  itself; libqarm's source is not public.
- **Scalar functions, table functions, aggregates.** A function that gives one value, or a STRUCT, is a scalar
  function with a variant for each count of arguments (DuckDB's scalar functions take no arguments by name); NULL
  reaches the function and means the default. A function that gives rows is a table function with its optional
  arguments by name. An aggregate cannot share a scalar function's name: `qaoa_agg`, `qmolecule_agg`.
- **Threads.** DuckDB calls functions from many threads and the core keeps state (the config, the jobs sent, the
  random generator), so the adapter lets one call of the core run at a time.
- **Settings.** The stable API has no settings of an extension, so `qnative_backend()` and `qnative_config()` are
  functions, and what they set is the process's.

## Build and test

```
python3 packaging/build_duckdb.py --out dist --test --duckdb 1.3.0,latest
python3 -m tests.test_duckdb                              # builds the extension, uses this Python's duckdb package
```

`tests/test_duckdb.py` loads the extension in a real DuckDB and calls every function. It runs the same calls
through the Excel add-in and checks that both give the same numbers, and it sends a job from SQL to a stand-in for
IBM's REST API.

## Files

| file | |
|---|---|
| `qnative_duckdb.c` | the adapter: SQL values to the core's, results to values and rows, the settings |
| `duckdb_capi/duckdb.h`, `duckdb_extension.h` | DuckDB's C API, version 1.2.0 (MIT license, DuckDB Foundation) |
| `CMakeLists.txt` | the library; the footer is the packaging script's |
| `../core/qnative_core.h`, `../../qkernel/core/qnative_core.c` | the functions themselves, the same for every host |
