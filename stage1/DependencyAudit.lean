import Lean
import Lean.Replay

open Lean

namespace ProofReducer.DependencyAudit

partial def name (n : Name) : Json :=
  match n with
  | .anonymous => .arr #[]
  | .str p s => match name p with
    | .arr xs => .arr (xs.push (toJson s))
    | _ => unreachable!
  | .num p i => match name p with
    | .arr xs => .arr (xs.push (toJson i))
    | _ => unreachable!

def decodeName (value : Json) : Except String Name := do
  let parts ← value.getArr?
  let mut result := Name.anonymous
  for part in parts do
    match part.getStr? with
    | .ok text => result := .str result text
    | .error _ => result := .num result (← part.getNat?)
  return result

partial def level (u : Level) : IO Json := do
  match u with
  | .zero => return toJson #["zero"]
  | .succ u => return .arr #[toJson "succ", ← level u]
  | .max u v => return .arr #[toJson "max", ← level u, ← level v]
  | .imax u v => return .arr #[toJson "imax", ← level u, ← level v]
  | .param n => return .arr #[toJson "param", name n]
  | .mvar _ => throw (IO.userError "unresolved universe metavariable in compiled declaration")

structure State where
  nodes : Std.HashMap USize Nat := {}
  next : Nat := 0

/-- Emit a DAG, never expand a shared expression into an exponential tree.
Python computes domain-separated SHA-256 Merkle hashes from these records. -/
unsafe def expression (ref : IO.Ref State) (out : IO.FS.Stream) (e : Expr) : IO Nat := do
  if let .mdata _ inner := e then return ← expression ref out inner
  if let some id := (← ref.get).nodes[ptrAddrUnsafe e]? then return id
  let (tag, payload, children) ← match e with
    | .bvar i => pure ("bvar", toJson i, #[])
    | .sort u => pure ("sort", ← level u, #[])
    | .const n us => pure ("const", .arr #[name n, .arr (← us.toArray.mapM level)], #[])
    | .app f a => pure ("app", Json.null, #[← expression ref out f, ← expression ref out a])
    | .lam _ t b bi => pure ("lam", toJson (reprStr bi), #[← expression ref out t, ← expression ref out b])
    | .forallE _ t b bi => pure ("forall", toJson (reprStr bi), #[← expression ref out t, ← expression ref out b])
    | .letE _ t v b nondep => pure ("let", toJson nondep, #[← expression ref out t, ← expression ref out v, ← expression ref out b])
    -- As text, because JSON readers limit how long a number can be.
    | .lit (.natVal n) => pure ("nat", toJson (toString n), #[])
    | .lit (.strVal s) => pure ("string", toJson s, #[])
    | .proj n i b => pure ("proj", .arr #[name n, toJson i], #[← expression ref out b])
    | .fvar _ | .mvar _ => throw (IO.userError "open expression in compiled declaration")
    | .mdata _ _ => unreachable!
  -- Taking the state through modifyGet releases the reference's old owner
  -- before insertion. get/set would keep the HashMap shared and copy its
  -- backing array for every expression node on large dependency cones.
  let id ← ref.modifyGet fun s =>
    (s.next, {nodes := s.nodes.insert (ptrAddrUnsafe e) s.next, next := s.next + 1})
  out.putStrLn (Json.mkObj [("node", toJson id), ("tag", toJson tag),
    ("payload", payload), ("children", toJson children)]).compress
  return id

unsafe def dependencies (e : Expr) : Array Name := Id.run do
  let mut seen : Std.HashSet USize := {}
  let mut names : Std.HashSet Name := {}
  let mut todo := #[e]
  while !todo.isEmpty do
    let e := todo.back!; todo := todo.pop
    if seen.contains (ptrAddrUnsafe e) then continue
    seen := seen.insert (ptrAddrUnsafe e)
    match e with
    | .const n _ => names := names.insert n
    | .app f a => todo := (todo.push f).push a
    | .lam _ t b _ | .forallE _ t b _ => todo := (todo.push t).push b
    | .letE _ t v b _ => todo := ((todo.push t).push v).push b
    | .mdata _ b => todo := todo.push b
    | .proj n _ b => names := names.insert n; todo := todo.push b
    | _ => pure ()
  return names.toArray

/-- No record-level BEq is used: these fields are shared by all five pins. -/
def sameConstantVal (a b : ConstantVal) : Bool :=
  a.name == b.name && a.levelParams == b.levelParams && a.type == b.type

def sameHints : ReducibilityHints → ReducibilityHints → Bool
  | .opaque, .opaque | .abbrev, .abbrev => true
  | .regular a, .regular b => a == b
  | _, _ => false

def sameSafety : DefinitionSafety → DefinitionSafety → Bool
  | .safe, .safe | .unsafe, .unsafe | .partial, .partial => true
  | _, _ => false

def sameRecursorRules : List RecursorRule → List RecursorRule → Bool
  | [], [] => true
  | a :: restA, b :: restB =>
    a.ctor == b.ctor && a.nfields == b.nfields && a.rhs == b.rhs && sameRecursorRules restA restB
  | _, _ => false

/-- Exact field-by-field structural equality, including every payload field.
Only primitive, Name, Level and Expr equality (and lists thereof) is used. -/
def sameCompiledConstant : ConstantInfo → ConstantInfo → Bool
  | .axiomInfo a, .axiomInfo b =>
    sameConstantVal a.toConstantVal b.toConstantVal && a.isUnsafe == b.isUnsafe
  | .defnInfo a, .defnInfo b =>
    sameConstantVal a.toConstantVal b.toConstantVal && a.value == b.value &&
      sameHints a.hints b.hints && sameSafety a.safety b.safety && a.all == b.all
  | .thmInfo a, .thmInfo b =>
    sameConstantVal a.toConstantVal b.toConstantVal && a.value == b.value && a.all == b.all
  | .opaqueInfo a, .opaqueInfo b =>
    sameConstantVal a.toConstantVal b.toConstantVal && a.value == b.value &&
      a.isUnsafe == b.isUnsafe && a.all == b.all
  | .inductInfo a, .inductInfo b =>
    sameConstantVal a.toConstantVal b.toConstantVal && a.numParams == b.numParams &&
      a.numIndices == b.numIndices && a.all == b.all && a.ctors == b.ctors &&
      a.numNested == b.numNested && a.isRec == b.isRec &&
      a.isUnsafe == b.isUnsafe && a.isReflexive == b.isReflexive
  | .ctorInfo a, .ctorInfo b =>
    sameConstantVal a.toConstantVal b.toConstantVal && a.induct == b.induct &&
      a.cidx == b.cidx && a.numParams == b.numParams && a.numFields == b.numFields &&
      a.isUnsafe == b.isUnsafe
  | .recInfo a, .recInfo b =>
    sameConstantVal a.toConstantVal b.toConstantVal && a.all == b.all &&
      a.numParams == b.numParams && a.numIndices == b.numIndices &&
      a.numMotives == b.numMotives && a.numMinors == b.numMinors &&
      sameRecursorRules a.rules b.rules && a.k == b.k && a.isUnsafe == b.isUnsafe
  | .quotInfo a, .quotInfo b =>
    sameConstantVal a.toConstantVal b.toConstantVal && match a.kind, b.kind with
      | .type, .type | .ctor, .ctor | .lift, .lift | .ind, .ind => true
      | _, _ => false
  | _, _ => false

/-- Discover the actual root closure from compiled headers. The external state
is loaded once. Only that state may seed kernel replay. Metadata extensions
are finalized from a separate view extended with the root modules. -/
unsafe def integratedImports (roots : Std.HashSet Name) (imports : Array Import) :
    IO (Environment × Environment) := do
  let mut todo := imports.reverse
  let mut seen : Std.HashSet Name := {}
  let mut external : Array Import := #[]
  while !todo.isEmpty do
    let i := todo.back!
    todo := todo.pop
    if seen.contains i.module then continue
    seen := seen.insert i.module
    if roots.contains i.module then
      let file ← findOLean i.module
      let (md, _) ← readModuleData file
      todo := todo ++ md.imports.reverse
    else
      external := external.push {module := i.module}
  withImporting do
    let (_, deps) ← (importModulesCore external).run
    let (_, full) ← (importModulesCore imports).run deps
    let env ← finalizeImport full imports {} 0 false true
    let seed ← finalizeImport deps external {} 0 false false
    unless seed.header.moduleNames.all (fun m => !roots.contains m) do
      throw (IO.userError "external replay seed contains a root module")
    let loaded : Std.HashSet Name := seed.header.moduleNames.foldl (fun a n => a.insert n) {}
    unless env.header.moduleNames.all (fun m => if roots.contains m then seen.contains m
        else loaded.contains m) do
      throw (IO.userError "incomplete external import closure")
    return (env, seed)

/-- Use the same most-private module parts as stock leanchecker. Private proof
realizations can occur in module data even when ordinary lookup omits them.
No string/name-pattern fallback fabricates a declaration. Every loaded local
constant is replayed by the stock kernel before proposition certification. -/
structure Replayed where
  checked : Environment
  raw : Std.HashMap Name ConstantInfo
  /-- Theorems whose proofs only the gate's own replay checks. -/
  reused : Std.HashSet Name := {}

/-- The constant as compiled. In `checked`, a reused theorem has only its statement. -/
def Replayed.find? (r : Replayed) (n : Name) : Option ConstantInfo :=
  if r.reused.contains n then r.raw[n]? else (r.checked.toKernelEnv.find? n).orElse (fun _ => r.raw[n]?)

/-- Theorems in these modules that the targets depend on. A package below them can't refer to them. -/
unsafe def targetTheorems (raw : Std.HashMap Name ConstantInfo) (targets : Array Name) : Std.HashSet Name := Id.run do
  let mut seen : Std.HashSet Name := {}
  let mut found : Std.HashSet Name := {}
  let mut todo := targets
  while !todo.isEmpty do
    let n := todo.back!
    todo := todo.pop
    if seen.contains n then continue
    seen := seen.insert n
    let some ci := raw[n]? | continue
    if ci.isTheorem then found := found.insert n
    todo := todo ++ dependencies ci.type
    if let some value := ci.value? (allowOpaque := true) then todo := todo ++ dependencies value
    match ci with
    | .recInfo d => todo := d.rules.foldl (fun a rule => a ++ dependencies rule.rhs) (todo ++ d.all.toArray)
    | .inductInfo d => todo := todo ++ d.all.toArray ++ d.ctors.toArray
    | .ctorInfo d => todo := todo.push d.induct
    | _ => pure ()
  return found

/-- With `proved` targets, the gate has a stock replay of everything that they depend on.
Their proofs then get no second check here, only their statements. Every other
proof is still replayed. -/
unsafe def replayPrivateParts (modules : Array String) (shared : Option Environment) (proved : Array Name) : IO Replayed := do
  let names := modules.map String.toName
  let roots : Std.HashSet Name := names.foldl (fun acc n => acc.insert n) {}
  let mut constants : Std.HashMap Name ConstantInfo := {}
  let mut imports : Std.HashSet Name := {}
  let mut repeated : Std.HashSet Name := {}
  for module in names do
    let file ← findOLean module
    let mut files := #[file]
    for level in #[OLeanLevel.server, OLeanLevel.private] do
      let part := level.adjustFileName file
      if ← part.pathExists then files := files.push part
    let parts ← readModuleDataParts files
    let some (md, _) := parts.back? | throw (IO.userError s!"missing private module data {module}")
    unless md.constNames.size == md.constants.size do
      throw (IO.userError s!"invalid private declaration count {module}")
    for imp in md.imports do
      if !roots.contains imp.module then imports := imports.insert imp.module
    for n in md.constNames, ci in md.constants do
      unless n == ci.name do throw (IO.userError s!"compiled private name differs {n}")
      if let some previous := constants[n]? then
        repeated := repeated.insert n
        -- Stock replay admits shared private theorem realizations only when
        -- name/type/universes/mutual block agree. Definitions never get this.
        unless sameCompiledConstant previous ci || (previous.isTheorem && ci.isTheorem &&
            previous.type == ci.type && previous.levelParams == ci.levelParams &&
            previous.name == ci.name && previous.all == ci.all) do
          throw (IO.userError s!"ambiguous compiled private declaration {n}")
      constants := constants.insert n ci
  let seed ← match shared with
    | none => importModules (imports.toArray.map fun n => {module := n}) {} (loadExts := false)
    | some seed => do
      unless imports.toArray.all (fun n => seed.header.moduleNames.contains n) do
        throw (IO.userError "missing external replay import")
      pure seed
  let mut reused : Std.HashSet Name := {}
  let mut statements := constants
  for n in targetTheorems constants proved do
    -- Two modules can hold different proofs. The gate's replay sees one of them.
    if repeated.contains n || (seed.toKernelEnv.find? n).isSome then continue
    let some ci := constants[n]? | continue
    reused := reused.insert n
    statements := statements.insert n (.axiomInfo {name := n, levelParams := ci.levelParams, type := ci.type, isUnsafe := false})
  unless reused.isEmpty do
    -- A definition can need a proof to compute. Then replay everything.
    try return {checked := ← seed.replay statements, raw := constants, reused}
    catch _ => pure ()
  return {checked := ← seed.replay constants, raw := constants}

def kernelProposition (env : Environment) (ci : ConstantInfo) : IO Bool := do
  let type ← match Kernel.check env {} ci.type with
    | .ok value => pure value
    | .error _ => throw (IO.userError s!"kernel helper-type check failed {ci.name}")
  let sort ← match Kernel.whnf env {} type with
    | .ok value => pure value
    | .error _ => throw (IO.userError s!"kernel helper-type reduction failed {ci.name}")
  return sort == .sort .zero

/-- The definition with this public name. It can be private to its module. -/
def helperDefinition? (env : Environment) (parent : Name) : Option Name :=
  if (env.getModuleIdxFor? parent).isSome then some parent
  else env.header.moduleNames.findSome? fun m =>
    let n := mkPrivateNameCore m parent
    if (env.getModuleIdxFor? n).isSome then some n else none

/-- Resolve real compiled prefix owners, then check every kept declaration in
all imported modules that can depend on those owners. No family-name allowlist.
Source-command ownership is separately frozen from authenticated .ilean ranges. -/
unsafe def removedOwners (env : Environment) (constants : Replayed) (request : Json) : IO Json := do
  let checks := (request.getObjValAs? (Array Json) "removed_owner_checks").toOption.getD #[]
  let removedKeys := (request.getObjValAs? (Array Json) "planned_removed_keys").toOption.getD #[]
  let mut removed : Std.HashSet Name := {}
  for key in removedKeys do removed := removed.insert (← IO.ofExcept (decodeName key))
  let mut wanted : Std.HashSet Name := {}
  let mut affected : Std.HashSet Name := {}
  let mut owners := #[]
  for check in checks do
    let key ← IO.ofExcept (check.getObjVal? "key")
    let source ← IO.ofExcept (check.getObjVal? "source_key")
    let n ← IO.ofExcept (decodeName key)
    let parent ← IO.ofExcept (decodeName source)
    let expectedModule ← IO.ofExcept (check.getObjValAs? String "module")
    let publicName := privateToUserName n
    let privateResolved := isPrivateName n && parent.isPrefixOf publicName && n != parent
    unless n != parent && (parent.isPrefixOf n || privateResolved) && removed.contains parent && removed.contains n do
      throw (IO.userError s!"invalid removed-source compiled prefix owner {n}")
    let some _ := constants.find? n | throw (IO.userError s!"missing compiled helper {n}")
    let some _ := constants.find? parent | throw (IO.userError s!"missing compiled source owner {parent}")
    let some owner := env.getModuleIdxFor? n | throw (IO.userError s!"helper has no compiled owner {n}")
    let some parentOwner := env.getModuleIdxFor? parent | throw (IO.userError s!"source has no compiled owner {parent}")
    let module := env.header.moduleNames[owner.toNat]!
    unless owner == parentOwner && module.toString == expectedModule do
      throw (IO.userError s!"removed-source compiled module ownership differs {n}")
    wanted := wanted.insert n
    affected := affected.insert module
    owners := owners.push (Json.mkObj [("key", key), ("source_key", source),
      ("module", toJson module.toString), ("compiled_prefix_owner", toJson true),
      ("private_name_resolution", toJson privateResolved), ("resolved_name", name publicName)])
  -- The definition of a private matcher splitter can stay, or be in another
  -- module. Only proofs may refer to such a splitter.
  let mut splitters := #[]
  let mut splitterNames : Std.HashSet Name := {}
  for check in (request.getObjValAs? (Array Json) "splitter_checks").toOption.getD #[] do
    let key ← IO.ofExcept (check.getObjVal? "key")
    let source ← IO.ofExcept (check.getObjVal? "source_key")
    let n ← IO.ofExcept (decodeName key)
    let parent ← IO.ofExcept (decodeName source)
    let expectedModule ← IO.ofExcept (check.getObjValAs? String "module")
    unless isPrivateName n && (privateToUserName parent).isPrefixOf (privateToUserName n) do
      throw (IO.userError s!"invalid private splitter {n}")
    let some _ := constants.find? n | throw (IO.userError s!"missing compiled helper {n}")
    let some _ := constants.find? parent | throw (IO.userError s!"missing compiled helper parent {parent}")
    let some owner := env.getModuleIdxFor? n | throw (IO.userError s!"helper has no compiled owner {n}")
    let module := env.header.moduleNames[owner.toNat]!
    unless module.toString == expectedModule do
      throw (IO.userError s!"private splitter module differs {n}")
    splitterNames := splitterNames.insert n
    affected := affected.insert module
    splitters := splitters.push (Json.mkObj [("key", key), ("source_key", source), ("module", toJson module.toString)])
  -- A module also stores other hidden helpers, for definitions here or in other
  -- packages. The definition must exist. Again, only proofs may refer to the helper. One that another module could also have must be a theorem, or
  -- be gone from the whole result.
  let rootModules := (request.getObjValAs? (Array String) "root_modules").toOption.getD #[]
  let rootSet : Std.HashSet Name := rootModules.foldl (fun acc m => acc.insert m.toName) {}
  let mut hidden := #[]
  for check in (request.getObjValAs? (Array Json) "hidden_checks").toOption.getD #[] do
    let key ← IO.ofExcept (check.getObjVal? "key")
    let source ← IO.ofExcept (check.getObjVal? "source_key")
    let n ← IO.ofExcept (decodeName key)
    let parent ← IO.ofExcept (decodeName source)
    let module := (← IO.ofExcept (check.getObjValAs? String "module")).toName
    unless parent != privateToUserName n && parent.isPrefixOf (privateToUserName n) do
      throw (IO.userError s!"invalid hidden helper {n}")
    let some ci := constants.find? n | throw (IO.userError s!"missing compiled helper {n}")
    unless ci.isTheorem || removed.contains n || privatePrefix? n == privatePrefix? (mkPrivateNameCore module `x) do
      throw (IO.userError s!"shared hidden helper is not a theorem {n}")
    if (helperDefinition? env parent).isNone then
      throw (IO.userError s!"no definition for hidden helper {n}")
    let some position := env.getModuleIdx? module | throw (IO.userError s!"helper module is not imported {module}")
    unless rootSet.contains module && env.header.moduleData[position.toNat]!.constNames.contains n do
      throw (IO.userError s!"module does not hold helper {n}")
    splitterNames := splitterNames.insert n
    affected := affected.insert module
    hidden := hidden.push (Json.mkObj [("key", key), ("source_key", source), ("module", toJson module.toString),
      ("theorem", toJson ci.isTheorem)])
  -- Imported modules form a DAG. A fixed point also handles any header order.
  let mut changed := true
  while changed do
    changed := false
    for module in env.header.moduleNames, md in env.header.moduleData do
      if !affected.contains module && md.imports.any (fun i => affected.contains i.module) then
        affected := affected.insert module
        changed := true
  let mut kept := 0
  let mut references := #[]
  let mut splitterReferences := #[]
  let mut visited : Std.HashSet Name := {}
  if !wanted.isEmpty || !splitterNames.isEmpty then
    for module in env.header.moduleNames, md in env.header.moduleData do
      if !affected.contains module then continue
      for n in md.constNames do
        if removed.contains n || visited.contains n then continue
        visited := visited.insert n
        let some ci := constants.find? n | throw (IO.userError s!"missing kept compiled declaration {n}")
        kept := kept + 1
        let mut edges := dependencies ci.type
        if let some value := ci.value? (allowOpaque := true) then
          edges := edges ++ dependencies value
        if let .recInfo r := ci then
          for rule in r.rules do edges := edges ++ dependencies rule.rhs
        for edge in edges do
          if wanted.contains edge then
            references := references.push (Json.mkObj [("kept", name n), ("helper", name edge)])
        if !splitterNames.contains n then
          for edge in (if ci.isTheorem then dependencies ci.type else edges) do
            if splitterNames.contains edge then
              splitterReferences := splitterReferences.push (Json.mkObj [("kept", name n), ("helper", name edge)])
  return Json.mkObj [("owners", .arr owners), ("splitters", .arr splitters), ("hidden_helpers", .arr hidden), ("splitter_references", .arr splitterReferences), ("kept_declarations_checked", toJson kept),
    ("affected_modules", toJson (affected.toArray.map Name.toString)),
    ("kept_references", .arr references), ("complete", toJson true)]

/-- Printed statement and axioms of each target, as the target audit reports them. -/
unsafe def statements (env : Environment) (targets : Array String) : IO (Array Json) := do
  let mut rows := #[]
  for target in targets do
    let n := target.toName
    let some ci := env.find? n | throw (IO.userError s!"missing target {target}")
    if let .axiomInfo _ := ci then throw (IO.userError s!"target is an axiom: {target}")
    let some owner := env.getModuleIdxFor? n | throw (IO.userError s!"no owner for {target}")
    let ((statement, axioms), _) ← (do
      let expression ← Meta.ppExpr ci.type
      let axioms ← collectAxioms n
      pure (expression.pretty, axioms)).run' |>.toIO
        {fileName := "<dependency-audit>", fileMap := default,
          options := ({} : Options).setBool `pp.fullNames true |>.setBool `pp.universes true |>.setBool `pp.explicit true
            |>.setBool `pp.notation false} {env := env}
    rows := rows.push <| Json.mkObj [("name", toJson target),
      ("module", toJson env.header.moduleNames[owner.toNat]!.toString), ("type", toJson statement),
      ("axioms", toJson (axioms.map Name.toString)),
      ("kind", toJson (if ci.isTheorem then "theorem" else "other"))]
  return rows

/-- A quick look at a build before its full audit: which of these helpers does a
statement or definition use, or has no definition? -/
unsafe def unsupported (request : Json) (output : String) : IO Unit := do
  let rootModules ← IO.ofExcept (request.getObjValAs? (Array String) "root_modules")
  let rootSet : Std.HashSet Name := rootModules.foldl (fun acc m => acc.insert m.toName) {}
  let checks ← IO.ofExcept (request.getObjValAs? (Array Json) "unsupported_checks")
  let mut removed : Std.HashSet Name := {}
  for key in (request.getObjValAs? (Array Json) "planned_removed_keys").toOption.getD #[] do
    removed := removed.insert (← IO.ofExcept (decodeName key))
  let mut wanted : Std.HashSet Name := {}
  let mut parents : Std.HashMap Name (Array (Name × Name)) := {}
  for check in checks do
    let n ← IO.ofExcept (decodeName (← IO.ofExcept (check.getObjVal? "key")))
    wanted := wanted.insert n
    if (check.getObjValAs? Bool "hidden").toOption.getD false then
      let parent ← IO.ofExcept (decodeName (← IO.ofExcept (check.getObjVal? "source_key")))
      let module := (← IO.ofExcept (check.getObjValAs? String "module")).toName
      parents := parents.insert module ((parents.getD module #[]).push (n, parent))
  let mut bad : Std.HashSet Name := {}
  unless parents.isEmpty do
    -- Two modules can declare the same name, and Lean can't import both.
    let together ← try some <$> importModules (parents.keysArray.map fun m => {module := m}) {} (loadExts := false)
      catch _ => pure none
    for (module, rows) in parents do
      let env ← match together with
        | some env => pure env
        | none => importModules #[{module}] {} (loadExts := false)
      for (n, parent) in rows do
        if (helperDefinition? env parent).isNone then bad := bad.insert n
  for module in rootSet do
    -- Not every module of the project is part of the build.
    let some file ← (try some <$> findOLean module catch _ => pure none) | continue
    unless ← file.pathExists do continue
    let mut files := #[file]
    for level in #[OLeanLevel.server, OLeanLevel.private] do
      let part := level.adjustFileName file
      if ← part.pathExists then files := files.push part
    let parts ← readModuleDataParts files
    let some (md, _) := parts.back? | continue
    for ci in md.constants do
      if removed.contains ci.name || wanted.contains ci.name then continue
      let mut edges := dependencies ci.type
      unless ci.isTheorem do
        if let some value := ci.value? (allowOpaque := true) then edges := edges ++ dependencies value
        if let .recInfo r := ci then
          for rule in r.rules do edges := edges ++ dependencies rule.rhs
      for edge in edges do
        if wanted.contains edge then bad := bad.insert edge
  IO.FS.writeFile output (Json.mkObj [("complete", toJson true), ("unsupported", .arr (bad.toArray.map name))]).compress

unsafe def inspect (input output : String) : IO Unit := do
  let request ← IO.ofExcept (Json.parse (← IO.FS.readFile input))
  let modules ← IO.ofExcept (request.getObjValAs? (Array String) "modules")
  let targets ← IO.ofExcept (request.getObjValAs? (Array String) "targets")
  let rootModules ← IO.ofExcept (request.getObjValAs? (Array String) "root_modules")
  let rootSet : Std.HashSet Name := rootModules.foldl (fun acc m => acc.insert m.toName) {}
  unless modules.all (fun m => rootSet.contains m.toName) do
    throw (IO.userError "dependency audit imports a module outside its root-package scope")
  let requiredKeys := (request.getObjValAs? (Array Json) "required_keys").toOption.getD #[]
  let inspectKeys := (request.getObjValAs? (Array Json) "inspect_keys").toOption.getD #[]
  let valueKeys := (request.getObjValAs? (Array Json) "value_keys").toOption.getD #[]
  let valueNames ← valueKeys.mapM fun key => IO.ofExcept (decodeName key)
  let required ← requiredKeys.mapM fun key => IO.ofExcept (decodeName key)
  let inspected ← inspectKeys.mapM fun key => IO.ofExcept (decodeName key)
  let imports : Array Import := modules.map fun m => {module := m.toName}
  let mode := (request.getObjValAs? String "fingerprint_mode").toOption.getD "ordinary"
  let (env, shared) ← if mode == "ordinary" then do
      let env ← importModules imports {} (loadExts := true)
      pure (env, none)
    else do
      unless mode == "original" || mode == "candidate" do throw (IO.userError "bad fingerprint mode")
      let (env, seed) ← integratedImports rootSet imports
      pure (env, some seed)
  let replayModules := env.header.moduleNames.filter (fun m => rootSet.contains m)
  let proved := (request.getObjValAs? Bool "targets_replayed").toOption.getD false
  let constants ← replayPrivateParts (replayModules.map Name.toString) shared (if proved then targets.map String.toName else #[])
  let {checked, raw, reused} := constants
  let mut replayed := 0
  let mut compiledOnly := 0
  let mut inputCount := 0
  let out ← IO.FS.Stream.ofHandle <$> IO.FS.Handle.mk output .write
  let ref ← IO.mkRef ({} : State)
  out.putStrLn (Json.mkObj [("schema", toJson (1 : Nat)), ("modules", toJson modules),
    ("targets", toJson targets), ("root_modules", toJson rootModules),
    ("identity_scope", toJson "root-package-target-dependencies-v1"),
    ("replayed_root_modules", toJson (replayModules.map Name.toString)), ("helper_certification", toJson "stock replay + Kernel.check/whnf type : Prop"), ("required_keys", .arr requiredKeys), ("inspect_keys", .arr inspectKeys), ("value_keys", .arr valueKeys)]).compress
  out.putStrLn (Json.mkObj [("statements", .arr (← statements env targets))]).compress
  out.putStrLn (Json.mkObj [("removed_owner_certificate", ← removedOwners env constants request)]).compress
  let mut seen : Std.HashSet Name := {}
  -- Target/required work is popped before metadata-only requests.
  let mut todo := (inspected.map fun n => (n, false)) ++
    ((targets.map String.toName ++ required).map fun n => (n, true))
  let mut total := 0
  let mut external := 0
  let mut axioms := #[]
  while !todo.isEmpty do
    let (n, inTarget) := todo.back!; todo := todo.pop
    if seen.contains n then continue
    seen := seen.insert n
    let some ci := (constants.find? n).orElse (fun _ => env.find? n)
      | throw (IO.userError s!"missing compiled target dependency {n}")
    match ci with
    | .defnInfo _ | .opaqueInfo _ | .thmInfo _ =>
      if (ci.value? (allowOpaque := true)).isNone then
        throw (IO.userError s!"compiled value unavailable for {n}")
    | _ => pure ()
    let owner := match env.getModuleIdxFor? n with
      | some idx => env.header.moduleNames[idx.toNat]!.toString
      | none => "<kernel primitive>"
    let inRoot := rootSet.contains owner.toName
    -- Keep the complete target proof/type axiom walk, including dependencies.
    -- Their declaration bodies are traversed but never emitted into the hash DAG.
    if inTarget then
      todo := todo ++ ((dependencies ci.type).map fun x => (x, true))
      if let some value := ci.value? (allowOpaque := true) then
        todo := todo ++ ((dependencies value).map fun x => (x, true))
      match ci with
      | .recInfo d =>
        for rule in d.rules do
          todo := todo ++ ((dependencies rule.rhs).map fun x => (x, true))
        todo := todo ++ (d.all.toArray.map fun x => (x, true))
      | .inductInfo d => todo := todo ++ ((d.all.toArray ++ d.ctors.toArray).map fun x => (x, true))
      | .ctorInfo d => todo := todo.push (d.induct, true)
      | .axiomInfo _ => axioms := axioms.push n.toString
      | _ => pure ()
    if !inRoot then
      if required.contains n || inspected.contains n || valueNames.contains n then
        throw (IO.userError s!"explicit identity request is outside root package {n}")
      external := external + 1
      continue
    let ci ← if shared.isSome then do
        let some source := raw[n]? | throw (IO.userError s!"missing compiled root input {n}")
        if mode == "original" then
          pure source
        else if source.isUnsafe || source.isPartial || reused.contains n then
          pure source
        else
          let some verified := checked.toKernelEnv.find? n
            | throw (IO.userError s!"stock replay omitted safe declaration {n}")
          pure verified
      else pure ci
    if shared.isSome then
      if mode == "original" then inputCount := inputCount + 1
      else if ci.isUnsafe || ci.isPartial then compiledOnly := compiledOnly + 1
      else replayed := replayed + 1
    let (parent, _) ← (Meta.isEqnThm? n).toIO
      {fileName := "<dependency-audit>", fileMap := default} {env := env}
    let auxRec := isAuxRecursor env n
    let matcher := Meta.isMatcherCore env n
    let isInst := Meta.isInstanceCore env n
    let helperRequested := inspected.contains n || valueNames.contains n
    -- Replay returns an elaborator wrapper whose async lookup can omit newly
    -- checked private constants. Query the actual replayed kernel map.
    -- Certify the actual type of every root declaration, including theorem
    -- bodies and Prop-valued definitions. No kind/name/extension flag suffices.
    let canCertify := !ci.isUnsafe && !ci.isPartial && (checked.toKernelEnv.find? n).isSome
    let proposition ← if canCertify then kernelProposition checked ci else pure false
    let protectValue := !ci.isTheorem || parent.isSome || auxRec || matcher || isInst
    let hashValue := protectValue || helperRequested
    let guarded := inTarget && protectValue && !proposition
    let type ← expression ref out ci.type
    let mut values := #[]
    if hashValue then
      if let some value := ci.value? (allowOpaque := true) then
        values := values.push (← expression ref out value)
    let mut extra := #[]
    let kind ← match ci with
      | .defnInfo d => do
        extra := #[toJson (reprStr d.safety), toJson (d.all.map Name.toString)]
        pure "definition"
      | .opaqueInfo d => do extra := #[toJson d.isUnsafe]; pure "opaque"
      | .inductInfo d => do
        extra := #[toJson d.numParams, toJson d.numIndices, toJson (d.all.map Name.toString),
          toJson (d.ctors.map Name.toString), toJson d.numNested, toJson d.isRec, toJson d.isUnsafe, toJson d.isReflexive]
        pure "inductive"
      | .ctorInfo d => do
        extra := #[name d.induct, toJson d.cidx, toJson d.numParams, toJson d.numFields, toJson d.isUnsafe]
        pure "constructor"
      | .recInfo d => do
        extra := #[toJson (d.all.map Name.toString), toJson d.numParams, toJson d.numIndices,
          toJson d.numMotives, toJson d.numMinors, toJson d.k, toJson d.isUnsafe]
        for rule in d.rules do
          extra := extra.push (.arr #[name rule.ctor, toJson rule.nfields])
          values := values.push (← expression ref out rule.rhs)
        pure "recursor"
      | .axiomInfo _ => do
        pure "axiom"
      | .thmInfo _ => pure "theorem"
      | .quotInfo _ => pure "quotient"
    out.putStrLn (Json.mkObj [("declaration", name n), ("name", toJson n.toString),
      ("kind", toJson kind), ("type_node", toJson type), ("value_nodes", toJson values),
      ("extra", .arr extra), ("level_params", toJson (ci.levelParams.map Name.toString)),
      ("owner", toJson owner), ("protected", toJson guarded),
      ("lean_auxiliary", toJson (parent.isSome || auxRec || matcher)),
      ("proof_irrelevant", toJson ci.isTheorem),
      ("kernel_proposition", toJson proposition),
      ("kernel_proposition_checked", toJson canCertify), ("instance", toJson isInst),
      ("in_target_environment", toJson inTarget),
      ("equation_parent", match parent with | none => Json.null | some n => name n)]).compress
    total := total + 1
  out.putStrLn (Json.mkObj [("complete", toJson true), ("declarations", toJson total),
    ("nodes", toJson (← ref.get).next), ("external_declarations_traversed", toJson external), ("axioms", toJson axioms)]).compress
  out.flush
  if let some seed := shared then
    let paths ← replayModules.mapM fun m => do
      let file ← findOLean m
      pure file.toString
    let marker := Json.mkObj [("paths", toJson paths), ("mode", toJson mode), ("seed_modules", toJson seed.header.moduleNames.size),
      ("root_modules", toJson replayModules.size), ("original", toJson inputCount),
      ("replayed", toJson replayed), ("compiled_only", toJson compiledOnly),
      ("total", toJson total), ("proofs_left_to_gate_replay", toJson reused.size), ("single_import_state", toJson true)]
    IO.FS.writeFile (output ++ ".execution.json") marker.compress
end ProofReducer.DependencyAudit

unsafe def main (args : List String) : IO Unit := do
  Lean.initSearchPath (← Lean.findSysroot)
  Lean.enableInitializersExecution
  match args with
  | [input, output] =>
    let request ← IO.ofExcept (Json.parse (← IO.FS.readFile input))
    if (request.getObjVal? "unsupported_checks").isOk then ProofReducer.DependencyAudit.unsupported request output
    else ProofReducer.DependencyAudit.inspect input output
  | _ => throw (IO.userError "expected dependency-audit request and output")
