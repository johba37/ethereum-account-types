# Direct ML-DSA-65 account

**Experimental · local EVM only.** [Manifest](manifest.json) · [Vectors](vectors.json) · [Original specification](https://github.com/johba37/erc-8499-reference-account/blob/750220c94961f9daba3b31f87ee744325af1a72a/specification.md)

Use the original 1,952 raw ML-DSA-65 public key bytes at index 0. No classical key or separate creation input is required. The account number is a decimal ASCII label without leading zeroes. The embedded slash is part of the type label.

```json
["SLIP-0028", "60", "0", "erc-8499/mldsa65-v1", "ML-DSA-65", "0", "seed"]
```

Derive the 32-byte seed using the [shared rules](../../../docs/design.md#signer-interface). The original [factory](https://github.com/johba37/erc-8499-reference-account/blob/750220c94961f9daba3b31f87ee744325af1a72a/contracts/AccountFactory.sol) uses the commitment as both CREATE2 salt and constructor argument.

```text
K        = keccak256(publicKey)
initHash = keccak256(Account.creationCode || abi.encode(K))
address  = create2(factory, K, initHash)
```

The pinned [creation bytes](creation.hex) exclude the constructor argument. Account 0 yields `0x16D61a1b56250406221578689596623b6F452eec`.

## Discovery and authority

On local chains 31337 and 31338, predict the same address for each account number. Check for code or a positive native balance, even before deployment. Follow the [common scan rules](../../../docs/design.md#recovery). This example does not detect token-only balances.

After deployment verify the factory and account runtime hashes against the [reference profile](https://github.com/johba37/erc-8499-reference-account/blob/750220c94961f9daba3b31f87ee744325af1a72a/wallet/profile.py). Replay `KeyRotated` from the original commitment, compare with `keyHash()` and read the chain's nonce. The current key alone can execute, rotate or sign messages using the original specification's signing domains. Check the local verifier at `0x8499`. Rotation preserves the address. This profile defines no general reverse lookup. A replacement signer without creation inputs needs a backed-up address or a separate index.
