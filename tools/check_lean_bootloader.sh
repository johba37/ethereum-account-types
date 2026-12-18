#!/usr/bin/env bash
# Build the pinned upstream contracts in a temporary checkout. No live RPC or user keys.
set -euo pipefail

root=$(cd "$(dirname "$0")/.." && pwd)
forge="${FORGE:-forge}"
command -v "$forge" >/dev/null || forge="$HOME/.foundry/bin/forge"
"$forge" --version
revision=b7ddb5545e9c24c8c3e27eae71484b0a63774df5
work=$(mktemp -d)
echo "Temporary workspace: $work"
git clone -q --no-checkout https://github.com/kassandraoftroy/lean-account.git "$work/lean"
cd "$work/lean"
git checkout -q --detach "$revision"
git submodule update -q --init --depth 1 lib/account-abstraction lib/forge-std lib/lean-sphincs lib/openzeppelin-contracts
cp "$root/tools/LeanRegistry.t.sol" test/
for profile in lean-v1-pq lean-v1-hybrid; do
    mkdir "test/fixtures/$profile"
    cp "$root/types/erc-8499/$profile/"{manifest,vectors}.json "test/fixtures/$profile/"
done
"$forge" test --match-path test/LeanRegistry.t.sol -vv
