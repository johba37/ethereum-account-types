#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
lake build
lake env lean Tests.lean
expect_status() {
    local expected="$1"
    shift
    local actual=0
    .lake/build/bin/wallet "$@" || actual=$?
    if [[ "$expected" != "$actual" ]]; then
        echo "Expected status $expected, got $actual" >&2
        exit 1
    fi
}
expect_status 2 direct fixtures/direct.hex 33945:1 33945:1
expect_status 2 lean fixtures/lean.hex 1:11,2:22 1:11,2:22
expect_status 1 lean fixtures/lean.hex 1:11 1:11,2:22
expect_status 1 direct fixtures/direct.hex 33945:1 33945:2
expect_status 1 lean fixtures/direct.hex 1:11 1:11
expect_status 1 direct fixtures/direct.hex 1:11 1:11
expect_status 1 lean fixtures/lean.hex invalid invalid
