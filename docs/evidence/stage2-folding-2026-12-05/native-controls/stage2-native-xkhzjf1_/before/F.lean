import Init
namespace ContextFixture
def unchanged (n : Nat) : Nat := n
def implicit (n : Nat) : Nat := n
def instanceBinder {α : Type} (inst : Inhabited α) : α := @default α inst
def renamed (n : Nat) : Nat := n
def statement (n : Nat) : Nat := n
def levelOrder.{u,v} (α : Sort u) (β : Sort v) : α → α := fun x => x
end ContextFixture

namespace AliasFixture
def target (n : Nat) : Nat := n
def alias (n : Nat) : Nat := target n
def badBody (n : Nat) : Nat := n + 1
def badBinder (m : Nat) : Nat := target m
def polyTarget.{u} {α : Type u} (x : α) : α := x
def polyAlias.{u} {α : Type u} (x : α) : α := polyTarget x
def user (n : Nat) (x : Fin (alias n)) : Fin (alias n) := x
end AliasFixture
