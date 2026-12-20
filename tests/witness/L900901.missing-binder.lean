import Mathlib

namespace QPCP.Witness

/-- Leaves out the hypothesis n ≤ 3. -/
theorem L900901 : ∃ (n : ℕ) (_ : 0 < n), True := ⟨5, by norm_num, trivial⟩

end QPCP.Witness
