import json
import shutil
import sys
from dataclasses import replace

import pytest
from eth_utils import keccak, to_checksum_address
from jsonschema import Draft202012Validator

from account_types.__main__ import main
from account_types.calculator import create2
from account_types.registry import ROOT, Profile, read_json, registry, validate_manifest

DIRECT = "erc-8499/mldsa65-v1"
PROXY = "erc-8499/pace-mldsa65-v1"


@pytest.fixture
def direct():
    return registry()[DIRECT]


def test_catalog_and_vectors():
    Draft202012Validator.check_schema(read_json(ROOT / "schema.json"))
    catalog = registry()
    assert {DIRECT, PROXY} <= catalog.keys()
    for profile in catalog.values():
        assert profile.vectors()
    assert (
        catalog[DIRECT].vectors()[0]["expected"]["address"]
        == "0x16D61a1b56250406221578689596623b6F452eec"
    )
    assert (
        catalog[PROXY].vectors()[0]["expected"]["address"]
        == "0x2a6477882b404100AE0fDAfa431D74f302D39eF4"
    )


def test_eip1014_example_zero():
    address = create2(bytes(20), bytes(32), keccak(b"\x00"))
    assert to_checksum_address(address) == "0x4D1A2e2bB4F88F0250f26Ffff098B0b30B26BF38"


def test_label_is_one_component(direct):
    assert direct.paths(17) == {
        "publicKey": ["SLIP-0028", "60", "17", DIRECT, "ML-DSA-65", "0", "seed"]
    }
    for invalid in (False, -1, 2**256, "01"):
        with pytest.raises(ValueError):
            direct.paths(invalid)


def test_same_input_different_construction(direct):
    vector = direct.vectors()[0]
    proxy = registry()[PROXY]
    same = proxy.predict(vector["inputs"])
    assert same.trace["actorId"] == vector["expected"]["actorId"]
    assert same.address != vector["expected"]["address"]
    assert proxy.vectors()[0]["inputs"] != vector["inputs"]


@pytest.mark.parametrize("value", ["00", "0x01", "0xzz", "0x" + "00" * 1952, "0x" + "01" * 1953, 5])
def test_bad_public_key(direct, value):
    with pytest.raises(ValueError):
        direct.predict({"publicKey": value})


def test_reject_extra_missing_or_private_inputs(direct):
    public = direct.vectors()[0]["inputs"]
    for data in ({}, {**public, "seed": "0x01"}, {"publicKey": "0x" + "ff" * 32}):
        with pytest.raises(ValueError):
            direct.predict(data)


def test_code_and_manifest_pins(direct, tmp_path):
    inputs = direct.vectors()[0]["inputs"]
    with pytest.raises(ValueError, match="code hash"):
        replace(direct, code=direct.code + b"\x00").predict(inputs)
    shutil.copytree(ROOT / "types", tmp_path / "types")
    shutil.copy(ROOT / "registry.json", tmp_path)
    file = tmp_path / "types" / DIRECT / "manifest.json"
    file.write_bytes(file.read_bytes() + b" ")
    with pytest.raises(ValueError, match="digest mismatch"):
        registry(tmp_path)


def test_duplicate_json_key(tmp_path):
    file = tmp_path / "input.json"
    file.write_text('{"value":"0x01","value":"0x02"}')
    with pytest.raises(ValueError, match="duplicate"):
        read_json(file)


def test_closed_schema(direct):
    for change in (
        {"script": "test"},
        {"label": "../test"},
        {"network": "mainnet"},
        {"version": 2},
    ):
        with pytest.raises(ValueError):
            validate_manifest({**direct.manifest, **change})
    direct.manifest["steps"][0]["op"] = "fetch"
    with pytest.raises(ValueError):
        validate_manifest(direct.manifest)


@pytest.mark.parametrize("bad_ref", ["later", "actorId", "unknown"])
def test_forward_or_unknown_reference(direct, bad_ref):
    inputs = direct.vectors()[0]["inputs"]
    direct.manifest["steps"][0]["args"] = [bad_ref]
    with pytest.raises(ValueError, match="earlier"):
        direct.predict(inputs)


def test_shadowing_and_unused_values(direct):
    inputs = direct.vectors()[0]["inputs"]
    direct.manifest["constants"]["extra"] = "0x"
    with pytest.raises(ValueError, match="unused"):
        direct.predict(inputs)
    direct.manifest["steps"][0]["id"] = "factory"
    with pytest.raises(ValueError, match="duplicate"):
        direct.predict(inputs)


@pytest.mark.parametrize(
    "kind", ["bytes31", "uint", "uint7", "string", "address", "(bytes32", "bytes32[]"]
)
def test_bad_abi_width_or_shape(direct, kind):
    inputs = direct.vectors()[0]["inputs"]
    direct.manifest["steps"][1]["types"] = [kind]
    with pytest.raises(ValueError):
        direct.predict(inputs)


def test_bounded_step(direct):
    inputs = direct.vectors()[0]["inputs"]
    direct.manifest["steps"][:0] = [
        {"id": "wide", "op": "concat", "args": ["publicKey"] * 16},
        {"id": "larger", "op": "concat", "args": ["wide"] * 3},
    ]
    with pytest.raises(ValueError, match="too large"):
        direct.predict(inputs)


def test_lean_order_and_nonce():
    lean = Profile.load(ROOT / "examples" / "lean-account")
    first, other = lean.vectors()
    assert first["expected"]["account"] != other["expected"]["account"]
    lean.manifest["steps"][0]["args"][0].reverse()
    assert lean.predict(first["inputs"]).address != first["expected"]["account"]


def test_winterlock_has_two_distinct_addresses():
    winter = Profile.load(ROOT / "examples" / "winterlock")
    [vector] = winter.vectors()
    result = winter.predict(vector["inputs"])
    assert result.trace["owner"] == "0xd2479c9aC75d9757FCec547486CB5328a74e17fd"
    assert result.address == "0x34e8338b540E8F6C296B218D8C2d4bfAB2e514EB"
    assert winter.paths(0) == {}


def test_cli_public_file(direct, tmp_path, monkeypatch, capsys):
    v = direct.vectors()[1]
    file = tmp_path / "public.json"
    file.write_text(json.dumps(v["inputs"]))
    monkeypatch.setattr(
        sys, "argv", ["account_types", "predict", DIRECT, "--inputs", str(file), "--trace"]
    )
    main()
    assert json.loads(capsys.readouterr().out) == v["expected"]


def test_cli_rejects_unknown_labels(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["account_types", "path", "winterlock", "0"])
    with pytest.raises(SystemExit) as exc:
        main()
    assert exc.value.code == 2 and "unknown label" in capsys.readouterr().err
