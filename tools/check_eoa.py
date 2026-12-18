"""Rederive the EOA vectors with Foundry's cast and the public test words."""

import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORDS = "abandon " * 23 + "art"


def main():
    cast = shutil.which("cast") or str(Path.home() / ".foundry/bin/cast")
    for label in ("eoa-index", "eoa-account"):
        vectors = json.loads((ROOT / "types" / label / "vectors.json").read_text())
        for vector in vectors:
            path = vector["paths"]["eoa"]
            address = subprocess.check_output(
                [
                    cast,
                    "wallet",
                    "address",
                    "--mnemonic",
                    WORDS,
                    "--mnemonic-derivation-path",
                    path,
                ],
                text=True,
            ).strip()
            assert vector["inputs"]["eoa"] == address, (label, path)
        print(label, f"{len(vectors)} addresses matched")


if __name__ == "__main__":
    main()
