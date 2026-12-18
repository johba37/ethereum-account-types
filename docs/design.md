# Ethereum account type registry

*Design draft 0.1 · Local interoperability experiment*

## Scope

The [SLIP-0028 draft](https://github.com/satoshilabs/slips/blob/f38cd4d893c04c65acfaf30e2f60819d73005ff3/slip-0028.md#path-structure) leaves each coin to specify its script types. The [ERC-8499 draft](https://github.com/johba37/ERCs/blob/de8aeac3923d1be05135ef8898e1a8fa7d4dff41/ERCS/erc-8499.md#account-types) calls these Ethereum account types. The registry maps one exact label to the original address calculation. Two wallets with the same public inputs and the same type should calculate the same address, even when the account has never emitted a log.

The specification describes how to recover the inputs, discover accounts and check authority. The manifest covers only the reproducible public calculation. A wallet can support a new address calculation built from existing operations without installing a new calculator. A new scheme, signing policy or discovery method may still require wallet support.

## Signer interface

1. Select the exact type in a reviewed copy of [registry.json](../registry.json). Give the signer the account number and the input's derivation labels. Treat the embedded slash in the account type as part of one label.
2. For the two experimental types the signer takes the BIP-39 seed as the SLIP-0021 master secret. Derive `Key(N)` at the ordered labels below. Encode each as ASCII, with decimal integers and no leading zeroes. The 32-byte result provides the seed for FIPS 204 ML-DSA-65 key generation.
3. Return only the 1,952 raw public key bytes. Resolve any other public creation inputs from the specification. A missing input makes the calculation incomplete.

```text
["SLIP-0028", "60", account, label, "ML-DSA-65", "0", "seed"]
```

The `path` command returns this array for each derived input. The calculator does not handle phrases, seed material or private keys. An input without a derivation rule is supplied separately. A device must independently decide which labels and operations it permits.

## Manifest v1

The [schema](../schema.json) defines the JSON shape. The [loader](../account_types/registry.py) and [calculator](../account_types/calculator.py) check the remaining invariants.

- `registry.json` maps each label to the lowercase SHA-256 digest of the exact UTF-8 bytes of `types/<label>/manifest.json`. Preserve LF line endings. This v1 directory format uses two lowercase path components. Other ERC-8499 labels may need a later directory format.
- `kind: account` requires one initial ML-DSA-65 key at index 0. `kind: address-only` has no signing path or registry assignment. The only network setting is `local`. Constants are identical on the two reference chains.
- Each input declares a byte length and whether all-zero bytes are prohibited. The caller supplies exactly those names. Values and constants are even-length, `0x`-prefixed hex. A byte-length check alone cannot establish that a public key or verifier works.
- When `creationCodeKeccak256` is present, bind `creationCode` to the decoded bytes of the adjacent `creation.hex` after verifying their Ethereum Keccak-256 hash. These bytes are data for hashing. No EVM execution is involved.
- Evaluate steps in order. An argument names an input, constant, code blob or earlier result. Every value must contribute to the last step. Reject shadows, unused values, unknown operations, missing inputs and malformed encodings.

| Operation | Arguments | Result |
| --- | --- | --- |
| `concat` | Ordered byte strings | Concatenation with no padding or length prefixes |
| `keccak256` | One byte string | 32-byte Ethereum Keccak digest |
| `abi` | Canonical `types` and corresponding `args` | [Solidity ABI encoding](https://docs.soliditylang.org/en/latest/abi-spec.html). An optional `function` prepends the first four bytes of Keccak of `name(type1,type2,...)` |
| `create2` | Factory (20 bytes), salt (32), init code hash (32) | Last 20 bytes of `keccak256(0xff ‖ factory ‖ salt ‖ initHash)` per [EIP-1014](https://eips.ethereum.org/EIPS/eip-1014) |

ABI leaves support `address`, `bytes`, `bytes1` through `bytes32` and explicitly sized unsigned integers in 8-bit increments through `uint256`. Integer inputs have exactly the declared width in big-endian bytes. Use JSON arrays for tuples and nonempty dynamic arrays. A tuple may contain arrays. Multidimensional and fixed-size arrays are unsupported. The last operation must be CREATE2. The CLI displays checksummed addresses and can trace each hash and CREATE2 result.

Example from the [proxy manifest](../types/erc-8499/pace-mldsa65-v1/manifest.json), where one array element contains an actor ID and its configuration.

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

## Trust and open questions

The registry is a reviewed Git snapshot. A digest detects mismatched files inside a trusted snapshot. Anyone able to replace both the index and its manifests can redirect predictions. Pin a reviewed commit and verify the actual network deployments before use. Registry membership says nothing about authorization, deployment availability or contract safety.

Before supporting production networks, decide how to authenticate releases, represent deployment differences across chains and handle account types with more than one derivation scheme. These examples do not establish that arbitrary factory logic can be expressed by four operations.
