"""Offline public address calculator."""

import argparse
import json
from pathlib import Path

from .registry import ROOT, Profile, read_json, registry


def examples():
    for path in sorted((ROOT / "examples").rglob("manifest.json")):
        profile = Profile.load(path.parent)
        name = path.parent.relative_to(ROOT / "examples").as_posix()
        if profile.manifest.get("label", name) != name:
            raise ValueError("example label mismatch")
        yield name, profile


def predict(profile, args):
    if args.vector is not None:
        vectors = profile.vectors()
        if not 0 <= args.vector < len(vectors):
            raise ValueError("vector index out of range")
        inputs = vectors[args.vector]["inputs"]
    else:
        inputs = read_json(args.inputs)
    result = profile.predict(inputs)
    print(json.dumps(result.trace, indent=2) if args.trace else result.address)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list", help="show entries and their account type labels")
    commands.add_parser("verify", help="verify all registered types and comparison fixtures")
    path = commands.add_parser("path", help="show the exact labels for the offline signer")
    path.add_argument("label")
    path.add_argument("account", type=int)
    for command, description in (
        ("predict", "calculate a local address from public inputs"),
        ("example", "evaluate a comparison fixture outside the registry"),
    ):
        sub = commands.add_parser(command, help=description)
        sub.add_argument("label" if command == "predict" else "name")
        mode = sub.add_mutually_exclusive_group(required=True)
        mode.add_argument("--inputs", type=Path, help="JSON object of named public inputs")
        mode.add_argument("--vector", type=int, help="zero-based public test vector")
        sub.add_argument(
            "--trace", action="store_true", help="print hashes and intermediate addresses"
        )
    args = parser.parse_args()
    try:
        if args.command == "example":
            fixtures = dict(examples())
            if args.name not in fixtures:
                raise ValueError(f"expected one of: {', '.join(fixtures)}")
            return predict(fixtures[args.name], args)
        entries = registry()
        profiles = {label: p for group in entries.values() for label, p in group.items()}
        if args.command == "list":
            for entry, group in entries.items():
                print(entry)
                for label in group:
                    print("  " + label)
        elif args.command == "verify":
            for label, profile in profiles.items():
                print(f"{label}: {len(profile.vectors())} vectors OK")
            for name, profile in examples():
                print(f"example/{name}: {len(profile.vectors())} vectors OK")
        elif args.label not in profiles:
            raise ValueError("unknown label (see list)")
        elif args.command == "path":
            print(json.dumps(profiles[args.label].paths(args.account)))
        else:
            predict(profiles[args.label], args)
    except (ValueError, OSError, RecursionError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
