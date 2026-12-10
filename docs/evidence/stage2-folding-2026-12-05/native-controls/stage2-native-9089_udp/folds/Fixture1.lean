import Init
namespace NativeFoldFixture1


theorem target {α : Type} [Inhabited α] (a : α) : (a = a) ∧ (a = a) := (by
  let x := a
  exact ⟨rfl, rfl⟩
)

end NativeFoldFixture1
