import Mathlib

namespace PrometheusFormal

/-- Exact affine identity used by the rational mechanism regression corpus. -/
theorem affine_identity (x : ℚ) : 2 * x + 1 = x + x + 1 := by
  ring

/-- Rational cancellation is valid only under an explicit nonzero denominator. -/
theorem rational_division_cancel (a b : ℚ) (hb : b ≠ 0) : (a / b) * b = a := by
  field_simp

/-- The interpreter's division guard corresponds to the mathematical domain condition. -/
theorem rational_self_division (x : ℚ) (hx : x ≠ 0) : x / x = 1 := by
  field_simp

/-- A simple compositional affine identity for mechanism recombination tests. -/
theorem affine_composition (x : ℚ) : (x + 1) * 2 = 2 * x + 2 := by
  ring

end PrometheusFormal
