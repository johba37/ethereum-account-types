"""Public fixtures. No wallet access or network required."""

import json
from pathlib import Path
from statistics import median

import pytest
from eth_utils import keccak

from account_types.calculator import hex0
from experiments.benchmark import run
from experiments.restore import (
    DIRECT,
    PROXY,
    SHARED,
    allocate,
    from_commitment,
    profiles,
    public_key,
    scan,
)

# Independently deployed by tools/check_shared_keys.py in the pinned reference wallet.
EXPECTED = {
    DIRECT: "0x56E9c3226Ec9e49573a68649674e4bA0eAE9881d",
    PROXY: "0xe6d184dB29fF7fd09B92c05d865C700571B2316e",
}


@pytest.fixture(scope="module")
def formulas():
    return profiles(2)


def predict(profile, label, number):
    return profile.predict({"publicKey": hex0(public_key(number, label))})


def test_per_type_derivation_matches_original_vectors(formulas):
    for label, profile in formulas.items():
        for v in profile.vectors():
            assert hex0(public_key(v["account"], label)) == v["inputs"]["publicKey"]
            assert from_commitment(profile, v["expected"]["actorId"]) == v["expected"]["address"]


def test_shared_commitment_identifies_other_address(formulas):
    direct = predict(formulas[DIRECT], SHARED, 0)
    assert direct.address == EXPECTED[DIRECT]
    # The proxy can be located with the direct account's exposed key hash alone.
    assert from_commitment(formulas[PROXY], direct.trace["actorId"]) == EXPECTED[PROXY]
    isolated = predict(formulas[DIRECT], DIRECT, 0)
    assert (
        from_commitment(formulas[PROXY], isolated.trace["actorId"])
        != predict(formulas[PROXY], PROXY, 0).address
    )


@pytest.mark.parametrize("policy", "ABC")
@pytest.mark.parametrize("workload", ("fixed", "allocated"))
def test_scan_work(policy, workload):
    counts, _ = run(profiles(10), policy, workload)
    check_counts(counts, workload, policy, 10)


def check_counts(counts, workload, policy, size):
    indices = 11 if workload == "fixed" or policy == "C" else 2
    assert counts["hits"] == 10 and counts["conflicts"] == 0
    assert counts["stop"] == indices - 1
    assert counts["keys"] == indices * (size if policy == "A" else 1)
    assert counts["response_bytes"] == counts["keys"] * 1952
    assert counts["addresses"] == indices * size and counts["probes"] == indices * size * 5


def test_published_results():
    path = Path(__file__).resolve().parents[1] / "experiments" / "results.json"
    rows = json.loads(path.read_text())["rows"]
    assert len(rows) == 18
    assert {(r["workload"], r["policy"], r["size"]) for r in rows} == {
        (w, p, n) for w in ("fixed", "allocated") for p in "ABC" for n in (10, 100, 1000)
    }
    for row in rows:
        check_counts(row, row["workload"], row["policy"], row["size"])
        assert len(row["samples_ns"]) == 3
        for key in ("signer_ns", "calculator_ns"):
            assert row["median_ns"][key] == median(s[key] for s in row["samples_ns"]) > 0


@pytest.mark.parametrize("policy", "ABC")
def test_sequential_creation(policy, formulas):
    reservations = set()
    keys = set()
    funded = set()
    for label in (DIRECT, PROXY):
        number = allocate(policy, reservations, label)
        result = predict(formulas[label], label if policy == "A" else SHARED, number)
        keys.add(result.trace["actorId"])
        funded.add(result.address)
    assert len(keys) == (1 if policy == "B" else 2)
    restored = scan(policy, formulas, [funded], 3)
    assert len(restored.hits) == 2 and not restored.conflicts
    assert restored.stop == (2 if policy == "C" else 1)


def test_two_fresh_devices_and_secondary_funding(formulas):
    # Both devices independently see an unused number. The same chain evidence
    # arises when someone simply funds the second predicted address.
    first, second = set(), set()
    assert allocate("C", first, DIRECT) == allocate("C", second, PROXY) == 0
    funded = [{EXPECTED[DIRECT]}, {EXPECTED[PROXY]}]
    observed = scan("C", formulas, funded, 2)
    assert observed.hits == {(0, DIRECT, 0, EXPECTED[DIRECT]), (0, PROXY, 1, EXPECTED[PROXY])}
    assert observed.conflicts == {0}
    allowed = scan("B", formulas, funded, 2)
    assert allowed.hits == observed.hits and not allowed.conflicts


def test_same_formula_on_two_chains(formulas):
    funded = {EXPECTED[DIRECT]}
    result = scan("C", formulas, [funded, funded], 2)
    assert len(result.hits) == 2 and not result.conflicts


def test_legacy_addresses_still_need_original_paths(formulas):
    funded = {predict(formulas[DIRECT], DIRECT, 0).address}
    assert scan("C", formulas, [funded], 2).hits == set()
    assert len(scan("A", formulas, [funded], 2).hits) == 1


def test_scheme_change_preserves_address_but_requires_live_match(formulas):
    # Model a successor with an independent scheme. The two test contracts
    # themselves only authorize ML-DSA-65 in this experiment.
    initial = ("ML-DSA-65", keccak(public_key(0, SHARED)))
    replacement = ("other", keccak(text="unrelated external credential"))
    states = [{EXPECTED[DIRECT]: initial}, {EXPECTED[DIRECT]: replacement}]
    result = scan("C", formulas, states, 2)
    assert len(result.hits) == 2
    assert {i for _, _, i, address in result.hits if states[i][address] == initial} == {0}


def test_incomplete_coverage_and_gaps(formulas):
    with pytest.raises(ValueError, match="missing chain"):
        scan("C", formulas, [set(), None], 2)
    with pytest.raises(ValueError, match="limit"):
        scan("C", formulas, [{EXPECTED[DIRECT]}], 1)
    later = predict(formulas[DIRECT], SHARED, 1).address
    used = [{EXPECTED[PROXY], later}]
    assert scan("C", {DIRECT: formulas[DIRECT]}, used, 3).stop == 0
    assert len(scan("C", formulas, used, 3).hits) == 2
    assert not scan("C", formulas, [{later}], 3).hits
