"""A bounded sequence of byte operations. No imports or callbacks from a manifest."""

import re
from dataclasses import dataclass

from eth_abi import encode
from eth_abi.exceptions import ParseError
from eth_abi.grammar import TupleType, parse
from eth_utils import keccak, to_checksum_address

MAX_BYTES = 65536


def raw(value, size=None):
    if not isinstance(value, str) or not re.fullmatch(r"0x(?:[a-fA-F0-9]{2})*", value):
        raise ValueError("expected 0x-prefixed even-length hex")
    data = bytes.fromhex(value[2:])
    if len(data) > MAX_BYTES or (size is not None and len(data) != size):
        raise ValueError(f"unexpected byte length {len(data)} (expected {size})")
    return data


def hex0(data):
    return "0x" + data.hex()


def create2(factory, salt, init_hash):
    if (len(factory), len(salt), len(init_hash)) != (20, 32, 32):
        raise ValueError("CREATE2 requires a 20-byte factory and two 32-byte arguments")
    return keccak(b"\xff" + factory + salt + init_hash)[-20:]


def abi_value(typ, arg, read):
    if typ.is_array:
        if typ.arrlist != ((),) or not isinstance(arg, list) or not arg:
            raise ValueError("expected a nonempty one-dimensional dynamic array")
        return [abi_value(typ.item_type, item, read) for item in arg]
    if isinstance(typ, TupleType):
        if not isinstance(arg, list) or len(arg) != len(typ.components):
            raise ValueError("ABI tuple shape mismatch")
        return tuple(abi_value(t, a, read) for t, a in zip(typ.components, arg, strict=True))
    data = read(arg)
    name = typ.to_type_str()
    if name == "bytes":
        return data
    if name == "address" and len(data) == 20:
        return data
    if typ.base == "uint" and typ.sub in range(8, 257, 8) and len(data) * 8 == typ.sub:
        return int.from_bytes(data, "big")
    if typ.base == "bytes" and typ.sub in range(1, 33) and len(data) == typ.sub:
        return data
    raise ValueError(f"unsupported ABI type or incorrect width for {name}")


def abi_step(step, read):
    types = step["types"]
    if len(types) != len(step["args"]):
        raise ValueError("ABI arity mismatch")
    values = []
    for name, arg in zip(types, step["args"], strict=True):
        if name.count("(") > 4:
            raise ValueError("ABI nesting limit exceeded")
        try:
            typ = parse(name)
        except ParseError as exc:
            raise ValueError(f"invalid ABI type {name}") from exc
        if typ.to_type_str() != name:
            raise ValueError("noncanonical ABI type")
        values.append(abi_value(typ, arg, read))
    prefix = b""
    if "function" in step:
        signature = step["function"] + "(" + ",".join(types) + ")"
        prefix = keccak(text=signature)[:4]
    return prefix + encode(types, values)


@dataclass(frozen=True)
class Result:
    address: str
    trace: dict[str, str]


def calculate(manifest, inputs, code=None):
    """Evaluate an already schema-validated manifest using raw public values."""
    if not isinstance(inputs, dict) or set(inputs) != set(manifest["inputs"]):
        raise ValueError(f"expected exactly these inputs: {', '.join(manifest['inputs'])}")
    values = {name: raw(value) for name, value in manifest["constants"].items()}
    if "creationCodeKeccak256" in manifest:
        if not code or hex0(keccak(code)) != manifest["creationCodeKeccak256"]:
            raise ValueError("creation code hash mismatch")
        if "creationCode" in values:
            raise ValueError("duplicate creationCode")
        values["creationCode"] = code
    for name, spec in manifest["inputs"].items():
        if name in values:
            raise ValueError(f"duplicate name {name}")
        data = raw(inputs[name], spec["bytes"])
        if spec["nonzero"] and not any(data):
            raise ValueError(f"zero {name}")
        if spec.get("derivation", {}).get("scheme") == "erc-8499/lean-sphincs-v1" and not any(
            data[18:]
        ):
            raise ValueError("zero leanSPHINCS root")
        values[name] = data

    referenced = set()
    trace = {}
    for step in manifest["steps"]:
        name, op, args = step["id"], step["op"], step["args"]
        if name in values:
            raise ValueError(f"duplicate name {name}")
        budget = MAX_BYTES

        def read(ref, step_name=name):
            nonlocal budget
            if not isinstance(ref, str) or ref not in values:
                raise ValueError(f"{step_name}: expected an earlier value, got {ref!r}")
            referenced.add(ref)
            budget -= len(values[ref])
            if budget < 0:
                raise ValueError("step input too large")
            return values[ref]

        if op == "abi":
            result = abi_step(step, read)
        elif op == "concat":
            result = b"".join(read(ref) for ref in args)
        elif op == "keccak256" and len(args) == 1:
            result = keccak(read(args[0]))
            trace[name] = hex0(result)
        elif op == "create2" and len(args) == 3:
            result = create2(*(read(ref) for ref in args))
            trace[name] = to_checksum_address(result)
        elif op == "address" and len(args) == 1:
            if step is not manifest["steps"][-1]:
                raise ValueError("address must be the last step")
            result = read(args[0])
            if len(result) != 20:
                raise ValueError("address requires a 20-byte value")
            trace[name] = to_checksum_address(result)
        else:
            raise ValueError(f"invalid operation or arity: {op}")
        if len(result) > MAX_BYTES:
            raise ValueError("step result too large")
        values[name] = result

    if manifest["steps"][-1]["op"] not in ("create2", "address"):
        raise ValueError("last step must be create2 or address")
    unused = set(values) - referenced - {name}
    if unused:
        raise ValueError(f"unused values: {sorted(unused)}")
    return Result(trace[name], trace)
