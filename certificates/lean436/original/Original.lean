def Demo.base : Nat := 1
def Demo.val : Nat := Demo.base
def Demo.unused : Nat := 2
theorem Demo.t : Demo.val = Demo.val := rfl
