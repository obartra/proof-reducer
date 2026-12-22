def Demo.base : Nat := @OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1))

def Demo.val : Nat := Demo.base

theorem Demo.t : @Eq.{1} Nat Demo.val Demo.val := by sorry
