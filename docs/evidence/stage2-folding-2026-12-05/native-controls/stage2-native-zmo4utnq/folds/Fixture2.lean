import Init
namespace NativeFoldFixture2


theorem target (x y : Nat) (h : y = x) : (x = y) ∧ (y = y) := (by
  let __stage2_capture_0_1 := x
  let x := y
  let y := __stage2_capture_0_1
  exact ⟨h.symm, rfl⟩
)

end NativeFoldFixture2
