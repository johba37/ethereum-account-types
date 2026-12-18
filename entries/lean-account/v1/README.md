# Lean Account bootloader v1

One [UniversalAccountFactory](https://github.com/kassandraoftroy/lean-account/blob/b7ddb5545e9c24c8c3e27eae71484b0a63774df5/src/UniversalAccountFactory.sol) deploys an ERC-1967 proxy pointing to a shared initial implementation. The account can install a compatible implementation immediately or later. A different destination leaves the predicted address unchanged.

`lean-account/v1` identifies this local deployment configuration. The two account type labels below and the custom scheme label are experimental choices for ERC-8499 interoperability tests. They do not designate an Ethereum deployment or an upstream key convention.

| Type and manifest | Initial signer list | Public fixtures |
| --- | --- | --- |
| [`erc-8499/lean-v1-pq`](../../../types/erc-8499/lean-v1-pq/manifest.json) | leanSPHINCS | [Vectors](../../../types/erc-8499/lean-v1-pq/vectors.json) |
| [`erc-8499/lean-v1-hybrid`](../../../types/erc-8499/lean-v1-hybrid/manifest.json) | secp256k1, then leanSPHINCS | [Vectors](../../../types/erc-8499/lean-v1-hybrid/vectors.json) |

## Derive the public inputs

The test phrase is 23 copies of `abandon` followed by `art`, with an empty passphrase. Use the BIP-39 seed directly as the SLIP-0021 master secret. For the initial leanSPHINCS key take the 32-byte `Key(N)` at these ASCII labels, substituting the decimal account number and the exact type above. Each string is a single label, including any slash.

```text
["SLIP-0028", "60", account, account_type, "erc-8499/lean-sphincs-v1", "0", "seed"]
```

The custom scheme fixes [leanSPHINCS STANDARD](https://github.com/ethereum/lean-sphincs/blob/79f5ff35279a9925965e460dd00649b293465926/evm/sphincs.py#L204-L217) at this revision, context `leanSPHINCS:n18:h5.5.18:k16a10w16v36T340`, pruning parameter 10. Run `keygen(Key(N), STANDARD)`. The 36-byte public input `key` is the 18-byte public seed followed by the 18-byte root. Reject an all-zero root.

The hybrid type also takes `owner`, the 20-byte Ethereum address of the secp256k1 key at the proposed BIP-32 path `m/44'/60'/account'/0/0`. Use the same BIP-39 seed and account number below 2³¹. This conventional path can coincide with a user’s existing EOA. Only the hybrid type uses it.

## Calculate the address

Use the [original deployment script](https://github.com/kassandraoftroy/lean-account/blob/b7ddb5545e9c24c8c3e27eae71484b0a63774df5/script/Deploy.s.sol) and [verifier configuration](https://github.com/kassandraoftroy/lean-account/blob/b7ddb5545e9c24c8c3e27eae71484b0a63774df5/src/libraries/DefaultVerifiers.sol) on a disposable Foundry chain.

| Constant | Local value |
| --- | --- |
| Factory | `0x63a7df216925153a05D7dEE46b20fcA58D02cBc3` |
| Initial implementation | `0x78ffC9e135197eBa15E49aEdeFF06843EAe368Eb` |
| ECDSA verifier | `0x0DdB9b0137405910e5f69682EC0b275e73acbafc` |
| leanSPHINCS verifier | `0x7866f1D939bCb0FD32e61762aE7f99090E32B5E0` |

Build `initial` as an ordered array of `(address verifier, bytes key)` tuples. Use the exact verifier addresses above and raw key bytes. The nonce input is a 32-byte big-endian unsigned integer.

```text
salt      = keccak256(abi.encode(initial, deploymentNonce))
proxyHash = keccak256(ERC1967Proxy.creationCode || abi.encode(initialImplementation, bytes("")))
account   = last20(keccak256(0xff || factory || salt || proxyHash))
```

The [independent check](../../../docs/reproduce.md#lean-account-bootloader) rebuilds the proxy hash and verifies both manifests against prefunded deployments. The older [address-only example](../../../examples/lean-account/README.md) uses a different local factory.

## Restore and authorize

- Try both supported types at each account number. Start at deployment nonce 0 per type and account. Allocate consecutive nonces only after the previous address is used. Scan through the first unused nonce across checked chains and check every separately recorded nonce. Preserve nonces if gaps are possible. Upstream permits arbitrary nonces. The same initial keys can control multiple addresses.
- In this local test, deployed code or positive native balance counts as use. Token-only balances need another source. Keep the original label, signer order, factory configuration and any independent inputs. Changing the deployment nonce never advances the key index.
- After deployment, verify the proxy, implementation and verifier code. Read `signers()` on each chain. An uninitialized proxy can have no stored signers. Inspect `SignerAdded` and `SignerRemoved` history and match verifier and key bytes. The key is unindexed. Log scans need supported emitters and historical data. These types provide no direct indexed key lookup. Back up the account address for a replacement signer without creation inputs.
- Keep the original type on rotation or migration. Coordinate key indices across chains and deployment nonces. For secp256k1 the key index is the final BIP-32 component. Retired indices remain used.
- For hybrid rotations, reserve the next index for both schemes even when replacing only one key. The unchanged key keeps its active index. Record both reservations and skip the unused counterpart on future rotations. On restore, scan both schemes together until neither shows use at an index, and check all recorded indices. Back up reservations and independent credentials.
- Follow the pinned [authorization and installation rules](https://github.com/kassandraoftroy/lean-account/blob/b7ddb5545e9c24c8c3e27eae71484b0a63774df5/README.md#install-a-wallet-by-relay). Check every required signer and verify the signed operation for the intended account and chain. For migration check the destination, setup data and deadline. Check the installed implementation’s current policy before signing. Report unknown authority if it cannot be verified.
