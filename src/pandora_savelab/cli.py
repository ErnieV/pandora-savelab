"""Pandora SaveLab entry point."""
import argparse
import json
from pathlib import Path
import sys

from . import __version__, cloud, willowtree, headless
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
    stage = sub.add_parser('willowtree-stage', help='stage a verified local WSG candidate')
    stage.add_argument('backup', type=Path)
    stage.add_argument('--atom', required=True)
    stage.add_argument('--out-dir', required=True, type=Path)
    review = sub.add_parser('willowtree-review', help='compare the local edited copy')
    review.add_argument('directory', type=Path)
    for name in ('headless-inspect', 'headless-roundtrip'):
        command = sub.add_parser(name, help='run the separately built GPL parser locally')
        command.add_argument('save', type=Path)
        command.add_argument('--engine', type=Path, required=True)
    ui = sub.add_parser("ui", help="open local save manager and inventory workspace")
    ui.add_argument("--workspace", type=Path, default=Path.home()/".pandora-savelab")
    ui.add_argument("--engine", type=Path, default=Path("engines/willowtree-headless/bin/Release/net10.0/WillowTree.Headless.dll"))
    ui.add_argument("--port", type=int, default=0)
    ui.add_argument("--no-browser", action="store_true")
    return p


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        if args.command == "ui":
            from .ui import serve
            return serve(args.workspace, args.engine, args.port, not args.no_browser)
        if args.command in ("headless-inspect", "headless-roundtrip"):
            return headless.run(args.command.removeprefix("headless-"), args.save, args.engine)
        if args.command == "cloud-login":
            return cloud.run("login")
        if args.command == "cloud-list":
            return cloud.run("list", probe=args.probe)
        if args.command == "cloud-export":
            return cloud.run("export", title_id=args.title_id, out_dir=args.out_dir)
        if args.command == "willowtree-stage":
            report = willowtree.stage(args.backup, args.atom, args.out_dir)
        elif args.command == "willowtree-review":
            report = willowtree.review(args.directory)
        elif args.command == "inspect":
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
