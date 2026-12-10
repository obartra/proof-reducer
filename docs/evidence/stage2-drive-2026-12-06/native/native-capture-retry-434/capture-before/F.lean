import Init
namespace CaptureControl
abbrev f : Nat := 1
theorem helper : ∃ n : Nat, n = f := by exact ⟨f, rfl⟩
noncomputable def pick (f : Nat) : Nat := Classical.choose helper
theorem goal (x : Nat) : 0 ≤ pick x := Nat.zero_le _
theorem valueCheck (x : Nat) : pick x = 1 := by
  unfold pick
  exact Classical.choose_spec (show ∃ n : Nat, n = 1 from ⟨1, rfl⟩)
end CaptureControl
