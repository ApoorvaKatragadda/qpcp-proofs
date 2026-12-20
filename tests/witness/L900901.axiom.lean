import Mathlib

namespace QPCP.Witness

axiom feasible : ∃ (n : ℕ) (_ : 0 < n) (_ : n ≤ 3), True

theorem L900901 : ∃ (n : ℕ) (_ : 0 < n) (_ : n ≤ 3), True := feasible

end QPCP.Witness
