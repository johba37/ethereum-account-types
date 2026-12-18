# Proposing an account type

Start with an address-only fixture under `examples/` if the origin of the keys, address algorithm or recovery procedure is still unsettled.

For a proposed registry entry, create `types/<namespace>/<name>/` and include the following files.

1. **specification.md** defines a label you are entitled to use, the fixed initial schemes, exact input encodings and paths, backup requirements and the address calculation. Describe use before deployment, current and retired key discovery, reverse lookup limits, permissions per chain, signing and verification. Include any classical paths and stateful key recovery requirements. Identify which cases a wallet cannot recover from the phrase alone.
2. **manifest.json** follows the [schema](schema.json) and [design](docs/design.md). V1 only admits the local ML-DSA-65 profile for registered derivation. Propose a format extension when necessary.
3. **creation.hex** supplies the exact creation bytes when needed. Pin their Keccak-256 digest, upstream source revision, compiler settings and redistribution terms.
4. **vectors.json** contains public inputs, exact derivation paths, intermediate hashes and expected checksummed addresses. Compare against an independent implementation or deployed factory in a disposable environment. Include the reproduction command. Never commit private keys or real wallet backups.

Add the SHA-256 digest of the manifest to [registry.json](registry.json) and link the specification in the README. Run `make check`. Reviewers should reproduce the vectors and check the label's provenance before accepting the entry.

Preserve previously published labels and their manifests. Corrections to the surrounding documentation can retain the label. New address calculations require new labels. Leave old entries available to restoring wallets.
