// SPDX-License-Identifier: MIT
pragma solidity ^0.8.28;

import {Test} from "forge-std/Test.sol";
import {ERC1967Proxy} from "@openzeppelin/contracts/proxy/ERC1967/ERC1967Proxy.sol";
import {Deploy} from "../script/Deploy.s.sol";
import {UniversalAccountFactory as Factory} from "../src/UniversalAccountFactory.sol";
import {DefaultVerifiers} from "../src/libraries/DefaultVerifiers.sol";
import {IPortableAccountCore as Core, SIGNER_STORAGE} from "../src/interfaces/IPortableAccountCore.sol";

/// Compiled in the pinned Lean Account checkout by check_lean_bootloader.sh.
contract LeanRegistryTest is Test {
    Factory factory;
    bytes32 proxyHash;

    function setUp() public {
        (address deployed, address bootloader,) = new Deploy().run();
        factory = Factory(deployed);
        assertEq(address(factory.initialImplementation()), bootloader);
        proxyHash = keccak256(abi.encodePacked(type(ERC1967Proxy).creationCode, abi.encode(bootloader, "")));
    }

    function testLeanSphincs() public {
        _check("test/fixtures/lean-v1-pq/", false);
    }

    function testHybrid() public {
        _check("test/fixtures/lean-v1-hybrid/", true);
    }

    function _check(string memory folder, bool hybrid) private {
        string memory manifest = vm.readFile(string.concat(folder, "manifest.json"));
        assertEq(vm.parseJsonAddress(manifest, ".constants.factory"), address(factory));
        assertEq(vm.parseJsonBytes32(manifest, ".constants.proxyHash"), proxyHash);
        assertEq(vm.parseJsonAddress(manifest, ".constants.pqVerifier"), address(DefaultVerifiers.LEAN_SPHINCS));
        if (hybrid) assertEq(vm.parseJsonAddress(manifest, ".constants.ecVerifier"), address(DefaultVerifiers.ECDSA));

        string memory vectors = vm.readFile(string.concat(folder, "vectors.json"));
        uint256 i;
        while (vm.keyExistsJson(vectors, string.concat("$[", vm.toString(i), "]"))) {
            string memory path = string.concat("$[", vm.toString(i), "]");
            bytes memory key = vm.parseJsonBytes(vectors, string.concat(path, ".inputs.key"));
            address owner = hybrid ? vm.parseJsonAddress(vectors, string.concat(path, ".inputs.owner")) : address(0);
            if (hybrid) assertNotEq(owner, address(0));
            Core.Signer[] memory initial = this.signers(key, owner);
            uint256 nonce = uint256(vm.parseJsonBytes32(vectors, string.concat(path, ".inputs.nonce")));
            address expected = vm.parseJsonAddress(vectors, string.concat(path, ".expected.account"));
            assertEq(
                keccak256(abi.encode(initial, nonce)),
                vm.parseJsonBytes32(vectors, string.concat(path, ".expected.salt"))
            );
            assertEq(factory.initialImplementation().checkSigners(initial), SIGNER_STORAGE);
            assertEq(factory.getAddress(initial, nonce), expected);
            assertEq(expected.code.length, 0);
            payable(expected).transfer(7);
            assertEq(factory.create(initial, nonce), expected);
            assertEq(abi.encode(Core(expected).signers()), abi.encode(initial));
            assertEq(expected.balance, 7);
            emit log_named_address("Matched and deployed", expected);
            ++i;
        }
        assertGe(i, 2);
    }

    function signers(bytes calldata key, address owner) external view returns (Core.Signer[] memory) {
        assertEq(key.length, 36);
        bytes18 seed = bytes18(key[:18]);
        bytes18 root = bytes18(key[18:]);
        if (owner == address(0)) return DefaultVerifiers.leanSphincsSigners(seed, root);
        return DefaultVerifiers.hybridSigners(owner, seed, root);
    }
}
