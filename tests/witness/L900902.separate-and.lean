import Mathlib

namespace QPCP.Witness

/-- Reviewer's example 2: separate examples for n = 0 and 0 < n, no single n for both. -/
theorem L900902 : (∃ (n : ℕ) (_ : n = 0), True) ∧ (∃ (n : ℕ) (_ : 0 < n), True) :=
  ⟨⟨0, rfl, trivial⟩, ⟨1, by norm_num, trivial⟩⟩

end QPCP.Witness
