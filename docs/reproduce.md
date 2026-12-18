# Independent address checks

`make check` works from the committed fixtures. These optional checks compare them against separately maintained implementations. They fetch upstream code and require Git, [Foundry](https://getfoundry.sh/), uv and Node.js. Use a disposable directory and reviewed revisions. Start at the root of this repository.

```sh
REGISTRY="$PWD"
WORK="$(mktemp -d)"
cd "$WORK"
```

## Lean Account bootloader

```sh
cd "$REGISTRY"
bash tools/check_lean_bootloader.sh
```

The [Foundry check](../tools/LeanRegistry.t.sol) runs both paths through [Lean Account at b7ddb55](https://github.com/kassandraoftroy/lean-account/tree/b7ddb5545e9c24c8c3e27eae71484b0a63774df5) on a local EVM. It checks verifier addresses, factory, proxy hash, salts, signer compatibility and predictions. It sends 7 wei to each address before deployment and verifies the stored signers and balances afterward. No mocks or public network are used. It does not sign a payment. The script prints the temporary checkout directory. Set `LEAN` to that directory’s `lean` subdirectory.

```sh
uv run --locked python tools/check_lean_keys.py "$LEAN"
cd "$WORK"
```

The [public key check](../tools/check_lean_keys.py) uses the pinned [leanSPHINCS generator](https://github.com/ethereum/lean-sphincs/blob/79f5ff35279a9925965e460dd00649b293465926/evm/sphincs.py) with native Keccak and SHAKE functions, plus Foundry’s `cast` for the BIP-32 address. The [shared specification](lean-account.md) specifies the proposed derivations. The checks use public test words only.

## Existing EOAs

```sh
cd "$REGISTRY"
uv run --locked python tools/check_eoa.py
cd "$WORK"
```

The [EOA check](../tools/check_eoa.py) rederives every `eoa-index` and `eoa-account` vector with Foundry's `cast` from the public test words. The [shared specification](eoa.md) gives the two paths.

## Reference wallet

The [reference check](../tools/check_reference.py) uses the upstream signer, factory predictions and actual local deployments. It compares creation bytes, paths, raw public keys, commitments, init hashes and addresses for accounts 0 and 1 of both types. The public BIP-39 fixture uses 23 copies of `abandon` followed by `art` and an empty passphrase.

```sh
git clone https://github.com/johba37/erc-8499-reference-account.git reference
cd reference
git checkout 3ba0da59bad6e7682f44b315242df3cbea0e3ce4
make pace-build build
PYTHONPATH=. uv run --locked python "$REGISTRY/tools/check_reference.py"
PYTHON="$PWD/.venv/bin/python"
cd "$WORK"
```

Both contracts use Solidity 0.8.33, Prague, 200 optimizer runs, no CBOR metadata and no bytecode hash. The PACE profile additionally uses IR compilation. Its proxy uses OpenZeppelin Contracts at `69c8def5f222ff96f2b5beff05dfba996368aa79`. See [the pinned Foundry profiles](https://github.com/johba37/erc-8499-reference-account/blob/3ba0da59bad6e7682f44b315242df3cbea0e3ce4/foundry.toml).

## Lean Account comparison

Use the Python environment from the reference check. [This comparison](../tools/check_lean.py) deploys the upstream frame helper and factory in PyEVM. The verifier addresses contain a single STOP byte to satisfy the factory's code-presence check. The factory answers `getAddress` for two nonces. No funds or verifications are involved.

```sh
git clone https://github.com/kassandraoftroy/lean-account.git lean
cd lean
git checkout b7ddb5545e9c24c8c3e27eae71484b0a63774df5
git submodule update --init --depth 1 lib/account-abstraction lib/openzeppelin-contracts lib/forge-std lib/lean-sphincs
forge build src/UniversalAccountFactory.sol
"$PYTHON" "$REGISTRY/tools/check_lean.py"
cd "$WORK"
```

The upstream [build configuration](https://github.com/kassandraoftroy/lean-account/blob/b7ddb5545e9c24c8c3e27eae71484b0a63774df5/foundry.toml) pins Solidity 0.8.33, Cancun, IR compilation and 1,000,000 optimizer runs. This fixture uses the local implementation at `0xc8624589Ede8b4895513755817933fa17e3eF1F3`.

## Winterlock

The [viem comparison](../tools/check_winterlock.cjs) reads the original public manager material, bytecode, salts and Safe parameters from the pinned Git objects. It recomputes both addresses, including the Safe proxy hash. The script assumes viem is available from the checkout's `app/` directory. Only that dependency is needed.

```sh
git clone https://github.com/winterlock-eth/winterlock.git winterlock
git -C winterlock checkout 48acddcf29a93ab4a29f1ec3f7e17047bce27803
npm install --prefix "$WORK" --no-save --ignore-scripts viem@2.57.7
node "$REGISTRY/tools/check_winterlock.cjs" "$WORK/winterlock"
```
