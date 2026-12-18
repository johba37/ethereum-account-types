# Existing EOA at a BIP-44 address index

Use `eoa-index` as one SLIP-0028 script type label. The account's address is the existing EOA of the secp256k1 key at `m/44'/60'/0'/0/account`, the path that MetaMask uses for its accounts. The [address script](manifest.json) returns that address unchanged.

For [test account 1](vectors.json) the address is `0xf785bD075874b8423D3583728a981399f31e95aA`.

[Post-quantum keys, discovery and authority](../../docs/eoa.md)
