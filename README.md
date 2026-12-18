# Ethereum account types

A wallet can receive ETH before its smart account is deployed. To find the balance on restore, the wallet needs to calculate the address from the original keys and deployment inputs.

## Registry

Each row maps one [SLIP-0028 script type](https://github.com/satoshilabs/slips/blob/85f326aef00e06963f42fee38587fd14dbac2db5/slip-0028.md#path-structure) to an address calculation. The [ERC-8499 draft](https://github.com/johba37/ERCs/blob/a0c584f3bef68feefe71513e3ac041acd55dfca8/ERCS/erc-8499.md#account-types) calls this label the **account type**.

| Script type label | Account at creation | Address calculation |
| --- | --- | --- |
| [`erc-8499/lean-v1-pq`](types/erc-8499/lean-v1-pq/specification.md) | Lean Account v1 with one post-quantum signer | [CREATE2 from the leanSPHINCS public key and nonce](types/erc-8499/lean-v1-pq/manifest.json) |
| [`erc-8499/lean-v1-hybrid`](types/erc-8499/lean-v1-hybrid/specification.md) | Lean Account v1 with ECDSA and post-quantum signers | [CREATE2 from the ECDSA owner address, leanSPHINCS public key and nonce](types/erc-8499/lean-v1-hybrid/manifest.json) |

Put one complete label, including the slash, in the `<script type>` field. For example, the hybrid account's first post-quantum key uses this path.

```text
m / "SLIP-0028" / "60" / "0" / "erc-8499/lean-v1-hybrid" / "erc-8499/lean-sphincs-v1" / "0" / "seed"
```

Both scripts use the [same Lean Account factory](docs/lean-account.md#calculate-the-address). Each label derives a different post-quantum key from the same phrase. On restore, try each supported label. Keep the original label after a key rotation or wallet upgrade.

**Local experiment.** These labels and paths are proposals. The fixtures use a local deployment and public test keys.

[Registry index](registry.json) · [Manifest schema](schema.json) · [Design](docs/design.md) · [Independent checks](docs/reproduce.md)

## Try it

With [uv](https://docs.astral.sh/uv/) and Python 3.12 or 3.13, run these from the repository root.

```sh
uv run --locked python -m account_types list
uv run --locked python -m account_types path erc-8499/lean-v1-hybrid 0
uv run --locked python -m account_types predict erc-8499/lean-v1-hybrid --vector 0 --trace
uv run --locked python -m account_types verify
```

The hybrid example gives `0x119d3276A404Fa054Ae30FB5D2105a904E322851`. Replace `--vector 0` with `--inputs public.json` to supply the public `inputs` object from a [vector](types/erc-8499/lean-v1-hybrid/vectors.json). No RPC or private key is needed. The calculator predicts an address. Wallets verify use and current permissions separately.

## Examples outside the registry

| Example name | What it tests |
| --- | --- |
| [`erc-8499/mldsa65-v1`](examples/erc-8499/mldsa65-v1/specification.md) | Direct account with a public key commitment |
| [`erc-8499/pace-mldsa65-v1`](examples/erc-8499/pace-mldsa65-v1/specification.md) | Proxy initialized with one ML-DSA-65 admin |
| [`winterlock`](examples/winterlock/README.md) | Two CREATE2 calculations from a manager key to FlatOwner and its solo Safe |
| [`lean-account`](examples/lean-account/README.md) | Earlier comparison using a separate local factory and explicit public keys |

```sh
uv run --locked python -m account_types example erc-8499/mldsa65-v1 --vector 0 --trace
```

Run `make check` for the registry, tests, lint and formatting. See [contributing](CONTRIBUTING.md) to add a type and [notices](NOTICE.md) for upstream materials.
