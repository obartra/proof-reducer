namespace Example

structure Box where
  value : Nat

inductive Mode where
  | left
  | right

instance boxDefault : Inhabited Box := ⟨⟨1⟩⟩

def spareValue : Nat := 17

theorem box_refl (b : Box) : b = b := rfl

end Example
