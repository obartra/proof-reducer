import Init
namespace AliasFixture
def target (n : Nat) : Nat := n
def alias (n : Nat) : Nat := target n
def badBody (n : Nat) : Nat := n + 1
def badBinder (m : Nat) : Nat := target m
def polyTarget.{u} {α : Type u} (x : α) : α := x
def polyAlias.{u} {α : Type u} (x : α) : α := polyTarget x
def user (n : Nat) (x : Fin (alias n)) : Fin (alias n) := x
end AliasFixture
