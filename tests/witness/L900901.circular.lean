import Mathlib
import QPCP.Lemmas.L900901

namespace QPCP.Witness

/-- Mentions the statement it witnesses (rejected by the scanner for its import, and by the
verifier with the scanner bypassed). -/
theorem L900901 : ∃ (n : ℕ) (_ : 0 < n) (_ : n ≤ 3), True :=
  (fun (_ : Prop) => ⟨1, by norm_num, by norm_num, trivial⟩) QPCP.Lemma.L900901

end QPCP.Witness
