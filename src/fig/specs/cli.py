"""`fig spec lint|packet|targets`."""

from __future__ import annotations

import argparse
import json
import sys

from fig.specs.packet import packet_text
from fig.specs.source import UsageError, read_directory, read_limits
from fig.specs.spec import NotBuildable, Spec, UnknownItem


def _parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--spec", default="spec", metavar="DIR")
    common.add_argument("--config", metavar="FILE")
    common.add_argument("--json", action="store_true")
    parser = argparse.ArgumentParser(prog="fig spec")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("lint", parents=[common], help="check a spec")
    packet = commands.add_parser("packet", parents=[common], help="show the packet of an item")
    packet.add_argument("id")
    commands.add_parser("targets", parents=[common], help="list the targets of a spec")
    return parser


def main(argv: list[str]) -> int:
    try:
        args = _parser().parse_args(argv[1:])
    except SystemExit as stop:
        return int(stop.code or 0)
    try:
        spec = Spec(read_directory(args.spec), read_limits(args.config))
    except (UsageError, ValueError) as error:
        sys.stderr.write(f"error: {error}\n")
        return 2
    if args.command == "lint" or not spec.ok:
        return _print_report(spec, args.json)
    if args.command == "packet":
        return _print_packet(spec, args.id, args.json)
    return _print_targets(spec, args.json)


def _print_report(spec: Spec, as_json: bool) -> int:
    if as_json:
        print(json.dumps(spec.report()))
    else:
        for f in spec.findings:
            print(f"{f.file}:{f.line} {f.code} {f.item or '-'} {f.message}")
        print(f"ok: {len(spec.items)} items" if spec.ok else f"findings: {len(spec.findings)}")
    return 0 if spec.ok else 1


def _print_packet(spec: Spec, item_id: str, as_json: bool) -> int:
    try:
        packet = spec.packet(item_id)
    except UnknownItem:
        sys.stderr.write(f"error: UNKNOWN_ITEM {item_id} is not an item of the spec\n")
        return 2
    except NotBuildable:
        sys.stderr.write(f"error: NOT_BUILDABLE {item_id} is not a contract or screen\n")
        return 2
    sys.stdout.write(json.dumps(packet) + "\n" if as_json else packet_text(packet))
    return 0


def _print_targets(spec: Spec, as_json: bool) -> int:
    listing = spec.targets()
    if as_json:
        print(json.dumps(listing))
    else:
        for t in listing["targets"]:
            print(f"{t['id']} {t['module']} deps={','.join(t['deps']) or '-'}")
    return 0
