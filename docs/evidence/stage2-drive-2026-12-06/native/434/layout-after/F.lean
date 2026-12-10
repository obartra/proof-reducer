import Init


theorem target (n m : Nat) (h : n = m) : n = m ∧ n = n := by
  have t := (
    have __stage2_fold_0 : (
      let a := n
      let b := m
      a = b ∧ n = n
    ) := by
      exact ⟨h, rfl⟩
    __stage2_fold_0
  )
  exact t
