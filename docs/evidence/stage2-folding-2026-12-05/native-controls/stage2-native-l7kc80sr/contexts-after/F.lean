import Init
namespace ContextFixture
def unchanged (n : Nat) : Nat := n
def implicit {n : Nat} : Nat := n
def instanceBinder {α : Type} [inst : Inhabited α] : α := @default α inst
def renamed (x : Nat) : Nat := x
def statement (n : Nat) : Bool := true
def levelOrder.{v,u} (α : Sort u) (β : Sort v) : α → α := fun x => x
end ContextFixture
