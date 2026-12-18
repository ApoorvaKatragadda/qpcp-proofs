import QPCP.Statements

namespace QPCP.Proof

open Matrix
open scoped ComplexOrder

/-! Helpers for S114. The argument splits a unit vector `ψ` as `u + v` with `u = P ψ` and
`v = (1 - P) ψ`, and bounds the cross term of `B` by two discriminant (Cauchy–Schwarz)
estimates, one for `B` and one for `1 - B`. -/

private lemma s114_re_nonneg {ι : Type} [Fintype ι] {M : Matrix ι ι ℂ} (hM : M.PosSemidef)
    (x : ι → ℂ) : 0 ≤ (star x ⬝ᵥ (M *ᵥ x)).re :=
  (Complex.le_def.mp (hM.dotProduct_mulVec_nonneg x)).1

private lemma s114_expand {ι : Type} [Fintype ι] (M : Matrix ι ι ℂ) (u v : ι → ℂ) (r : ℝ) :
    (star (u + r • v) ⬝ᵥ (M *ᵥ (u + r • v))).re =
      (star u ⬝ᵥ (M *ᵥ u)).re + r * ((star u ⬝ᵥ (M *ᵥ v)).re + (star v ⬝ᵥ (M *ᵥ u)).re)
        + r * r * (star v ⬝ᵥ (M *ᵥ v)).re := by
  simp only [star_add, star_smul, star_trivial, mulVec_add, mulVec_smul, dotProduct_add,
    add_dotProduct, dotProduct_smul, smul_dotProduct, Complex.add_re, Complex.smul_re,
    smul_eq_mul]
  ring

/-- The real-arithmetic core: the two cross-term bounds and the root identity give the
energy bound. -/
private lemma s114_core (α δ s X Y t b ℓ : ℝ) (ht : 0 ≤ t) (hℓ0 : 0 ≤ ℓ) (hℓ1 : ℓ ≤ 1)
    (hℓb : ℓ ≤ b) (hℓt : ℓ ≤ t) (hroot : ℓ ^ 2 - (1 + t) * ℓ + t * b = 0) (hX : 0 ≤ X)
    (hY : 0 ≤ Y) (hδ : 0 ≤ δ) (hα : b * X ≤ α) (h1 : s ^ 2 ≤ 4 * (α * δ))
    (h2 : s ^ 2 ≤ 4 * ((X - α) * (Y - δ))) :
    ℓ * (X + Y) ≤ α + δ + s + t * Y := by
  have hcomb : s ^ 2 ≤ 4 * ((1 - ℓ) * (α * δ) + ℓ * ((X - α) * (Y - δ))) := by
    nlinarith [mul_le_mul_of_nonneg_left h1 (sub_nonneg.mpr hℓ1),
      mul_le_mul_of_nonneg_left h2 hℓ0]
  have hid : (α - ℓ * X) * (δ + (t - ℓ) * Y)
      - ((1 - ℓ) * (α * δ) + ℓ * ((X - α) * (Y - δ))) = t * Y * (α - b * X) := by
    linear_combination (X * Y) * hroot
  have hnn : 0 ≤ t * Y * (α - b * X) := mul_nonneg (mul_nonneg ht hY) (by linarith)
  have ha : 0 ≤ α - ℓ * X := by nlinarith [mul_le_mul_of_nonneg_right hℓb hX]
  have hd : 0 ≤ δ + (t - ℓ) * Y := by nlinarith [mul_nonneg (sub_nonneg.mpr hℓt) hY]
  have hsq : s ^ 2 ≤ (α - ℓ * X + (δ + (t - ℓ) * Y)) ^ 2 := by
    nlinarith [sq_nonneg (α - ℓ * X - (δ + (t - ℓ) * Y))]
  have hab := abs_le_of_sq_le_sq' hsq (by linarith)
  nlinarith [hab.1]

/-- The energy bound for one unit vector. -/
private lemma s114_energy {ι : Type} [Fintype ι] [DecidableEq ι] (B K P : Matrix ι ι ℂ)
    (b γ l ℓ : ℝ) (hP : IsStarProjection P) (hB : B.PosSemidef) (h1B : (1 - B).PosSemidef)
    (hPBP : (P * B * P - (b : ℂ) • P).PosSemidef)
    (hK : (K - (γ : ℂ) • (1 - P)).PosSemidef) (hl : 0 ≤ l) (ht : 0 ≤ l * γ)
    (hℓ0 : 0 ≤ ℓ) (hℓ1 : ℓ ≤ 1) (hℓb : ℓ ≤ b) (hℓt : ℓ ≤ l * γ)
    (hroot : ℓ ^ 2 - (1 + l * γ) * ℓ + (l * γ) * b = 0) (ψ : ι → ℂ)
    (hψ : star ψ ⬝ᵥ ψ = 1) :
    ℓ ≤ (star ψ ⬝ᵥ ((B + (l : ℂ) • K) *ᵥ ψ)).re := by
  have hPh : Pᴴ = P := by
    rw [← star_eq_conjTranspose]
    exact hP.isSelfAdjoint
  have hPP : P * P = P := hP.isIdempotentElem
  have adj : ∀ x y : ι → ℂ, star (P *ᵥ x) ⬝ᵥ y = star x ⬝ᵥ (P *ᵥ y) := by
    intro x y
    rw [star_mulVec, hPh, ← dotProduct_mulVec]
  have hPv : P *ᵥ (ψ - P *ᵥ ψ) = 0 := by
    rw [mulVec_sub, mulVec_mulVec, hPP, sub_self]
  have huv : star (P *ᵥ ψ) ⬝ᵥ (ψ - P *ᵥ ψ) = 0 := by
    rw [adj, hPv, dotProduct_zero]
  have hvu : star (ψ - P *ᵥ ψ) ⬝ᵥ (P *ᵥ ψ) = 0 := by
    rw [← adj, hPv, star_zero, zero_dotProduct]
  have hPsi : star ψ ⬝ᵥ (P *ᵥ ψ) = star (P *ᵥ ψ) ⬝ᵥ (P *ᵥ ψ) := by
    rw [adj, mulVec_mulVec, hPP]
  have hPBPe : star ψ ⬝ᵥ ((P * B * P) *ᵥ ψ) = star (P *ᵥ ψ) ⬝ᵥ (B *ᵥ (P *ᵥ ψ)) := by
    rw [← mulVec_mulVec, ← mulVec_mulVec, adj]
  have hsplit : ψ = P *ᵥ ψ + (1 : ℝ) • (ψ - P *ᵥ ψ) := by
    rw [one_smul, add_sub_cancel]
  set u := P *ᵥ ψ with hu
  set v := ψ - u with hv
  -- the energy of `B`, split
  have hEB : (star ψ ⬝ᵥ (B *ᵥ ψ)).re = (star u ⬝ᵥ (B *ᵥ u)).re
      + ((star u ⬝ᵥ (B *ᵥ v)).re + (star v ⬝ᵥ (B *ᵥ u)).re) + (star v ⬝ᵥ (B *ᵥ v)).re := by
    rw [hsplit, s114_expand]
    ring
  -- the norm, split
  have hN : (star ψ ⬝ᵥ ψ).re = (star u ⬝ᵥ u).re + (star v ⬝ᵥ v).re := by
    have h := s114_expand 1 u v 1
    simp only [one_mulVec, huv, hvu, Complex.zero_re, one_smul] at h
    rw [hsplit, one_smul, h]
    ring
  have hN1 : (star u ⬝ᵥ u).re + (star v ⬝ᵥ v).re = 1 := by
    rw [← hN, hψ, Complex.one_re]
  -- `P B P ≥ b P`
  have hα : b * (star u ⬝ᵥ u).re ≤ (star u ⬝ᵥ (B *ᵥ u)).re := by
    have h := s114_re_nonneg hPBP ψ
    rw [sub_mulVec, smul_mulVec, dotProduct_sub, dotProduct_smul, hPBPe, hPsi,
      Complex.sub_re, smul_eq_mul, Complex.re_ofReal_mul] at h
    linarith
  -- `K ≥ γ (1 - P)`
  have hKb : γ * (star v ⬝ᵥ v).re ≤ (star ψ ⬝ᵥ (K *ᵥ ψ)).re := by
    have h := s114_re_nonneg hK ψ
    rw [sub_mulVec, smul_mulVec, sub_mulVec, one_mulVec, dotProduct_sub,
      dotProduct_smul, dotProduct_sub, Complex.sub_re, smul_eq_mul, Complex.re_ofReal_mul,
      Complex.sub_re, hψ, hPsi, Complex.one_re] at h
    have hY : 1 - (star u ⬝ᵥ u).re = (star v ⬝ᵥ v).re := by linarith
    rw [hY] at h
    linarith
  -- the two discriminant bounds
  have hD1 : ((star u ⬝ᵥ (B *ᵥ v)).re + (star v ⬝ᵥ (B *ᵥ u)).re) ^ 2
      ≤ 4 * ((star u ⬝ᵥ (B *ᵥ u)).re * (star v ⬝ᵥ (B *ᵥ v)).re) := by
    have h := discrim_le_zero (a := (star v ⬝ᵥ (B *ᵥ v)).re)
      (b := (star u ⬝ᵥ (B *ᵥ v)).re + (star v ⬝ᵥ (B *ᵥ u)).re)
      (c := (star u ⬝ᵥ (B *ᵥ u)).re) (fun r => by
        have h0 := s114_re_nonneg hB (u + r • v)
        rw [s114_expand] at h0
        nlinarith [h0])
    unfold discrim at h
    nlinarith [h]
  have hD2 : ((star u ⬝ᵥ (B *ᵥ v)).re + (star v ⬝ᵥ (B *ᵥ u)).re) ^ 2
      ≤ 4 * (((star u ⬝ᵥ u).re - (star u ⬝ᵥ (B *ᵥ u)).re)
        * ((star v ⬝ᵥ v).re - (star v ⬝ᵥ (B *ᵥ v)).re)) := by
    have hexp : ∀ x y : ι → ℂ, (star x ⬝ᵥ ((1 - B) *ᵥ y)).re
        = (star x ⬝ᵥ y).re - (star x ⬝ᵥ (B *ᵥ y)).re := by
      intro x y
      rw [sub_mulVec, one_mulVec, dotProduct_sub, Complex.sub_re]
    have h := discrim_le_zero (a := (star v ⬝ᵥ v).re - (star v ⬝ᵥ (B *ᵥ v)).re)
      (b := -((star u ⬝ᵥ (B *ᵥ v)).re + (star v ⬝ᵥ (B *ᵥ u)).re))
      (c := (star u ⬝ᵥ u).re - (star u ⬝ᵥ (B *ᵥ u)).re) (fun r => by
        have h0 := s114_re_nonneg h1B (u + r • v)
        rw [s114_expand, hexp, hexp, hexp, hexp, huv, hvu, Complex.zero_re] at h0
        nlinarith [h0])
    unfold discrim at h
    nlinarith [h]
  have hXn : 0 ≤ (star u ⬝ᵥ u).re := by
    have h1 := s114_re_nonneg hB u
    have h2 := s114_re_nonneg h1B u
    rw [sub_mulVec, one_mulVec, dotProduct_sub, Complex.sub_re] at h2
    linarith
  have hYn : 0 ≤ (star v ⬝ᵥ v).re := by
    have h1 := s114_re_nonneg hB v
    have h2 := s114_re_nonneg h1B v
    rw [sub_mulVec, one_mulVec, dotProduct_sub, Complex.sub_re] at h2
    linarith
  have hcore := s114_core _ _ _ _ _ (l * γ) b ℓ ht hℓ0 hℓ1 hℓb hℓt hroot hXn hYn
    (s114_re_nonneg hB v) hα hD1 hD2
  rw [add_mulVec, smul_mulVec, dotProduct_add, dotProduct_smul, Complex.add_re,
    smul_eq_mul, Complex.re_ofReal_mul, hEB]
  rw [hN1, mul_one] at hcore
  nlinarith [mul_le_mul_of_nonneg_left hKb hl]

theorem S114 : QPCP.Statement.S114 := by
  intro ι _ _ _ B K P b γ l hP hB h1B hPBP hK hb0 hb1 hγ hl
  have ht : 0 ≤ l * γ := mul_nonneg hl hγ.le
  set t := l * γ with htdef
  set D := (1 + t) ^ 2 - 4 * t * b with hDdef
  have hD : (1 - t) ^ 2 ≤ D := by
    nlinarith [mul_nonneg ht (sub_nonneg.mpr hb1)]
  have hD0 : 0 ≤ D := le_trans (sq_nonneg _) hD
  have hsq : Real.sqrt D ^ 2 = D := Real.sq_sqrt hD0
  have hs1 : |1 - t| ≤ Real.sqrt D := Real.abs_le_sqrt hD
  have hs2 : |1 + t - 2 * b| ≤ Real.sqrt D :=
    Real.abs_le_sqrt (by nlinarith [mul_nonneg hb0 (sub_nonneg.mpr hb1)])
  have hs3 : Real.sqrt D ≤ 1 + t :=
    (Real.sqrt_le_sqrt (by nlinarith [mul_nonneg ht hb0])).trans_eq
      (Real.sqrt_sq (by linarith))
  have ha1 := le_abs_self (1 - t)
  have ha2 := neg_abs_le (1 - t)
  have ha3 := le_abs_self (1 + t - 2 * b)
  set ℓ := (1 + t - Real.sqrt D) / 2 with hℓdef
  have hroot : ℓ ^ 2 - (1 + t) * ℓ + t * b = 0 := by
    rw [hℓdef]
    linear_combination (1 / 4) * hsq + (1 / 4) * hDdef
  constructor
  · unfold groundEnergyOn
    apply le_csInf
    · refine ⟨_, ⟨Pi.single (Classical.arbitrary ι) 1, ?_, rfl⟩⟩
      show star (Pi.single (Classical.arbitrary ι) (1 : ℂ)) ⬝ᵥ
        Pi.single (Classical.arbitrary ι) 1 = 1
      simp [dotProduct_single]
    · rintro _ ⟨ψ, hψ, rfl⟩
      exact s114_energy B K P b γ l ℓ hP hB h1B hPBP hK hl ht (by linarith) (by linarith)
        (by linarith) (by linarith) hroot ψ hψ
  · have hS : 0 < 1 + t := by linarith
    set ℓ0 := t * b / (1 + t) with hℓ0def
    have hm : ℓ0 * (1 + t) = t * b := by
      rw [hℓ0def]
      field_simp
    have hR : 0 ≤ 1 + t - 2 * ℓ0 := by
      nlinarith [mul_nonneg ht (sub_nonneg.mpr hb1)]
    have hle : Real.sqrt D ≤ 1 + t - 2 * ℓ0 :=
      (Real.sqrt_le_sqrt (by nlinarith [sq_nonneg ℓ0])).trans_eq (Real.sqrt_sq hR)
    linarith

end QPCP.Proof
