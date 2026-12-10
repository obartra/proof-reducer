# Class B hint-stripping post-mortem

Ten isolated failed commands from the actual PR C runs. No build was started for this audit. Every source replacement was replayed byte-for-byte against the immutable input and parser authorization; the ten reconstructions match their recorded hint provenance. B means hint-only source references after a hypothetical complete A removal, not redundant hints. Nine examples show proof failures after valid hint-only edits and the resulting expected restoration; one exposes conditional B eligibility after A was withdrawn. No mechanically invalid hint-list edit is demonstrated by these ten failures.

| Project | Trial | Deleted name | Exact first Lean failure | Finding |
|---|---:|---|---|---|
| grh | 4 | `New.Data.volume_targetLattice` | error: src/New/Determinant/Twist/LongForms.lean:237:4: `simp` made no progress | no bug demonstrated: hint-only use; this transformed proof failed |
| grh | 5 | `New.copyEmbedding_apply` | error: src/New/Derivatives/Sharpness/BoundAttained.lean:66:58: unsolved goals | no bug demonstrated: hint-only use; this transformed proof failed |
| grh | 7 | `New.Selmer.relationMatrix_apply` | error: src/New/Congruences/Selmer/OneSystem.lean:221:73: unsolved goals | no bug demonstrated: hint-only use; this transformed proof failed |
| grh | 8 | `New.Selmer.characterModule_add_apply` | error: src/New/Congruences/Selmer/Mirror.lean:486:59: unsolved goals | no bug demonstrated: hint-only use; this transformed proof failed |
| nonvanishing | 4 | `OAI.SevenEighths.CenteredMomentEnergySourceInputReindexGates.allocationLabels_map` | error: OAI/NumberTheory/DirichletL/Energy/SourceInputReindexGates.lean:103:6: Tactic `rewrite` failed: Did not find an occurrence of the pattern | no bug demonstrated: hint-only use; this transformed proof failed |
| nonvanishing | 5 | `OAI.SevenEighths.CenteredMomentFirstDivisorSupport.right_coefficient_zero` | error: OAI/NumberTheory/DirichletL/Moments/FirstDivisorSupport.lean:56:2: `simp` made no progress | no bug demonstrated: hint-only use; this transformed proof failed |
| nonvanishing | 9 | `OAI.SevenEighths.CenteredMomentSecondExceptionalBudget.sourceBudget_exact` | error: OAI/NumberTheory/DirichletL/Moments/SecondExceptionalBudget.lean:72:6: Tactic `rewrite` failed: Did not find an occurrence of the pattern | no bug demonstrated: hint-only use; this transformed proof failed |
| nonvanishing | 13 | `OAI.SevenEighths.CenteredMomentFirstExceptionalPrefactor.exceptional_core_log` | error: OAI/NumberTheory/DirichletL/Moments/FirstExceptionalPrefactor.lean:48:9: unsolved goals | conditional B eligibility/application bug |
| nonvanishing | 19 | `OAI.SevenEighths.CenteredMomentFirstPhysicalLedger.retained_nominal_frequency` | error: OAI/NumberTheory/DirichletL/Moments/FirstPhysicalLedger.lean:46:2: linarith failed to find a contradiction | no bug demonstrated: hint-only use; this transformed proof failed |
| nonvanishing | 22 | `OAI.SevenEighths.CenteredMomentWholeDivisorShell.sum_moebius_live` | error: OAI/NumberTheory/DirichletL/Moments/WholeDivisorShell.lean:110:52: typeclass instance problem is stuck | no bug demonstrated: hint-only use; this transformed proof failed |

## Example 1: grh trial 4

The recorded replacements reproduce exactly from immutable source and parser-authorized hint lists. Syntactic hint-only classification does not claim the hint is redundant. The unchanged build rejected the resulting proof; restoring this trial is expected search behavior. No control rebuild was run, so this does not establish that the lemma is indispensable under every alternative proof or transform.

Trial: `${HOME}/stage1-runs/reference-1202/grh-final-prune/evidence/trial-0004.json` (SHA-256 `4d291a2fe74228fa115e9a668b4a1db59d06babf11e7b55e46eb42d29c6473c1`). Log: `${HOME}/stage1-runs/reference-1202/grh-final-prune/evidence/1796270717839833000-build-modules.log` (SHA-256 `9dddf3de6250173b3887f19b530c2277e314e9f7c063041f225d99ff03ef3b8e`).

`New.Determinant.Twist.LongForms`, original line 237; simp hint list:
```lean
[volume_targetLattice]
```
becomes
```lean
[]
```

Exact Lean diagnostic (wrapper traceback is kept in the original log):
```text
error: src/New/Determinant/Twist/LongForms.lean:237:4: `simp` made no progress
```

## Example 2: grh trial 5

The recorded replacements reproduce exactly from immutable source and parser-authorized hint lists. Syntactic hint-only classification does not claim the hint is redundant. The unchanged build rejected the resulting proof; restoring this trial is expected search behavior. No control rebuild was run, so this does not establish that the lemma is indispensable under every alternative proof or transform.

Trial: `${HOME}/stage1-runs/reference-1202/grh-final-prune/evidence/trial-0005.json` (SHA-256 `cf3a5e3fb7b0968fbc1e0cbe3575b29caa9da81e8288888c834f531e3306fb22`). Log: `${HOME}/stage1-runs/reference-1202/grh-final-prune/evidence/1796270764491310000-build-modules.log` (SHA-256 `676899479cbc766b83834e106a9f9ae9a3df7ad2b91466c5f17fdf7a8c06b140`).

`New.Derivatives.Sharpness.BoundAttained`, original line 67; simp hint list:
```lean
[copyEmbedding_apply, hb']
```
becomes
```lean
[hb']
```
`New.Derivatives.Sharpness.BoundAttained`, original line 111; simp hint list:
```lean
[linearSeries, copyEmbedding_apply, sum_prod_type, smul_eq_C_mul]
```
becomes
```lean
[linearSeries, sum_prod_type, smul_eq_C_mul]
```

Exact Lean diagnostic (wrapper traceback is kept in the original log):
```text
error: src/New/Derivatives/Sharpness/BoundAttained.lean:66:58: unsolved goals
X : Type
k : ℕ
α : Fin k → X × Unit →₀ ℕ
x : X
b b' : Fin k
x✝ : b' ∈ univ
hb' : b' ≠ b
⊢ ∀ (x_1 : X) (x_2 : Unit), ¬(copyEmbedding b') (x_1, x_2) = (x, b, ())
warning: src/New/Derivatives/Sharpness/BoundAttained.lean:66:67: This simp argument is unused:
  hb'

Hint: Omit it from the simp argument list.
  [apply] simp

Note: This linter can be disabled with `set_option linter.unusedSimpArgs false`
error: src/New/Derivatives/Sharpness/BoundAttained.lean:109:94: unsolved goals
p : ℕ
inst✝² : Fact (Nat.Prime p)
inst✝¹ : PadicPlace p
X : Type
inst✝ : Fintype X
k : ℕ
f : ℂ → ℂ
μ : X → ℂ
b : Fin k
⊢ ∑ x, C (ιₚ (μ x)) * MvPowerSeries.X (x, b, ()) =
    ∑ x, C (ιₚ (μ x)) * MvPowerSeries.X ((copyEmbedding b) (x, PUnit.unit))
```

PermissionError during failure cleanup appears after the Lean diagnostic; it is not the proof failure. PR C7016bd8 handles post-exit groups.

## Example 3: grh trial 7

The recorded replacements reproduce exactly from immutable source and parser-authorized hint lists. Syntactic hint-only classification does not claim the hint is redundant. The unchanged build rejected the resulting proof; restoring this trial is expected search behavior. No control rebuild was run, so this does not establish that the lemma is indispensable under every alternative proof or transform.

Trial: `${HOME}/stage1-runs/reference-1202/grh-final-prune/evidence/trial-0007.json` (SHA-256 `52a524ad58c1390a7ddc1d91a33e4af10fc4b95e4f14af75181ce556e9c5eeaa`). Log: `${HOME}/stage1-runs/reference-1202/grh-final-prune/evidence/1796270824894396000-build-modules.log` (SHA-256 `e3c6e3893abecd7ac68103b1be35d2ccbcfa30faafb02385b4d23a100bf5a9f7`).

`New.Congruences.Selmer.OneSystem`, original line 224; simp hint list:
```lean
[mem_matrixKernel, mem_obeying, Set.forall_mem_image, Prod.forall, Subtype.forall,
    funext_iff, ← sum_mapDomain_smul_eq_relEval, Matrix.map_apply, relationMatrix_apply,
    Pi.zero_apply]
```
becomes
```lean
[mem_matrixKernel, mem_obeying, Set.forall_mem_image, Prod.forall, Subtype.forall, funext_iff, ← sum_mapDomain_smul_eq_relEval, Matrix.map_apply, Pi.zero_apply]
```

Exact Lean diagnostic (wrapper traceback is kept in the original log):
```text
error: src/New/Congruences/Selmer/OneSystem.lean:221:73: unsolved goals
Γ 𝒢 n Λ O B : Type
inst✝⁶ : Fintype 𝒢
inst✝⁵ : Fintype n
inst✝⁴ : DecidableEq n
inst✝³ : CommRing Λ
inst✝² : CommRing O
inst✝¹ : AddCommGroup B
inst✝ : Module O B
π : Γ → 𝒢
R : Set (Γ →₀ Matrix n n Λ)
ev : Λ →+* O
w : 𝒢 × n → B
⊢ (∀ (a : Γ →₀ Matrix n n Λ) (b : a ∈ R) (b_1 : n), ∑ j, ev (relationMatrix π R (⟨a, b⟩, b_1) j) • w j = 0) ↔
    ∀ ⦃x : Γ →₀ Matrix n n Λ⦄, x ∈ R → ∀ (x_1 : n), ∑ c, ev ((Finsupp.mapDomain π x) c.1 x_1 c.2) • w c = 0
```

PermissionError during failure cleanup appears after the Lean diagnostic; it is not the proof failure. PR C7016bd8 handles post-exit groups.

## Example 4: grh trial 8

The recorded replacements reproduce exactly from immutable source and parser-authorized hint lists. Syntactic hint-only classification does not claim the hint is redundant. The unchanged build rejected the resulting proof; restoring this trial is expected search behavior. No control rebuild was run, so this does not establish that the lemma is indispensable under every alternative proof or transform.

Trial: `${HOME}/stage1-runs/reference-1202/grh-final-prune/evidence/trial-0008.json` (SHA-256 `37636733ff0d1ba1fecd4f16f46effdd979c35eece8e45322c4568e1bfba663c`). Log: `${HOME}/stage1-runs/reference-1202/grh-final-prune/evidence/1796270855198304000-build-modules.log` (SHA-256 `00f96924259bc5d61c45b86d53ea5e68d301dcd9467e771f5b5b648942e5f45a`).

`New.Congruences.Selmer.Mirror`, original line 488; simp hint list:
```lean
[mirrorForm, map_mul, hz_mul hU, hz_mul hU_conj, hy.map_mul _ hU _ hU',
      hy.map_mul _ hU_conj _ hU'_conj, smul_add, map_add, characterModule_add_apply]
```
becomes
```lean
[mirrorForm, map_mul, hz_mul hU, hz_mul hU_conj, hy.map_mul _ hU _ hU', hy.map_mul _ hU_conj _ hU'_conj, smul_add, map_add]
```
`New.Congruences.Selmer.Mirror`, original line 610; simp hint list:
```lean
[characterModule_add_apply, hα, hβ]
```
becomes
```lean
[hα, hβ]
```
`New.Congruences.Selmer.Mirror`, original line 654; simp hint list:
```lean
[characterModule_add_apply, hu, hu']
```
becomes
```lean
[hu, hu']
```

Exact Lean diagnostic (wrapper traceback is kept in the original log):
```text
error: src/New/Congruences/Selmer/Mirror.lean:486:59: unsolved goals
ℓ : ℕ
inst✝⁷ : ThePrime ℓ
E : Type
inst✝⁶ : Field E
inst✝⁵ : EmbeddedNumberField E
inst✝⁴ : NumberField.IsCMField E
S₀ : Finset (FinPlace E)
g₀ : Gal(Ω/E)
O n ι : Type
inst✝³ : CommRing O
inst✝² : PadicIntegerRing O ℓ
inst✝¹ : Fintype n
inst✝ : DecidableEq n
T : SelmerDatum ℓ S₀ g₀ O n
M N : ℕ
a : O
V : ι → Gal(Ω/E) → Prop
W : Set Gal(Ω/E)
P₀ : FinPlace E
J : Finset (FinPlace E)
x : FinPlace E → AuxPrimeData E (ℓ ^ N) × (ι → O)
i : ι
hp : IsTiedPrimes ℓ S₀ V W N P₀ J x
hV : ∀ (g : Gal(Ω/E)), V i g ↔ (reduceModPow ℓ M T.ρ) g = 1
hN : M < N
ha : a ∣ ↑ℓ ^ M
A : (v : FinPlace E) → { A // IsPlaceOver A v }
R : Finset (FinPlace E)
y : Gal(Ω/E) → CharacterModule (n → QuotSpan a)
z : Gal(Ω/E) → n → QuotSpan a
hy : y ∈ T.dualSelmer hp hV hN ha A R
hz : z ∈ T.tiedSelmer J J x i a
hz_frobInTameImage :
  ∀ (P : FinPlace E) (l : AuxPrimeData E (ℓ ^ N)),
    IsNewAuxiliaryPrime ℓ V S₀ J P₀ x i P l → z ∈ T.frobInTameImage J x i a P l
t : O
h h' : Gal(Ω/E)
hh : h ∈ T.sahGroup
hh' : h' ∈ T.sahGroup
hz_mul : ∀ {g : Gal(Ω/E)}, g ∈ T.reductionKer M N → ∀ (g' : Gal(Ω/E)), z (g * g') = z g + z g'
hU : h ∈ ↑(↑(T.reductionKer M N).toOpenSubgroup).toSubmonoid
hU_conj : h ∈ ↑(comap conjGal ↑(T.reductionKer M N).toOpenSubgroup).toSubmonoid
hU' : h' ∈ ↑(↑(T.reductionKer M N).toOpenSubgroup).toSubmonoid
hU'_conj : h' ∈ ↑(comap conjGal ↑(T.reductionKer M N).toOpenSubgroup).toSubmonoid
⊢ (y h + y h') (t • z h) +
      ((y h + y h') (t • z h') +
        (-1 • (y (conjGal h) + y (conjGal h')) (t • z (conjGal h)) +
          -1 • (y (conjGal h) + y (conjGal h')) (t • z (conjGal h')))) =
    (y h) (t • z h) +
      (-1 • (y (conjGal h)) (t • z (conjGal h)) +
        ((y h') (t • z h') +
          (-1 • (y (conjGal h')) (t • z (conjGal h')) +
            ((y h') (t • z h) +
              (-1 • (y (conjGal h)) (t • z (conjGal h')) +
                ((y h) (t • z h') + -1 • (y (conjGal h')) (t • z (conjGal h))))))))
error: src/New/Congruences/Selmer/Mirror.lean:608:20: unsolved goals
case add
ℓ : ℕ
inst✝⁷ : ThePrime ℓ
E : Type
inst✝⁶ : Field E
inst✝⁵ : EmbeddedNumberField E
inst✝⁴ : NumberField.IsCMField E
S₀ : Finset (FinPlace E)
g₀ : Gal(Ω/E)
O n ι : Type
inst✝³ : CommRing O
inst✝² : PadicIntegerRing O ℓ
inst✝¹ : Fintype n
inst✝ : DecidableEq n
T : SelmerDatum ℓ S₀ g₀ O n
M N : ℕ
a : O
V : ι → Gal(Ω/E) → Prop
W : Set Gal(Ω/E)
P₀ : FinPlace E
J : Finset (FinPlace E)
x : FinPlace E → AuxPrimeData E (ℓ ^ N) × (ι → O)
i : ι
hp : IsTiedPrimes ℓ S₀ V W N P₀ J x
hV : ∀ (g : Gal(Ω/E)), V i g ↔ (reduceModPow ℓ M T.ρ) g = 1
hN : M < N
ha : a ∣ ↑ℓ ^ M
A : (v : FinPlace E) → { A // IsPlaceOver A v }
R : Finset (FinPlace E)
y : Gal(Ω/E) → CharacterModule (n → QuotSpan a)
z : Gal(Ω/E) → n → QuotSpan a
hy : y ∈ T.dualSelmer hp hV hN ha A R
hz : z ∈ T.tiedSelmer J J x i a
hz_frobInTameImage :
  ∀ (P : FinPlace E) (l : AuxPrimeData E (ℓ ^ N)),
    IsNewAuxiliaryPrime ℓ V S₀ J P₀ x i P l → z ∈ T.frobInTameImage J x i a P l
hz_span : Submodule.span O (z '' ↑T.sahGroup) = ⊤
π : (↥T.sahGroup →₀ O) →ₗ[O] n → QuotSpan a := Finsupp.linearCombination O fun h ↦ z ↑h
θ : (↥T.sahGroup →₀ O) →ₗ[O] CharacterModule (n → QuotSpan a) := Finsupp.linearCombination O fun h ↦ y (conjGal ↑h)
hπ : Function.Surjective ⇑π
t : O
h' : Gal(Ω/E)
hh' : h' ∈ T.sahGroup
α β : ↥T.sahGroup →₀ O
hα : (θ α) (t • z (conjGal h')) = (y h') (t • π α)
hβ : (θ β) (t • z (conjGal h')) = (y h') (t • π β)
⊢ (θ α + θ β) (t • z (conjGal h')) = (y h') (t • π α) + (y h') (t • π β)
warning: src/New/Congruences/Selmer/Mirror.lean:608:29: This simp argument is unused:
  hα

Hint: Omit it from the simp argument list.
  [apply] simp [hβ]

Note: This linter can be disabled with `set_option linter.unusedSimpArgs false`
warning: src/New/Congruences/Selmer/Mirror.lean:608:33: This simp argument is unused:
  hβ

Hint: Omit it from the simp argument list.
  [apply] simp [hα]

Note: This linter can be disabled with `set_option linter.unusedSimpArgs false`
error: src/New/Congruences/Selmer/Mirror.lean:652:24: unsolved goals
case add
ℓ : ℕ
inst✝⁷ : ThePrime ℓ
E : Type
inst✝⁶ : Field E
inst✝⁵ : EmbeddedNumberField E
inst✝⁴ : NumberField.IsCMField E
S₀ : Finset (FinPlace E)
g₀ : Gal(Ω/E)
O n ι : Type
inst✝³ : CommRing O
inst✝² : PadicIntegerRing O ℓ
inst✝¹ : Fintype n
inst✝ : DecidableEq n
T : SelmerDatum ℓ S₀ g₀ O n
M N : ℕ
a : O
V : ι → Gal(Ω/E) → Prop
W : Set Gal(Ω/E)
P₀ : FinPlace E
J : Finset (FinPlace E)
x : FinPlace E → AuxPrimeData E (ℓ ^ N) × (ι → O)
i : ι
hp : IsTiedPrimes ℓ S₀ V W N P₀ J x
hV : ∀ (g : Gal(Ω/E)), V i g ↔ (reduceModPow ℓ M T.ρ) g = 1
hN : M < N
ha : a ∣ ↑ℓ ^ M
A : (v : FinPlace E) → { A // IsPlaceOver A v }
R : Finset (FinPlace E)
y : Gal(Ω/E) → CharacterModule (n → QuotSpan a)
z : Gal(Ω/E) → n → QuotSpan a
hy : y ∈ T.dualSelmer hp hV hN ha A R
hz : ∀ (g g' : Gal(Ω/E)), z (g * g') = z g + T.ρ g • z g'
hz_span : Submodule.span O (z '' ↑T.sahGroup) = ⊤
η : (n → QuotSpan a) →ₗ[O] CharacterModule (n → QuotSpan a)
hη : ∀ h ∈ T.sahGroup, η (z h) = y (conjGal h)
g : Gal(Ω/E)
u✝ u u' : n → QuotSpan a
hx✝ : u ∈ Submodule.span O (z '' ↑T.sahGroup)
hy✝ : u' ∈ Submodule.span O (z '' ↑T.sahGroup)
hu : ∀ (m : n → QuotSpan a), (η (T.ρ g • u)) m = (η u) (↑((cyclotomicCharIn O Ω ℓ) (conjGal g)) • T.ρ (conjGal g)⁻¹ • m)
hu' :
  ∀ (m : n → QuotSpan a), (η (T.ρ g • u')) m = (η u') (↑((cyclotomicCharIn O Ω ℓ) (conjGal g)) • T.ρ (conjGal g)⁻¹ • m)
⊢ ∀ (m : n → QuotSpan a),
    (η (T.ρ g • u) + η (T.ρ g • u')) m = (η u + η u') (↑((cyclotomicChar Ω ℓ) g) • T.ρ (conjGal g)⁻¹ • m)
warning: src/New/Congruences/Selmer/Mirror.lean:652:33: This simp argument is unused:
  hu

Hint: Omit it from the simp argument list.
  [apply] simp [hu']

Note: This linter can be disabled with `set_option linter.unusedSimpArgs false`
warning: src/New/Congruences/Selmer/Mirror.lean:652:37: This simp argument is unused:
  hu'

Hint: Omit it from the simp argument list.
  [apply] simp [hu]

Note: This linter can be disabled with `set_option linter.unusedSimpArgs false`
```

PermissionError during failure cleanup appears after the Lean diagnostic; it is not the proof failure. PR C7016bd8 handles post-exit groups.

## Example 5: nonvanishing trial 4

The recorded replacements reproduce exactly from immutable source and parser-authorized hint lists. Syntactic hint-only classification does not claim the hint is redundant. The unchanged build rejected the resulting proof; restoring this trial is expected search behavior. No control rebuild was run, so this does not establish that the lemma is indispensable under every alternative proof or transform.

Trial: `${HOME}/stage1-runs/reference-1202/nonvanishing-prune/evidence/trial-0004.json` (SHA-256 `0c7712c883395eb41a39545b6657e20494fbd3de53fe9839567364bd2bb5ac7d`). Log: `${HOME}/stage1-runs/reference-1202/nonvanishing-prune/evidence/1796271181515792000-build-closure.log` (SHA-256 `22b7adc7f8e20015c37f1dcebcd05fa9f00f3c7bf080c4550e43a85ac3a3469b`).

`OAI.NumberTheory.DirichletL.Energy.SourceInputReindexGates`, original line 108; rw hint list:
```lean
[←allocationLabels_map e s C,Finset.filter_image]
```
becomes
```lean
[Finset.filter_image]
```

Exact Lean diagnostic (wrapper traceback is kept in the original log):
```text
error: OAI/NumberTheory/DirichletL/Energy/SourceInputReindexGates.lean:103:6: Tactic `rewrite` failed: Did not find an occurrence of the pattern
  Finset.filter ?m.64 (Finset.image ?m.62 ?m.63)
in the target expression
  Finset.image (⇑(tupleMap e)) ({B ∈ allocationLabels s.pools C | finiteTupleProduct B = C}) =
    {B ∈ allocationLabels (reindex e s).pools C | finiteTupleProduct B = C}

α : Type u_1
β : Type u_2
inst✝¹ : Fintype α
inst✝ : Fintype β
e : α ≃ β
s : Input α
C : Ideal O
⊢ Finset.image (⇑(tupleMap e)) ({B ∈ allocationLabels s.pools C | finiteTupleProduct B = C}) =
    {B ∈ allocationLabels (reindex e s).pools C | finiteTupleProduct B = C}
```

PermissionError during failure cleanup appears after the Lean diagnostic; it is not the proof failure. PR C7016bd8 handles post-exit groups.

## Example 6: nonvanishing trial 5

The recorded replacements reproduce exactly from immutable source and parser-authorized hint lists. Syntactic hint-only classification does not claim the hint is redundant. The unchanged build rejected the resulting proof; restoring this trial is expected search behavior. No control rebuild was run, so this does not establish that the lemma is indispensable under every alternative proof or transform.

Trial: `${HOME}/stage1-runs/reference-1202/nonvanishing-prune/evidence/trial-0005.json` (SHA-256 `0b6e3a728e923b29d4e9dcd0ebeca87c13cd438fad21c6a1a82cba50423820e9`). Log: `${HOME}/stage1-runs/reference-1202/nonvanishing-prune/evidence/1796271200906830000-build-closure.log` (SHA-256 `658d38b7ce254668dcb928464beb1390720b1cf762dedc5b0001f3dbc1711a55`).

`OAI.NumberTheory.DirichletL.Moments.FirstDivisorSupport`, original line 71; simp hint list:
```lean
[right_coefficient_zero s C D hD H hβ L hL η m t χ,
    zero_mul,Finset.sum_const_zero]
```
becomes
```lean
[zero_mul, Finset.sum_const_zero]
```

Exact Lean diagnostic (wrapper traceback is kept in the original log):
```text
error: OAI/NumberTheory/DirichletL/Moments/FirstDivisorSupport.lean:56:2: `simp` made no progress

Note: The target expression is not type-correct under the `implicit` transparency level, which may have triggered the failure. This is usually caused by unfolding of semireducible definitions in prior tactic steps. Use `set_option linter.tacticCheckInstances true` to investigate the source of the issue.
Full error:
  Application type mismatch: The argument
    activeGood C D hC
  has type
    ∀ (P : ↥(ActiveIndex C D)), ConcretePrimeRowBridge.goodLambda ∉ activePrime C D P
  but is expected to have type
    ∀ (i : ↥(ActiveIndex C D)), ActualEisensteinCubic.lambda ∉ activePrime C D i
  in the application
    ActualEisensteinCubic.finiteSexticRow (activePrime C D) ⋯
```

PermissionError during failure cleanup appears after the Lean diagnostic; it is not the proof failure. PR C7016bd8 handles post-exit groups.

## Example 7: nonvanishing trial 9

The recorded replacements reproduce exactly from immutable source and parser-authorized hint lists. Syntactic hint-only classification does not claim the hint is redundant. The unchanged build rejected the resulting proof; restoring this trial is expected search behavior. No control rebuild was run, so this does not establish that the lemma is indispensable under every alternative proof or transform.

Trial: `${HOME}/stage1-runs/reference-1202/nonvanishing-prune/evidence/trial-0009.json` (SHA-256 `3d888daf023a7934b1b12207828a9edab540eba52e7eaeb1ee6d33fe002e728b`). Log: `${HOME}/stage1-runs/reference-1202/nonvanishing-prune/evidence/1796271277164974000-build-closure.log` (SHA-256 `7ad512deaea2d19b594c2a615d83628f1be34382d3b56fb0b04bb92b9de5a431`).

`OAI.NumberTheory.DirichletL.Moments.SecondExceptionalBudget`, original line 91; rw hint list:
```lean
[sourceBudget_exact s p J Q C D hC U K Z ε δ θ r _ hZ (dyadicScale_pos _),hpow]
```
becomes
```lean
[hpow]
```

Exact Lean diagnostic (wrapper traceback is kept in the original log):
```text
error: OAI/NumberTheory/DirichletL/Moments/SecondExceptionalBudget.lean:72:6: Tactic `rewrite` failed: Did not find an occurrence of the pattern
  forcingNorm C D U ^ (2 / 3)
in the target expression
  1 / CenteredMomentExceptionalAmplitudePair.volume s.toData * outerScalar C D Kphys n * normalizer C D U *
        sourceBudget s p J Q C D U K Z ε δ θ r 1 (Real.logb Z (dyadicScale (n 1))) /
      (1 + dyadicScale (n 0) * dyadicScale (n 1) / (dyadicScale (n 2) * dyadicScale (n 3))) =
    profileFactor s p J Q K *
            Z ^ (2 * ε + δ - max (r - min (Real.logb Z ↑(Ideal.absNorm C)) (Real.logb Z ↑(Ideal.absNorm D))) 0) *
          (↑(Ideal.absNorm C) * ↑(Ideal.absNorm D)) ^ θ *
        centralPhysicalCost C D U Kphys (CenteredMomentExceptionalAmplitudePair.volume s.toData) n /
      (↑(Ideal.absNorm (∏ P, ↑P)) * forcingNorm C D U ^ (1 / 3))

ι : Type u
inst✝¹ : Fintype ι
inst✝ : DecidableEq ι
s : Input ι
p : Tests
J : ℕ
Q C D : Ideal O
hC : Supported C
_hD : Supported D
U : Finset (CommonIndex C D)
K Z ε δ θ r Kphys : ℝ
n : Fin 4 → ℤ
hZ : 1 < Z
hf : 0 < forcingNorm C D U
hp : 0 < ↑(Ideal.absNorm (∏ P, ↑P))
hpow : forcingNorm C D U ^ (2 / 3) = forcingNorm C D U ^ (1 / 3) * forcingNorm C D U ^ (1 / 3)
⊢ 1 / CenteredMomentExceptionalAmplitudePair.volume s.toData * outerScalar C D Kphys n * normalizer C D U *
        sourceBudget s p J Q C D U K Z ε δ θ r 1 (Real.logb Z (dyadicScale (n 1))) /
      (1 + dyadicScale (n 0) * dyadicScale (n 1) / (dyadicScale (n 2) * dyadicScale (n 3))) =
    profileFactor s p J Q K *
            Z ^ (2 * ε + δ - max (r - min (Real.logb Z ↑(Ideal.absNorm C)) (Real.logb Z ↑(Ideal.absNorm D))) 0) *
          (↑(Ideal.absNorm C) * ↑(Ideal.absNorm D)) ^ θ *
        centralPhysicalCost C D U Kphys (CenteredMomentExceptionalAmplitudePair.volume s.toData) n /
      (↑(Ideal.absNorm (∏ P, ↑P)) * forcingNorm C D U ^ (1 / 3))
```

PermissionError during failure cleanup appears after the Lean diagnostic; it is not the proof failure. PR C7016bd8 handles post-exit groups.

## Example 8: nonvanishing trial 13

The trial retained an A command with a non-hint reference while deleting its B dependency. The earlier B classification assumed all A would disappear. PR C7016bd8 already added the actual-surviving-nonhint guard; no hint transform repair is indicated.

Trial: `${HOME}/stage1-runs/reference-1202/nonvanishing-prune/evidence/trial-0013.json` (SHA-256 `fabbefc3f4e930851661e390f9348b62cbfeacbca50b090a04751691e5b0c464`). Log: `${HOME}/stage1-runs/reference-1202/nonvanishing-prune/evidence/1796271358663221000-build-closure.log` (SHA-256 `cc7308f0cbfe9e2ffa866821af2d61ad08d303f5ce7b4da41097492669ea4275`).

`OAI.NumberTheory.DirichletL.Moments.FirstExceptionalPrefactor`, original line 56; rw hint list:
```lean
[exceptional_core_log K V E R C D Z j g hK hV hE hR hC hD hZ]
```
becomes
```lean
[]
```

Exact Lean diagnostic (wrapper traceback is kept in the original log):
```text
error: OAI/NumberTheory/DirichletL/Moments/FirstExceptionalPrefactor.lean:48:9: unsolved goals
s μ H K V E R C D Z j g : ℝ
hK : 0 < K
hV : 0 < V
hE : 0 < E
hR : 0 < R
hC : 0 < C
hD : 0 < D
hZ : 1 < Z
hs : s * V ≤ μ * H * K * √(C * D) / (E * √R)
hdiv : s / V ≤ μ * H * K * √(C * D) / (E * √R) / V ^ 2
he : s * V / V ^ 2 = s / V
⊢ μ * H * (K * √(C * D) / (E * √R * V ^ 2) * (V / C) ^ (2 / 3) * (V / D) ^ (2 / 3) * (Z ^ (j + g)) ^ (5 / 6)) =
    μ * H *
      (V * K ^ (1 / 6) * R ^ (1 / 3) / (E ^ (1 / 6) * C * D) *
        Z ^ (5 * (j - Real.logb Z (E * R * V ^ 2 / (K * C * D)) + g) / 6))
error: OAI/NumberTheory/DirichletL/Moments/FirstExceptionalPrefactor.lean:61:8: Unknown identifier `exceptional_core_log`
```

Surviving non-hint callers: `OAI.SevenEighths.CenteredMomentFirstExceptionalPrefactor.actual_nominal_cancellation`.

PermissionError during failure cleanup appears after the Lean diagnostic; it is not the proof failure. PR C7016bd8 handles post-exit groups.

## Example 9: nonvanishing trial 19

The recorded replacements reproduce exactly from immutable source and parser-authorized hint lists. Syntactic hint-only classification does not claim the hint is redundant. The unchanged build rejected the resulting proof; restoring this trial is expected search behavior. No control rebuild was run, so this does not establish that the lemma is indispensable under every alternative proof or transform.

Trial: `${HOME}/stage1-runs/reference-1202/nonvanishing-prune/evidence/trial-0019.json` (SHA-256 `3500c6c9f66c3c200eb29289772100b29bd4a276852b1398bcc68386cd8cd4a7`). Log: `${HOME}/stage1-runs/reference-1202/nonvanishing-prune/evidence/1796271472387454000-build-closure.log` (SHA-256 `3ec9302ce28293b3c394c226f541c6bff8ce5aa58ed6b41f177b52bbfb226f47`).

`OAI.NumberTheory.DirichletL.Moments.FirstPhysicalLedger`, original line 54; linarith hint list:
```lean
[retained_nominal_frequency I J E hE Z H X Tsec Csec ξ hZ hH hX hC hsec n hn]
```
becomes
```lean
(empty optional hint list removed)
```

Exact Lean diagnostic (wrapper traceback is kept in the original log):
```text
error: OAI/NumberTheory/DirichletL/Moments/FirstPhysicalLedger.lean:46:2: linarith failed to find a contradiction
I J E : Ideal O
hE : E ≠ 0
Z H X Tsec Csec ξ : ℝ
hZ : 1 < Z
hH : 0 < H
hX : 0 < X
hC : 0 < Csec
hsec : Tsec ≤ Csec * firstNominalScale I J E H X
n : ℤ
hn : Retained (frequencyRadius Tsec Z ξ) n
a✝ :
  Real.logb Z ↑(Ideal.absNorm (commonPart J I)) + Real.logb Z (firstNominalScale I J E H X) -
      Real.logb Z (dyadicScale n) <
    Real.logb Z ↑(Ideal.absNorm (commonPart J I)) - frequencyLoss Z Csec ξ
⊢ False
failed
```

## Example 10: nonvanishing trial 22

The recorded replacements reproduce exactly from immutable source and parser-authorized hint lists. Syntactic hint-only classification does not claim the hint is redundant. The unchanged build rejected the resulting proof; restoring this trial is expected search behavior. No control rebuild was run, so this does not establish that the lemma is indispensable under every alternative proof or transform.

Trial: `${HOME}/stage1-runs/reference-1202/nonvanishing-prune/evidence/trial-0022.json` (SHA-256 `6f53964fd696b6820de20ff272351dce6a86c038a0cdf92d454a4df99be78b0b`). Log: `${HOME}/stage1-runs/reference-1202/nonvanishing-prune/evidence/1796271535125075000-build-closure.log` (SHA-256 `413bede43da6e18f29ea569fcfae9c7af6274d816f35ef64beec4dc499cb8128`).

`OAI.NumberTheory.DirichletL.Moments.WholeDivisorShell`, original line 117; rw hint list:
```lean
[sum_moebius_live]
```
becomes
```lean
[]
```

Exact Lean diagnostic (wrapper traceback is kept in the original log):
```text
error: OAI/NumberTheory/DirichletL/Moments/WholeDivisorShell.lean:110:52: typeclass instance problem is stuck
  DecidableEq ?m.65

Note: Lean will not try to resolve this typeclass instance problem because the type argument to `DecidableEq` is a metavariable. This argument must be fully determined before Lean will try to resolve the typeclass.

Hint: Adding type annotations and supplying implicit arguments to functions can give Lean more information for typeclass resolution. For example, if you have a variable `x` that you intend to be a `Nat`, but Lean reports it as having an unresolved type like `?m`, replacing `x` with `(x : Nat)` can get typeclass resolution un-stuck.
```

PermissionError during failure cleanup appears after the Lean diagnostic; it is not the proof failure. PR C7016bd8 handles post-exit groups.

The other GRH B commands and time-withdrawn populations were not proved necessary. Failed multi-command batches are not individual necessity evidence. All 27 GRH and142 Nonvanishing B declarations remain;0 accepted hints. The prior fixture positively demonstrated a removable redundant hint and restoration of an essential hint on both compiler pins.
