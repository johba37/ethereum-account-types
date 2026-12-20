import Authorization.Policy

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
