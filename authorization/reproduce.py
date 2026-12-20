"""Reproduce the two offline runtime fixtures from clean, built upstream checkouts."""

import json
import re
import subprocess
import sys
from pathlib import Path

from eth_utils import keccak
from web3 import EthereumTesterProvider, Web3

DIRECT = "3ba0da59bad6e7682f44b315242df3cbea0e3ce4"
LEAN = "c7b41de06c2dd47e38de9a50174bd767f01b182c"
FIXTURES = Path(__file__).parent / "fixtures"


def artifact(root, name):
    return json.loads((root / f"out/{name}.sol/{name}.json").read_text())


def check(name, code):
    print(name, len(code), "bytes", "keccak256", keccak(code).hex())
    if (FIXTURES / f"{name}.hex").read_text().strip() != bytes(code).hex():
        raise ValueError(f"{name} runtime mismatch")


def wallet(name, expected, observed, status):
    exe = FIXTURES.parent / ".lake/build/bin/wallet"
    result = subprocess.run(
        [exe, name, FIXTURES / f"{name}.hex", expected, observed],
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode != status:
        raise ValueError(f"unexpected wallet result: {result}")
    print((result.stdout + result.stderr).strip())


def policy(signers):
    return ",".join(
        f"{int(verifier, 16)}:{int.from_bytes(keccak(key), 'big')}" for verifier, key in signers
    )


def main(direct, lean):
    for root, pin in [(direct, DIRECT), (lean, LEAN)]:
        if subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root).decode().strip() != pin:
            raise ValueError(f"unexpected revision in {root}")
    eth = Web3(EthereumTesterProvider()).eth
    eth.default_account = eth.accounts[0]

    def deploy(data):
        receipt = eth.wait_for_transaction_receipt(eth.send_transaction({"data": data}))
        if not receipt.status:
            raise ValueError("fixture deployment reverted")
        return receipt.contractAddress

    # Deploy in a fixed order so the factory, helper and implementation immutables match.
    src = (lean / "src/libraries/FrameCode.sol").read_text()
    helper = deploy("0x" + re.search(r'constant FRAME_HELPER =\s+hex"(\w+)"', src)[1])
    spec = artifact(lean, "UniversalAccountFactory")
    factory = eth.contract(
        abi=spec["abi"], address=deploy(spec["bytecode"]["object"] + "0" * 24 + helper[2:])
    )
    impl = factory.functions.initialImplementation().call()
    check("lean", eth.get_code(impl))
    direct_address = deploy(artifact(direct, "Account")["bytecode"]["object"] + "0" * 63 + "1")
    check("direct", eth.get_code(direct_address))
    direct_contract = eth.contract(address=direct_address, abi=artifact(direct, "Account")["abi"])
    observed = int.from_bytes(direct_contract.functions.keyHash().call(), "big")
    wallet("direct", "33945:1", f"33945:{observed}", 2)
    wallet("direct", "33945:2", f"33945:{observed}", 1)

    # A two-signer proxy exercises ordered list matching without a native Frames chain.
    verifier = deploy(artifact(lean, "EcdsaVerifier")["bytecode"]["object"])
    initial = [(verifier, bytes.fromhex(sender[2:])) for sender in eth.accounts[1:3]]
    address = factory.functions.getAddress(initial, 0).call()
    receipt = eth.wait_for_transaction_receipt(factory.functions.create(initial, 0).transact())
    slot = int.from_bytes(keccak(text="eip1967.proxy.implementation"), "big") - 1
    if not receipt.status or eth.get_storage_at(address, slot)[12:] != bytes.fromhex(impl[2:]):
        raise ValueError("incorrect bootloader implementation")
    proxy = artifact(lean, "ERC1967Proxy")["deployedBytecode"]["object"]
    if eth.get_code(address) != bytes.fromhex(proxy[2:]):
        raise ValueError("incorrect proxy runtime")
    account = eth.contract(address=address, abi=artifact(lean, "LeanAccount")["abi"])
    observed = policy(account.functions.signers().call())
    wallet("lean", policy(initial), observed, 2)
    wallet("lean", policy(initial[:1]), observed, 1)
    wallet("lean", policy(initial[::-1]), observed, 1)


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
