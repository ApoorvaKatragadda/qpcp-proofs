import QPCP.Statements

namespace QPCP.Proof

open Matrix
open scoped ComplexOrder

/-! Helpers for S113. For a unit vector `ψ`, write `e i = Re ⟨ψ, P i ψ⟩`. Expanding
`0 ≤ ‖P ψ - ψ‖²` gives `e i ≤ 1`, and for an anticommuting pair, expanding
`0 ≤ ‖P ψ + Q ψ - √2 ψ‖²` gives `e P + e Q ≤ √2`. Summing over the disjoint pairs of the
list, and dropping the other (nonnegative) terms, gives the bound. -/

private lemma s113_adj {ι : Type} [Fintype ι] {A : Matrix ι ι ℂ} (hA : A.IsHermitian)
    (x y : ι → ℂ) : star (A *ᵥ x) ⬝ᵥ y = star x ⬝ᵥ (A *ᵥ y) := by
  rw [star_mulVec, hA.eq, ← dotProduct_mulVec]

private lemma s113_sq_nonneg {ι : Type} [Fintype ι] (x : ι → ℂ) : 0 ≤ (star x ⬝ᵥ x).re :=
  (Complex.le_def.mp (dotProduct_star_self_nonneg x)).1

private lemma s113_norm_eq {ι : Type} [Fintype ι] [DecidableEq ι] {A : Matrix ι ι ℂ} (hA : A.IsHermitian)
    (hAA : A * A = 1) (x : ι → ℂ) : star (A *ᵥ x) ⬝ᵥ (A *ᵥ x) = star x ⬝ᵥ x := by
  rw [s113_adj hA, mulVec_mulVec, hAA, one_mulVec]

/-- One Hermitian involution: `Re ⟨ψ, A ψ⟩ ≤ 1` on a unit vector. -/
private lemma s113_single {ι : Type} [Fintype ι] [DecidableEq ι] {A : Matrix ι ι ℂ} (hA : A.IsHermitian)
    (hAA : A * A = 1) (ψ : ι → ℂ) (hψ : star ψ ⬝ᵥ ψ = 1) :
    (star ψ ⬝ᵥ (A *ᵥ ψ)).re ≤ 1 := by
  have h0 := s113_sq_nonneg (A *ᵥ ψ - ψ)
  have h1 := s113_norm_eq hA hAA ψ
  have h2 := s113_adj hA ψ ψ
  simp only [star_sub, sub_dotProduct, dotProduct_sub, Complex.sub_re] at h0
  rw [h1, h2, hψ, Complex.one_re] at h0
  linarith

/-- An anticommuting pair of Hermitian involutions: `Re ⟨ψ, A ψ⟩ + Re ⟨ψ, B ψ⟩ ≤ √2`. -/
private lemma s113_pair {ι : Type} [Fintype ι] [DecidableEq ι] {A B : Matrix ι ι ℂ} (hA : A.IsHermitian)
    (hAA : A * A = 1) (hB : B.IsHermitian) (hBB : B * B = 1) (hAB : A * B = -(B * A))
    (ψ : ι → ℂ) (hψ : star ψ ⬝ᵥ ψ = 1) :
    (star ψ ⬝ᵥ (A *ᵥ ψ)).re + (star ψ ⬝ᵥ (B *ᵥ ψ)).re ≤ Real.sqrt 2 := by
  have hcross : star (A *ᵥ ψ) ⬝ᵥ (B *ᵥ ψ) + star (B *ᵥ ψ) ⬝ᵥ (A *ᵥ ψ) = 0 := by
    rw [s113_adj hA, s113_adj hB, mulVec_mulVec, mulVec_mulVec, ← dotProduct_add,
      ← add_mulVec, hAB, neg_add_cancel, zero_mulVec, dotProduct_zero]
  have hcross' := congrArg Complex.re hcross
  rw [Complex.add_re, Complex.zero_re] at hcross'
  have h0 := s113_sq_nonneg (A *ᵥ ψ + B *ᵥ ψ - Real.sqrt 2 • ψ)
  simp only [star_add, star_sub, star_smul, star_trivial, add_dotProduct, sub_dotProduct,
    dotProduct_add, dotProduct_sub, smul_dotProduct, dotProduct_smul, Complex.add_re,
    Complex.sub_re, Complex.smul_re, smul_eq_mul] at h0
  rw [s113_norm_eq hA hAA, s113_norm_eq hB hBB, s113_adj hA ψ ψ, s113_adj hB ψ ψ, hψ,
    Complex.one_re] at h0
  have hs : Real.sqrt 2 * Real.sqrt 2 = 2 := Real.mul_self_sqrt (by norm_num)
  have hspos : 0 < Real.sqrt 2 := Real.sqrt_pos.mpr (by norm_num)
  have hle : Real.sqrt 2 * ((star ψ ⬝ᵥ (A *ᵥ ψ)).re + (star ψ ⬝ᵥ (B *ᵥ ψ)).re)
      ≤ Real.sqrt 2 * Real.sqrt 2 := by
    nlinarith [hcross', hs]
  exact le_of_mul_le_mul_left hle hspos

private lemma s113_flat_sum {m : ℕ} (f : Fin m → ℝ) (M : List (Fin m × Fin m)) :
    ((M.flatMap fun e => [e.1, e.2]).map f).sum = (M.map fun e => f e.1 + f e.2).sum := by
  induction M with
  | nil => simp
  | cons e M ih => simp [ih, add_assoc]

private lemma s113_len_le {α : Type} (g : α → ℝ) (k : ℝ) (M : List α)
    (h : ∀ e ∈ M, k ≤ g e) : (M.length : ℝ) * k ≤ (M.map g).sum := by
  induction M with
  | nil => simp
  | cons e M ih =>
    have h1 := h e (by simp)
    have h2 := ih (fun x hx => h x (by simp [hx]))
    simp only [List.length_cons, List.map_cons, List.sum_cons, Nat.cast_succ]
    nlinarith

theorem S113 : QPCP.Statement.S113 := by
  intro ι _ _ _ m P M hP hM hanti
  set c : ℝ := (2 * (m : ℝ))⁻¹ with hc
  have hc0 : 0 ≤ c := by positivity
  unfold groundEnergyOn
  apply le_csInf
  · refine ⟨_, ⟨Pi.single (Classical.arbitrary ι) 1, ?_, rfl⟩⟩
    show star (Pi.single (Classical.arbitrary ι) (1 : ℂ)) ⬝ᵥ
      Pi.single (Classical.arbitrary ι) 1 = 1
    simp [dotProduct_single]
  · rintro _ ⟨ψ, hψ, rfl⟩
    have hψ' : star ψ ⬝ᵥ ψ = 1 := hψ
    have hE : energyOn (∑ i, ((c : ℝ) : ℂ) • (1 - P i)) ψ
        = c * ∑ i, (1 - (star ψ ⬝ᵥ (P i *ᵥ ψ)).re) := by
      unfold energyOn
      rw [sum_mulVec, dotProduct_sum, Complex.re_sum, Finset.mul_sum]
      refine Finset.sum_congr rfl (fun i _ => ?_)
      rw [smul_mulVec, sub_mulVec, one_mulVec, dotProduct_smul, dotProduct_sub, hψ',
        smul_eq_mul, Complex.re_ofReal_mul, Complex.sub_re, Complex.one_re]
    rw [hE]
    have hf0 : ∀ i, 0 ≤ 1 - (star ψ ⬝ᵥ (P i *ᵥ ψ)).re := fun i => by
      have := s113_single (hP i).1 (hP i).2 ψ hψ'
      linarith
    have hpair : ∀ e ∈ M, 2 - Real.sqrt 2 ≤ (1 - (star ψ ⬝ᵥ (P e.1 *ᵥ ψ)).re)
        + (1 - (star ψ ⬝ᵥ (P e.2 *ᵥ ψ)).re) := fun e he => by
      have := s113_pair (hP e.1).1 (hP e.1).2 (hP e.2).1 (hP e.2).2 (hanti e he) ψ hψ'
      linarith
    have hsub : ∑ i ∈ (M.flatMap fun e => [e.1, e.2]).toFinset,
        (1 - (star ψ ⬝ᵥ (P i *ᵥ ψ)).re) ≤ ∑ i, (1 - (star ψ ⬝ᵥ (P i *ᵥ ψ)).re) :=
      Finset.sum_le_sum_of_subset_of_nonneg (Finset.subset_univ _) (fun i _ _ => hf0 i)
    rw [List.sum_toFinset _ hM, s113_flat_sum] at hsub
    have hlen := s113_len_le _ _ M hpair
    have hsum : (M.length : ℝ) * (2 - Real.sqrt 2)
        ≤ ∑ i, (1 - (star ψ ⬝ᵥ (P i *ᵥ ψ)).re) := hlen.trans hsub
    rcases Nat.eq_zero_or_pos m with hm | hm
    · have hm0 : (m : ℝ) = 0 := by exact_mod_cast hm
      rw [hm0, div_zero]
      exact mul_nonneg hc0 (Finset.sum_nonneg (fun i _ => hf0 i))
    · have hmR : (0 : ℝ) < m := Nat.cast_pos.mpr hm
      have hs : Real.sqrt 2 * Real.sqrt 2 = 2 := Real.mul_self_sqrt (by norm_num)
      have hspos : 0 < Real.sqrt 2 := Real.sqrt_pos.mpr (by norm_num)
      have hinv : 1 / Real.sqrt 2 = Real.sqrt 2 / 2 := by
        rw [div_eq_div_iff hspos.ne' two_ne_zero]
        linarith
      have hlhs : (1 - 1 / Real.sqrt 2) * (M.length : ℝ) / (m : ℝ)
          = c * ((M.length : ℝ) * (2 - Real.sqrt 2)) := by
        rw [hinv, hc]
        field_simp
      rw [hlhs]
      exact mul_le_mul_of_nonneg_left hsum hc0

end QPCP.Proof
