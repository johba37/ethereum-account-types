# Ethereum account types

A restoring wallet can know the right keys and still miss an account that received ETH before deployment. This experimental registry records how to reconstruct the address from the original public inputs.

## Registry

| Entry | Initial signers | Proposed ERC-8499 account type |
| --- | --- | --- |
| [Lean Account bootloader v1](entries/lean-account/v1/README.md) | leanSPHINCS only | [`erc-8499/lean-v1-pq`](types/erc-8499/lean-v1-pq/manifest.json) |
| ↳ Same bootloader | ECDSA + leanSPHINCS, in that order | [`erc-8499/lean-v1-hybrid`](types/erc-8499/lean-v1-hybrid/manifest.json) |

One factory and bootloader can serve many wallet implementations. The two initial signer sets have separate derivation labels under the [ERC-8499 draft](https://github.com/johba37/ERCs/blob/a0c584f3bef68feefe71513e3ac041acd55dfca8/ERCS/erc-8499.md#account-types). The signer uses the selected type label in the post-quantum path. The catalog ID `lean-account/v1` groups the two types.

**Local experiment.** The version, paths and labels are proposals in this repository. Ethereum and the Lean Account project have not designated this deployment as canonical. The fixtures use public test keys.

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
