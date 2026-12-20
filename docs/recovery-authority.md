# What did i actually recover?

Quick braindump for ERC-8499.

I restore my mnemonic. I get my ECDSA key A and my leanSPHINCS key B back. The account also mentions C. Is that a problem? Depends what C can do.

Say R is the set of credentials i recovered. For each action (spend, rotate, recover, upgrade) take the smallest sets of signers that can do it. Two questions seem enough for a first pass.

* **Necessary?** Does every way of doing it need at least one key in R?
* **Sufficient?** Is there a way of doing it with just keys in R?

| Rule | Necessary | Sufficient | What i'd show |
| --- | --- | --- | --- |
| A AND B | yes | yes | You control it |
| A AND C | yes | no | You need C. C can block you |
| A OR C | no | yes | C can also do it alone |
| 2 of A, C, D | no | no | You need help. C and D can act without you |

That last row is why just counting how many keys i recognise doesnt work. Also, A OR B passes both questions. If i expected a hybrid requiring **both** signatures i'd still want a warning.

The phishing case i keep coming back to is A AND B for spending but C can upgrade the wallet tomorrow. Check who can change the rules before saying “only you”. And if somebody adds me to a 2 of 2 i never asked for, please dont suggest i deposit there.

First experiment in Lean: prove the two checks against the actual policy, then try the single-key reference account and the hybrid bootloader. Keep an unknown result if we cant establish the policy from code and current state. An empty list of ways to spend means nobody can spend. It shouldn't count as successful recovery.

Open question for later — how do we cover delayed recovery and changes of policy across transactions? Even a perfect policy check can't tell us who else has a copy of the mnemonic.
