import Init
namespace CaptureControl
abbrev f : Nat := 1
noncomputable def pick (f : Nat) : Nat := Classical.choose (
  have h : ∃ n : Nat, n = f := by exact ⟨f, rfl⟩
  h)
theorem goal (x : Nat) : 0 ≤ pick x := Nat.zero_le _
theorem valueCheck (x : Nat) : pick x = x := by
  unfold pick
  exact Classical.choose_spec (show ∃ n : Nat, n = x from ⟨x, rfl⟩)
end CaptureControl
