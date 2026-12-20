/-
PROGRAM: gap
PLAIN: No natural number equals both zero and one (a negation: its conclusion is False).
-/
import Mathlib

namespace QPCP.Lemma

def L900904 : Prop := ∀ (n : ℕ), n = 0 → n = 1 → False

end QPCP.Lemma
