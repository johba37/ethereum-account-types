"""Reproduce the two Lean address-only vectors in a disposable EVM.

Run from the pinned Lean Account checkout with its factory already built.
Uses web3, eth-tester and PyEVM from the optional reference environment.
"""

import json
import re
from pathlib import Path

from eth_abi import encode
from eth_tester import EthereumTester, PyEVMBackend
from eth_utils import keccak
from web3 import EthereumTesterProvider, Web3


def raw(value):
    return bytes.fromhex(value[2:])


def artifact(name):
    return json.loads(Path(f"out/{name}.sol/{name}.json").read_text())


def main():
    folder = Path(__file__).resolve().parents[1] / "examples" / "lean-account"
    constants = json.loads((folder / "manifest.json").read_text())["constants"]
    vectors = json.loads((folder / "vectors.json").read_text())
    # The factory checks code presence. STOP satisfies that check for address
    # prediction only. No account is initialized and no signatures are checked.
    genesis = PyEVMBackend.generate_genesis_state()
    for name in ("ecVerifier", "pqVerifier"):
        genesis[raw(constants[name])] = {"balance": 0, "nonce": 1, "code": b"\x00", "storage": {}}
    chain = EthereumTester(PyEVMBackend(genesis_state=genesis))
    eth = Web3(EthereumTesterProvider(chain)).eth
    eth.default_account = eth.accounts[0]
    frame = re.search(
        r'constant FRAME_HELPER =\s+hex"(\w+)"', Path("src/libraries/FrameCode.sol").read_text()
    )[1]
    helper = eth.wait_for_transaction_receipt(
        eth.send_transaction({"data": "0x" + frame})
    ).contractAddress
    spec = artifact("UniversalAccountFactory")
    factory = eth.contract(abi=spec["abi"], bytecode=spec["bytecode"]["object"])
    address = eth.wait_for_transaction_receipt(
        factory.constructor(helper).transact()
    ).contractAddress
    assert address == constants["factory"]
    deployed = eth.contract(abi=spec["abi"], address=address)
    impl = deployed.functions.initialImplementation().call()
    proxy = raw(artifact("ERC1967Proxy")["bytecode"]["object"])
    assert keccak(proxy + encode(["address", "bytes"], [impl, b""])) == raw(constants["proxyHash"])
    for vector in vectors:
        inputs = vector["inputs"]
        keys = [
            (constants["ecVerifier"], raw(inputs["owner"])),
            (constants["pqVerifier"], raw(inputs["key"])),
        ]
        actual = deployed.functions.getAddress(keys, int(inputs["nonce"], 16)).call()
        assert actual == vector["expected"]["account"]
        print("Lean factory matched", actual)


if __name__ == "__main__":
    main()
