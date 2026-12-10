import Init
namespace ContextFixture
def unchanged (n : Nat) : Nat := n
def implicit (n : Nat) : Nat := n
def instanceBinder {α : Type} (inst : Inhabited α) : α := @default α inst
def renamed (n : Nat) : Nat := n
def statement (n : Nat) : Nat := n
def levelOrder.{u,v} (α : Sort u) (β : Sort v) : α → α := fun x => x
end ContextFixture
