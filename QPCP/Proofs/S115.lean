import QPCP.Statements

namespace QPCP.Proof

open Matrix
open scoped ComplexOrder

/-! Helpers for S115. Write `D = √(L² + 4 s (b - a))` and `p = L / D`, so `0 < p ≤ 1`.
The energy of `F = p A + (1 - p) B` at a state is `p E_A + (1 - p) E_B`. For YES this is
`(1 - p) E_B ≤ (1 - p) a` at the given state. For NO, with `x = √r`, it is at least
`p s x² + (1 - p) (b - L x)`, and the real identity `s115_key` shows that this exceeds the
claimed bound by `L / (D s) * (s x - (D - L) / 2)²`, which is nonnegative. -/

private lemma s115_re_nonneg {ι : Type} [Fintype ι] {M : Matrix ι ι ℂ} (hM : M.PosSemidef)
    (x : ι → ℂ) : 0 ≤ (star x ⬝ᵥ (M *ᵥ x)).re :=
  (Complex.le_def.mp (hM.dotProduct_mulVec_nonneg x)).1

/-- The real-number identity behind the NO bound (completing the square in `x`). -/
private lemma s115_key (s L a b D x : ℝ) (hs : 0 < s) (hD : 0 < D)
    (hD2 : D ^ 2 = L ^ 2 + 4 * s * (b - a)) :
    L / D * s * x ^ 2 + (1 - L / D) * (b - L * x) - ((1 - L / D) * a + (D - L) ^ 2 / (4 * s))
      = L / (D * s) * (s * x - (D - L) / 2) ^ 2 := by
  have hb : b = a + (D ^ 2 - L ^ 2) / (4 * s) := by
    field_simp
    linarith
  subst hb
  field_simp
  ring

private lemma s115_energy {ι : Type} [Fintype ι] (A B : Matrix ι ι ℂ) (p q : ℝ) (ψ : ι → ℂ) :
    energyOn ((p : ℂ) • A + (q : ℂ) • B) ψ = p * energyOn A ψ + q * energyOn B ψ := by
  unfold energyOn
  rw [add_mulVec, smul_mulVec, smul_mulVec, dotProduct_add, dotProduct_smul, dotProduct_smul,
    smul_eq_mul, smul_eq_mul, Complex.add_re, Complex.re_ofReal_mul, Complex.re_ofReal_mul]

theorem S115 : QPCP.Statement.S115 := by
  intro ι _ _ _ A B s L a b hA _ hB _ hs hL ha hab _
  set D := Real.sqrt (L ^ 2 + 4 * s * (b - a)) with hDdef
  intro p F
  have hp : p = L / D := rfl
  have hrad : 0 ≤ L ^ 2 + 4 * s * (b - a) := by nlinarith
  have hD2 : D ^ 2 = L ^ 2 + 4 * s * (b - a) := Real.sq_sqrt hrad
  have hLD : L ≤ D := by
    have h := Real.sqrt_le_sqrt (show L ^ 2 ≤ L ^ 2 + 4 * s * (b - a) by nlinarith)
    rwa [Real.sqrt_sq hL.le] at h
  have hD : 0 < D := lt_of_lt_of_le hL hLD
  have hp0 : 0 ≤ p := by rw [hp]; positivity
  have hp1 : 0 ≤ 1 - p := by
    rw [hp, sub_nonneg, div_le_one hD]
    exact hLD
  have hlin : ∀ ψ, energyOn F ψ = p * energyOn A ψ + (1 - p) * energyOn B ψ :=
    fun ψ => s115_energy A B p (1 - p) ψ
  have hEnn : ∀ ψ, 0 ≤ energyOn F ψ := fun ψ => by
    rw [hlin]
    exact add_nonneg (mul_nonneg hp0 (s115_re_nonneg hA ψ)) (mul_nonneg hp1 (s115_re_nonneg hB ψ))
  refine ⟨?_, ?_⟩
  · rintro ⟨ψ, hψ, hA0, hBa⟩
    have hbdd : BddBelow (energyOn F '' {ψ | IsStateOn ψ}) := by
      refine ⟨0, ?_⟩
      rintro _ ⟨φ, _, rfl⟩
      exact hEnn φ
    calc groundEnergyOn F ≤ energyOn F ψ := csInf_le hbdd ⟨ψ, hψ, rfl⟩
      _ = p * energyOn A ψ + (1 - p) * energyOn B ψ := hlin ψ
      _ ≤ (1 - p) * a := by
        rw [hA0, mul_zero, zero_add]
        exact mul_le_mul_of_nonneg_left hBa hp1
  · intro H
    unfold groundEnergyOn
    apply le_csInf
    · refine ⟨_, ⟨Pi.single (Classical.arbitrary ι) 1, ?_, rfl⟩⟩
      show star (Pi.single (Classical.arbitrary ι) (1 : ℂ)) ⬝ᵥ
        Pi.single (Classical.arbitrary ι) 1 = 1
      simp [dotProduct_single]
    · rintro _ ⟨ψ, hψ, rfl⟩
      obtain ⟨r, hr0, _, hAr, hBr⟩ := H ψ hψ
      rw [hlin]
      have hx2 : Real.sqrt r ^ 2 = r := Real.sq_sqrt hr0
      have key := s115_key s L a b D (Real.sqrt r) hs hD hD2
      rw [← hp, hx2] at key
      have hsq : 0 ≤ L / (D * s) * (s * Real.sqrt r - (D - L) / 2) ^ 2 := by positivity
      have h1 : p * (s * r) ≤ p * energyOn A ψ := mul_le_mul_of_nonneg_left hAr hp0
      have h2 : (1 - p) * (b - L * Real.sqrt r) ≤ (1 - p) * energyOn B ψ :=
        mul_le_mul_of_nonneg_left hBr hp1
      nlinarith

end QPCP.Proof
