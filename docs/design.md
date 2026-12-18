# Ethereum account type registry

*Design draft 0.2 · Local interoperability experiment*

## Scope

The [SLIP-0028 draft](https://github.com/satoshilabs/slips/blob/f38cd4d893c04c65acfaf30e2f60819d73005ff3/slip-0028.md#path-structure) leaves each coin to specify its script types. The [ERC-8499 draft](https://github.com/johba37/ERCs/blob/f8b01aec25aa9ede2f0f1e8554e553e3babc64d8/ERCS/erc-8499.md#account-types) calls these Ethereum account types.

Each label in [registry.json](../registry.json) selects the initial signing schemes, key paths and address calculation. The two [Lean Account scripts](lean-account.md) share a factory and use different initial signer lists. Later installations and key rotations keep the original label.

## Signer interface

1. Use the complete registry label in the SLIP-0028 script type field. An independent type can use a domain prefix such as `example.org/account`. Keep that string as one label.
2. Give the signer the account number and each derived input’s path. The `path` command returns ordered ASCII labels for post-quantum keys. Numbers are decimal without leading zeroes. A classical input uses a BIP-32 path string.
3. Use the BIP-39 seed as the SLIP-0021 master secret. The signer takes the 32-byte `Key(N)` at the post-quantum path and uses the specified key generator. Return only the required public inputs. The ML-DSA-65 types use the FIPS 204 generator and 1,952 raw public bytes. Lean’s inputs are specified [here](lean-account.md#derive-the-public-inputs).
4. Supply non-derived public inputs such as a deployment nonce separately. Missing data implies incomplete discovery. A device independently decides which paths and operations it permits.

## Index v1 and manifest v1

The [schema](../schema.json) defines the manifest shape. The [loader](../account_types/registry.py) and [calculator](../account_types/calculator.py) check the remaining invariants.

- `types[label]` maps each script type to the lowercase SHA-256 digest of the exact UTF-8 bytes of `types/<label>/manifest.json`. Preserve LF line endings. Each label occurs once and occupies one directory under `types/`. The loader returns profiles keyed directly by label.
- `kind: account` declares a key path for each derived input. `kind: address-only` has no assigned label. Only types included in the index are registry members. The only network setting is `local`.
- Each input declares a byte length and whether all-zero bytes are prohibited. The caller supplies exactly those names. Values and constants are even-length, `0x`-prefixed hex. A byte-length check alone cannot establish that a public key or verifier works.
- When `creationCodeKeccak256` is present, bind `creationCode` to the decoded bytes of the adjacent `creation.hex` after verifying their Ethereum Keccak-256 hash. These bytes are data for hashing. No EVM execution is involved.
- Evaluate steps in order. An argument names an input, constant, code blob or earlier result. Every value must contribute to the last step. Reject shadows, unused values, unknown operations, missing inputs and malformed encodings.

| Operation | Arguments | Result |
| --- | --- | --- |
| `concat` | Ordered byte strings | Concatenation with no padding or length prefixes |
| `keccak256` | One byte string | 32-byte Ethereum Keccak digest |
| `abi` | Canonical `types` and corresponding `args` | [Solidity ABI encoding](https://docs.soliditylang.org/en/latest/abi-spec.html). An optional `function` prepends the first four bytes of Keccak of `name(type1,type2,...)` |
| `create2` | Factory (20 bytes), salt (32), init code hash (32) | Last 20 bytes of `keccak256(0xff ‖ factory ‖ salt ‖ initHash)` per [EIP-1014](https://eips.ethereum.org/EIPS/eip-1014) |
| `address` | One 20-byte value | The value itself. Only as the single step of an [existing EOA](eoa.md) type |

ABI leaves support `address`, `bytes`, `bytes1` through `bytes32` and explicitly sized unsigned integers in 8-bit increments through `uint256`. Integer inputs have exactly the declared width in big-endian bytes. Use JSON arrays for tuples and nonempty dynamic arrays. A tuple may contain arrays. Multidimensional and fixed-size arrays are unsupported. The last operation must be CREATE2, or `address` for an existing EOA. The CLI displays checksummed addresses and can trace each hash and CREATE2 result.

Example from the [proxy manifest](../types/pace-mldsa65-v1/manifest.json), where one array element contains an actor ID and its configuration.

```json
{
  "id": "initializer",
  "op": "abi",
  "function": "initialize",
  "types": ["(bytes32,(address,uint16))[]"],
  "args": [[["actorId", ["authenticator", "scope"]]]]
}
```

The local interpreter caps JSON files at 256 KiB, steps at 32, argument lists at 16, and each step's total input and output at 64 KiB each. Wallets should set their own resource limits. A hardware wallet may need to stream the creation bytes or reject a profile that exceeds its capabilities.

## Recovery

Address discovery and authority discovery are separate problems.

- Starting at account 0, try each supported type. Reproduce the original public inputs and check predicted addresses across the supported chains. These fixtures count deployed code or positive native balance as use. Token-only balances need an additional discovery source.
- Query available reverse indexes independently. An incoming signer may know a registered key without knowing the original inputs. A log is a candidate. Confirm the current code, verifier, live credentials and permissions for the action on the requested chain.
- Retired keys count as used. Preserve known allocated indices, original labels and any additional creation inputs across upgrades. Check explicit requests past gaps. Missing data or a failed chain check implies incomplete discovery. A successfully recovered address alone cannot establish the next safe key index.
- A factory, original implementation or initializer change that changes the predicted address for the same public inputs needs a new label. Rotating a key or migrating existing code in place preserves the original creation rules.

## Default account

The [EIP-8141 draft](https://github.com/ethereum/EIPs/blob/441aaabadc22f18811908b9c446d4301a32e3927/EIPS/eip-8141.md) lets an account sign with a key in its storage and no contract code. It reaches the registry in three ways.

- **Existing EOA.** The EOA keeps its address and adopts a post-quantum key. The [`eoa-index` and `eoa-account`](eoa.md) types cover it with the `address` operation.
- **New account without code.** A CREATE2 factory deploys initcode that delegates to the default code and holds the key. The existing operations express this once that initcode is specified. No row yet.
- **Bootloader.** An account created by the [Lean Account bootloader](lean-account.md) that later loads the default account keeps its `lean-v1-*` label. Only authority discovery changes.

## Trust and open questions

The registry is a reviewed Git snapshot. A digest detects mismatched files inside a trusted snapshot. Anyone able to replace both the index and its manifests can redirect predictions. Pin a reviewed commit and verify the actual network deployments before use. Registry membership says nothing about authorization, deployment availability or contract safety.

Before supporting production networks, decide how to authenticate releases, represent deployment differences across chains and retain older configurations. These examples do not establish that arbitrary factory logic can be expressed by four operations.
