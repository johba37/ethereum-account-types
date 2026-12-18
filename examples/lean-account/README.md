# Lean Account with two initial signers

[Manifest](manifest.json) · [Public vectors](vectors.json) · [Independent check](../../docs/reproduce.md#lean-account-comparison)

**Address-only fixture.** This deployment uses a different local factory from the [registered Lean Account scripts](../../docs/lean-account.md). This targets [UniversalAccountFactory at b7ddb55](https://github.com/kassandraoftroy/lean-account/blob/b7ddb5545e9c24c8c3e27eae71484b0a63774df5/src/UniversalAccountFactory.sol), which has a different construction from the [Ethlabs LeanActorsAccountFactory](https://github.com/ethlabs-org/portable-account-core-interface/blob/6a9b85e6370002e0d211144f93aed26cdb58fbf0/implementations/lean-account/src/LeanActorsAccountFactory.sol). The local factory address is a test deployment. The example makes no assumptions about a user's key paths.

```sh
uv run --locked python -m account_types example lean-account --vector 1 --trace
```

The salt is `keccak256(abi.encode(initial, deploymentNonce))`. The ABI types are `(address,bytes)[]` and `uint256`. The first pair contains the ECDSA verifier and the 20-byte owner address. The second contains the leanSPHINCS verifier and its 18-byte public seed followed by its 18-byte root. Keep the original verifier addresses and ordering. The fixed proxy init hash covers ERC1967Proxy creation code followed by the ABI encoding of the original implementation address and empty bytes.

| Deployment nonce | Local factory prediction |
| --- | --- |
| 0 | `0x8b8ac1A53Dd9818E727D928e08231a3D692c6ad3` |
| 7 | `0x06B36a181d97Fe88dcD92cB5614aBdbE402cd2C7` |

Both vectors use the first public key in the upstream [known-answer test](https://github.com/kassandraoftroy/lean-account/blob/b7ddb5545e9c24c8c3e27eae71484b0a63774df5/test/fixtures/kat.json). A wallet needs the original signer list and nonce or a reliable way to recover them. The nonce is independent of the ERC-8499 key index. The test covers address prediction only. It does not validate the keys, deployed verifiers or current signing policy.
