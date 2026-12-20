import Main

open Auth

#print axioms Direct.authorization
#print axioms Direct.advances
#print axioms Direct.noReplay
#print axioms Boot.authorization
#print axioms Boot.initialization
#print axioms Guards.returnWord
#print axioms Guards.onlySelf
#print axioms Guards.entryPoint
#print axioms Guards.exactFragment
#print axioms Guards.selfFragment
#print axioms Guards.entryFragment
#print axioms Guards.directFragment
#print axioms wallet
#print axioms bypass
#print axioms Flow.coverage
#print axioms walletForRuntime

-- Synthetic oracle responses exercise the model. There is no signature material here.
def a : Key := ⟨1,11⟩
def b : Key := ⟨2,22⟩
def keys := [a,b]
def demo : Direct.State := ⟨11,3,[10,11],false⟩
def call : Request := ⟨1,42,.execute 3 99 100 0⟩
def auth : Direct.Envelope := ⟨5261,11,7⟩
def yes : Reply := ⟨true,32,1⟩
def oracle : Direct.Verify := fun k r sig =>
  if k == 11 && r == call && sig == 7 then yes else ⟨false,0,0⟩
def sigs : Boot.Verify := fun k _ sig =>
  if sig == [k.commitment.toUInt8] then ⟨true,32,Boot.magic⟩ else ⟨false,0,0⟩

#guard matchesPolicy keys keys
#guard !matchesPolicy [] []
#guard !matchesPolicy [a] keys
#guard !matchesPolicy keys [b,a]
#guard !matchesPolicy [a,a] [a,a]
#guard !matchesPolicy [a] [⟨2,11⟩]
#guard (Direct.step oracle demo call auth).isSome
#guard (Direct.step oracle demo {call with chain := 2} auth).isNone
#guard (Direct.step oracle demo {call with account := 43} auth).isNone
#guard (Direct.step oracle demo {call with action := .execute 3 99 101 0} auth).isNone
#guard (Direct.step oracle demo call {auth with size := 5260}).isNone
#guard (Direct.step oracle demo call {auth with publicKeyHash := 12}).isNone
#guard (Direct.step oracle {demo with entered := true} call auth).isNone
#guard (Direct.step (fun _ _ _ => yes) demo {call with action := .rotate 3 10} auth).isNone
#guard (Direct.step (fun _ _ _ => yes) demo {call with action := .rotate 3 12} auth).isSome
#guard !accepted 1 ⟨true,0,1⟩ && !accepted 1 ⟨true,32,2⟩ && !accepted 1 ⟨false,32,1⟩
#guard Boot.signed sigs call keys [0,1,11,0,1,22]
#guard !Boot.signed sigs call [] []
#guard !Boot.signed sigs call keys [0,1,11]
#guard !Boot.signed sigs call keys [0,1,22,0,1,11]
#guard !Boot.signed sigs call keys [0,1,11,0,1,22,0]
#guard !Boot.signed sigs call keys [0,1,11,1,1,22]
#guard !Boot.claims (fun k _ => k == a) keys call
#guard !Boot.claims (fun _ _ => true) [] call
#guard !Boot.frame (fun k _ => k == a) ⟨[a],0,1,1⟩ {call with action := .replace 123 keys}
#guard Boot.frame (fun _ _ => true) ⟨keys,0,1,1⟩ {call with action := .replace 123 [a]}
#guard !Boot.frame (fun _ _ => true) ⟨keys,0,1,1⟩ {call with action := .frame 123 0}
#guard (Boot.initProxy (fun _ _ => 41) 42 [] keys 0).isNone
#guard (Boot.initProxy (fun _ _ => 42) 42 keys [a] 0) == some keys

-- Neither a one-node certificate hiding a branch nor an unchecked effect at a
-- purported checkpoint is valid. PUSH data must not be interpreted as code.
#guard !checkFlow Flow.direct ⟨#[0x5b,0x55]⟩ {Flow.entry}
#guard !checkFlow ⟨[0],[]⟩ ⟨#[0xf1]⟩ {Flow.entry}
#guard (Flow.search Flow.boot ⟨#[0x60,0x55,0]⟩).isOk
#guard !(Flow.search Flow.direct ⟨#[0x36,0x56]⟩).isOk
#guard !(Flow.search Flow.boot ⟨#[0x36,0x60,5,0x57,0,0x5b,0xf4]⟩).isOk

def mainTests : IO Unit := do
  for (name, pin, ks) in [("direct", directHex, [⟨0x8499,11⟩]), ("lean", bootHex, keys)] do
    let count ← IO.ofExcept (diagnose name pin ks ks)
    IO.println s!"{name}: {count} states"
    if (diagnose name pin ks (b :: ks)).isOk then throw (IO.userError "extra signer")
    if (diagnose name (pin ++ "00") ks ks).isOk then throw (IO.userError "changed bytes")
    let bytes ← IO.ofExcept (parseHex pin)
    let p := if name == "direct" then Flow.direct else Flow.boot
    -- All the named checkpoints must actually be reached by the exploration.
    let cert ← IO.ofExcept (Flow.search p bytes)
    for gate in p.gates do
      unless cert.toList.any (fun n => n.1 == gate) do throw (IO.userError s!"missing PC {gate}")
    if (Flow.search p (bytes.set! 0 0xf1)).isOk then throw (IO.userError "unguarded CALL")

#eval mainTests
