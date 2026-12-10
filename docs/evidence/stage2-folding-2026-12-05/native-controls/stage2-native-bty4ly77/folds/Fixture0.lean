import Init
namespace NativeFoldFixture0


theorem target (n m : Nat) (h : n = m) : (m = n) ∧ (n = n) := (by
  let x := n
  let y := m
  exact ⟨h.symm, rfl⟩
)

end NativeFoldFixture0
