"""Compare initial address discovery for two derivation policies and three allocators."""

import hashlib
import hmac
from dataclasses import dataclass, field, replace
from time import perf_counter_ns

from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA65PrivateKey
from eth_utils import keccak

from account_types.calculator import hex0
from account_types.registry import registry

DIRECT = "erc-8499/mldsa65-v1"
PROXY = "erc-8499/pace-mldsa65-v1"
SHARED = "experiment.invalid/shared-v1"
# Fixed public BIP-39 example from the pinned reference wallet. No user seed input.
SEED = hashlib.pbkdf2_hmac("sha512", b"abandon " * 23 + b"art", b"mnemonic", 2048)


def public_key(number, label, index=0):
    """Test signer. Return raw ML-DSA-65 public bytes only."""
    node = hmac.digest(b"Symmetric key seed", SEED, "sha512")
    for item in ("SLIP-0028", "60", str(number), label, "ML-DSA-65", str(index), "seed"):
        node = hmac.digest(node[:32], b"\x00" + item.encode("ascii"), "sha512")
    key = MLDSA65PrivateKey.from_seed_bytes(node[32:])
    return key.public_key().public_bytes_raw()


def profiles(size):
    """Two original calculations followed by variants with distinct local factory constants."""
    if size < 2:
        raise ValueError("need both reference profiles")
    registered = registry()
    result = {label: registered[label] for label in (DIRECT, PROXY)}
    for i in range(2, size):
        base = registered[DIRECT if i % 2 == 0 else PROXY]
        label = f"experiment.invalid/type-{i}"
        constants = dict(base.manifest["constants"], factory=hex0(keccak(text=label)[-20:]))
        result[label] = replace(
            base, manifest=dict(base.manifest, label=label, constants=constants)
        )
    return result


def allocate(policy, reservations, label):
    """Local reservations are (account number, formula label) pairs."""
    if policy not in ("A", "B", "C"):
        raise ValueError("unknown allocation policy")
    number = 0
    while (number, label) in reservations or (
        policy == "C" and any(n == number for n, _ in reservations)
    ):
        number += 1
    reservations.add((number, label))
    return number


@dataclass
class Scan:
    hits: set = field(default_factory=set)  # (number, label, chain, address)
    conflicts: set = field(default_factory=set)  # C has multiple used formulas here
    stop: int | None = None
    keys: int = 0
    response_bytes: int = 0
    addresses: int = 0
    probes: int = 0
    signer_ns: int = 0
    calculator_ns: int = 0


def scan(policy, formulas, chains, limit):
    """Model code-or-balance checks. Each chain is a set of used addresses or None."""
    if policy not in ("A", "B", "C") or not formulas or not chains:
        raise ValueError("missing policy, formulas or chains")
    if any(chain is None for chain in chains):
        raise ValueError("incomplete discovery: missing chain")
    result = Scan()
    for number in range(limit):
        started = perf_counter_ns()
        keys = {
            label: public_key(number, label) for label in (formulas if policy == "A" else (SHARED,))
        }
        result.signer_ns += perf_counter_ns() - started
        result.keys += len(keys)
        result.response_bytes += sum(map(len, keys.values()))

        started = perf_counter_ns()
        candidates = {}
        for label, profile in formulas.items():
            key = keys[label if policy == "A" else SHARED]
            candidates[label] = profile.predict({"publicKey": hex0(key)}).address
        result.calculator_ns += perf_counter_ns() - started
        result.addresses += len(candidates)

        used = set()
        for label, address in candidates.items():
            for chain, state in enumerate(chains):
                result.probes += 1
                if address in state:
                    result.hits.add((number, label, chain, address))
                    used.add(label)
        if not used:
            result.stop = number
            return result
        if policy == "C" and len(used) > 1:
            result.conflicts.add(number)
    raise ValueError("incomplete discovery: scan limit reached")


def from_commitment(profile, actor_id):
    """For these two formulas, start after the first hash using a public commitment."""
    first, *steps = profile.manifest["steps"]
    if first != {"id": "actorId", "op": "keccak256", "args": ["publicKey"]}:
        raise ValueError("expected a commitment-based formula")
    inputs = {"actorId": {"bytes": 32, "nonzero": True, "description": "Original commitment"}}
    data = dict(profile.manifest, inputs=inputs, steps=steps, kind="address-only")
    data.pop("label")
    return replace(profile, manifest=data).predict({"actorId": actor_id}).address
