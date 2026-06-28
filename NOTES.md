# Design notes

## Scope

The utility answers one question: what does this JSON file look like when
rendered canonically? Everything else follows from that.

## Decisions

- Parsing uses `json.loads` with default settings, so duplicate keys keep the
  last value and numbers round-trip through `float` where Python does the same.
- Key ordering is delegated to `json.dumps(sort_keys=True)`; the recursive
  comparison is part of the encoder and does not need a second traversal.
- Rewrites go through `tempfile.NamedTemporaryFile` plus `os.replace`, so a
  reader never observes a partially written file on the same filesystem.
- The backup copy is written before the replacement and stores the original
  bytes verbatim, including any trailing whitespace.
- Exit codes separate user error (1: parse), environment error (2: I/O), and
  drift (3: `--check` found a difference), which keeps shell wrappers simple.

## Known limits

- JSON with a top-level scalar is accepted; some formatters reject it.
- Comments are not supported, since they are not part of the JSON grammar.
- Files are read whole into memory; documents larger than a few hundred
  megabytes are out of scope.
