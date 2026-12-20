import Authorization.RecoveryModels
import Authorization.KeyInput

open Auth Auth.Recovery

namespace RecoveryCli

def parseKeys (text : String) : Except String (List Key) := do
  let keys ← parsePolicy text
  if !matchesPolicy keys keys then throw "expected distinct nonzero verifier:commitment pairs"
  return keys

def parseRule (text : String) : Except String (Option Rule) := do
  match text with
  | "unknown" => return none
  | "off" => return some Rule.disabled
  | _ =>
    let [n, list] := text.splitOn "/" | throw "use threshold/key-list, off or unknown"
    let some count := n.toNat? | throw "invalid threshold"
    let some p := Rule.threshold count (← parseKeys list) | throw "threshold out of range"
    return some p

def describe : Verdict → String
  | .unknown => "UNKNOWN"
  | .disabled => "DISABLED (no signer set can act)"
  | .exclusive => "EXCLUSIVE (recovered keys necessary and sufficient)"
  | .shared => "SHARED (recovered keys necessary, additional approval required)"
  | .independent => "INDEPENDENT (outsiders can also act alone)"
  | .insufficient => "INSUFFICIENT (outsiders can act without the recovered keys)"

def report (recovered spend rotate recover upgrade : String)
    (expected : Option String) : Except String (List String) := do
  let r := held (← if recovered == "-" then pure [] else parseKeys recovered)
  let a : Actions := ⟨← parseRule spend, ← parseRule rotate, ← parseRule recover, ← parseRule upgrade⟩
  let rows := [("spend", a.spend), ("rotate", a.rotate), ("recover", a.recover), ("upgrade", a.upgrade)]
  let mut out := rows.map fun (name, p) => s!"{name}: {describe (classify p r)}"
  let wanted ← expected.mapM parseKeys
  if let some ks := wanted then
    let status := match a.spend with
      | none => "UNKNOWN"
      | some p => if matchesAllOf p ks then "MATCH" else "MISMATCH"
    out := out ++ [s!"expected all-of spending policy: {status}"]
  let status := if checkPolicy a r wanted then "PASS" else "UNCONFIRMED"
  out := out ++ [s!"combined policy check: {status}"]
  return out

end RecoveryCli

def main (args : List String) : IO UInt32 := do
  let recovered :: spend :: rotate :: recover :: upgrade :: rest := args | usage
  if rest.length > 1 then return ← usage
  match RecoveryCli.report recovered spend rotate recover upgrade rest.head? with
  | .error msg =>
    IO.eprintln s!"Invalid input: {msg}"
    return 1
  | .ok lines =>
    IO.println "POLICY MODEL ONLY. Account code, state and credential access are unverified."
    for line in lines do IO.println line
    return 0
where
  usage : IO UInt32 := do
    IO.eprintln "usage: recovery RECOVERED SPEND ROTATE RECOVER UPGRADE [EXPECTED-ALL-OF]"
    IO.eprintln "Keys are verifier:commitment pairs separated by commas. Use - for no recovered keys."
    IO.eprintln "Rules are threshold/key-list, off or unknown."
    return 64
