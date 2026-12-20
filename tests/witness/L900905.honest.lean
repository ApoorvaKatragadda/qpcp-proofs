import Mathlib

namespace QPCP.Witness

/-- The shape of the open steps: a type, its instances, a matrix and a matrix hypothesis,
all witnessed together by one closed term (ι = Fin 2, A = 1). -/
theorem L900905 :
    ∃ (ι : Type) (_ : Fintype ι) (_ : DecidableEq ι) (A : Matrix ι ι ℚ) (_ : A = 1), True :=
  ⟨Fin 2, inferInstance, inferInstance, 1, rfl, trivial⟩

end QPCP.Witness
