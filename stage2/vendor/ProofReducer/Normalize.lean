module

public import Lean
public import Lean.Meta.Sym.ExprPtr

public section

open Lean Meta

namespace ProofReducer.Normalize

def sizeLimit : Nat := 100000

structure State where
  locals : Array FVarId := #[]
  universes : Array Name := #[]
  memo : Std.HashMap Sym.ExprPtr Json := {}
  sizes : Std.HashMap Sym.ExprPtr Nat := {}
  expandedNodes : Nat := 0
  deriving Inhabited

abbrev M := StateRefT State MetaM

def atom (tag : String) (args : Array Json := #[]) : Json :=
  Json.arr (#[toJson tag] ++ args)

partial def name (n : Name) : Json :=
  match n with
  | .anonymous => atom "anonymous"
  | .str p s => atom "str" #[name p, toJson s]
  | .num p i => atom "num" #[name p, toJson i]

def identifier (n : Name) : String := (name n).compress

partial def level (u : Level) : M Json := do
  match u with
  | .zero => return atom "zero"
  | .succ u => return atom "succ" #[← level u]
  | .max u v => return atom "max" #[← level u, ← level v]
  | .imax u v => return atom "imax" #[← level u, ← level v]
  | .param n =>
    let mut s ← get
    let i := (s.universes.idxOf? n).getD s.universes.size
    if i == s.universes.size then
      s := { s with universes := s.universes.push n }
      set s
    return atom "param" #[toJson i]
  | .mvar _ => throwError "unresolved universe metavariable in normalization"

/-- Saturating expanded-tree accounting, memoized by pointer. This also bounds
raw evidence and pretty printing, which necessarily expand the shared tree. -/
partial def expandedSize (e : Expr) (depth : Nat := 0) : M Nat := do
  if depth > 1024 then throwError "NORMALIZATION_SIZE_LIMIT depth (1024)"
  if let some n := (← get).sizes.get? ⟨e⟩ then return n
  let children := match e with
    | .app f a => #[f, a]
    | .lam _ t b _ | .forallE _ t b _ => #[t, b]
    | .letE _ t v b _ => #[t, v, b]
    | .mdata _ b | .proj _ _ b => #[b]
    | _ => #[]
  let mut n := 1
  for child in children do
    n := n + (← expandedSize child (depth + 1))
    if n > sizeLimit then throwError "NORMALIZATION_SIZE_LIMIT expanded nodes ({sizeLimit})"
  modify fun s => { s with sizes := s.sizes.insert ⟨e⟩ n }
  return n

def budget (e : Expr) : M Unit := do
  let n ← expandedSize e
  let total := (← get).expandedNodes + n
  if total > sizeLimit then throwError "NORMALIZATION_SIZE_LIMIT context nodes ({sizeLimit})"
  modify fun s => { s with expandedNodes := total }

partial def expression (e : Expr) : M Json := do
  if let some j := (← get).memo.get? ⟨e⟩ then return j
  let j ← encode e
  modify fun s => { s with memo := s.memo.insert ⟨e⟩ j }
  return j
where
 encode (e : Expr) : M Json := do
  match e with
  | .bvar i => return atom "bvar" #[toJson i]
  | .fvar id =>
    let mut s ← get
    let i := (s.locals.idxOf? id).getD s.locals.size
    if i == s.locals.size then
      s := { s with locals := s.locals.push id }
      set s
    return atom "fvar" #[toJson i]
  | .mvar _ => throwError "unresolved expression metavariable in normalization"
  | .sort u => return atom "sort" #[← level u]
  | .const n us => return atom "const" #[name n, .arr (← us.toArray.mapM level)]
  | .app f a => return atom "app" #[← expression f, ← expression a]
  | .lam _ t b bi =>
    return atom "lam" #[toJson (reprStr bi), ← expression t, ← expression b]
  | .forallE _ t b bi =>
    return atom "forall" #[toJson (reprStr bi), ← expression t, ← expression b]
  | .letE _ t v b nondep =>
    return atom "let" #[toJson nondep, ← expression t, ← expression v, ← expression b]
  | .lit (.natVal n) => return atom "nat" #[toJson n]
  | .lit (.strVal s) => return atom "string" #[toJson s]
  | .mdata _ e => expression e
  | .proj n i e => return atom "proj" #[name n, toJson i, ← expression e]

/-- A canonical open-expression graph: body variables first, then the types of
their local binders and let values in encounter order, recursively. Hidden type dependencies
are included, so `x = x` for Nat and Bool cannot merge. Unsolved metas fail. -/
def normalizeWithState (e : Expr) : MetaM (Json × State) := do
  let e ← instantiateMVars e
  let (body, s) ← (do budget e; expression e).run {}
  let action : M (Array Json × Array Json) := do
    let mut types := #[]
    let mut values := #[]
    let mut i := 0
    while i < (← get).locals.size do
      let d := (← getLCtx).get! (← get).locals[i]!
      let t ← instantiateMVars d.type
      budget t
      types := types.push (← expression t)
      let value ← match d.value? with
        | none => pure Json.null
        | some v => do
          let v ← instantiateMVars v
          budget v
          expression v
      values := values.push value
      i := i + 1
    return (types, values)
  let ((types, values), s) ← action.run s
  return (Json.mkObj [("body", body), ("local_types", .arr types), ("local_values", .arr values),
    ("universe_parameter_count", toJson s.universes.size)], s)

def normalize (e : Expr) : MetaM Json := return (← normalizeWithState e).1

partial def rawLevel (u : Level) : Json :=
  match u with
  | .zero => atom "zero"
  | .succ u => atom "succ" #[rawLevel u]
  | .max u v => atom "max" #[rawLevel u, rawLevel v]
  | .imax u v => atom "imax" #[rawLevel u, rawLevel v]
  | .param n => atom "param" #[toJson (identifier n)]
  | .mvar n => atom "mvar" #[toJson (identifier n.name)]

/-- Raw evidence retains original binder names and local identities. It is
compared by a separate Python alpha-equivalence checker, not by its hash. -/
partial def rawExpression (e : Expr) : Json :=
  match e with
  | .bvar i => atom "bvar" #[toJson i]
  | .fvar id => atom "fvar" #[toJson (identifier id.name)]
  | .mvar id => atom "mvar" #[toJson (identifier id.name)]
  | .sort u => atom "sort" #[rawLevel u]
  | .const n us => atom "const" #[name n, .arr (us.toArray.map rawLevel)]
  | .app f a => atom "app" #[rawExpression f, rawExpression a]
  | .lam n t b bi => atom "lam" #[toJson n.toString, toJson (reprStr bi),
    rawExpression t, rawExpression b]
  | .forallE n t b bi => atom "forall" #[toJson n.toString, toJson (reprStr bi),
    rawExpression t, rawExpression b]
  | .letE n t v b nd => atom "let" #[toJson n.toString, toJson nd,
    rawExpression t, rawExpression v, rawExpression b]
  | .lit (.natVal n) => atom "nat" #[toJson n]
  | .lit (.strVal s) => atom "string" #[toJson s]
  | .mdata _ b => rawExpression b
  | .proj n i b => atom "proj" #[name n, toJson i, rawExpression b]

def evidence (e : Expr) (s : State) : MetaM Json := do
  let mut types := []
  let mut values := []
  for id in s.locals do
    let d := (← getLCtx).get! id
    types := types ++ [(identifier id.name, rawExpression (← instantiateMVars d.type))]
    values := values ++ [(identifier id.name, ← match d.value? with
      | none => pure Json.null
      | some v => pure (rawExpression (← instantiateMVars v)))]
  return Json.mkObj [("body", rawExpression (← instantiateMVars e)),
    ("local_types", Json.mkObj types), ("local_values", Json.mkObj values)]

def availableLocals (s : State) : MetaM Json := do
  let mut locals := #[]
  for id in s.locals do
    let decl := (← getLCtx).get! id
    locals := locals.push (Json.mkObj [("id", toJson (identifier decl.fvarId.name)),
      ("name", toJson decl.userName.toString),
      ("type", rawExpression (← instantiateMVars decl.type)),
      ("is_let", toJson decl.isLet), ("value", match decl.value? with
        | some e => rawExpression e | none => Json.null)])
  return Json.arr locals

partial def renameBinders (e : Expr) (depth : Nat := 0) : Expr :=
  let n := Name.mkSimple s!"b{depth}"
  match e with
  | .lam _ t b bi => .lam n (renameBinders t depth) (renameBinders b (depth + 1)) bi
  | .forallE _ t b bi => .forallE n (renameBinders t depth) (renameBinders b (depth + 1)) bi
  | .letE _ t v b nd => .letE n (renameBinders t depth) (renameBinders v depth)
    (renameBinders b (depth + 1)) nd
  | .app f a => .app (renameBinders f depth) (renameBinders a depth)
  | .mdata _ b => renameBinders b depth
  | .proj n i b => .proj n i (renameBinders b depth)
  | e => e

def pretty (e : Expr) (s : State) : MetaM String := do
  let lctx ← getLCtx
  let mut pending := s.locals
  let mut ordered : Array FVarId := #[]
  while !pending.isEmpty do
    let mut next : Option FVarId := none
    for id in pending do
      let type ← instantiateMVars (lctx.get! id).type
      let decl := lctx.get! id
      let value ← decl.value?.mapM instantiateMVars
      let hasPending (e : Expr) := (e.find? fun e => match e with
        | .fvar other => pending.contains other
        | _ => false).isSome
      let dependency := hasPending type || value.any hasPending
      /- Both the type and the value must precede a let binder. -/
      if !dependency then
        next := some id
        break

    let some id := next | throwError "cyclic local-type dependencies"
    ordered := ordered.push id
    pending := pending.filter (· != id)
  let mut closed := renameBinders (← instantiateMVars e)
  for id in ordered.reverse do
    let i := (s.locals.idxOf? id).getD 0
    let type ← instantiateMVars (lctx.get! id).type
    let body := closed.abstract #[mkFVar id]
    closed ← match (lctx.get! id).value? with
      | none => pure (.forallE (.mkSimple s!"x{i}") (renameBinders type) body .default)
      | some value => do
        pure (.letE (.mkSimple s!"x{i}") (renameBinders type)
          (renameBinders (← instantiateMVars value)) body false)
  let levels := s.universes.mapIdx fun i _ => Level.param (.mkSimple s!"u{i}")
  closed := closed.instantiateLevelParamsArray s.universes levels
  if closed.hasFVar then throwError "pretty-printed normalized type is not closed"
  withLCtx {} #[] do
    withOptions (fun _ => ({} : Options).setBool `pp.all true
        |>.setBool `pp.fullNames true |>.setBool `pp.universes true
        |>.setBool `pp.notation false |>.setBool `pp.explicit true |>.setBool `pp.proofs true
        |>.setBool `pp.deepTerms true |>.set `pp.maxSteps (1000000000 : Nat)
        |>.set `maxRecDepth (1000000 : Nat) |>.set `maxHeartbeats (4000000 : Nat)) do
      return (← ppExpr closed).pretty 100

/-- A cap hit remains explicit evidence, never an omitted source occurrence. -/
def describe (e : Expr) : MetaM Json := do
  try
    let (j, s) ← normalizeWithState e
    return Json.mkObj [("normalized", j), ("pretty", toJson (← pretty e s)),
      ("raw", ← evidence e s), ("available_locals", ← availableLocals s)]
  catch error =>
    let message ← error.toMessageData.toString
    if !message.startsWith "NORMALIZATION_SIZE_LIMIT" then throw error
    return Json.mkObj [("normalized", Json.mkObj [("normalization_limit", toJson message)]),
      ("pretty", toJson ""), ("raw", Json.null), ("available_locals", Json.arr #[])]

end ProofReducer.Normalize
