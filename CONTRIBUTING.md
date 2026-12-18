# Proposing an account type

An entry groups account types that share an original deployment configuration. Use an existing entry when the bootloader, factory and address rules still apply. An implementation installed later at the same address does not need a new entry.

1. Write or extend `entries/<id>/README.md`. Identify the immutable deployment inputs, source revision, compiler settings and signer configurations. Document each proposed type label, its provenance, paths, input encodings, discovery and backup requirements, and how to verify permissions and signing requests after migration.
2. Create `types/<label>/manifest.json` and `vectors.json` per [schema](schema.json) and [design](docs/design.md). A new initial scheme set or incompatible derivation needs a separate label. Include exact public inputs, paths, intermediate hashes and predicted addresses. Pin any required creation bytes in `creation.hex` with their Keccak-256 digest and redistribution terms.
3. Put the SHA-256 digest of the manifest under the entry’s `types` in [registry.json](registry.json). Keep entry IDs separate from type labels. Link the entry in the README. Preserve previously issued labels and calculations for recovery.
4. Run `make check`. Compare predictions with an independent implementation or deployed factory on a disposable chain. Include [reproduction instructions](docs/reproduce.md).

Use `examples/` for comparisons outside the registry. Never commit private keys or real wallet backups.
