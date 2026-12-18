# Existing EOAs with post-quantum keys

An existing EOA keeps its address when it adopts a post-quantum key, either through the [EIP-8141 default account](#authority-on-the-eip-8141-default-account) or through an [EIP-7702](https://eips.ethereum.org/EIPS/eip-7702) delegate. The address comes from the secp256k1 key alone, so the [address script](design.md#index-v1-and-manifest-v1) returns the EOA unchanged. SLIP-0028 allows this: its rule on schemes "does not restrict the schemes of key pairs which an account adopts later without changing its address."

| Script type | EOA path | Example wallet |
| --- | --- | --- |
| [`eoa-index`](../types/eoa-index/specification.md) | `m/44'/60'/0'/0/account` | MetaMask |
| [`eoa-account`](../types/eoa-account/specification.md) | `m/44'/60'/account'/0/0` | Ledger Live |

## Two labels

The two conventions give the same EOA at account 0 and different EOAs at every other account. With one label, account 1 would give the same post-quantum key to two EOAs. Separate labels keep their keys apart. At account 0 the two labels give the same EOA two different post-quantum keys. A wallet records the label it used, and a restore tries both.

## Post-quantum keys

```text
m / "SLIP-0028" / "60" / account / label / scheme / key_index / input_labels
```

- The first key that the EOA adopts under a scheme takes key index 0. Each replacement takes the next index. Retired indices stay used.
- The scheme is the one that the account's verifier, or its delegate, checks. Keep one index sequence per scheme across all chains.
- After the EOA adopts a key on one chain, its secp256k1 key still controls the EOA on every chain where it hasn't. Wallets should adopt the key on every chain where the EOA holds or may receive funds.

## Discovery

- Derive the EOA at the label's path. On each checked chain, a nonzero nonce, a positive balance or any code (a delegation indicator) counts as use.
- SLIP-0028 stops account discovery at the first account with no used address. Wallets such as MetaMask let a user leave an account unused and use the next one. **Open point for ERC-8499:** allow these two types a gap of unused accounts, for example 20 as in BIP-44 address discovery.

## Authority on the EIP-8141 default account

This follows the draft in [ethereum/EIPs#12975 at 441aaab](https://github.com/ethereum/EIPs/blob/441aaabadc22f18811908b9c446d4301a32e3927/EIPS/eip-8141.md). Its constants are "provisional devnet assignments".

| Constant | Draft value |
| --- | --- |
| `DEFAULT_ACCOUNT` | `address(0x8141)` |
| `KEY_SLOT` | `0x4cf110af0614b7abfdf5bfd60516d2af6541bc1d8bea938b4179b8d8c495c500` |
| `SET_KEY_SELECTOR` | `0x327ef592` |

1. Read the code of the EOA on each chain. `0xef0100 || DEFAULT_ACCOUNT` delegates to the default code with ECDSA still on: no post-quantum key yet. `0xef0101 || DEFAULT_ACCOUNT` is a keyed account.
2. For a keyed account read the storage words at `KEY_SLOT` and `KEY_SLOT + 1`. The verifier is bytes 0 to 19, `k` is byte 20, and the key is the next `k` bytes, with `32 <= k <= 64`. Read `KEY_SLOT + 2` as well if `k > 43`.
3. Match the verifier and key against the derived keys at key index 0, 1 and so on, under the scheme that the verifier checks. Scan to the first index unused on every checked chain, and check every recorded index.
4. A set-key that replaces a key must prove the current key and the new one. The new key takes the next key index.

**Open:**
- The protocol may keep the key in a keystore contract instead of `KEY_SLOT`. The wallet group presents both options within one to two weeks of 17 December 2026. With a keystore, read the account's row there.
- The draft leaves out ERC-1271.

## Other ways to adopt a key

An EOA that delegates to a wallet contract through EIP-7702 keeps its label. Its authority follows that wallet's specification. Moving between the default account and a delegate doesn't change the label.
