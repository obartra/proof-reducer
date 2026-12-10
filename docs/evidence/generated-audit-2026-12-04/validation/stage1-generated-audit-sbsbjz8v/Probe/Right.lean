import Probe.Base
theorem proofRight (a b : Nat) (h : a = b) : demo a = demo b := demo.congr_simp a b h
theorem unexpected : True := True.intro
