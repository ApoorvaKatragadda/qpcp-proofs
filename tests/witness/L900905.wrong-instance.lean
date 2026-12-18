import Mathlib

namespace QPCP.Witness

/-- Wrong: the matrix hypothesis is stated with a fixed index type's own instances, not the
bound ones, so it is not the statement's hypothesis. -/
theorem L900905 :
    ∃ (ι : Type) (_ : Fintype ι) (_ : DecidableEq ι) (A : Matrix (Fin 2) (Fin 2) ℚ) (_ : A = 1), True :=
  ⟨Fin 2, inferInstance, inferInstance, 1, rfl, trivial⟩

end QPCP.Witness
