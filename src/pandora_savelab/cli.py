"""Pandora SaveLab entry point."""
import argparse
import json
from pathlib import Path
import sys

from . import __version__, cloud
from .offline import compare_files, inspect_file, verify_export


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="pandora", description=__doc__)
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="command", required=True)
    for name in ("inspect", "verify"):
        command = sub.add_parser(name)
        command.add_argument("path", type=Path)
    diff = sub.add_parser("diff")
    diff.add_argument("a", type=Path)
    diff.add_argument("b", type=Path)
    sub.add_parser("cloud-login")
    listing = sub.add_parser("cloud-list")
    listing.add_argument("--probe", action="store_true", help="probe listed titles read-only")
    export = sub.add_parser("cloud-export")
    export.add_argument("--title-id", required=True)
    export.add_argument("--out-dir", required=True, type=Path)
    return p


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        if args.command == "cloud-login":
            return cloud.run("login")
        if args.command == "cloud-list":
            return cloud.run("list", probe=args.probe)
        if args.command == "cloud-export":
            return cloud.run("export", title_id=args.title_id, out_dir=args.out_dir)
        if args.command == "inspect":
            report = inspect_file(args.path)
        elif args.command == "verify":
            report = verify_export(args.path)
        else:
            report = compare_files(args.a, args.b)
        print(json.dumps(report, indent=2, sort_keys=True))
        return 0 if report.get("ok", True) else 1
    except (OSError, ValueError) as exc:
        # Avoid echoing raw paths or malformed private data.
        print(f"Error: {exc if isinstance(exc, ValueError) else 'local file or process operation failed'}",
              file=sys.stderr)
        return 2
