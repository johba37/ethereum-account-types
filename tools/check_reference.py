"""Optional check. Run from a built, trusted reference checkout as documented."""

import json
from pathlib import Path

from eth_abi import encode
from eth_utils import keccak
from pace.local import Network
from pace.local import artifact as proxy_artifact
from pace.signer import TYPE as PROXY
from pace.signer import PaceSigner
from wallet.companion import deploy
from wallet.local import local_chain
from wallet.profile import TYPE as DIRECT
from wallet.profile import creation_code, hex0, path, raw
from wallet.signer import EXAMPLE_WORDS, Signer


def fixtures():
    direct, proxy = Signer(EXAMPLE_WORDS), PaceSigner(EXAMPLE_WORDS)
    w3, net = local_chain(), Network()
    proxy_code = raw(proxy_artifact("ERC1967Proxy")["bytecode"]["object"])
    result = {}
    for label, signer, code in ((DIRECT, direct, creation_code()), (PROXY, proxy, proxy_code)):
        vectors = []
        for number in (0, 1):
            pk = signer.public_key(number, 0)
            actor = keccak(pk)
            if label == DIRECT:
                address = deploy(w3, signer.public_account(number, 1)).address
                args = encode(["bytes32"], [actor])
                labels = path(number, 0)
            else:
                address = net.create(actor).address
                net.select(address, actor)
                init = net.implementation.encode_abi(
                    "initialize", args=[[(actor, (net.auth.address, 0))]]
                )
                args = encode(["address", "bytes"], [net.implementation.address, raw(init)])
                labels = signer.path(number, 0)
            vectors.append(
                {
                    "account": number,
                    "paths": {"publicKey": labels},
                    "inputs": {"publicKey": hex0(pk)},
                    "expected": {
                        "actorId": hex0(actor),
                        "initHash": hex0(keccak(code + args)),
                        "address": address,
                    },
                }
            )
        result[label] = (hex0(code), vectors)
    return result


if __name__ == "__main__":
    for label, (creation, vectors) in fixtures().items():
        folder = Path(__file__).resolve().parents[1] / "examples" / label
        if (folder / "creation.hex").read_text().strip() != creation or json.loads(
            (folder / "vectors.json").read_text()
        ) != vectors:
            raise SystemExit(f"reference mismatch for {label}")
        print(f"{label}: {len(vectors)} factory predictions and deployments matched")
