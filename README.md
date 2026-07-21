# jsonfmt-cli

A standard-library formatter for JSON files. It parses a document, renders it
with a fixed indent, optionally sorts object keys, and rewrites the file in
place through a temporary file; the original bytes are copied to a `.bak`
sibling first.

python -m src.jsonfmt config.json --sort --in-place

`--check` exits 3 when a file is not formatted, 1 when the JSON is invalid,
and 2 when the file cannot be read or written. Tests run with
`python -m unittest discover -s tests`.
