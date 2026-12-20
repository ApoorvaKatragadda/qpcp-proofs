/-
PROGRAM: gap
PLAIN: Every natural number between one and three has square at most nine.
-/
import Mathlib

namespace QPCP.Lemma

def L900901 : Prop := ∀ (n : ℕ), 0 < n → n ≤ 3 → n * n ≤ 9

end QPCP.Lemma
