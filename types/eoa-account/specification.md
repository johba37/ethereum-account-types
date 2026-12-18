# Existing EOA at a BIP-44 account

Use `eoa-account` as one SLIP-0028 script type label. The account's address is the existing EOA of the secp256k1 key at `m/44'/60'/account'/0/0`, the path that Ledger Live uses for its accounts. The [address script](manifest.json) returns that address unchanged.

For [test account 1](vectors.json) the address is `0x94142B4f665316D3304C3a595ec83aC9C8046598`.

[Post-quantum keys, discovery and authority](../../docs/eoa.md)
