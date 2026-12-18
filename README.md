# Ethereum account types

Given a public key and an account type, can a wallet recover a smart account's address before deployment?

This experimental registry pairs each [ERC-8499 account type](https://github.com/johba37/ERCs/blob/de8aeac3923d1be05135ef8898e1a8fa7d4dff41/ERCS/erc-8499.md#account-types) with a versioned address calculation, its original deployment inputs and public test vectors. One offline calculator evaluates all four examples using concatenation, Keccak-256, ABI encoding and CREATE2. It needs no RPC, PACE events, private keys or account-specific plugins.

**Local fixtures only.** The entries use test deployments and public test keys. Do not send funds to these addresses. This repository has no official registry status.

[Restore experiment](experiments/README.md) · Compare separate and shared keys across 10, 100 and 1,000 account types.

## Try it

With [uv](https://docs.astral.sh/uv/) and Python 3.12 or 3.13, run these commands from the repository root. The first run installs the locked dependencies.

```sh
uv run --locked python -m account_types verify
uv run --locked python -m account_types path erc-8499/mldsa65-v1 0
uv run --locked python -m account_types predict erc-8499/mldsa65-v1 --vector 0 --trace
```

The first vector gives `0x16D61a1b56250406221578689596623b6F452eec`. To supply your own public key, replace `--vector 0` with `--inputs public.json`. Use the `inputs` object from a [vector](types/erc-8499/mldsa65-v1/vectors.json) as the file format. Use only public data. A wallet sends the path to its signer and receives the original public key at index 0.

## Experimental registry

[Registry index](registry.json) · [Manifest schema](schema.json) · [Design draft](docs/design.md)

| Label | Address calculation | Files |
| --- | --- | --- |
| [`erc-8499/mldsa65-v1`](types/erc-8499/mldsa65-v1/specification.md) | Direct account with a public key commitment as constructor argument | [Manifest](types/erc-8499/mldsa65-v1/manifest.json) · [Vectors](types/erc-8499/mldsa65-v1/vectors.json) |
| [`erc-8499/pace-mldsa65-v1`](types/erc-8499/pace-mldsa65-v1/specification.md) | ERC-1967 proxy initialized with one ML-DSA-65 admin | [Manifest](types/erc-8499/pace-mldsa65-v1/manifest.json) · [Vectors](types/erc-8499/pace-mldsa65-v1/vectors.json) |

## Compatibility experiments

These fixtures exercise other address calculations without assigning a derivation label to either project.

| Example | What it tests |
| --- | --- |
| [Winterlock](examples/winterlock/README.md) | Two CREATE2 calculations in sequence, from an initial manager key to a FlatOwner and its solo Safe |
| [Lean Account](examples/lean-account/README.md) | Ordered hybrid signers and a deployment nonce encoded in the salt with fixed proxy init code |

```sh
uv run --locked python -m account_types example winterlock --vector 0 --trace
uv run --locked python -m account_types example lean-account --vector 1 --trace
```

**What this establishes.** A single interpreter can reproduce these four constructions. Each wallet still needs trusted manifests, the appropriate key derivation and a way to check live permissions. See [recovery limits](docs/design.md#recovery).

Run `make check` for the registry, tests, lint and formatting. See [independent checks](docs/reproduce.md) for the Solidity and viem comparisons, [contributing](CONTRIBUTING.md) to add a type and [notices](NOTICE.md) for upstream materials.
