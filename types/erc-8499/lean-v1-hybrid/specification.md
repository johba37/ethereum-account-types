# Lean Account v1 with ECDSA and post-quantum signers

Use `erc-8499/lean-v1-hybrid` as one SLIP-0028 script type label. [Derive the 20-byte Ethereum owner address and 36-byte leanSPHINCS public key](../../../docs/lean-account.md#derive-the-public-inputs) and supply a 32-byte deployment nonce.

The [address script](manifest.json) builds this ordered signer list for [Lean Account's CREATE2 calculation](../../../docs/lean-account.md#calculate-the-address).

```text
initial = [(ecVerifier, owner), (pqVerifier, key)]
```

For [test account 0, nonce 0](vectors.json) the predicted address is `0x119d3276A404Fa054Ae30FB5D2105a904E322851`.

[Recovery, rotation and authorization](../../../docs/lean-account.md#restore-and-authorize)
