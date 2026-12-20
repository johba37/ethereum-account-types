import RecoveryCli

open Auth Auth.Recovery

#print axioms necessary_iff
#print axioms sufficient_iff
#print axioms classify_correct
#print axioms matchesAllOf_iff
#print axioms walletPolicy_iff
#print axioms direct_iff
#print axioms frame_iff
#print axioms usedRecovered

namespace RecoveryTests

def a : Key := ⟨1,11⟩
def b : Key := ⟨2,22⟩
def c : Key := ⟨3,33⟩
def d : Key := ⟨4,44⟩
def recovered := held [a,b]
def hybrid := Rule.allOf [a,b]
def weakened := (Rule.allOf [a]).either (Rule.allOf [b])
def guardian := Rule.allOf [c]
def disabled := some Rule.disabled
def account : Actions := ⟨some hybrid, some hybrid, disabled, disabled⟩
def wanted := some [a,b]

-- The four examples in the design note, plus disabled and unknown routes.
#guard classify (some hybrid) recovered == .exclusive
#guard classify (Rule.threshold 2 [a,c]) recovered == .shared
#guard classify (Rule.threshold 1 [a,c]) recovered == .independent
#guard classify (Rule.threshold 2 [a,c,d]) recovered == .insufficient
#guard classify disabled recovered == .disabled
#guard classify none recovered == .unknown
#guard classify (Rule.threshold 2 [a,a]) recovered == .unknown
#guard classify (Rule.threshold 0 [a,b]) recovered == .unknown
#guard classify (Rule.threshold 3 [a,b]) recovered == .unknown
#guard classify (some hybrid) (held [a]) == .shared
#guard classify (some hybrid) (held []) == .insufficient

-- An exact expectation rejects both weaker and stricter rules.
#guard classify (some weakened) recovered == .exclusive
#guard !matchesAllOf weakened [a,b]
#guard !matchesAllOf (hybrid.both guardian) [a,b]
#guard matchesAllOf ((Rule.allOf [b]).both (Rule.allOf [a])) [a,b]
#guard !matchesAllOf Rule.disabled [a,b]
#guard checkPolicy account recovered wanted
#guard !checkPolicy {account with spend := some weakened} recovered wanted
#guard !checkPolicy {account with upgrade := some guardian} recovered wanted
#guard !checkPolicy {account with rotate := none} recovered wanted
#guard !checkPolicy {account with recover := some (guardian.either hybrid)} recovered wanted
-- A co-signer can veto recovery but cannot take over independently.
#guard checkPolicy {account with recover := some (guardian.both hybrid)} recovered wanted
#guard !checkPolicy {account with spend := disabled} recovered none

-- Native Frame signer replacement needs both the old and incoming list.
def boot : Boot.State := ⟨[a,b], 0, 123, 17⟩
def req (op : Action) : Request := ⟨1,42,op⟩
#guard classify (frameRule boot (req (.frame 77 1))) recovered == .exclusive
#guard classify (frameRule boot (req (.frame 77 0))) recovered == .disabled
#guard classify (frameRule boot (req (.replace 77 [c]))) recovered == .shared
#guard classify (frameRule boot (req (.replaceAndMigrate 77 [c] 99 0))) recovered == .shared
#guard classify (frameRule boot (req (.migrate 77 99 0))) recovered == .unknown

def direct : Direct.State := ⟨11,3,[10,11],false⟩
def directCheck (op : Action) := classify (some (directRule direct (req op))) (held [Direct.key direct])
#guard directCheck (.execute 3 99 100 0) == .exclusive
#guard directCheck (.execute 2 99 100 0) == .disabled
#guard directCheck (.rotate 3 10) == .disabled
#guard directCheck (.rotate 3 12) == .exclusive

open RecoveryCli
#guard (parseKeys "1:11,1:11").isOk == false
#guard (parseKeys "0:11").isOk == false
#guard (parseRule "2/1:11").isOk == false
#guard (parseRule "0/1:11").isOk == false
#guard (parseRule "0/").isOk == false
#guard (parseRule "1/1:11,1:11").isOk == false

end RecoveryTests
