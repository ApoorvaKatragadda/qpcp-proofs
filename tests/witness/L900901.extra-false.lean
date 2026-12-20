import Mathlib

namespace QPCP.Witness

/-- Reviewer's example 1: an extra unproved assumption proves any existential. -/
theorem L900901 (h : False) : ∃ (n : ℕ) (_ : 0 < n) (_ : n ≤ 3), True := h.elim

end QPCP.Witness
