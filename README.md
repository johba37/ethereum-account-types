# Ethereum account types

A wallet can receive ETH before its smart account is deployed. To find the balance on restore, the wallet needs to calculate the address from the original keys and deployment inputs.

## Registry

Each row maps one [SLIP-0028 script type](https://github.com/satoshilabs/slips/blob/f38cd4d893c04c65acfaf30e2f60819d73005ff3/slip-0028.md#path-structure) to an address calculation. The [ERC-8499 draft](https://github.com/johba37/ERCs/blob/f8b01aec25aa9ede2f0f1e8554e553e3babc64d8/ERCS/erc-8499.md#account-types) calls this label the **account type**.

| Script type label | Account at creation | Address calculation |
| --- | --- | --- |
| [`lean-v1-pq`](types/lean-v1-pq/specification.md) | Lean Account v1 with one post-quantum signer | [CREATE2 from the leanSPHINCS public key and nonce](types/lean-v1-pq/manifest.json) |
| [`lean-v1-hybrid`](types/lean-v1-hybrid/specification.md) | Lean Account v1 with ECDSA and post-quantum signers | [CREATE2 from the ECDSA owner address, leanSPHINCS public key and nonce](types/lean-v1-hybrid/manifest.json) |
| [`mldsa65-v1`](types/mldsa65-v1/specification.md) | Direct account with one ML-DSA-65 signer | [CREATE2 from the initial public key commitment](types/mldsa65-v1/manifest.json) |
| [`pace-mldsa65-v1`](types/pace-mldsa65-v1/specification.md) | PACE proxy with one ML-DSA-65 admin | [CREATE2 from the initial commitment and proxy initializer](types/pace-mldsa65-v1/manifest.json) |
| [`eoa-index`](types/eoa-index/specification.md) | Existing EOA at `m/44'/60'/0'/0/account` that adopts a post-quantum key | [The EOA address itself](types/eoa-index/manifest.json) |
| [`eoa-account`](types/eoa-account/specification.md) | Existing EOA at `m/44'/60'/account'/0/0` that adopts a post-quantum key | [The EOA address itself](types/eoa-account/manifest.json) |

Use the exact label in the `<script type>` field. For example, the [reference account](https://github.com/johba37/erc-8499-reference-account/tree/3ba0da59bad6e7682f44b315242df3cbea0e3ce4) derives its first signing key at this path.

```text
m / "SLIP-0028" / "60" / "0" / "mldsa65-v1" / "ML-DSA-65" / "0" / "seed"
```

On restore, try each supported label. Each derives a different post-quantum key from the same phrase. Keep the original label after a key rotation or wallet upgrade.

**Local experiment.** These examples use local deployments and public test keys. For addresses created with earlier prefixed labels, use the [original paths and fixtures](https://github.com/johba37/ethereum-account-types/tree/113c3d27695209389b69049f8abdd96a4f2856ee).

[Registry index](registry.json) · [Manifest schema](schema.json) · [Design](docs/design.md) · [Independent checks](docs/reproduce.md)

[Authorization proofs](authorization/README.md) · Can a wallet verify that every spending path requires the expected signatures?

## Try it

With [uv](https://docs.astral.sh/uv/) and Python 3.12 or 3.13, run these from the repository root.

```sh
uv run --locked python -m account_types list
uv run --locked python -m account_types path mldsa65-v1 0
uv run --locked python -m account_types predict mldsa65-v1 --vector 0 --trace
uv run --locked python -m account_types verify
```

The direct account example gives `0x97dDF08F5387548004F429642a2E8FF540f42fa0`. Replace `--vector 0` with `--inputs public.json` to supply the public `inputs` object from a [vector](types/mldsa65-v1/vectors.json). No RPC or private key is needed. The calculator predicts an address. Wallets verify use and current permissions separately.

## Examples outside the registry

| Example name | What it tests |
| --- | --- |
| [`winterlock`](examples/winterlock/README.md) | Two CREATE2 calculations from a manager key to FlatOwner and its solo Safe |
| [`lean-account`](examples/lean-account/README.md) | Earlier comparison using a separate local factory and explicit public keys |

```sh
uv run --locked python -m account_types example winterlock --vector 0 --trace
```

Run `make check` for the registry, tests, lint and formatting. See [contributing](CONTRIBUTING.md) to add a type and [notices](NOTICE.md) for upstream materials.
