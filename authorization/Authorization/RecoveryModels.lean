import Authorization.Recovery

namespace Auth.Recovery

/-- An operation with every listed approval must have used a recovered
    credential if the all-of policy needs one. Works directly with the
    Authorized conclusion of walletForRuntime for either account model. -/
theorem usedRecovered {ks r req approval}
    (needed : Necessary (Rule.allOf ks) r) (auth : Authorized ks req approval) :
    ∃ k, r k = true ∧ approval k req := by
  obtain ⟨k, mem, recovered⟩ := needed (fun k => ks.contains k)
    (by simp [Rule.allOf, auth.1, List.all_eq_true])
  exact ⟨k, recovered, auth.2 k (List.contains_iff_mem.mp mem)⟩

/-- A concrete request is enabled only with the right nonce, lock state
    and (on rotation) a fresh, nonzero commitment. -/
def ready (s : Direct.State) (req : Request) : Bool :=
  !s.entered && s.nonce < 2^256 - 1 &&
    match req.action with
    | .execute n .. => n == s.nonce
    | .rotate n k => n == s.nonce && k != 0 && !s.used.contains k
    | _ => false

def directRule (s : Direct.State) (req : Request) : Rule :=
  if ready s req then Rule.allOf (Direct.policy s) else Rule.disabled

/-- Availability here means that an accepted signature for this precise
    request exists in the abstract model. A recovery client still needs the
    means to produce it. -/
theorem direct_iff (s : Direct.State) (req : Request) (v : Direct.Verify) (keys : Keys)
    (available : keys (Direct.key s) = true ↔
      ∃ sig, accepted 1 (v s.current req sig) = true) :
    (directRule s req).accepts keys = true ↔ Direct.allows v s req := by
  have shape : (directRule s req).accepts keys = true ↔
      ready s req = true ∧ keys (Direct.key s) = true := by
    cases h : ready s req <;>
      simp [directRule, h, Rule.disabled, Rule.allOf, Direct.policy]
  rw [shape, available]
  constructor
  · rintro ⟨ok, sig, yes⟩
    refine ⟨⟨5261, s.current, sig⟩, ?_⟩
    cases ha : req.action <;>
      simp [ha, ready, Direct.step, Direct.valid, yes, guard, Option.bind_eq_some_iff] at ok ⊢ <;>
      grind
  · rintro ⟨e, t, ok⟩
    cases ha : req.action <;>
      simp [ha, ready, Direct.step, Direct.valid, guard, Option.bind_eq_some_iff] at ok ⊢ <;>
      exact ⟨by grind, e.signature, by grind⟩

/-- Only the native Frame route. Migration and signed installation have
    different evidence requirements and stay unknown to this adapter. -/
def frameRule (s : Boot.State) (req : Request) : Option Rule :=
  match req.action with
  | .frame _ scope =>
    some (if scope == 0 then Rule.disabled else Rule.allOf s.current)
  | .replace _ next | .replaceAndMigrate _ next _ _ =>
    some ((Rule.allOf s.current).both (Rule.allOf next))
  | _ => none

theorem frame_iff (s : Boot.State) (req : Request) (has : Boot.Claims) {p : Rule}
    (known : frameRule s req = some p) :
    p.accepts (fun k => has k req) = true ↔ Boot.frame has s req = true := by
  cases ha : req.action <;> simp [ha, frameRule] at known <;> subst p <;>
    simp [ha, Boot.frame, Boot.claims, Rule.allOf, Rule.both]
  split <;> simp_all [Rule.disabled]

end Auth.Recovery
