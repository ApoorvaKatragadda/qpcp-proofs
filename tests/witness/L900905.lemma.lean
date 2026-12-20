/-
PROGRAM: gap
PLAIN: The trace of the identity matrix over a finite index type is the number of indices.
-/
import Mathlib

namespace QPCP.Lemma

def L900905 : Prop :=
  ∀ (ι : Type) [Fintype ι] [DecidableEq ι] (A : Matrix ι ι ℚ), A = 1 → A.trace = (Fintype.card ι : ℚ)

end QPCP.Lemma
