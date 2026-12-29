"""Pandora SaveLab entry point."""
import argparse
import json
from pathlib import Path
import sys

from . import __version__, cloud, willowtree, headless
from .offline import compare_files, inspect_file, verify_export, ValidationError
from .editor_engine import EngineConfig, select_adapter, FORMATS


def engine_options(command):
    command.add_argument('--bl3-python', type=Path, help='Python interpreter in reviewed BL3 venv')
    command.add_argument('--gibbed-engine', type=Path, help='locally built Gibbed.Headless.dll')
    command.add_argument('--gibbed-libraries', type=Path, help='reviewed local BL2 Gibbed library directory')
    command.add_argument('--tps-libraries', type=Path, help='separate reviewed local TPS Gibbed library directory')


def config_for(args):
    def expand(path): return path.expanduser().absolute() if path else None
    return EngineConfig(expand(args.bl3_python), expand(args.gibbed_engine), expand(args.gibbed_libraries), expand(args.tps_libraries))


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
    check = sub.add_parser("ps01-check", help="compare two private exports and produce a redacted PS-01 report")
    check.add_argument("first", type=Path)
    check.add_argument("second", type=Path)
    check.add_argument("--engine", type=Path)
    check.add_argument("--atom-first")
    check.add_argument("--atom-second")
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
    for action in ("native-inspect", "native-roundtrip"):
        command = sub.add_parser(action, help="explicit local native-engine operation")
        command.add_argument("save", type=Path)
        command.add_argument("--format", required=True, choices=FORMATS[1:])
        engine_options(command)
    gear = sub.add_parser("gear-check", help="decode a private BL1 text code and check local reference evidence")
    gear.add_argument("--engine", type=Path, required=True)
    gear.add_argument("--workspace", type=Path, default=Path.home()/".pandora-savelab")
    gear.add_argument("--format", choices=("willowtree-bl1-text-v4","willowtree-bl1-text-v6"), required=True)
    gear.add_argument("--kind", choices=("weapon","item"), required=True)
    gear.add_argument("--edition", default="", help="Exact local catalog edition label (not verified)")
    ui = sub.add_parser("ui", help="open local save manager and inventory workspace")
    ui.add_argument("--workspace", type=Path, default=Path.home()/".pandora-savelab")
    ui.add_argument("--engine", type=Path, default=Path("engines/willowtree-headless/bin/Release/net10.0/WillowTree.Headless.dll"))
    engine_options(ui)
    ui.add_argument("--port", type=int, default=0)
    ui.add_argument("--no-browser", action="store_true")
    return p


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        if args.command == "gear-check":
            from .gear_exchange import check_code, MAX_INPUT
            raw = sys.stdin.buffer.read(MAX_INPUT + 1)
            if len(raw) > MAX_INPUT:
                raise ValidationError("Exchange input exceeds size limit.")
            try:
                code = raw.decode("utf-8")
            except UnicodeError:
                raise ValidationError("Invalid UTF-8 exchange code.") from None
            report = check_code(args.workspace, args.engine, args.format, args.kind, code, args.edition)
            print(json.dumps(report, indent=2))
            return 0  # evidence collected; not validation success
        if args.command == "ps01-check":
            from .ps01 import check_pair
            report = check_pair(args.first,args.second,engine=args.engine,
                                atom_first=args.atom_first,atom_second=args.atom_second)
            print(json.dumps(report,indent=2,sort_keys=True))
            return 0 if report["status"] == "offline-evidence-collected" else 1
        if args.command == "ui":
            from .ui import serve
            return serve(args.workspace, args.engine, args.port, not args.no_browser, config_for(args))
        if args.command in ("native-inspect", "native-roundtrip"):
            import subprocess
            if not args.save.is_file() or args.save.stat().st_size > 16 * 1024 * 1024:
                raise ValidationError("Provide a native save up to 16 MiB.")
            info = inspect_file(args.save)
            adapter = select_adapter(info['signature_hint'], Path('unused.dll'), config_for(args), args.format)
            if adapter is None:
                raise ValidationError("No compatible native adapter selected.")
            try:
                native = adapter.inspect(args.save, args.command.removeprefix('native-'))
            except subprocess.TimeoutExpired:
                raise ValidationError("Backend timed out.") from None
            report = adapter.project(native) if args.command == 'native-inspect' else native
            print(json.dumps(report, indent=2))
            return 0 if report.get('identical', True) else 1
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
