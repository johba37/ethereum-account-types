"""Run from the root with uv run --locked python -m experiments.benchmark."""

import json
import platform
from dataclasses import asdict
from statistics import median

import cryptography

from account_types.calculator import hex0

from .restore import SHARED, allocate, profiles, public_key, scan

ACCOUNTS = 10
CHAINS = 5
REPEATS = 3


def run(formulas, policy, workload):
    if workload not in ("fixed", "allocated") or len(formulas) < ACCOUNTS:
        raise ValueError("expected a known workload and at least ten formulas")
    chains = [set() for _ in range(CHAINS)]
    expected = set()
    reservations = set()
    for i, label in enumerate(list(formulas)[:ACCOUNTS]):
        number = i if workload == "fixed" else allocate(policy, reservations, label)
        public = public_key(number, label if policy == "A" else SHARED)
        address = formulas[label].predict({"publicKey": hex0(public)}).address
        chain = i % CHAINS
        expected.add((number, label, chain, address))
        chains[chain].add(address)

    result = scan(policy, formulas, chains, ACCOUNTS + 1)
    stop = 1 + max(number for number, *_ in expected)
    if result.hits != expected or result.stop != stop or result.conflicts:
        raise AssertionError("incorrect recovery")
    counts = asdict(result)
    counts["hits"] = len(result.hits)
    counts["conflicts"] = len(result.conflicts)
    times = {key: counts.pop(key) for key in ("signer_ns", "calculator_ns")}
    return counts, times


def measure(formulas, workload):
    samples = {policy: [] for policy in "ABC"}
    for trial in range(REPEATS):
        order = "ABC"[trial:] + "ABC"[:trial]
        for policy in order:
            samples[policy].append(run(formulas, policy, workload))
    for policy, trials in samples.items():
        counts = trials[0][0]
        if any(c != counts for c, _ in trials):
            raise AssertionError("inconsistent counts")
        times = [t for _, t in trials]
        medians = {k: median(t[k] for t in times) for k in times[0]}
        yield dict(
            workload=workload,
            size=len(formulas),
            policy=policy,
            **counts,
            median_ns=medians,
            samples_ns=times,
        )


def benchmark():
    rows = []
    for size in (10, 100, 1000):
        formulas = profiles(size)
        for workload in ("fixed", "allocated"):
            rows.extend(measure(formulas, workload))
    return {
        "python": platform.python_version(),
        "arch": platform.machine(),
        "cryptography": cryptography.__version__,
        "used_accounts": ACCOUNTS,
        "chains": CHAINS,
        "rows": rows,
    }


if __name__ == "__main__":
    print(json.dumps(benchmark(), indent=2))
