import QPCP.Statements

namespace QPCP.Proof

theorem S119 : QPCP.Statement.S119 := by
  intro ι κ _ _ _ _ J B L h β _ _ hβ hβpos hL hcomm _ hker
  apply le_antisymm ?_ bot_le
  intro v hv
  rcases hv with ⟨hhv, hBv⟩
  rw [hker] at hhv
  rcases hhv with ⟨x, rfl⟩
  change B.mulVec ((L * J).mulVec x) = 0 at hBv
  have hBJ : B.mulVec (J.mulVec x) = 0 := by
    apply Matrix.mulVec_injective_of_isUnit hL
    simpa only [Matrix.mulVec_zero, Matrix.mulVec_mulVec, ← Matrix.mul_assoc, hcomm] using hBv
  have hxβ : (β : ℂ) • x = 0 := by
    have hxβ' := congrArg (fun y => J.conjTranspose.mulVec y) hBJ
    simpa only [Matrix.mulVec_zero, Matrix.mulVec_mulVec, ← Matrix.mul_assoc, hβ,
      Matrix.smul_mulVec, Matrix.one_mulVec] using hxβ'
  have hb : (β : ℂ) ≠ 0 := by exact_mod_cast (ne_of_gt hβpos)
  have hx : x = 0 := (smul_eq_zero.mp hxβ).resolve_left hb
  simp [hx]

end QPCP.Proof
