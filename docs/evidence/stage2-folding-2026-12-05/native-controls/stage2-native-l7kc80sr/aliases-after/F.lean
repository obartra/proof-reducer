import Init
namespace AliasFixture
def target (n : Nat) : Nat := n
def badBody (n : Nat) : Nat := n + 1
def badBinder (m : Nat) : Nat := target m
def polyTarget.{u} {α : Type u} (x : α) : α := x
def polyAlias.{u} {α : Type u} (x : α) : α := polyTarget x
def user (n : Nat) (x : Fin (target n)) : Fin (target n) := x
end AliasFixture
