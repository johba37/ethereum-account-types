import Authorization.Guards
import Authorization.Flow
import Authorization.Policy

namespace Auth
open Flow

/-- A nonempty abstract path, newest instruction first. -/
inductive Path (b : ByteArray) : List Node → Node → Prop
  | start : Path b [] entry
  | step {n m xs history} : Path b history n →
      successors b n = some xs → m ∈ xs → Path b (n :: history) m

def through (p : Profile) (history : List Node) : Prop :=
  ∃ n ∈ history, n.1 ∈ p.gates

theorem before_of_avoids {p b history n} (path : Path b history n)
    (miss : ¬through p history) : Before p b n := by
  induction path with
  | start => exact .start
  | @step n m xs history _ hs hm ih =>
    apply Before.step (ih ?_) ?_ hs hm
    · exact fun ⟨v,h,g⟩ => miss ⟨v, List.mem_cons_of_mem _ h,g⟩
    · exact fun g => miss ⟨n, List.mem_cons_self ..,g⟩

/-- Every path to a protected effect must pass one of the specified PCs.
    Require that the checkpoint itself is not a protected opcode. -/
def checkFlow (p : Profile) (b : ByteArray) (c : Certificate) : Bool :=
  check p b c && p.gates.all (fun pc => !effect p b (pc, []))

theorem crosses {p b c history n} (ok : checkFlow p b c = true)
    (path : Path b history n) (sensitive : effect p b n = true) : through p history := by
  obtain ⟨valid, guards⟩ := Bool.and_eq_true_iff.mp ok
  apply Classical.byContradiction
  intro miss
  by_cases gate : n.1 ∈ p.gates
  · have word := List.all_eq_true.mp guards n.1 gate
    simp [effect] at word sensitive
    grind
  · have safer := (coverage valid (before_of_avoids path miss) gate).1
    simp [sensitive] at safer

/-- Runtime observation at the first sensitive effect of a call. The relation
    'real' must include every such execution with its true policy and request. -/
abbrev Observation (S : Type) := S → Request → List Node → Node → Prop

/-- Separate proof obligation for the actual semantics of each checkpoint.
    A code fingerprint or a successful search does not supply this proof. -/
def Bridge {S : Type} (p : Profile) (b : ByteArray) (real : Observation S)
    (allows : S → Request → Prop) : Prop :=
  ∀ s r hist n, real s r hist n →
    Path b hist n ∧ effect p b n = true ∧ (through p hist → allows s r)

def preflight (p : Profile) (b : ByteArray) (c : Certificate)
    (expected current : List Key) : Bool :=
  checkFlow p b c && matchesPolicy expected current

/-- Can anyone spend or change the keys without the required approvals?

A keystore can list Alice as the only signer even if the account lets Bob
withdraw. A wallet needs evidence that every path enforces the same rule.

This theorem says every protected operation requires approval of that exact
operation by every signer the wallet expects, given three conditions.

* `model` proves the account rules require every current signer.
* `link` proves the deployed code enforces those rules on every relevant path.
* `ok` checks control flow and matches the full signer list to the expected one.

The Lean Account and ERC-8499 models have proofs. The full EVM proof for
`link` remains open, so the prototype reports unknown authority. -/
theorem walletForRuntime {S : Type} {policy : S → List Key} {allows : S → Request → Prop}
    {a : Approved} {p b c} {expected : List Key} {s : S} {real : Observation S}
    (model : RequiresAll policy allows a)
    (link : Bridge p b real allows)
    (ok : preflight p b c expected (policy s) = true) :
    ∀ r hist n, real s r hist n → Authorized expected r a := by
  obtain ⟨flow, keys⟩ := Bool.and_eq_true_iff.mp ok
  intro r hist n execution
  obtain ⟨path, sensitive, guard⟩ := link s r hist n execution
  exact wallet model keys r (guard (crosses flow path sensitive))

end Auth
