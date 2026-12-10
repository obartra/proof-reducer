import Init


theorem target {α : Type} [Inhabited α] (a : α) : (a = a) ∧ (a = a) := (by
  let x := a
  exact ⟨rfl, rfl⟩
)
