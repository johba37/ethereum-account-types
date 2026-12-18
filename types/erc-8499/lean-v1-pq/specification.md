# Lean Account v1 with one post-quantum signer

Use `erc-8499/lean-v1-pq` as one SLIP-0028 script type label. [Derive the 36-byte leanSPHINCS public key](../../../docs/lean-account.md#derive-the-public-inputs) and supply a 32-byte deployment nonce.

The [address script](manifest.json) builds a single-element signer list for [Lean Account's CREATE2 calculation](../../../docs/lean-account.md#calculate-the-address).

```text
initial = [(pqVerifier, key)]
```

For [test account 0, nonce 0](vectors.json) the predicted address is `0x2494b31b5cF23eD8854AC0FD3111f92E527ca5fc`.

[Recovery, rotation and authorization](../../../docs/lean-account.md#restore-and-authorize)
