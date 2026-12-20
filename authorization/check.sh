#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
lake build
lake env lean Tests.lean
lake env lean RecoveryTests.lean
check_recovery() {
    local expected="$1"
    shift
    local output
    output=$(.lake/build/bin/recovery "$@")
    if [[ "${output##*$'\n'}" != "combined policy check: $expected" ]]; then
        printf '%s\n' "$output" >&2
        exit 1
    fi
}
check_recovery PASS 1:11,2:22 2/1:11,2:22 off off off 1:11,2:22
check_recovery UNCONFIRMED 1:11,2:22 1/1:11,2:22 off off off 1:11,2:22
check_recovery UNCONFIRMED 1:11 1/1:11 off off 1/3:33
check_recovery UNCONFIRMED 1:11 1/1:11 off unknown off
check_recovery UNCONFIRMED - 1/1:11 off off off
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
