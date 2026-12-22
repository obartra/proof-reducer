import Types

namespace Example

def steps : Nat → Nat
  | 0 => 0
  | n + 1 => steps n + 1

theorem spareProof : True := True.intro

theorem result (m : Mode) (n : Nat) :
    m = m ∧ steps n = steps n ∧ (default : Box) = default :=
  ⟨rfl, rfl, rfl⟩

end Example
