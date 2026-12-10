import Init
theorem helper (n m : Nat) (h : n = m) :
    let a := n
    let b := m
    a = b ∧ n = n := by
  exact ⟨h, rfl⟩

theorem target (n m : Nat) (h : n = m) : n = m ∧ n = n := by
  have t := helper n m h
  exact t
