import ProofReducer.Normalize

open Lean
namespace Stage2
unsafe def dependencies (e : Expr) : Array String := Id.run do
  let mut visited : Std.HashSet USize := {}
  let mut names : Std.HashSet String := {}
  let mut stack := #[e]
  while !stack.isEmpty do
    let e := stack.back!
    stack := stack.pop
    if visited.contains (ptrAddrUnsafe e) then continue
    visited := visited.insert (ptrAddrUnsafe e)
    match e with
    | .const n _ => names := names.insert n.toString
    | .app f a => stack := (stack.push f).push a
    | .lam _ t b _ | .forallE _ t b _ => stack := (stack.push t).push b
    | .letE _ t v b _ => stack := ((stack.push t).push v).push b
    | .mdata _ b | .proj _ _ b => stack := stack.push b
    | _ => pure ()
  return names.toArray

partial def peel (e : Expr) (arity : Nat := 0) : Expr × Nat :=
  match e with
  | .mdata _ b => peel b arity
  | .lam _ _ b _ => peel b (arity+1)
  | _ => (e, arity)
partial def args (e : Expr) (xs : Array Expr := #[]) : Expr × Array Expr :=
  match e with
  | .mdata _ b => args b xs
  | .app f a => args f (#[a] ++ xs)
  | _ => (e, xs)
def arg (e : Expr) : Json :=
  match e with
  | .bvar i => Json.mkObj [("bvar",toJson i)]
  | .const n _ => Json.mkObj [("const",toJson n.toString)]
  | .lit _ => toJson "literal"
  | _ => toJson "complex"
def shape (e : Expr) : Json := Id.run do
  let (e, n) := peel e
  let (head, xs) := args e
  let target := match head with | .const n _ => toJson n.toString | _ => Json.null
  return Json.mkObj [("head",target),("arity",toJson n),("args",.arr (xs.map arg))]

partial def binders (e : Expr) : Array String :=
  match e with
  | .forallE n _ b _ => #[n.toString] ++ binders b
  | _ => #[]

partial def argument (e : Expr) (locals : Array String) (fuel : Nat := 24) : Json := Id.run do
  if fuel == 0 then return Json.null
  match e with
  | .mdata _ b => return argument b locals (fuel-1)
  | .bvar i => return if i < locals.size then Json.mkObj [("local",toJson locals[locals.size-i-1]!)] else Json.null
  | .const n _ => return Json.mkObj [("constant",toJson n.toString)]
  | .app _ _ =>
    let (head,xs) := args e
    return Json.mkObj [("application",.arr (#[argument head locals (fuel-1)] ++ xs.map (fun x => argument x locals (fuel-1))))]
  | _ => return Json.null

unsafe def applications (e : Expr) (selected : Std.HashSet String) : Json := Id.run do
  let mut stack := #[(e, (#[] : Array String))]
  let mut seen : Std.HashSet (USize × UInt64) := {}
  let mut found := #[]
  let mut count := 0
  while !stack.isEmpty && count < 500000 do
    let (e,locals) := stack.back!
    stack := stack.pop
    let key := (ptrAddrUnsafe e, hash locals)
    if seen.contains key then continue
    seen := seen.insert key
    count := count + 1
    let (head,xs) := args e
    if let .const name _ := head then
      if selected.contains name.toString then
        found := found.push (Json.mkObj [("target",toJson name.toString),("arguments",.arr (xs.map (fun x => argument x locals)))])
        for x in xs do stack := stack.push (x,locals)
        continue
    match e with
    | .app f a => stack := (stack.push (f,locals)).push (a,locals)
    | .lam n t b _ | .forallE n t b _ => stack := (stack.push (t,locals)).push (b,locals.push n.toString)
    | .letE n t v b _ => stack := ((stack.push (t,locals)).push (v,locals)).push (b,locals.push n.toString)
    | .mdata _ b | .proj _ _ b => stack := stack.push (b,locals)
    | _ => pure ()
  return Json.mkObj [("complete",toJson stack.isEmpty),("visited",toJson count),("calls",.arr found)]

unsafe def readConstant (file name : String) : IO ConstantInfo := do
  let mut paths := #[(System.FilePath.mk file)]
  for level in #[OLeanLevel.server, OLeanLevel.private] do
    let p := level.adjustFileName file
    if ← p.pathExists then paths := paths.push p
  let parts ← readModuleDataParts paths
  let some (md, _) := parts.back? | throw (IO.userError "missing alias module data")
  for n in md.constNames, c in md.constants do
    if n.toString == name then return c
  throw (IO.userError ("missing alias constant: " ++ name))

unsafe def certifiedAliases (request : Json) : IO (Std.HashMap Name Name) := do
  let mut result := {}
  for row in (request.getObjValAs? (Array Json) "alias_bindings").toOption.getD #[] do
    let name ← IO.ofExcept (row.getObjValAs? String "name")
    let target ← IO.ofExcept (row.getObjValAs? String "target")
    let left ← readConstant (← IO.ofExcept (row.getObjValAs? String "olean")) name
    let right ← readConstant (← IO.ofExcept (row.getObjValAs? String "target_olean")) target
    unless !left.isTheorem && left.levelParams.isEmpty && right.levelParams.isEmpty &&
      binders left.type == binders right.type &&
      Expr.equal (ProofReducer.Normalize.renameBinders left.type) (ProofReducer.Normalize.renameBinders right.type) do
      throw (IO.userError ("uncertified computational alias interface: " ++ name))
    let some value := left.value? | throw (IO.userError "alias has no value")
    let (body, arity) := peel value
    let (head, xs) := args body
    let .const callee levels := head | throw (IO.userError "alias body is not a constant")
    unless callee.toString == target && levels.isEmpty && xs.size == arity &&
      (xs.toList.zipIdx.all fun (x,i) => match x with | .bvar n => n == arity-i-1 | _ => false) do
      throw (IO.userError ("uncertified computational alias body: " ++ name))
    result := result.insert left.name right.name
  return result

def expandAliases (e : Expr) (aliases : Std.HashMap Name Name) : Expr :=
  e.replace fun x => match x with
    | .const n [] => (aliases[n]?).map (fun target => Expr.const target [])
    | _ => none

unsafe def readBatch (request : Json) : IO Unit := do
  let aliases ← certifiedAliases request
  let env ← mkEmptyEnvironment
  let rows ← IO.ofExcept (request.getObjValAs? (Array Json) "modules")
  let raw ← IO.ofExcept (request.getObjValAs? Bool "raw")
  let withCalls := (request.getObjValAs? Bool "with_calls").toOption.getD false
  let metadataOnly := (request.getObjValAs? Bool "metadata_only").toOption.getD false
  let onlySelected := (request.getObjValAs? Bool "selected_only").toOption.getD false
  let stream ← IO.getStdout
  for row in rows do
    let module ← IO.ofExcept (row.getObjValAs? String "module")
    let file ← IO.ofExcept (row.getObjValAs? String "olean")
    let requested ← IO.ofExcept (row.getObjValAs? (Array String) "names")
    let selected : Std.HashSet String := requested.foldl (fun s n => s.insert n) {}
    let mut paths := #[(System.FilePath.mk file)]
    for level in #[OLeanLevel.server, OLeanLevel.private] do
      let p := level.adjustFileName file
      if ← p.pathExists then paths := paths.push p
    let parts ← readModuleDataParts paths
    let some (md, _) := parts.back? | throw (IO.userError "missing module data")
    let mut previous : Std.HashMap String ConstantInfo := {}
    if let .ok other := row.getObjValAs? String "other_olean" then
      let mut otherPaths := #[(System.FilePath.mk other)]
      for level in #[OLeanLevel.server, OLeanLevel.private] do
        let p := level.adjustFileName other
        if ← p.pathExists then otherPaths := otherPaths.push p
      let otherParts ← readModuleDataParts otherPaths
      if let some (otherData, _) := otherParts.back? then
        for n in otherData.constNames, c in otherData.constants do
          previous := previous.insert n.toString c
    for name in md.constNames, info in md.constants do
      let name := name.toString
      if (raw || onlySelected) && !(selected.contains name) then continue
      let mut fields := [("module",toJson module),("name",toJson name)]
      if !raw then
        fields := fields ++ [("theorem",toJson info.isTheorem),("kind",toJson (match info with | .thmInfo _ => "theorem" | .defnInfo _ => "def" | .opaqueInfo _ => "opaque" | .axiomInfo _ => "axiom" | _ => "generated_or_inductive")),
          ("type_deps",toJson (dependencies info.type)),
          ("body_deps",toJson (((info.value? (allowOpaque := true)).map dependencies).getD #[]))]
      if selected.contains name then
        if let some old := previous[name]? then
          let oldType := ProofReducer.Normalize.renameBinders (expandAliases old.type aliases)
          let newType := ProofReducer.Normalize.renameBinders info.type
          fields := fields ++ [("context_equal",toJson (Expr.equal oldType newType && old.levelParams == info.levelParams)),
            ("context_policy",toJson "structural-alpha-binder-annotations-v1")]
        if withCalls then
          fields := fields ++ [("applications",(info.value? (allowOpaque := true)).map (fun e => applications e selected) |>.getD Json.null)]
        fields := fields ++ [("binders",toJson (binders info.type)), ("universe_params",toJson (info.levelParams.map Name.toString))]
        if raw then
          fields := fields ++ [("raw",Json.mkObj [("body",ProofReducer.Normalize.rawExpression info.type),
             ("local_types",Json.mkObj []),("local_values",Json.mkObj [])])]
        else if !metadataOnly then
          try
            let (value, _) ← (ProofReducer.Normalize.normalize info.type).run' |>.toIO
              {fileName := "<stage2-compiled-reader>",fileMap := default,
               options := ({} : Options).set `maxRecDepth (4096 : Nat) |>.set `maxHeartbeats (0 : Nat)} {env := env}
            fields := fields ++ [("normalized",value)]
          catch e => fields := fields ++ [("normalization_error",toJson (toString e))]
          fields := fields ++ [("shape",(info.value? (allowOpaque := true)).map shape |>.getD Json.null)]
      stream.putStrLn (Json.mkObj fields).compress
    stream.putStrLn (Json.mkObj [("complete",toJson module),("imports",toJson (md.imports.map (·.module.toString)))]).compress
    stream.flush
end Stage2
unsafe def main (args : List String) : IO UInt32 := do
  initSearchPath (← findSysroot)
  let request ← IO.ofExcept (Json.parse (← IO.FS.readFile args[0]!))
  Stage2.readBatch request
  return 0
