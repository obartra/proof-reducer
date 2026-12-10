import Init
namespace AliasFixture
def target (n : Nat) : Nat := n
def alias (n : Nat) : Nat := target n
def other (n : Nat) : Nat := n
def user (n : Nat) (target : Nat) : Nat := alias n
theorem goal (n target : Nat) : user n target = n := rfl
end AliasFixture
