import Init
namespace AliasFixture
def target (n : Nat) : Nat := n

def other (n : Nat) : Nat := n
def user (n : Nat) (target : Nat) : Nat := _root_.AliasFixture.target n
theorem goal (n target : Nat) : user n target = n := rfl
end AliasFixture
