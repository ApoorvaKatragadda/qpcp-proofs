import QPCP.Statements

namespace QPCP.Proof

private def s120A (δ : ℝ) : Matrix (Fin 2) (Fin 2) ℂ :=
  !![0, 1; ((δ ^ 2 : ℝ) : ℂ), 0]

private def s120M (δ s : ℝ) : Matrix (Fin 2 × Fin 2) (Fin 2 × Fin 2) ℂ :=
  Matrix.kroneckerMap (· * ·) (s120A δ) (1 : Matrix (Fin 2) (Fin 2) ℂ) -
    (s : ℂ) • Matrix.kroneckerMap (· * ·) (1 : Matrix (Fin 2) (Fin 2) ℂ) (s120A δ)

private def s120W₁ (δ s : ℝ) (x : Fin 2 × Fin 2) : ℂ :=
  if x = (0, 0) then ((δ ^ 2 : ℝ) : ℂ) else if x = (1, 1) then -(s : ℂ) else 0

private def s120W₂ (s : ℝ) (x : Fin 2 × Fin 2) : ℂ :=
  if x = (0, 1) then 1 else if x = (1, 0) then -(s : ℂ) else 0

private noncomputable def s120H (δ s : ℝ) : Matrix (Fin 2 × Fin 2) (Fin 2 × Fin 2) ℂ :=
  (((1 + δ ^ 4)⁻¹ : ℝ) : ℂ) • Matrix.vecMulVec (s120W₁ δ s) (star (s120W₁ δ s)) +
    ((2⁻¹ : ℝ) : ℂ) • Matrix.vecMulVec (s120W₂ s) (star (s120W₂ s))

private theorem s120_idempotent (δ s : ℝ) (hs : s = 1 ∨ s = -1) :
    s120H δ s * s120H δ s = s120H δ s := by
  have hdR : (1 + δ ^ 4 : ℝ) ≠ 0 := ne_of_gt (by positivity)
  have hd : (1 + (δ : ℂ) ^ 4) ≠ 0 := by exact_mod_cast hdR
  rcases hs with rfl | rfl <;>
    apply Matrix.ext <;> intro i j <;> fin_cases i <;> fin_cases j <;>
    norm_num [s120H, s120W₁, s120W₂, Matrix.mul_apply,
      Fintype.sum_prod_type, Fin.sum_univ_two, Matrix.vecMulVec] <;>
    field_simp [hd] <;> ring

private theorem s120_selfadjoint (δ s : ℝ) : star (s120H δ s) = s120H δ s := by
  apply Matrix.ext
  intro i j
  fin_cases i <;> fin_cases j <;>
    simp [s120H, s120W₁, s120W₂, Matrix.vecMulVec, mul_comm]

private theorem s120_annihilate_plus (δ s : ℝ) (hs : s = 1 ∨ s = -1) :
    (s120H δ s).mulVec (fun x => (![1, (δ : ℂ)] : Fin 2 → ℂ) x.1 *
      (if s = 1 then (![1, (δ : ℂ)] : Fin 2 → ℂ) else ![1, -(δ : ℂ)]) x.2) = 0 := by
  rcases hs with rfl | rfl <;> funext i <;> fin_cases i <;>
    norm_num [s120H, s120W₁, s120W₂, Matrix.mulVec, dotProduct,
      Fintype.sum_prod_type, Fin.sum_univ_two, Matrix.vecMulVec] <;> ring

private theorem s120_annihilate_minus (δ s : ℝ) (hs : s = 1 ∨ s = -1) :
    (s120H δ s).mulVec (fun x => (![1, -(δ : ℂ)] : Fin 2 → ℂ) x.1 *
      (if s = 1 then (![1, -(δ : ℂ)] : Fin 2 → ℂ) else ![1, (δ : ℂ)]) x.2) = 0 := by
  rcases hs with rfl | rfl <;> funext i <;> fin_cases i <;>
    norm_num [s120H, s120W₁, s120W₂, Matrix.mulVec, dotProduct,
      Fintype.sum_prod_type, Fin.sum_univ_two, Matrix.vecMulVec] <;> ring

private theorem s120_squares (δ s : ℝ) (hs : s = 1 ∨ s = -1) :
    s120H δ s = (((2 * (1 + δ ^ 4))⁻¹ : ℝ) : ℂ) •
      ((s120M δ s).conjTranspose * s120M δ s) := by
  have hdR : (1 + δ ^ 4 : ℝ) ≠ 0 := ne_of_gt (by positivity)
  have hd : (1 + (δ : ℂ) ^ 4) ≠ 0 := by exact_mod_cast hdR
  rcases hs with rfl | rfl <;>
    apply Matrix.ext <;> intro i j <;> fin_cases i <;> fin_cases j <;>
    norm_num [s120H, s120W₁, s120W₂, s120M, s120A, Matrix.mul_apply,
      Fintype.sum_prod_type, Fin.sum_univ_two, Matrix.kroneckerMap,
      Matrix.vecMulVec, Matrix.conjTranspose_apply, Matrix.one_apply,
      Matrix.sub_apply, Matrix.smul_apply, Matrix.of_apply] <;>
    field_simp [hd] <;> ring

theorem S120 : QPCP.Statement.S120 := by
  intro δ s _ _ hs
  exact ⟨⟨s120_idempotent δ s hs, s120_selfadjoint δ s⟩,
    s120_annihilate_plus δ s hs, s120_annihilate_minus δ s hs, s120_squares δ s hs⟩

end QPCP.Proof
