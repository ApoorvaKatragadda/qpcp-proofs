/-
PROGRAM: gap
PLAIN: A natural number that is both zero and positive equals seven (its premises cannot hold together).
-/
import Mathlib

namespace QPCP.Lemma

def L900902 : Prop := ∀ (n : ℕ), n = 0 → 0 < n → n = 7

end QPCP.Lemma
