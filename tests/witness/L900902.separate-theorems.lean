import Mathlib

namespace QPCP.Witness.L900902

/-- Reviewer's example 2, as two theorems: neither is the required witness. -/
theorem zero : ∃ (n : ℕ) (_ : n = 0), True := ⟨0, rfl, trivial⟩

theorem pos : ∃ (n : ℕ) (_ : 0 < n), True := ⟨1, by norm_num, trivial⟩

end QPCP.Witness.L900902
