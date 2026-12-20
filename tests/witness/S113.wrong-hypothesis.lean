import Mathlib

namespace QPCP.Witness

/-- Wrong: the last hypothesis says the pairs commute, not anticommute, so it is not S113's
hypothesis. -/
theorem S113 :
    ∃ (ι : Type) (_ : Fintype ι) (_ : DecidableEq ι) (_ : Nonempty ι) (m : ℕ) (P : Fin m → Matrix ι ι ℂ)
      (M : List (Fin m × Fin m)) (_ : ∀ i, (P i).IsHermitian ∧ P i * P i = 1)
      (_ : (M.flatMap fun e => [e.1, e.2]).Nodup) (_ : ∀ e ∈ M, P e.1 * P e.2 = P e.2 * P e.1), True :=
  ⟨Fin 1, inferInstance, inferInstance, inferInstance, 0, fun i => i.elim0, [], fun i => i.elim0,
    by simp, fun e he => by simp at he, trivial⟩

end QPCP.Witness
