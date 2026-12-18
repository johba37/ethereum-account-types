# Winterlock FlatOwner and solo Safe

[Manifest](manifest.json) · [Public vector](vectors.json) · [Independent check](../../docs/reproduce.md#winterlock)

**Address-only fixture.** These public inputs come from [Winterlock at 48acddc](https://github.com/winterlock-eth/winterlock/blob/48acddcf29a93ab4a29f1ec3f7e17047bce27803/contracts/flat-owner.json#L85-L94). That snapshot marks the deployment as local-only. This example assigns no script type and changes no key derivation.

```sh
uv run --locked python -m account_types example winterlock --vector 0 --trace
```

1. The input is [original manager material](https://github.com/winterlock-eth/winterlock/blob/48acddcf29a93ab4a29f1ec3f7e17047bce27803/contracts/script/flat-manifest.mjs#L13-L15), the 16-byte leanSPHINCS-f root followed by the 16-byte public seed. Hash the [member creation prefix](creation.hex) concatenated with these 32 bytes. Apply CREATE2 using the original deployer and member salt. The [owner calculation](https://github.com/winterlock-eth/winterlock/blob/48acddcf29a93ab4a29f1ec3f7e17047bce27803/app/src/lib/flat-address.ts#L9-L26) gives `0xd2479c9aC75d9757FCec547486CB5328a74e17fd`.
2. Construct the [single-owner Safe initializer](https://github.com/winterlock-eth/winterlock/blob/48acddcf29a93ab4a29f1ec3f7e17047bce27803/app/src/lib/solo.ts#L49-L61). The salt is Keccak-256 of the concatenated setup hash and Keccak-256 of ASCII `winterlock.solo-safe.v1`. The fixed Safe 1.4.1 init hash covers the proxy creation code followed by the 32-byte left-padded SafeL2 singleton address. CREATE2 under the Safe factory gives `0x34e8338b540E8F6C296B218D8C2d4bfAB2e514EB`.

Use the original public material after manager rotation. The wallet needs a way to recover it or a separate backup. The final output is the solo Safe. A team Safe may have different owners, thresholds, salts and initialization data. Finding team memberships and deciding which transactions an owner can approve both require additional information.
