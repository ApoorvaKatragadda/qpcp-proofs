import Mathlib

namespace QPCP.Witness

/-- A witness for another statement's hypotheses (L900901's), offered for L900902. -/
theorem L900902 : ∃ (n : ℕ) (_ : 0 < n) (_ : n ≤ 3), True := ⟨1, by norm_num, by norm_num, trivial⟩

end QPCP.Witness
