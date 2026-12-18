# ML-DSA-65 proxy account

**Experimental · local EVM only.** [Manifest](manifest.json) · [Vectors](vectors.json) · [Original specification](https://github.com/johba37/erc-8499-reference-account/blob/750220c94961f9daba3b31f87ee744325af1a72a/pace/README.md)

Use the original 1,952 raw ML-DSA-65 public key bytes at index 0 with the [shared rules](../../../docs/design.md#signer-interface). The distinct label changes the seed. No classical key or additional creation input is required.

```json
["SLIP-0028", "60", "0", "erc-8499/pace-mldsa65-v1", "ML-DSA-65", "0", "seed"]
```

The [factory](https://github.com/johba37/erc-8499-reference-account/blob/750220c94961f9daba3b31f87ee744325af1a72a/pace/contracts/PaceFactory.sol) commits to the original implementation and one actor in the proxy constructor. The selector covers the exact signature `initialize((bytes32,(address,uint16))[])`. Scope zero is an admin.

```text
K        = keccak256(publicKey)
init     = selector || abi.encode([(K, (authenticator, 0))])
initHash = keccak256(ERC1967Proxy.creationCode || abi.encode(implementation, init))
address  = create2(factory, K, initHash)
```

Use the [creation bytes](creation.hex) and the original deployment constants even after migration. Account 0 yields `0x2a6477882b404100AE0fDAfa431D74f302D39eF4`. Prediction requires no PACE calls, logs or RPC access.

## Discovery and authority

On local chains 31337 and 31338, code or native balance counts as use. Also check historical `ActorSet` logs for each supported actor ID. Follow the [common scan rules](../../../docs/design.md#recovery). A log can locate an address for a replacement signer. Confirm the proxy, current implementation, verifier availability, authenticator, full admin set and scope on that chain before relying on the match.

The contract accepts one individual admin for an ERC-4337 operation or ERC-1271 message. The reference companion automatically selects only a sole matching admin. The [reference signer](https://github.com/johba37/erc-8499-reference-account/blob/750220c94961f9daba3b31f87ee744325af1a72a/pace/signer.py) defines request hashes and envelopes. An unknown implementation, custom authenticator or group actor may require additional wallet support and backup data.
