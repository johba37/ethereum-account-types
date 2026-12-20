# ERC-8499 recovery — who can spend, and who can change the rules?

A wallet restores **A** (ECDSA) and **B** (leanSPHINCS) from one mnemonic. It expects both signatures on every payment. A keystore lists A and B. **Could a third key C still take the funds?**

| Spending rule | Who can install arbitrary code? | What the wallet learns |
| --- | --- | --- |
| A AND B | Nobody | Both signatures are required. |
| A OR B | Nobody | The recovered keys control spending, but either signature alone works. |
| A AND B | C alone | C can install code that bypasses both signatures. |
| A AND B | Unknown | The wallet cannot establish exclusive control. |

Assume rotation and recovery are disabled in these examples. Only the first row passes the expected hybrid policy and the administrator checks together.

For each action, ask **can the recovered keys act alone?** Then ask **can anyone act without them?** Apply this to spending, key rotation, recovery and upgrades. Separately check whether the spending rule requires exactly the expected signatures.

**What Lean proves.** The classifier answers these questions correctly for supplied monotone policies at a fixed state. Proving that deployed or counterfactual EVM code enforces those policies on every path remains open.

[Wallet theorem](Authorization/Recovery.lean#L221-L236) · [Executable examples](RecoveryTests.lean#L28-L54) · [Account models](Authorization/RecoveryModels.lean) · [Run locally](#try-the-policy-model) · [Design note](../docs/recovery-authority.md)

## Why two checks work

At a fixed state, take a rule where unused keys can be left out. Let R be the set of available approvals from recovered credentials. Test the rule once with R and once with every credential outside R. If even all outsiders together fail, no smaller outsider group can succeed. If all recovered credentials together fail, no subset of them suffices.

| Can R act? | Can outsiders act without R? | Result |
| --- | --- | --- |
| Yes | No | Exclusive for this action |
| Yes | Yes | Independent authority also exists |
| No | Yes | Insufficient credentials |
| No | No | Shared if any group can act, otherwise disabled |

When both sides fail, a third check with all credentials separates shared authority from a disabled action. A missing rule always returns unknown. The two sides refer to credentials. A signature rule cannot reveal whether another person holds a copy of the same key.

`walletPolicy_iff` proves that a combined pass means exactly the following.

1. Recovered credentials are necessary and sufficient for spending.
2. Rotation, recovery and upgrade policies are all known. No such action can succeed without at least one recovered credential. A co-signer can still veto these actions.
3. If an expected all-of spending rule is supplied, the actual rule accepts exactly the same signer sets. `matchesAllOf_iff` proves this by checking the expected set and removing each required signer in turn from the universe of keys. This comparison concerns which keys are required. The account must separately enforce any ordering and encoding constraints.

## What connects to an account

- `direct_iff` relates a specific execute or rotate request to the direct account model under an explicit assumption about availability of an accepted verifier receipt. It includes the lock, nonce, and freshness checks.
- `frame_iff` relates the native Frame check to the current signer policy. A replacement needs the old and new lists. Standalone migration and installation are outside this adapter and return unknown.
- `usedRecovered` turns the existing wallet theorem's all-of approval conclusion into evidence that some recovered credential approved the request, provided the policy requires one.

These are checks of supplied policies for a fixed action and state. A real wallet needs independent evidence that the rules cover all effective routes, including indirect upgrades and delayed recovery. The classifier does not derive credentials, inspect a deployment, simulate future transitions or prove that a signer is usable. The separate bytecode prototype still reports unknown authority.

## Try the policy model

From `authorization/`, build with `lake build recovery`. Use public identifiers only. No mnemonic, private key or network access is needed.

```sh
R=1:11,2:22
# Both signatures required. The same two keys can rotate the signer list.
.lake/build/bin/recovery "$R" "2/$R" "2/$R" off off "$R"
# Either signature works. Control is exclusive, but the hybrid expectation fails.
.lake/build/bin/recovery "$R" "1/$R" "2/$R" off off "$R"
# Both signatures required to spend. C can replace the implementation alone.
.lake/build/bin/recovery "$R" "2/$R" "2/$R" off 1/3:33 "$R"
# An independent credential is needed for spending. The upgrade rule is unknown.
.lake/build/bin/recovery "$R" 2/1:11,3:33 off off unknown
```

Arguments in order are the recovered keys, **spend**, **rotate**, **recover**, **upgrade**, and an optional expected all-of spending list. Keys use decimal `verifier:commitment` pairs. Use `-` for no recovered keys. Each rule is `threshold/key-list`, `off` for a known disabled action, or `unknown` when evidence is missing. The CLI accepts at most 64 distinct keys per list. Zero fields, duplicate entries and invalid thresholds are rejected.

The program prints the assessment for each action. Exit code 0 means the model ran, 1 means invalid input and 64 means incorrect arguments. A policy result never authorizes deposits or signing.
