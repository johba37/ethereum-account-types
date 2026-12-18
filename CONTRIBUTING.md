# Proposing a script type

Choose a unique short label, such as `mldsa65-v1`. This registry accepts up to 255 lowercase ASCII letters, digits, dots, underscores or hyphens, starting with a letter or digit. Independent types use a domain you control followed by `/` and a name. Keep the full label for any existing accounts. Don't use `default`: SLIP-0028 reserves it for coins whose addresses are all of one kind.

Reuse an existing label when its initial key derivation, signer set and address calculation still apply. Assign a new label when any of these changes. Installing another implementation at the same address keeps the original label.

1. Write `types/<label>/specification.md`. Describe the label’s provenance, paths, ordered inputs, encodings, deployment constants, source revision and build settings. Document discovery, backups and how to verify permissions and signing requests after migration. Several scripts can link to shared rules in `docs/`.
2. Add `manifest.json` and `vectors.json` in the same folder following the [schema](schema.json) and [design](docs/design.md). Include public inputs, paths, intermediate hashes and predicted addresses. Pin any required creation bytes in `creation.hex` with their Keccak-256 digest and redistribution terms.
3. Add the label and SHA-256 digest of its manifest to `types` in [registry.json](registry.json). Add one [README row](README.md#registry) linking to the specification and calculation. Preserve previously issued labels and calculations for recovery.
4. Run `make check`. Compare predictions with an independent implementation or deployed factory on a disposable chain. Include [reproduction instructions](docs/reproduce.md).

Use `examples/` for comparisons outside the registry. Never commit private keys or real wallet backups.
