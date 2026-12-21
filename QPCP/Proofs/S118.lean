import QPCP.Statements

namespace QPCP.Proof

open scoped ComplexOrder

theorem S118 : QPCP.Statement.S118 := by
  intro ι _ _ F W β hF hF_le hW hW_le hβ
  let Q := 1 - F
  have hFs : F.conjTranspose = F := hF.isHermitian
  have hQs : Q.conjTranspose = Q := by simp [Q, hFs]
  have scale {M : Matrix ι ι ℂ} (hM : M.PosSemidef) (r : ℝ) (hr : 0 ≤ r) :
      ((r : ℂ) • M).PosSemidef :=
    hM.smul (Complex.zero_le_real.mpr hr)
  have hgap : (F - F * F).PosSemidef := by
    have hp := (hF.conjTranspose_mul_mul_same Q).add
      (hF_le.conjTranspose_mul_mul_same F)
    convert hp using 1
    simp only [hQs, hFs, Q]
    noncomm_ring
  let U := F - (β : ℂ) • Q
  have hUs : U.conjTranspose = U := by simp [U, hFs, hQs]
  have hgram : (U * W * U).PosSemidef := by
    simpa only [hUs] using hW.conjTranspose_mul_mul_same U
  have hcomp : (Q * (1 - W) * Q).PosSemidef := by
    simpa only [hQs] using hW_le.conjTranspose_mul_mul_same Q
  have certificate := ((scale hgram (1 + β)⁻¹ (by positivity)).add
    (scale hcomp β hβ.le)).add (scale hgap (2 * β) (by positivity))
  convert certificate using 1
  simp only [U, Q, Matrix.add_mul, Matrix.mul_add, Matrix.sub_mul, Matrix.mul_sub,
    Matrix.smul_mul, Matrix.mul_smul, Matrix.one_mul, Matrix.mul_one, Matrix.mul_assoc]
  apply Matrix.ext
  intro i j
  simp only [Matrix.add_apply, Matrix.sub_apply, Matrix.smul_apply, smul_eq_mul]
  push_cast
  have hd : (1 + (β : ℂ)) ≠ 0 := by
    exact_mod_cast (ne_of_gt (show (0 : ℝ) < 1 + β by positivity))
  field_simp [hd]
  ring

end QPCP.Proof
