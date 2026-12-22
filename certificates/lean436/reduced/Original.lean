def Demo.base : Nat := 1
def Demo.val : Nat := Demo.base
theorem Demo.t : Demo.val = Demo.val := rfl
