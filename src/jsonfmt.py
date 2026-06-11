"""Pretty-print JSON documents and optionally sort their object keys.

The module deliberately keeps to the standard library. Reading, parsing,
rendering, and the in-place rewrite are separate functions so each step can
be tested on its own; the command line wrapper only wires them together and
maps failures to distinct exit codes.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Any

DEFAULT_INDENT = 2
DEFAULT_BACKUP_SUFFIX = ".bak"
EXIT_OK = 0
EXIT_PARSE_ERROR = 1
EXIT_IO_ERROR = 2
EXIT_DIFFERS = 3


class FormatError(Exception):
    """A recoverable failure with an exit code attached."""

    def __init__(self, message: str, status: int = EXIT_IO_ERROR) -> None:
        super().__init__(message)
        self.status = status


def read_source(path: Path) -> str:
    """Return the raw text of ``path`` or raise :class:`FormatError`."""
    try:
        return path.read_text(encoding="utf-8")
    except OSError as exc:
        raise FormatError(f"cannot read {path}: {exc}") from exc


def parse_document(text: str, path: Path) -> Any:
    """Parse ``text`` and report the first syntax error with its location."""
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise FormatError(
            f"invalid JSON in {path}: {exc.msg} at line {exc.lineno} column {exc.colno}",
            EXIT_PARSE_ERROR,
        ) from exc


def read_document(path: Path) -> Any:
    """Read and parse a single JSON file."""
    return parse_document(read_source(path), path)


def render_document(value: Any, indent: int = DEFAULT_INDENT, sort_keys: bool = False) -> str:
    """Serialise ``value`` with a trailing newline and optional key ordering."""
    if indent < 0:
        raise FormatError("indent must be zero or greater")
    text = json.dumps(value, indent=indent, sort_keys=sort_keys, ensure_ascii=False)
    return text + "\n"


def backup_path(path: Path, suffix: str = DEFAULT_BACKUP_SUFFIX) -> Path:
    """Return the sibling path used for the pre-rewrite copy."""
    if not suffix:
        raise FormatError("backup suffix must not be empty")
    return path.with_name(path.name + suffix)


def write_atomic(path: Path, text: str) -> None:
    """Write ``text`` to ``path`` through a temporary file in the same directory."""
    directory = path.parent
    handle = tempfile.NamedTemporaryFile(
        "w",
        encoding="utf-8",
        dir=directory,
        delete=False,
        newline="\n",
    )
    try:
        with handle:
            handle.write(text)
        os.replace(handle.name, path)
    except OSError as exc:
        try:
            os.unlink(handle.name)
        except OSError:
            pass
        raise FormatError(f"cannot write {path}: {exc}") from exc


def is_formatted(path: Path, indent: int = DEFAULT_INDENT, sort_keys: bool = False) -> bool:
    """Report whether the file already matches the rendered form."""
    text = read_source(path)
    return text == render_document(parse_document(text, path), indent=indent, sort_keys=sort_keys)


def format_file(
    path: Path,
    indent: int = DEFAULT_INDENT,
    sort_keys: bool = False,
    backup: bool = True,
    suffix: str = DEFAULT_BACKUP_SUFFIX,
) -> dict[str, Any]:
    """Rewrite ``path`` when its rendering differs, keeping a backup copy."""
    original = read_source(path)
    formatted = render_document(parse_document(original, path), indent=indent, sort_keys=sort_keys)
    result: dict[str, Any] = {
        "path": str(path),
        "changed": original != formatted,
        "written": False,
        "backup": None,
    }
    if not result["changed"]:
        return result
    if backup:
        target = backup_path(path, suffix)
        try:
            target.write_text(original, encoding="utf-8")
        except OSError as exc:
            raise FormatError(f"cannot write backup {target}: {exc}") from exc
        result["backup"] = str(target)
    write_atomic(path, formatted)
    result["written"] = True
    return result


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser used by the ``jsonfmt`` entry point."""
    parser = argparse.ArgumentParser(
        prog="jsonfmt",
        description="Pretty-print and optionally sort JSON files.",
    )
    parser.add_argument("files", nargs="+", type=Path, help="JSON files to inspect or rewrite")
    parser.add_argument("--sort", action="store_true", help="sort object keys alphabetically")
    parser.add_argument("--in-place", action="store_true", help="rewrite each file instead of printing it")
    parser.add_argument("--indent", type=int, default=DEFAULT_INDENT, help="spaces per nesting level")
    parser.add_argument("--no-backup", action="store_true", help="skip the backup copy during a rewrite")
    parser.add_argument("--backup-suffix", default=DEFAULT_BACKUP_SUFFIX, help="suffix for the backup copy")
    parser.add_argument("--check", action="store_true", help="exit with 3 when a file is not formatted")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run the command line interface and return a process exit code."""
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.indent < 0:
        parser.error("--indent must be zero or greater")
    status = EXIT_OK
    for path in args.files:
        try:
            if args.check:
                if not is_formatted(path, indent=args.indent, sort_keys=args.sort):
                    print(f"{path}: not formatted", file=sys.stderr)
                    status = EXIT_DIFFERS
                continue
            if args.in_place:
                result = format_file(
                    path,
                    indent=args.indent,
                    sort_keys=args.sort,
                    backup=not args.no_backup,
                    suffix=args.backup_suffix,
                )
                if result["changed"]:
                    note = f"backup {result['backup']}" if result["backup"] else "no backup"
                    print(f"{path}: rewritten ({note})", file=sys.stderr)
                else:
                    print(f"{path}: already formatted", file=sys.stderr)
            else:
                document = read_document(path)
                sys.stdout.write(render_document(document, indent=args.indent, sort_keys=args.sort))
        except FormatError as exc:
            print(f"jsonfmt: {exc}", file=sys.stderr)
            status = exc.status
    return status


if __name__ == "__main__":
    raise SystemExit(main())
