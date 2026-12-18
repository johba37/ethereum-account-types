"""Reproduce the two proposed paths with the pinned signer and public test words."""

import hashlib
import hmac
import json
import shutil
import subprocess
import sys
from pathlib import Path

from Crypto.Hash import keccak

ROOT = Path(__file__).resolve().parents[1]
WORDS = "abandon " * 23 + "art"
SCHEME = "erc-8499/lean-sphincs-v1"
REVISION = "79f5ff35279a9925965e460dd00649b293465926"


def derive(label):
    master = hashlib.pbkdf2_hmac("sha512", WORDS.encode(), b"mnemonic", 2048)
    node = hmac.digest(b"Symmetric key seed", master, "sha512")
    path = ["SLIP-0028", "60", "0", label, SCHEME, "0", "seed"]
    for component in path:
        node = hmac.digest(node[:32], b"\x00" + component.encode("ascii"), "sha512")
    return node[32:], path


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions for the fixture checks")
    checkout = Path(sys.argv[1]).resolve() / "lib/lean-sphincs"
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=checkout, text=True)
    if head.strip() != REVISION:
        raise ValueError(f"expected lean-sphincs at {REVISION}")
    sys.path.insert(0, str(checkout / "evm"))
    import sphincs

    # Use native hash implementations for the pinned reference key generator.
    # Check the two sponges against upstream before deriving the fixtures.
    def k256(data):
        return keccak.new(digest_bits=256, data=data).digest()

    def shake(data, length):
        return hashlib.shake_256(data).digest(length)

    assert k256(b"test") == sphincs.keccak256(b"test")
    assert shake(b"test", 50) == sphincs.shake256(b"test", 50)
    sphincs.keccak256, sphincs.shake256 = k256, shake
    ec_path = "m/44'/60'/0'/0/0"
    cast = shutil.which("cast") or str(Path.home() / ".foundry/bin/cast")
    owner = subprocess.check_output(
        [cast, "wallet", "address", "--mnemonic", WORDS, "--mnemonic-derivation-path", ec_path],
        text=True,
    ).strip()
    for variant in ("pq", "hybrid"):
        label = f"erc-8499/lean-v1-{variant}"
        vectors = json.loads((ROOT / "types" / label / "vectors.json").read_text())
        seed, labels = derive(label)
        public, _ = sphincs.keygen(seed, sphincs.STANDARD)
        for vector in vectors:
            assert vector["account"] == 0 and vector["paths"]["key"] == labels
            assert vector["inputs"]["key"] == "0x" + public.hex()
            if variant == "hybrid":
                assert vector["paths"]["owner"] == ec_path
                assert vector["inputs"]["owner"] == owner
        print(label, "public inputs matched")


if __name__ == "__main__":
    main()
