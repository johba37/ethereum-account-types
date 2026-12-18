# Does sharing a key make wallet recovery cheaper?

**Keep separate keys for now.** Sharing a derivation path saves signer work. It can also increase the number of addresses a wallet has to check to keep accounts independent. Two restored devices can still choose the same key. Both reference formulas can already use a 32-byte initial key commitment for address discovery, a smaller change worth testing first.

[Scanner](restore.py) · [Benchmark](benchmark.py) · [Measurements](results.json) · [Recovery tests](../tests/test_restore.py) · [Contract checks](../tools/check_shared_keys.py)

## Three wallet policies

| Wallet | Key at account number 0 | Where a second, different account type goes |
| --- | --- | --- |
| A · Current derivation | Separate key for each type | Can also use 0 with its own key |
| B · Shared key | One key across compatible formulas | Can also use 0 and share the first key |
| C · Shared path, separate numbers | Same derivation as B | Reserves 1 to get a different key |

All three scan every supported formula for each number, including the first unused number. A uses the original type label. B and C substitute `experiment.invalid/shared-v1` for the type in the [signer path](../docs/design.md#signer-interface). The account number, scheme and key index still distinguish keys. This is a local experiment outside the [SLIP-0028](https://github.com/satoshilabs/slips/blob/f38cd4d893c04c65acfaf30e2f60819d73005ff3/slip-0028.md#path-structure) and [ERC-8499](https://github.com/johba37/ERCs/blob/de8aeac3923d1be05135ef8898e1a8fa7d4dff41/ERCS/erc-8499.md#account-types) drafts. The registry entries stay unchanged.

## Ten accounts on five simulated chains

Each of ten distinct types has one used address on one chain. All runs recovered all ten. A probe checks one address for use on one chain. A wallet can batch several probes in one request. Checking code and balance separately can take two calls per probe.

### Same ten occupied numbers

First we give every wallet the same layout, numbers 0 through 9. Each stops at 10. For every size, B and C generate the same number of keys and check the same addresses. The table shows median milliseconds for signer work and address calculation separately.

| Types | Wallet | Keys generated | Response bytes | Probes | Signer ms | Calculator ms |
| ---: | :---: | ---: | ---: | ---: | ---: | ---: |
| 10 | A | 110 | 214,720 | 550 | 19.89 | 28.09 |
| 10 | B | 11 | 21,472 | 550 | 2.34 | 28.80 |
| 10 | C | 11 | 21,472 | 550 | 2.25 | 28.72 |
| 100 | A | 1,100 | 2,147,200 | 5,500 | 200.51 | 286.18 |
| 100 | B | 11 | 21,472 | 5,500 | 2.61 | 290.04 |
| 100 | C | 11 | 21,472 | 5,500 | 2.57 | 290.60 |
| 1,000 | A | 11,000 | 21,472,000 | 55,000 | 2,005.54 | 2,853.69 |
| 1,000 | B | 11 | 21,472 | 55,000 | 2.84 | 2,845.78 |
| 1,000 | C | 11 | 21,472 | 55,000 | 2.80 | 2,924.15 |

### Same ten creation requests

Now each wallet chooses the first available number for each type. A and B can put all ten at 0. C spreads them across 0 through 9. With 1,000 supported formulas the difference is substantial.

| Types | Wallet | Keys generated | Response bytes | Probes | Signer ms | Calculator ms |
| ---: | :---: | ---: | ---: | ---: | ---: | ---: |
| 1,000 | A | 2,000 | 3,904,000 | 10,000 | 362.64 | 549.72 |
| 1,000 | B | 2 | 3,904 | 10,000 | 0.47 | 560.30 |
| 1,000 | C | 11 | 21,472 | 55,000 | 2.89 | 3,056.27 |

A uses ten independent keys for the ten funded addresses, B uses one, and C uses ten. C checks **5.5 times as many addresses** as A in this layout. A wallet that always assigns a new number to every account would see the first table instead. Both layouts assume an initial key per formula and no missing creation inputs. Neither describes a typical distribution of accounts.

## What happens on restore?

- **Two devices.** Start both from the same phrase with no reservations. One picks the direct type at 0 and one picks the proxy at 0. Under C both get the same key. Each device followed its local rule. Recovery reports both addresses and flags the collision. Stopping at the first match would miss funds.
- **Unexpected funding.** The same two matches can arise if someone sends funds to a second predicted address. A balance gives no evidence that the owner chose the second formula. A shared commitment lets an observer compute that other address from either formula's exposed commitment alone.
- **Missing history.** A scan using only the shared path misses the original per-type fixtures. A transition would still need legacy scans. An unsupported type at 0 or a gap can hide later accounts. The experiment fails on a missing chain or exhausted scan limit.
- **Changed authority.** A simulated change of signing scheme on one chain leaves the original address discoverable. The old credential matches only on the other chain. Live permission checks remain necessary.

## What the contracts did

The [independent check](../tools/check_shared_keys.py) used two disposable EVMs with chain ID 31337 and the same experimental ML-DSA-65 key at number 0. It funded the [direct account](../types/erc-8499/mldsa65-v1/specification.md) and [proxy](../types/erc-8499/pace-mldsa65-v1/specification.md) with 7 wei each before deployment. Both addresses had empty code and the proxy had no registration event. Deployment preserved both balances.

Each contract accepted its own ERC-1271 message signature. Both rejected the other's signature after adjusting the envelope, and both rejected signatures made for another chain ID. The proxy also rejected a signature for the wrong address. These controls cover these two message validators only.

After rotating the direct account to key index 1, index 0 failed on that account and remained the proxy's sole admin. A signer retiring a shared key would have to find every remaining authorization separately.

## A smaller change to test on hardware

Both formulas begin with `keccak256(publicKey)`. The [tests](../tests/test_restore.py) reproduce the four original addresses from that commitment alone. At 1,000 types in the fixed layout, A could return 352,000 bytes of commitments instead of 21,472,000 bytes of public keys, a **61-fold reduction**. It still generates 11,000 keys. The signer must compute the commitments itself. This only works for formulas that accept those commitments and does not replace public keys needed for signing or verification.

## Reproduce

Run `make check` for the fast tests and `make benchmark > /tmp/restore.json` for fresh measurements. To run the contract checks, complete the [reference build](../docs/reproduce.md#reference-wallet) and run the following in that shell.

```sh
cd "$WORK/reference"
PYTHONPATH=. uv run --locked python "$REGISTRY/tools/check_shared_keys.py"
```

The benchmark uses a public test phrase and native ML-DSA-65 on a Ryzen 5 2600 desktop. Each row has three trials with rotating order. Signer time includes path derivation and raw public key generation from a precomputed BIP-39 seed. Payload counts raw responses only. Calculator time includes the registry interpreter and address formatting. The first two entries are real formulas. Additional entries alternate between copies of those two formulas with distinct synthetic factory addresses and labels. The interpreter evaluates every formula independently. A specialized implementation could cache shared intermediate hashes.

The scanner measures initial addresses at key index 0 only. Chain use is an in-memory lookup. The results exclude hardware transport, network latency, key history, reverse discovery and authorization. These numbers cannot predict end-to-end restore time on a hardware wallet.
