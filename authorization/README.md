# Checking authorization during account recovery

**Research prototype. A matching account still has unknown deposit safety.** Lean checks the authorization proofs for two models. The executable checks specific properties of two compiled runtimes. The proof connecting every EVM execution to its model remains open.

The question for a wallet is whether a protected operation can succeed while bypassing even one required signer. A registration or a successful test payment only demonstrates one path. For example, a two-signer account whose normal path checks both signatures would fail our theorem if a second path let an administrator move funds alone.

See the [recovery policy classifier](Recovery.md) for single keys, hybrid signatures, threshold rules and independent administrators.

## Try it

Run from this directory with Elan and Lean 4.36.0. No external Lean packages, RPC or secrets are needed.

```sh
bash check.sh
```

This builds the wallet executable, checks Lean examples and prints axiom dependencies. It also checks the CLI's exit statuses. Individual invocations use synthetic decimal identifiers.

```sh
.lake/build/bin/wallet direct fixtures/direct.hex 33945:1 33945:1
.lake/build/bin/wallet lean fixtures/lean.hex 1:11,2:22 1:11,2:22
.lake/build/bin/wallet lean fixtures/lean.hex 1:11 1:11,2:22
```

Arguments are the profile, implementation runtime hex file, independently expected policy, and observed policy in that order. Each policy is an ordered list of decimal `verifier:commitment` pairs. Use the direct contract's `keyHash` with verifier `0x8499` (33945), or each Lean Account verifier address with Keccak-256 of the corresponding raw key. Inputs must come from separate, trusted sources. Copying the same untrusted registration into both arguments defeats the comparison.

| Exit | Meaning |
| --- | --- |
| 2 | The runtime bytes, guard fragments, control-flow checks and supplied policy match. Authority remains unknown. |
| 1 | Reject the input or the claimed match. |
| 64 | Incorrect arguments. |

No exit code authorizes a deposit or signature. The CLI accepts only these two exact local fixtures, including immutable addresses. It cannot certify unfamiliar code. The underlying theorem has no registry lookup or list of approved code hashes.

## The common theorem

[Policy.lean](Authorization/Policy.lean) defines `RequiresAll`. For every state and protected request accepted by an account model, the current list must be nonempty and **every key in it must have approved that same request**. The request names the chain, account and specific action. A key pairs a verifier with a commitment. The theorem permits a single key or any nonempty all-of list. Thresholds, spending limits and independent recovery paths would require different policies.

- `Auth.wallet` transfers this guarantee to the user's expected policy after an exact comparison. It rejects duplicate, zero, missing, reordered or extra entries. An independently executable path missing one approval rules out this guarantee by `Auth.bypass`.
- [Authorization.lean](Authorization.lean) defines `Auth.walletForRuntime`. It combines the account proof, the executable `preflight` check and a separate proof called `Bridge`. Lean checks proofs at build time. The executable runs the decidable checks. It never loads a developer's Lean scripts.
- A complete implementation must fix the actual execution relation and the meaning of approval independently of the certificate producer. Allowing a producer to choose an empty execution relation or define every operation as approved would make the theorem vacuous.

### Direct ERC-8499 account

[Account.sol at 3ba0da5](https://github.com/johba37/erc-8499-reference-account/blob/3ba0da59bad6e7682f44b315242df3cbea0e3ce4/contracts/Account.sol) is the single-key profile, separate from the repository's PACE proxy.

`Direct.authorization` proves that every successful modeled execute or rotation requires the current key. The model checks the envelope length, commitment, strict ABI return, lock, nonce and rotation history. `Direct.advances` proves nonce advancement and fresh rotation. `Direct.noReplay` rules out accepting the same request in the immediately following state. The proof assumes a sound verifier at the local test address and accurate parsing and digest binding. It does not derive cryptographic security or prove ERC-1271 behavior.

### Lean Account bootloader

[LeanAccount at c7b41de](https://github.com/kassandraoftroy/lean-account/tree/c7b41de06c2dd47e38de9a50174bd767f01b182c/src) uses 40-byte leanSPHINCS keys in its default hybrid profile. This is a different revision from the older address-only example in the parent repository. The scope is the initialized ERC-1967 bootloader proxy, excluding delegated EOAs, LeanAccountWith4337 and any successor.

`Boot.authorization` covers modeled Frame approval, signer replacement, combined replacement and migration, initial signed or claim-based installation, and native self-dispatched migration. `Boot.ordered` checks the two-byte length framing of each ordered proof and exact consumption of the input. Replacement requires claims for both lists. A relayed installation binds implementation, target, setup data and deadline and requires update nonce zero. The model assumes correct verifier responses, faithful Frame matching and that native migration self-calls are backed by claims for this transaction. Checking the caller address alone cannot establish that last premise.

`Boot.initialization` separately proves that the list installed into an empty proxy equals the committed one, assuming the factory binds the address to that list across deployment indices. The proof does not verify the actual factory or CREATE2. Recheck all dependencies after migration. A migration signature authorizes installation, without establishing the successor's future behavior.

## Evidence from the compiled code

[Flow.lean](Authorization/Flow.lean) explores the runtime from PC 0 with abstract stacks. PUSH constants survive DUP and SWAP. Computed values become unknown, and unknown conditions branch both ways. Unresolved jumps, unsupported instructions and a search budget overrun fail the check. A separate checker verifies closure of the generated set of states. `Flow.coverage` and `Auth.crosses` prove the control-flow result in this abstract semantics for any accepted certificate.

The monitored instructions are SSTORE, TSTORE, CALL, CALLCODE, DELEGATECALL, CREATE, CREATE2 and SELFDESTRUCT. Two direct lock writes are exempt only at their fixed PCs with literal slot 3. Analysis stops at a checkpoint. It cannot exclude a bypass inside a checkpoint or unwanted effects after one.

| Fixture | Primary abstract states | Checkpoints in hexadecimal byte offsets |
| --- | ---: | --- |
| Direct | 2,855 | Rotation and execution success branches at 0355 and 04d7. Additional independent checks require passing 058a, 05c7, 0625 and 0632 for length, commitment, verifier call and return processing. |
| Lean Account | 40,023 | Self-caller checks at 0183, 0553, 0781 and 0db6. Migration checks at 0929 and 0aab. Initial address check at 0b61. Frame checks at 05b3 and 0c99. |

[Guards.lean](Authorization/Guards.lean) proves local properties of selected instruction sequences using a small 256-bit stack interpreter. It checks the direct verifier return computation and the bootloader's caller comparisons at the listed sites. These lemmas assume entry at the indicated PC with the specified stack and context. They do not prove how those values got there.

### What remains to prove

The missing `Bridge` must show that actual EVM effects have the corresponding abstract paths and that the reached checkpoints really enforce the modeled request. This includes calldata and digest construction, key storage, verifier and helper calls, nonce semantics, self-call provenance, proxy routing, reentrancy, delegation and initialization. An end-to-end proof would need a fixed EVM and chain model covering the relevant fork and Frame semantics. A wallet would still need authenticated chain state and to establish that the premises hold at the selected block. The present analysis neither proves availability of a working spending route nor covers external token allowances, unrelated protocol effects or user intent.

## Reproduce the runtime fixtures

Use clean checkouts, Foundry with solc 0.8.33, uv and Python 3.12. Run from this directory. The script deploys into a disposable PyEVM chain, compares runtime bytes, checks the proxy and its implementation slot, reads both live policies and exercises the wallet on matches and mismatches. It uses two local ECDSA signers for the bootloader. It does not execute native Frames.

```sh
HERE="$PWD"
WORK="$(mktemp -d)"
git clone https://github.com/johba37/erc-8499-reference-account.git "$WORK/direct"
git -C "$WORK/direct" checkout 3ba0da59bad6e7682f44b315242df3cbea0e3ce4
(cd "$WORK/direct" && make build && uv sync --locked)
git clone https://github.com/kassandraoftroy/lean-account.git "$WORK/lean"
git -C "$WORK/lean" checkout c7b41de06c2dd47e38de9a50174bd767f01b182c
git -C "$WORK/lean" submodule update --init --depth 1
(cd "$WORK/lean" && forge build --skip test --skip script)
lake build
"$WORK/direct/.venv/bin/python" "$HERE/reproduce.py" "$WORK/direct" "$WORK/lean"
```

The direct runtime comes from CC0-1.0 Account.sol. The Lean Account runtime uses the [upstream MIT license](fixtures/LICENSE-lean-account) with [OpenZeppelin](fixtures/LICENSE-OpenZeppelin) and [account-abstraction](fixtures/LICENSE-account-abstraction) components. Both are public local fixtures. Never send funds to the examples.
