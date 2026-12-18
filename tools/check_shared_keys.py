"""Local integration check in the pinned reference wallet's build and environment."""

from dataclasses import replace

from eth_utils import keccak
from pace.local import Network
from pace.signer import PaceSigner
from wallet.companion import deploy, discover, relay, request, rotation
from wallet.local import local_chain
from wallet.profile import hex0
from wallet.signer import EXAMPLE_WORDS, Signer


class SharedSigner(Signer, PaceSigner):
    """Change only the derivation path. Keep each account's signing domain."""

    @staticmethod
    def path(number, index):
        return [
            "SLIP-0028",
            "60",
            str(number),
            "experiment.invalid/shared-v1",
            "ML-DSA-65",
            str(index),
            "seed",
        ]


def main():
    if not __debug__:
        raise RuntimeError("run without -O to enable checks")

    # Separate local EVM fixtures have the same chain ID and distinct factories.
    w3, net = local_chain(), Network()
    assert w3.eth.chain_id == net.eth.chain_id == 31337
    signer = SharedSigner(EXAMPLE_WORDS)
    public = signer.public_account(0, 2)
    actor = signer.actor_id()
    assert actor == public.keys[0]
    predicted = net.predict(actor)
    assert predicted != public.address
    for eth, address in [(w3.eth, public.address), (net.eth, predicted)]:
        eth.send_transaction({"to": address, "value": 7})
        assert not eth.get_code(address) and eth.get_balance(address) == 7
    assert not net.history(actor)
    direct, proxy = deploy(w3, public), net.create(actor)
    assert direct.address == public.address and proxy.address == predicted
    assert w3.eth.get_balance(direct.address) == net.eth.get_balance(proxy.address) == 7
    print(f"Prefunded and deployed direct {direct.address} and proxy {proxy.address}")
    print(f"Shared commitment {hex0(actor)}")

    account = net.select(predicted, actor)
    row = discover(w3, public)
    message = keccak(text="local recovery experiment")

    def accepts(contract, signature):
        result = contract.functions.isValidSignature(message, signature).call()
        assert result in (bytes.fromhex("1626ba7e"), b"\xff" * 4)
        return result == bytes.fromhex("1626ba7e")

    req = request(public, row, "message", hash=hex0(message))
    first = signer.sign(req)
    second = signer.sign_message(account, message)
    assert first[:1952] == second[20:1972] == signer.public_key(0, 0)
    assert accepts(direct, first) and accepts(proxy, second)
    # Adapt only the proxy's 20-byte authenticator prefix so both envelopes parse.
    assert not accepts(proxy, second[:20] + first)
    assert not accepts(direct, second[20:])
    assert not accepts(direct, signer.sign(req | {"chain_id": 31338}))
    assert not accepts(proxy, signer.sign_message(replace(account, chain_id=31338), message))
    assert not accepts(
        proxy, signer.sign_message(replace(account, address=direct.address), message)
    )
    print("Both accepted their own ERC-1271 signatures and rejected mismatched domains")

    change = rotation(public, row, [row])
    relay(w3, public, change, signer.sign(change))
    current = discover(w3, public)
    assert current.key_index == 1
    fresh = request(public, current, "message", hash=hex0(message))
    assert accepts(direct, signer.sign(fresh))
    # Sign at the current nonce to isolate revocation from nonce changes.
    assert not accepts(direct, signer.sign(fresh | {"key_index": 0}))
    assert net.select(predicted, actor) == account
    assert accepts(proxy, signer.sign_message(account, message))
    print("Direct rotated to index 1. Index 0 remains the proxy's sole admin.")


if __name__ == "__main__":
    main()
