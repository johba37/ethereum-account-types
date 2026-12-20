import Std

/- A small *abstract* bytecode semantics for control-flow coverage.
   No block summaries supplied by the code producer. A literal survives PUSH,
   DUP and SWAP. Computed data is unknown. A computed jump fails the check. -/
namespace Flow

abbrev Stack := List (Option Nat)
abbrev Node := Nat × Stack
abbrev Certificate := Std.HashSet Node
def entry : Node := (0, [])

def byte (b : ByteArray) (i : Nat) : Nat := (b[i]?.getD 0).toNat

/-- Only effectful opcodes we allow before the first checkpoint are the two
    literal slot-3 lock writes in Account.sol. -/
structure Profile where
  gates : List Nat
  locks : List Nat := []

def effect (p : Profile) (b : ByteArray) (n : Node) : Bool :=
  let op := byte b n.1
  ([0x55,0x5d,0xf0,0xf1,0xf2,0xf4,0xf5,0xff] : List Nat).contains op &&
    !(op == 0x55 && p.locks.contains n.1 && n.2.head? == some (some 3))

-- Number of words consumed/produced by the remaining supported opcodes.
def arity (op : Nat) : Option (Nat × Nat) :=
  if [0x30,0x32,0x33,0x34,0x36,0x38,0x3a,0x3d,0x41,0x42,0x43,0x44,0x45,
      0x46,0x47,0x48,0x4a,0x58,0x59,0x5a].contains op then some (0,1)
  else if [0x15,0x19,0x31,0x35,0x3b,0x3f,0x40,0x49,0x51,0x54,0x5c].contains op then some (1,1)
  else if op == 8 || op == 9 then some (3,1)
  else if (1 ≤ op && op ≤ 0x0b) || (0x10 ≤ op && op ≤ 0x1d) || op == 0x20 then some (2,1)
  else if [0x37,0x39,0x3e,0x5e].contains op then some (3,0)
  else if op == 0x3c then some (4,0)
  else if op == 0x50 then some (1,0)
  else if [0x52,0x53,0x55,0x5d].contains op then some (2,0)
  else if op == 0x5b then some (0,0)
  else if 0xa0 ≤ op && op ≤ 0xa4 then some (op - 0xa0 + 2,0)
  else if op == 0xfa then some (6,1)
  else none

def successors (b : ByteArray) (n : Node) : Option (List Node) := do
  let (pc, s) := n
  let op := byte b pc
  let next := pc + 1
  if [0,0xf3,0xfd,0xfe].contains op then return []
  if 0x5f ≤ op && op ≤ 0x7f then
    let size := op - 0x5f
    let v := (List.range size).foldl (fun w i => w * 256 + byte b (next + i)) 0
    return [(next + size, some v :: s)]
  if 0x80 ≤ op && op ≤ 0x8f then
    let w ← s[op - 0x80]?
    return [(next, w :: s)]
  if 0x90 ≤ op && op ≤ 0x9f then
    let x :: xs := s | none
    let i := op - 0x90
    let y ← xs[i]?
    return [(next, y :: xs.set i x)]
  if op == 0x56 || op == 0x57 then
    let some dst :: xs := s | none
    if byte b dst != 0x5b then none
    if op == 0x56 then return [(dst, xs)]
    let c :: ys := xs | none
    match c with
    | some 0 => return [(next,ys)]
    | some _ => return [(dst,ys)]
    | none => return [(dst,ys),(next,ys)]
  let (pop, push) ← arity op
  if s.length < pop then none
  return [(next, List.replicate push none ++ s.drop pop)]

/-- Check each entry locally. Untrusted search cannot omit either branch. -/
def validNode (p : Profile) (b : ByteArray) (c : Certificate) (n : Node) : Bool :=
  if p.gates.contains n.1 then true
  else !effect p b n && match successors b n with
    | none => false
    | some xs => xs.all c.contains

def check (p : Profile) (b : ByteArray) (c : Certificate) : Bool :=
  c.contains entry && c.toList.all (validNode p b c)

inductive Before (p : Profile) (b : ByteArray) : Node → Prop
  | start : Before p b entry
  | step {n m xs} : Before p b n → n.1 ∉ p.gates →
      successors b n = some xs → m ∈ xs → Before p b m

theorem coverage {p b c} (ok : check p b c = true) {n}
    (path : Before p b n) (outside : n.1 ∉ p.gates) :
    effect p b n = false ∧ (successors b n).isSome = true := by
  obtain ⟨start, closed⟩ := Bool.and_eq_true_iff.mp ok
  have localRule (v : Node) (mem : v ∈ c) (h : v.1 ∉ p.gates) :
      effect p b v = false ∧ ∃ xs, successors b v = some xs ∧ ∀ x ∈ xs, x ∈ c := by
    have r := List.all_eq_true.mp closed v (Std.HashSet.mem_toList.mpr mem)
    simp only [validNode, List.contains_iff_mem, h, ↓reduceIte] at r
    cases hs : successors b v with
    | none => simp [hs] at r
    | some xs =>
      simp [hs, List.all_eq_true, Std.HashSet.contains_iff_mem] at r
      exact ⟨r.1, xs, rfl, fun x => r.2 x.1 x.2⟩
  have reach {v} (t : Before p b v) : v ∈ c := by
    induction t with
    | start => exact Std.HashSet.contains_iff_mem.mp start
    | step _ hg hs hm ih =>
      obtain ⟨_, xs, heq, all⟩ := localRule _ ih hg
      rw [hs] at heq
      cases heq
      exact all _ hm
  obtain ⟨safe, _, hs, _⟩ := localRule _ (reach path) outside
  exact ⟨safe, by simp [hs]⟩

-- Construction is outside the trusted argument. Only 'check' certifies closure.
def search (p : Profile) (b : ByteArray) : Except String Certificate := do
  let mut seen : Certificate := {}
  let mut work := [entry]
  for _ in [:150000] do
    let n :: more := work | return seen
    work := more
    if seen.contains n then continue
    seen := seen.insert n
    if p.gates.contains n.1 then continue
    if effect p b n then throw s!"uncovered effect at pc {n.1}"
    let some xs := successors b n | throw s!"unresolved opcode or stack at pc {n.1}"
    if n.2.length > 1024 then throw "stack limit"
    work := xs ++ work
  throw "analysis budget exhausted"

def direct : Profile := ⟨[0x0355,0x04d7], [0x02ed,0x04ab]⟩
def boot : Profile := ⟨[0x0183,0x0553,0x0781,0x0db6, -- onlySelf
  0x0929,0x0aab, -- initial migration after claims / ordered signatures
  0x0b61, -- proxy initialization after address check
  0x05b3,0x0c99], []⟩ -- initial / current Frame after claim checks

end Flow
