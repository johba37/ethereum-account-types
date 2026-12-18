// Optional independent calculation using viem and Winterlock's pinned public files.
const assert = require("node:assert/strict");
const { execFileSync } = require("node:child_process");
const { readFileSync } = require("node:fs");
const path = require("node:path");
const { createRequire } = require("node:module");

const upstream = path.resolve(process.argv[2] || ".");
const source = file => execFileSync("git", [
  "-C", upstream, "show", "48acddcf29a93ab4a29f1ec3f7e17047bce27803:" + file,
], { encoding: "utf8" });
const { concatHex, encodeFunctionData, getContractAddress, keccak256, padHex,
  parseAbi, stringToHex, zeroAddress } = createRequire(path.join(upstream, "app/package.json"))("viem");
const folder = path.resolve(__dirname, "../examples/winterlock");
const [vector] = require(path.join(folder, "vectors.json"));
const { constants } = require(path.join(folder, "manifest.json"));
const { deployer, member } = JSON.parse(source("contracts/flat-owner.json"));
const solo = source("app/src/lib/solo.ts");
const parameter = name => RegExp(name + ": getAddress\\('(0x[0-9a-fA-F]+)'\\)").exec(solo)[1];
const proxy = /PROXY_CREATION_CODE: Hex = '(0x[0-9a-fA-F]+)'/.exec(solo)[1];

assert.equal(readFileSync(path.join(folder, "creation.hex"), "utf8").trim(), member.initCodePrefix);
assert.equal(vector.inputs.material, member.example.material);
const init = concatHex([member.initCodePrefix, member.example.material]);
const owner = getContractAddress({ opcode: "CREATE2", from: deployer, salt: member.salt, bytecode: init });
assert.equal(owner, member.example.address);
const setup = encodeFunctionData({
  abi: parseAbi(["function setup(address[],uint256,address,bytes,address,address,uint256,address)"]),
  functionName: "setup",
  args: [[owner], 1n, zeroAddress, "0x", parameter("fallbackHandler"), zeroAddress, 0n, zeroAddress],
});
const nonce = keccak256(stringToHex("winterlock.solo-safe.v1"));
const safeSalt = keccak256(concatHex([keccak256(setup), nonce]));
const bytecode = concatHex([proxy, padHex(parameter("singletonL2"), { size: 32 })]);
assert.equal(keccak256(bytecode), constants.safeInitHash);
const safe = getContractAddress({ opcode: "CREATE2", from: parameter("factory"), salt: safeSalt, bytecode });
assert.deepEqual(vector.expected, {
  memberHash: keccak256(init), owner, setupHash: keccak256(setup), safeSalt, safe,
});
console.log("Winterlock owner and solo Safe matched", owner, safe);
