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

DIRECT = "mldsa65-v1"
PROXY = "pace-mldsa65-v1"
PQ = "lean-v1-pq"
HYBRID = "lean-v1-hybrid"
EOA_INDEX = "eoa-index"
EOA_ACCOUNT = "eoa-account"


@pytest.fixture
def direct():
    return registry()[DIRECT]


def test_catalog_and_vectors():
    Draft202012Validator.check_schema(read_json(ROOT / "schema.json"))
    catalog = registry()
    assert set(catalog) == {PQ, HYBRID, DIRECT, PROXY, EOA_INDEX, EOA_ACCOUNT}
    pq, hybrid = catalog[PQ], catalog[HYBRID]
    for field in ("factory", "pqVerifier", "proxyHash"):
        assert pq.manifest["constants"][field] == hybrid.manifest["constants"][field]
    for profile in (pq, hybrid):
        first, second = profile.vectors()
        assert first["paths"] == second["paths"]
        assert first["inputs"]["key"] == second["inputs"]["key"]
        assert [int(v["inputs"]["nonce"], 16) for v in (first, second)] == [0, 1]
        assert first["expected"]["account"] != second["expected"]["account"]
    assert pq.vectors()[0]["inputs"]["key"] != hybrid.vectors()[0]["inputs"]["key"]
    assert pq.vectors()[0]["expected"]["account"] == "0x1A1f8c2D2Ec6bC85c6d061860002DCD44e160f6B"
    assert (
        hybrid.vectors()[0]["expected"]["account"] == "0xbbee931f0099D8Ff6360Ffd5A57a0BAde1A0C868"
    )


def test_signer_paths():
    pq, hybrid = registry()[PQ], registry()[HYBRID]
    for label, profile in [(PQ, pq), (HYBRID, hybrid)]:
        assert profile.paths(2)["key"] == [
            "SLIP-0028",
            "60",
            "2",
            label,
            "erc-8499/lean-sphincs-v1",
            "0",
            "seed",
        ]
    assert "owner" not in pq.paths(2)
    assert hybrid.paths(2)["owner"] == "m/44'/60'/2'/0/0"
    with pytest.raises(ValueError, match="BIP-32"):
        hybrid.paths(2**31)


def test_reject_invalid_lean_inputs():
    profile = registry()[HYBRID]
    inputs = profile.vectors()[0]["inputs"]
    for field, value in (
        ("owner", "0x" + "00" * 20),
        ("key", "0x" + "12" * 18 + "00" * 18),
        ("nonce", "0x01"),
    ):
        with pytest.raises(ValueError):
            profile.predict({**inputs, field: value})
    for field in inputs:
        with pytest.raises(ValueError):
            profile.predict({k: v for k, v in inputs.items() if k != field})
    profile.manifest["inputs"]["key"]["bytes"] = 1952
    with pytest.raises(ValueError):
        validate_manifest(profile.manifest)


def test_cli_lists_script_labels(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["account_types", "list"])
    main()
    assert capsys.readouterr().out.splitlines() == [
        PQ,
        HYBRID,
        DIRECT,
        PROXY,
        EOA_INDEX,
        EOA_ACCOUNT,
    ]


def test_reject_duplicate_script_label(tmp_path):
    pair = f'"{PQ}": "{read_json(ROOT / "registry.json")["types"][PQ]}"'
    (tmp_path / "registry.json").write_text('{"version": 1, "types": {' + pair + ", " + pair + "}}")
    with pytest.raises(ValueError, match="duplicate JSON key"):
        registry(tmp_path)


def test_reject_mismatched_label(tmp_path):
    shutil.copytree(ROOT / "types", tmp_path / "types")
    data = read_json(ROOT / "registry.json")
    alias = "other"
    data["types"][alias] = data["types"].pop(PQ)
    (tmp_path / "types" / PQ).rename(tmp_path / "types" / alias)
    (tmp_path / "registry.json").write_text(json.dumps(data))
    with pytest.raises(ValueError, match="label mismatch"):
        registry(tmp_path)


def test_reference_account_addresses(direct):
    proxy = registry()[PROXY]
    assert (
        direct.vectors()[0]["expected"]["address"] == "0x97dDF08F5387548004F429642a2E8FF540f42fa0"
    )
    assert proxy.vectors()[0]["expected"]["address"] == "0xEFb37F3a8B293868985707b661F3761792d63265"


def test_eip1014_example_zero():
    address = create2(bytes(20), bytes(32), keccak(b"\x00"))
    assert to_checksum_address(address) == "0x4D1A2e2bB4F88F0250f26Ffff098B0b30B26BF38"


@pytest.mark.parametrize("label", [DIRECT, PROXY, PQ, HYBRID])
def test_script_type_matches_registry_label(label):
    profile = registry()[label]
    assert "/" not in label
    for v in profile.vectors():
        derived = [p for p in v["paths"].values() if isinstance(p, list)]
        assert len(derived) == 1
        assert derived[0][3] == label


def test_independent_domain_label_is_one_component(direct):
    direct.manifest["label"] = "example.org/account"
    validate_manifest(direct.manifest)
    assert direct.paths(0)["publicKey"][3] == "example.org/account"


def test_reject_qualified_registry_label(tmp_path):
    data = {"version": 1, "types": {"example.org/account": "0" * 64}}
    (tmp_path / "registry.json").write_text(json.dumps(data))
    with pytest.raises(ValueError, match="invalid registry entry"):
        registry(tmp_path)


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
    file = tmp_path / "types" / PQ / "manifest.json"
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


def test_cli_public_file(tmp_path, monkeypatch, capsys):
    v = registry()[HYBRID].vectors()[1]
    file = tmp_path / "public.json"
    file.write_text(json.dumps(v["inputs"]))
    monkeypatch.setattr(
        sys, "argv", ["account_types", "predict", HYBRID, "--inputs", str(file), "--trace"]
    )
    main()
    assert json.loads(capsys.readouterr().out) == v["expected"]


@pytest.mark.parametrize(
    "name",
    [
        "winterlock",
        "lean-account/v1",
        *("erc-8499/" + name for name in (DIRECT, PROXY, PQ, HYBRID)),
    ],
)
def test_cli_rejects_unknown_labels(name, monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["account_types", "path", name, "0"])
    with pytest.raises(SystemExit) as exc:
        main()
    assert exc.value.code == 2 and "unknown label" in capsys.readouterr().err


def test_existing_eoa_types():
    index, account = registry()[EOA_INDEX], registry()[EOA_ACCOUNT]
    assert index.paths(1)["eoa"] == "m/44'/60'/0'/0/1"
    assert account.paths(1)["eoa"] == "m/44'/60'/1'/0/0"
    with pytest.raises(ValueError, match="BIP-32"):
        index.paths(2**31)
    first, second = index.vectors(), account.vectors()
    assert first[0]["paths"] == second[0]["paths"]
    assert first[0]["expected"] == second[0]["expected"]
    assert first[0]["expected"]["account"] == registry()[HYBRID].vectors()[0]["inputs"]["owner"]
    assert first[1]["expected"] != second[1]["expected"]
    for profile in (index, account):
        for v in profile.vectors():
            assert v["expected"] == {"account": v["inputs"]["eoa"]}


def test_existing_eoa_rejects_bad_address():
    profile = registry()[EOA_INDEX]
    for value in ("0x" + "00" * 20, "0x" + "11" * 19, "0x" + "11" * 32):
        with pytest.raises(ValueError):
            profile.predict({"eoa": value})


def test_existing_eoa_manifest_shape():
    for change in (
        lambda m: m["constants"].update(extra="0x01"),
        lambda m: m["steps"].insert(0, {"id": "hash", "op": "keccak256", "args": ["eoa"]}),
        lambda m: m["inputs"].update(
            nonce={"bytes": 32, "description": "Deployment nonce", "nonzero": False}
        ),
        lambda m: m["inputs"]["eoa"]["derivation"].update(path="m/44'/60'/0'/{account}/0"),
    ):
        manifest = json.loads(json.dumps(registry()[EOA_INDEX].manifest))
        change(manifest)
        with pytest.raises(ValueError):
            validate_manifest(manifest)


def test_address_step_only_last(direct):
    vector = direct.vectors()[0]
    steps = direct.manifest["steps"]
    steps.append({"id": "copy", "op": "address", "args": [steps[-1]["id"]]})
    assert direct.predict(vector["inputs"]).address == vector["expected"]["address"]
    with pytest.raises(ValueError, match="only for an existing EOA"):
        validate_manifest(direct.manifest)
    steps.insert(0, {"id": "early", "op": "address", "args": ["publicKey"]})
    with pytest.raises(ValueError, match="last step"):
        direct.predict(vector["inputs"])
    example = {k: v for k, v in direct.manifest.items() if k != "label"}
    example["kind"] = "address-only"
    for spec in example["inputs"].values():
        spec.pop("derivation", None)
    with pytest.raises(ValueError, match="address-only example"):
        validate_manifest(example)
