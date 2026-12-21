import QPCP.Statements

namespace QPCP.Proof

open scoped ComplexOrder

private theorem s117_sq_tail {R : Type*} [Ring R] {A : R} (h : A * A = 1) (X : R) :
    A * (A * X) = X := by rw [← mul_assoc, h, one_mul]

private theorem s117_comm_tail {R : Type*} [Ring R] {A B : R}
    (h : A * B = B * A) (X : R) : A * (B * X) = B * (A * X) := by
  rw [← mul_assoc, h, mul_assoc]

private theorem s117_anti_tail {R : Type*} [Ring R] {A B : R}
    (h : A * B = -(B * A)) (X : R) : A * (B * X) = -(B * (A * X)) := by
  rw [← mul_assoc, h, neg_mul, mul_assoc]

private theorem s117_fourth {R : Type*} [Ring R] (A B C D : R)
    (hAA : A * A = 1) (hBB : B * B = 1) (hCC : C * C = 1) (hDD : D * D = 1)
    (hAB : A * B = -(B * A)) (hBC : B * C = -(C * B)) (hCD : C * D = -(D * C))
    (hAC : A * C = C * A) (hAD : A * D = D * A) (hBD : B * D = D * B) :
    let H := A + B + B + C + C + D
    H * (H * (H * H)) = (20 : ℕ) • (H * H) - (64 : ℕ) • (1 : R) := by
  let H := A + B + B + C + C + D
  let K := A * C + A * C + A * D + B * D + B * D
  have hBA : B * A = -(A * B) := by rw [hAB, neg_neg]
  have hCB : C * B = -(B * C) := by rw [hBC, neg_neg]
  have hDC : D * C = -(C * D) := by rw [hCD, neg_neg]
  have hCA := hAC.symm
  have hDA := hAD.symm
  have hDB := hBD.symm
  have hHsq : H * H = (10 : ℕ) • (1 : R) + K + K := by
    dsimp [H, K]
    noncomm_ring [hAA, hBB, hCC, hDD, hBA, hCB, hDC, hCA, hDA, hDB]
  have hKsq : K * K = (9 : ℕ) • (1 : R) := by
    dsimp [K]
    noncomm_ring [hAA, hBB, hCC, hDD, hBA, hCB, hDC, hCA, hDA, hDB,
      s117_sq_tail hAA, s117_sq_tail hBB, s117_sq_tail hCC, s117_sq_tail hDD,
      s117_anti_tail hBA, s117_anti_tail hCB, s117_anti_tail hDC,
      s117_comm_tail hCA, s117_comm_tail hDA, s117_comm_tail hDB]
  change H * (H * (H * H)) = _
  apply sub_eq_zero.mp
  calc
    H * (H * (H * H)) - ((20 : ℕ) • (H * H) - (64 : ℕ) • (1 : R)) =
        (H * H - (10 : ℕ) • (1 : R)) * (H * H - (10 : ℕ) • (1 : R)) -
          (36 : ℕ) • (1 : R) := by noncomm_ring
    _ = 0 := by rw [hHsq]; noncomm_ring [hKsq]

private theorem s117_upper {ι : Type} [Fintype ι] [DecidableEq ι]
    (A B C D : Matrix ι ι ℂ) (ψ : ι → ℂ)
    (hA : A.IsHermitian) (hB : B.IsHermitian) (hC : C.IsHermitian) (hD : D.IsHermitian)
    (hAA : A * A = 1) (hBB : B * B = 1) (hCC : C * C = 1) (hDD : D * D = 1)
    (hAB : A * B = -(B * A)) (hBC : B * C = -(C * B)) (hCD : C * D = -(D * C))
    (hAC : A * C = C * A) (hAD : A * D = D * A) (hBD : B * D = D * B)
    (hψ : IsStateOn ψ) :
    energyOn A ψ + 2 * energyOn B ψ + 2 * energyOn C ψ + energyOn D ψ ≤ 4 := by
  let H := A + B + B + C + C + D
  have hAs : A.conjTranspose = A := hA
  have hBs : B.conjTranspose = B := hB
  have hCs : C.conjTranspose = C := hC
  have hDs : D.conjTranspose = D := hD
  have hHs : H.conjTranspose = H := by simp [H, hAs, hBs, hCs, hDs]
  have h4 : H * (H * (H * H)) = (20 : ℂ) • (H * H) - (64 : ℂ) •
      (1 : Matrix ι ι ℂ) := by
    simpa only [← Nat.cast_smul_eq_nsmul ℂ, Nat.cast_ofNat] using
      s117_fourth A B C D hAA hBB hCC hDD hAB hBC hCD hAC hAD hBD
  let X := (16 : ℂ) • (1 : Matrix ι ι ℂ) - H * H
  let Y := (4 : ℂ) • (1 : Matrix ι ι ℂ) - H
  have hXs : X.conjTranspose = X := by simp [X, hHs]
  have hYs : Y.conjTranspose = Y := by simp [Y, hHs]
  have gram (M : Matrix ι ι ℂ) (hM : M.conjTranspose = M) : (M * M).PosSemidef := by
    simpa only [hM, Matrix.mul_one] using
      (Matrix.PosSemidef.one : (1 : Matrix ι ι ℂ).PosSemidef).conjTranspose_mul_mul_same M
  have certificate := ((gram X hXs).smul (Complex.zero_le_real.mpr (show (0 : ℝ) ≤ 1 / 96 by norm_num))).add
    ((gram Y hYs).smul (Complex.zero_le_real.mpr (show (0 : ℝ) ≤ 1 / 8 by norm_num)))
  have hbound : Y.PosSemidef := by
    convert certificate using 1
    simp only [X, Y, Matrix.sub_mul, Matrix.mul_sub, Matrix.smul_mul, Matrix.mul_smul,
      Matrix.one_mul, Matrix.mul_one, Matrix.mul_assoc, h4]
    apply Matrix.ext
    intro i j
    simp only [Matrix.add_apply, Matrix.sub_apply, Matrix.smul_apply, smul_eq_mul]
    norm_num
    ring
  have hnonneg : 0 ≤ energyOn Y ψ :=
    (Complex.nonneg_iff.mp (hbound.dotProduct_mulVec_nonneg ψ)).1
  change dotProduct (star ψ) ψ = 1 at hψ
  have he : energyOn Y ψ = 4 - energyOn H ψ := by
    simp [Y, energyOn, Matrix.sub_mulVec, Matrix.smul_mulVec, Matrix.one_mulVec,
      dotProduct_sub, dotProduct_smul, hψ]
  have hsum : energyOn H ψ =
      energyOn A ψ + 2 * energyOn B ψ + 2 * energyOn C ψ + energyOn D ψ := by
    simp only [H, energyOn, Matrix.add_mulVec, dotProduct_add, Complex.add_re]
    ring
  rw [he, hsum] at hnonneg
  exact sub_nonneg.mp hnonneg

theorem S117 : QPCP.Statement.S117 := by
  intro ι _ _ A B C D ψ hA hB hC hD hAA hBB hCC hDD hAB hBC hCD hAC hAD hBD hψ
  let σ := fun M : Matrix ι ι ℂ => if 0 ≤ energyOn M ψ then M else -M
  have herm (M : Matrix ι ι ℂ) (hM : M.IsHermitian) : (σ M).IsHermitian := by
    dsimp [σ]
    split_ifs
    · exact hM
    · exact hM.neg
  have sq (M : Matrix ι ι ℂ) (hM : M * M = 1) : σ M * σ M = 1 := by
    dsimp [σ]
    split_ifs <;> simpa using hM
  have comm (M N : Matrix ι ι ℂ) (h : M * N = N * M) : σ M * σ N = σ N * σ M := by
    dsimp [σ]
    split_ifs <;> simp_all [neg_mul, mul_neg]
  have anti (M N : Matrix ι ι ℂ) (h : M * N = -(N * M)) :
      σ M * σ N = -(σ N * σ M) := by
    dsimp [σ]
    split_ifs <;> simp_all [neg_mul, mul_neg]
  have energy (M : Matrix ι ι ℂ) : energyOn (σ M) ψ = |energyOn M ψ| := by
    dsimp [σ]
    split_ifs with h
    · exact (abs_of_nonneg h).symm
    · rw [abs_of_neg (lt_of_not_ge h)]
      simp [energyOn, Matrix.neg_mulVec, dotProduct_neg]
  simpa only [energy] using s117_upper (σ A) (σ B) (σ C) (σ D) ψ
    (herm A hA) (herm B hB) (herm C hC) (herm D hD)
    (sq A hAA) (sq B hBB) (sq C hCC) (sq D hDD)
    (anti A B hAB) (anti B C hBC) (anti C D hCD)
    (comm A C hAC) (comm A D hAD) (comm B D hBD) hψ

end QPCP.Proof
