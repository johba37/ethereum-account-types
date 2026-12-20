import Authorization

def parseHex (str : String) : Except String ByteArray := do
  let mut code := ByteArray.empty
  let mut hi := none
  for c in str.trimAscii.toString.toList do
    let some v := "0123456789abcdef".toList.idxOf? c | throw "invalid hex"
    if let some x := hi then
      code := code.push (x * 16 + v).toUInt8
      hi := none
    else hi := some v
  if hi.isSome || code.isEmpty then throw "invalid hex length"
  return code

open Auth

def parsePolicy (s : String) : Except String (List Key) := do
  let fields := s.splitOn ","
  if fields.length > 64 then throw "policy exceeds demo limit"
  fields.mapM fun field => do
    let [v,k] := field.splitOn ":" | throw "use verifier:commitment pairs"
    let some verifier := v.toNat? | throw "invalid verifier"
    let some key := k.toNat? | throw "invalid commitment"
    if verifier >= 2^160 || key >= 2^256 then throw "field out of range"
    return ⟨verifier,key⟩

def directHex := include_str "fixtures/direct.hex"
def bootHex := include_str "fixtures/lean.hex"

def diagnose (name hex : String) (expected current : List Key) : Except String Nat := do
  let (p, pin) ← match name with
    | "direct" => do
      let [key] := current | throw "expected a single direct signer"
      if key.verifier != 0x8499 then throw "wrong direct verifier"
      pure (Flow.direct, directHex)
    | "lean" => pure (Flow.boot, bootHex)
    | _ => throw "unknown profile"
  if hex.trimAscii != pin.trimAscii then throw "implementation bytes differ from fixture"
  let b ← parseHex hex
  if !(if name == "direct" then Guards.direct b else Guards.boot b) then
    throw "guard code mismatch"
  let cert ← Flow.search p b
  if !preflight p b cert expected current then throw "policy or flow mismatch"
  if name == "direct" then
    -- Independent path cuts. Even a failed validation path that returns
    -- zero without a STATICCALL must not lead to a protected effect.
    for pc in [0x58a,0x5c7,0x625,0x632] do
      let cut := {p with gates := [pc]}
      if !checkFlow cut b (← Flow.search cut b) then throw "incomplete verifier path"
  return cert.size

def main (args : List String) : IO UInt32 := do
  let [name, path, expected, current] := args | do
    IO.eprintln "usage: wallet (direct|lean) runtime.hex expected-list current-list"
    return 64
  let hex ← IO.FS.readFile path
  let result : Except String Nat := do
    diagnose name hex (← parsePolicy expected) (← parsePolicy current)
  match result with
  | .error msg =>
    IO.eprintln s!"REJECTED: {msg}. Authority unknown."
    return 1
  | .ok count =>
    IO.println s!"{name}: exact fixture, policy match, {count} abstract states checked."
    IO.println "UNKNOWN: runtime refinement and live state unverified. No deposit recommendation."
    return 2
