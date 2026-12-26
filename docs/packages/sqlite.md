# sqlite 1.0.0

A small SQLite client for Lumino **2.6.2**. Written entirely in Lumino, invoking
the existing **SQLite 3.38+ CLI** (`sqlite3`) through `systcm.exec`.
No custom DLL, Python runtime or implicit shell. Native Windows/Linux only.

```powershell
lpm install sqlite
sqlite3 --version
```

Install the SQLite CLI from [SQLite's official downloads](https://sqlite.org/download.html)
or your OS package manager and put the directory containing `sqlite3.exe`
(Windows) or `sqlite3` (Linux) on PATH. The module does not download tools.

```lmno
addm //sqlite,Console//
#[sqlite,Console]#.init()
var db:(string)="people.sqlite"
sqlite.execute(db,"CREATE TABLE IF NOT EXISTS people(id INTEGER PRIMARY KEY,name TEXT)")
sqlite.execute(db,"INSERT INTO people(name) VALUES(?1)",["Julien"])
var rows:(lst)=sqlite.query(db,"SELECT id,name FROM people ORDER BY id")
Console.println(rows)
var row:(any)=sqlite.queryOne(db,"SELECT * FROM people WHERE name=?1",["Julien"])
Console.println(row)
```

## API

| Function | Result |
| --- | --- |
| `available()` | Boolean: native SQLite CLI found |
| `version()` | CLI version string |
| `execute(database,sql,params=[],timeout_ms=30000)` | Process result dictionary; raises on error |
| `query(database,sql,params=[],timeout_ms=30000)` | List of row dictionaries; read-only database |
| `queryOne(database,sql,params=[],timeout_ms=30000)` | First row dictionary, or VOID |
| `transaction(database,statements,params=[],timeout_ms=30000)` | Execute a list of trusted SQL statements in one BEGIN IMMEDIATE/COMMIT process |

`execute` returns the systcm process result (including `stdout`, `stderr`,
`code`, `elapsed_ms`), not a persistent SQLite connection. `query`
uses SQLite's JSON output and Lumino's built-in data-only parser. Empty results
return `[]`. Use a single row-producing SQL statement per `query`, unique
column aliases, and `hex(blob_column)` when retrieving binary columns.
SQLite's 64-bit integers are supported; unrepresentable floats or integers
outside signed 64-bit are rejected. SQLite null becomes Lumino VOID.

## Parameter binding

Use numbered SQLite placeholders `?1`, `?2`, … and pass the values in order.
Parameters are **bound** by the real CLI's `.parameter` mechanism, not pasted
into SQL. Only generated numeric or hex expressions are used by the internal
parameter commands, including UTF-8 strings and byte buffers, so quotes,
newlines, and SQL punctuation in values cannot change the SQL statement.

```lmno
sqlite.execute(db,"INSERT INTO people(name) VALUES(?1)",["O'Reilly"])
sqlite.transaction(db,[
    "INSERT INTO people(name) VALUES(?1)",
    "INSERT INTO people(name) VALUES(?2)"
],["Alice","Bob"])
```

Supported bound value types: VOID (NULL), bool (0/1), int, finite float, string
(TEXT), bytes (BLOB). The same parameter list is available to each statement
in a transaction. The wrapper does not count placeholders in your SQL: supply
all referenced numbered parameters (SQLite may treat missing ones as NULL).
The CLI's parameter setup is checked before running any caller SQL: each
bound value must match the generated expression in both value and SQLite
type. SQLite 3.55.0 has a CLI regression where `.parameter` with `-bail`
can exit without diagnostics. The wrapper suspends `-bail` only for its
own generated parameter commands, immediately re-enables it, and checks
all bindings with a temporary SQL CHECK constraint. Caller SQL never runs
with bail disabled; SQLite safe mode remains enabled throughout.
Do not use string interpolation to build raw SQL from untrusted input.
Identifiers, query structure and statement lists are trusted SQL, not parameters.

## Boundaries

- One CLI subprocess per call; no persistent connection, cursor, or
  transaction across separate calls. Use `transaction` for multiple writes.
  Under normal SQL usage, `-bail` causes an uncommitted transaction to roll
  back on failure. Do not put transaction-control statements (BEGIN, COMMIT,
  ROLLBACK, etc.) into the statement list.
- `:memory:` databases exist only for the lifetime of a single invocation;
  use a regular database file across calls.
- CLI dot commands in raw SQL are rejected, user startup files are disabled,
  CLI safe mode is enabled, and queries open the database read-only. A fresh
  random temporary directory and empty startup file replace user CLI settings.
  Safe mode
  may restrict some SQL extensions, attached databases and filesystem
  operations. This is not an SQL sandbox: execute only trusted raw SQL and
  choose the intended database path (URI paths are rejected).
- Command-line size limit 12,000 bytes (including parameter encodings and checks), 64
  parameters, timeout 1–600,000 ms, native output cap 8 MiB. On timeout, SQL
  error or truncation it raises rather than returning an incomplete result.
  Some writes may already be committed if a non-transactional call fails.
- Values and SQL are subprocess arguments; avoid using this wrapper for
  confidential data if local process inspection is a concern.

Test: `python test.py /path/to/lumino` with this package installed and SQLite
CLI on PATH. The test uses a disposable database, verifies real parameter
bindings, checks rollback, probes the SQLite 3.55.0 CLI compatibility path (including
failed/missing/type-mismatched bindings), and independently reads
the result using Python's standard SQLite binding.
