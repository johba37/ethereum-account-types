import Authorization.Policy

/- Local semantics of the straight-line guard fragments in the runtime fixtures.
   Word values are 256-bit. Assume sufficient gas, a valid input stack and
   the stated PC. Reverting before the end cannot accept. -/
namespace Auth.Guards
abbrev Word := BitVec 256
abbrev Stack := List Word

structure Context where
  addr : Word := 0
  caller : Word := 0
  mem0 : Word := 0
  returnSize : Word := 0

def bit (b : Bool) : Word := if b then 1 else 0

-- Only straight-line opcodes present in these fragments are supported.
def run (ctx : Context) : List UInt8 → Stack → Option Stack
  | [], s => some s
  | 0x30 :: xs, s => run ctx xs (ctx.addr :: s)
  | 0x33 :: xs, s => run ctx xs (ctx.caller :: s)
  | 0x03 :: xs, x :: y :: s => run ctx xs ((x - y) :: s)
  | 0x14 :: xs, x :: y :: s => run ctx xs (bit (x == y) :: s)
  | 0x16 :: xs, x :: y :: s => run ctx xs ((x &&& y) :: s)
  | 0x3d :: xs, s => run ctx xs (ctx.returnSize :: s)
  | 0x51 :: xs, 0 :: s => run ctx xs (ctx.mem0 :: s)
  | 0x5f :: xs, s => run ctx xs (0 :: s)
  | 0x60 :: v :: xs, s => run ctx xs (BitVec.ofNat 256 v.toNat :: s)
  | 0x81 :: xs, x :: y :: s => run ctx xs (y :: x :: y :: s)
  | _, _ => none

-- Just after STATICCALL. The output buffer starts at address zero.
def resultCode : List UInt8 := [0x60,1,0x5f,0x51,0x14,0x60,32,0x3d,0x14,0x16,0x81,0x16]
def result (ctx : Context) (ok : Bool) : Bool :=
  ok && ctx.returnSize == 32 && ctx.mem0 == 1

theorem returnWord (ctx : Context) (ok : Bool) (tail : Stack) :
    run ctx resultCode (bit ok :: tail) =
      some (bit (result ctx ok) :: bit ok :: tail) := by
  by_cases size : ctx.returnSize = 32#256 <;> by_cases word : ctx.mem0 = 1#256 <;>
    cases ok <;> simp [run, resultCode, result, bit, size, word] <;> rfl

-- At the subsequent PUSH2/JUMPI a zero condition means fall through.
def onlySelfCode : List UInt8 := [0x30,0x33,0x03]
def entryCode : List UInt8 := [0x60,0xaa,0x33,0x03]

theorem onlySelf (ctx : Context) (tail : Stack) :
    run ctx onlySelfCode tail = some (0 :: tail) ↔ ctx.caller = ctx.addr := by
  simp [run, onlySelfCode]
  bv_decide

theorem entryPoint (ctx : Context) (tail : Stack) :
    run ctx entryCode tail = some (0 :: tail) ↔ ctx.caller = 0xaa := by
  simp [run, entryCode]
  bv_decide

def atOffset (b : ByteArray) (i : Nat) (fragment : List UInt8) : Bool :=
  (b.extract i (i + fragment.length)).toList == fragment

theorem exactFragment {b i code} (h : atOffset b i code = true)
    (ctx : Context) (s : Stack) :
    run ctx (b.extract i (i + code.length)).toList s = run ctx code s := by
  simp [atOffset] at h
  rw [h]

def direct (b : ByteArray) : Bool :=
  atOffset b 0x621 [0x61,0x84,0x99,0x5a,0xfa] && atOffset b 0x626 resultCode

def boot (b : ByteArray) : Bool :=
  [0x17c,0x54c,0x77a,0xdaf].all (fun i => atOffset b i onlySelfCode) &&
  [0x589,0xc87].all (fun i => atOffset b i entryCode)

theorem directFragment {b} (checked : direct b = true) (ctx : Context) (ok : Bool)
    (tail : Stack) :
    run ctx (b.extract 0x626 (0x626 + resultCode.length)).toList (bit ok :: tail) =
      some (bit (result ctx ok) :: bit ok :: tail) := by
  rw [exactFragment (Bool.and_eq_true_iff.mp checked).2, returnWord]

theorem selfFragment {b i} (checked : boot b = true)
    (site : i ∈ [0x17c,0x54c,0x77a,0xdaf]) (ctx : Context) (tail : Stack) :
    run ctx (b.extract i (i + onlySelfCode.length)).toList tail = some (0 :: tail) ↔
      ctx.caller = ctx.addr := by
  have slice := List.all_eq_true.mp (Bool.and_eq_true_iff.mp checked).1 i site
  rw [exactFragment slice, onlySelf]

theorem entryFragment {b i} (checked : boot b = true)
    (site : i ∈ [0x589,0xc87]) (ctx : Context) (tail : Stack) :
    run ctx (b.extract i (i + entryCode.length)).toList tail = some (0 :: tail) ↔
      ctx.caller = 0xaa := by
  have slice := List.all_eq_true.mp (Bool.and_eq_true_iff.mp checked).2 i site
  rw [exactFragment slice, entryPoint]

end Auth.Guards
