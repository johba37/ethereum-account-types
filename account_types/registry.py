"""Load pinned manifests and check their public test vectors."""

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path

from jsonschema import Draft202012Validator

from .calculator import calculate, raw

ROOT = Path(__file__).resolve().parents[1]
LABEL = re.compile(r"[a-z0-9][a-z0-9.-]*/[a-z0-9][a-z0-9._-]*")


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key {key}")
        result[key] = value
    return result


def read_json(path, expected=None):
    if path.stat().st_size > 256 * 1024:
        raise ValueError(f"oversized file {path.name}")
    data = path.read_bytes()
    if expected is not None and hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"manifest digest mismatch at {path}")
    obj = json.loads(
        data, object_pairs_hook=unique, parse_float=reject_number, parse_constant=reject_number
    )
    return obj


def reject_number(value):
    raise ValueError(f"expected integer, got {value}")


def check_shape(data, fields):
    if not isinstance(data, dict) or set(data) != set(fields):
        raise ValueError(f"expected fields {fields}")


def validate_manifest(data):
    validator = Draft202012Validator(read_json(ROOT / "schema.json"))
    error = next(validator.iter_errors(data), None)
    if error:
        raise ValueError(f"manifest {error.json_path}: {error.message[:180]}")
    if type(data["version"]) is not int:
        raise ValueError("invalid version")
    derived = [v["derivation"]["scheme"] for v in data["inputs"].values() if "derivation" in v]
    if data["kind"] == "account":
        if not LABEL.fullmatch(data["label"]) or sorted(derived) not in (
            ["ML-DSA-65"],
            ["erc-8499/lean-sphincs-v1"],
            ["erc-8499/lean-sphincs-v1", "secp256k1"],
        ):
            raise ValueError("invalid type label or unsupported initial schemes")
    elif derived:
        raise ValueError("address-only example cannot assign a derivation")


@dataclass(frozen=True)
class Profile:
    folder: Path
    manifest: dict
    code: bytes | None

    @classmethod
    def load(cls, folder, expected=None):
        data = read_json(folder / "manifest.json", expected)
        validate_manifest(data)
        code = None
        if "creationCodeKeccak256" in data:
            filename = folder / "creation.hex"
            if filename.stat().st_size > 2 * 65536 + 3:
                raise ValueError("oversized creation code")
            code = raw(filename.read_text().strip())
        return cls(folder, data, code)

    def predict(self, inputs):
        return calculate(self.manifest, inputs, self.code)

    def paths(self, account):
        if type(account) is not int or not 0 <= account < 2**256:
            raise ValueError("invalid account number")
        result = {}
        for name, spec in self.manifest["inputs"].items():
            if "derivation" in spec:
                rule = spec["derivation"]
                if rule["scheme"] == "secp256k1":
                    if account >= 2**31:
                        raise ValueError("account exceeds BIP-32 child index range")
                    result[name] = rule["path"].format(account=account)
                    continue
                result[name] = [
                    "SLIP-0028",
                    "60",
                    str(account),
                    self.manifest["label"],
                    rule["scheme"],
                    str(rule["keyIndex"]),
                    *rule["inputLabels"],
                ]
        return result

    def vectors(self):
        vectors = read_json(self.folder / "vectors.json")
        if not isinstance(vectors, list) or not vectors:
            raise ValueError("expected at least one test vector")
        seen = set()
        for v in vectors:
            fields = {"inputs", "expected"}
            if self.manifest["kind"] == "account":
                fields |= {"account", "paths"}
            check_shape(v, fields)
            if "account" in v and self.paths(v["account"]) != v["paths"]:
                raise ValueError("derivation path mismatch")
            result = self.predict(v["inputs"])
            if result.trace != v["expected"]:
                raise ValueError(f"vector {len(seen)} mismatch in {self.folder.name}")
            if result.address in seen:
                raise ValueError("duplicate vector address")
            seen.add(result.address)
        return vectors


def registry(root=ROOT):
    """Return one group per deployment configuration, keyed by its catalog ID."""
    data = read_json(root / "registry.json")
    check_shape(data, {"version", "entries"})
    if (
        type(data["version"]) is not int
        or data["version"] != 2
        or not isinstance(data["entries"], dict)
        or not data["entries"]
    ):
        raise ValueError("invalid or empty registry")
    groups = {}
    folders = set()
    for entry, config in data["entries"].items():
        check_shape(config, {"types"})
        if (
            not LABEL.fullmatch(entry)
            or not isinstance(config["types"], dict)
            or not config["types"]
        ):
            raise ValueError("invalid or empty registry entry")
        if not (root / "entries" / entry / "README.md").is_file():
            raise ValueError(f"missing specification for {entry}")
        groups[entry] = {}
        for label, digest in config["types"].items():
            if (
                not LABEL.fullmatch(label)
                or label in data["entries"]
                or not isinstance(digest, str)
                or not re.fullmatch("[0-9a-f]{64}", digest)
            ):
                raise ValueError("invalid type label or digest")
            folder = root / "types" / label
            if folder in folders or not folder.resolve().is_relative_to((root / "types").resolve()):
                raise ValueError("duplicate or misplaced account type")
            profile = Profile.load(folder, digest)
            if profile.manifest.get("label") != label:
                raise ValueError(f"label mismatch for {label}")
            groups[entry][label] = profile
            folders.add(folder)
    if {p.parent for p in (root / "types").rglob("manifest.json")} != folders:
        raise ValueError("unlisted account type")
    return groups
